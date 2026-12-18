import datetime as dt
import html
import logging
import pathlib
import random
import sqlite3
from typing import Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import BadRequest, TelegramError
from telegram.ext import CallbackQueryHandler, CommandHandler

import database
from questions import QUESTIONS_EN, QUESTIONS_ML

logger = logging.getLogger(__name__)

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
BONUS = 20
CORRECT_POINTS = 10

FEATURES_DB_PATH = pathlib.Path(__file__).resolve().parent / "features.db"
db = sqlite3.connect(FEATURES_DB_PATH, check_same_thread=False)
db.row_factory = sqlite3.Row
db.executescript(
    """
    CREATE TABLE IF NOT EXISTS players(
        id INTEGER PRIMARY KEY,
        name TEXT,
        points INTEGER DEFAULT 0,
        bonus_day TEXT,
        play_day TEXT,
        streak INTEGER DEFAULT 0,
        notify INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS history(
        n INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        question TEXT,
        correct INTEGER,
        day TEXT
    );
    """
)
_player_cols = {r["name"] for r in db.execute("PRAGMA table_info(players)")}
if "dm_started" not in _player_cols:
    db.execute("ALTER TABLE players ADD COLUMN dm_started INTEGER DEFAULT 0")
if "best_streak" not in _player_cols:
    db.execute("ALTER TABLE players ADD COLUMN best_streak INTEGER DEFAULT 0")
db.commit()

CATEGORIES = {
    "all": "🎲 Mixed",
    "capital": "🏛 Capitals",
    "city": "🏙 Cities",
    "country": "🌍 Countries & GK",
    "element": "⚗️ Chemistry",
    "area": "📐 Area",
}
KEYWORDS = {
    "capital": ("തലസ്ഥാന", "capital"),
    "city": ("നഗരം", "city of"),
    "element": ("മൂലക", "അറ്റോമിക", "element", "atomic", "chemical"),
    "area": ("വിസ്തീർണ്ണ", "by area"),
}

OPTION_BADGES = ["🔵 A", "🟢 B", "🔴 C", "🟣 D"]
OPTION_STYLES = ["primary", "success", "danger", "primary"]
ML_QUESTION_SET = {q[0] for q in QUESTIONS_ML}


def category_of(question: str) -> str:
    for key, words in KEYWORDS.items():
        if any(w in question for w in words):
            return key
    return "country"


POOLS = {key: [] for key in CATEGORIES}
for item in QUESTIONS_ML + QUESTIONS_EN:
    POOLS["all"].append(item)
    POOLS[category_of(item[0])].append(item)


def today(offset: int = 0) -> str:
    return str(dt.datetime.now(IST).date() + dt.timedelta(days=offset))


# ---------------------------------------------------------------------------
# Colored Button & Safe HTML Helpers
# ---------------------------------------------------------------------------
def colored_btn(
    text: str,
    callback_data: Optional[str] = None,
    url: Optional[str] = None,
    style: Optional[str] = None,
) -> InlineKeyboardButton:
    kwargs: dict = {}
    if callback_data is not None:
        kwargs["callback_data"] = callback_data
    if url is not None:
        kwargs["url"] = url
    if style in ("primary", "success", "danger"):
        kwargs["api_kwargs"] = {"style": style}
    return InlineKeyboardButton(text, **kwargs)


def strip_button_styles(markup: InlineKeyboardMarkup) -> InlineKeyboardMarkup:
    rows = []
    for row in markup.inline_keyboard:
        rows.append(
            [InlineKeyboardButton(text=b.text, url=b.url, callback_data=b.callback_data) for b in row]
        )
    return InlineKeyboardMarkup(rows)


async def safe_send(bot, chat_id: int, text: str, reply_markup: Optional[InlineKeyboardMarkup] = None):
    try:
        return await bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode="HTML",
            reply_markup=reply_markup,
            disable_web_page_preview=True,
        )
    except BadRequest as exc:
        if "style" in str(exc).lower() and reply_markup is not None:
            return await bot.send_message(
                chat_id=chat_id,
                text=text,
                parse_mode="HTML",
                reply_markup=strip_button_styles(reply_markup),
                disable_web_page_preview=True,
            )
        raise


async def safe_reply(message, text: str, reply_markup: Optional[InlineKeyboardMarkup] = None):
    try:
        return await message.reply_text(
            text=text,
            parse_mode="HTML",
            reply_markup=reply_markup,
            disable_web_page_preview=True,
        )
    except BadRequest as exc:
        if "style" in str(exc).lower() and reply_markup is not None:
            return await message.reply_text(
                text=text,
                parse_mode="HTML",
                reply_markup=strip_button_styles(reply_markup),
                disable_web_page_preview=True,
            )
        raise


async def safe_edit(message, text: str, reply_markup: Optional[InlineKeyboardMarkup] = None):
    try:
        return await message.edit_text(
            text=text,
            parse_mode="HTML",
            reply_markup=reply_markup,
            disable_web_page_preview=True,
        )
    except BadRequest as exc:
        msg = str(exc).lower()
        if "message is not modified" in msg:
            return None
        if "style" in msg and reply_markup is not None:
            return await message.edit_text(
                text=text,
                parse_mode="HTML",
                reply_markup=strip_button_styles(reply_markup),
                disable_web_page_preview=True,
            )
        raise


def build_option_rows(options: list[str], callback_prefix: str) -> list[list[InlineKeyboardButton]]:
    buttons = []
    for i, opt in enumerate(options):
        badge = OPTION_BADGES[i] if i < len(OPTION_BADGES) else f"🔹 {i + 1}"
        style = OPTION_STYLES[i] if i < len(OPTION_STYLES) else "primary"
        label = f"{badge}. {str(opt)[:52]}"
        buttons.append(colored_btn(label, callback_data=f"{callback_prefix}:{i}", style=style))

    if len(buttons) == 4 and max(len(str(o)) for o in options) <= 13:
        return [[buttons[0], buttons[1]], [buttons[2], buttons[3]]]
    return [[b] for b in buttons]


# ---------------------------------------------------------------------------
# Player, DM Tracking & Merged Leaderboard (features.db + quizora.db)
# ---------------------------------------------------------------------------
def player(user) -> dict:
    with db:
        db.execute("INSERT OR IGNORE INTO players(id) VALUES(?)", (user.id,))
        db.execute(
            "UPDATE players SET name=? WHERE id=?",
            (user.first_name or user.username or "Player", user.id),
        )
    row = db.execute(
        "SELECT points, bonus_day, play_day, streak, notify, dm_started, best_streak FROM players WHERE id=?",
        (user.id,),
    ).fetchone()
    return {
        "points": row["points"] or 0,
        "bonus_day": row["bonus_day"],
        "play_day": row["play_day"],
        "streak": row["streak"] or 0,
        "notify": row["notify"] or 0,
        "dm_started": row["dm_started"] or 0,
        "best_streak": row["best_streak"] or 0,
    }


def mark_dm_started(user) -> bool:
    """Marks user as DM-verified and grants +50 one-time welcome bonus if not already claimed."""
    database.register_user(user.id, user.username, user.first_name)
    player(user)
    newly_claimed = database.claim_bonus(user.id)
    with db:
        if newly_claimed:
            db.execute(
                "UPDATE players SET dm_started=1, points=points+50 WHERE id=?",
                (user.id,),
            )
        else:
            db.execute("UPDATE players SET dm_started=1 WHERE id=?", (user.id,))
    return newly_claimed


def is_dm_started(user_id: int) -> bool:
    if database.has_claimed_bonus(user_id):
        return True
    row = db.execute(
        "SELECT dm_started, bonus_day, notify FROM players WHERE id=?",
        (user_id,),
    ).fetchone()
    if not row:
        return False
    return bool(row["dm_started"] == 1 or row["bonus_day"] or row["notify"] == 1)


def dm_started_count() -> int:
    row = db.execute(
        "SELECT COUNT(*) AS c FROM players WHERE dm_started=1 OR bonus_day IS NOT NULL OR notify=1"
    ).fetchone()
    return row["c"] if row else 0


def record_answer(query, result: str, question_text: Optional[str] = None) -> None:
    if result not in ("correct", "wrong"):
        return
    user = query.from_user
    p = player(user)

    if not question_text:
        lines = (query.message.text or "").splitlines()
        question_text = next((l[2:].strip() for l in lines if l.startswith("❓ ")), "")

    streak = p["streak"]
    if result == "correct":
        if p["play_day"] != today():
            streak = streak + 1 if p["play_day"] == today(-1) else 1
        else:
            streak = max(1, streak + 1) if streak >= 0 else 1
    else:
        if p["play_day"] != today():
            streak = streak if p["play_day"] == today(-1) else 0

    best_streak = max(p["best_streak"], streak)
    with db:
        db.execute(
            "UPDATE players SET points=points+?, play_day=?, streak=?, best_streak=? WHERE id=?",
            (CORRECT_POINTS if result == "correct" else 0, today(), streak, best_streak, user.id),
        )
        db.execute(
            "INSERT INTO history(user_id, question, correct, day) VALUES(?,?,?,?)",
            (user.id, question_text[:200], int(result == "correct"), today()),
        )


def get_merged_global_leaderboard(limit: int = 15) -> list[dict]:
    """Merges old scores from both features.db (players) and quizora.db (scores + bonus_claims)."""
    merged: dict[int, dict] = {}

    for r in db.execute("SELECT id, name, points, streak, best_streak FROM players").fetchall():
        uid = r["id"]
        merged[uid] = {
            "user_id": uid,
            "name": r["name"] or "Player",
            "points": r["points"] or 0,
            "correct": 0,
            "best_streak": max(r["best_streak"] or 0, r["streak"] or 0),
        }

    with database.get_connection() as conn:
        q_rows = conn.execute(
            """
            WITH agg_scores AS (
                SELECT user_id,
                       MAX(first_name) AS first_name,
                       MAX(username) AS username,
                       SUM(points) AS grp_pts,
                       SUM(correct_answers) AS grp_cor
                FROM scores
                GROUP BY user_id
            ),
            ids AS (
                SELECT user_id FROM agg_scores
                UNION
                SELECT user_id FROM bonus_claims
            )
            SELECT i.user_id,
                   COALESCE(NULLIF(u.first_name, ''), NULLIF(s.first_name, ''), u.username, s.username, 'Player') AS name,
                   COALESCE(s.grp_pts, 0) + CASE WHEN b.user_id IS NOT NULL THEN 50 ELSE 0 END AS q_pts,
                   COALESCE(s.grp_cor, 0) AS q_cor
            FROM ids i
            LEFT JOIN agg_scores s ON s.user_id = i.user_id
            LEFT JOIN users u ON u.user_id = i.user_id
            LEFT JOIN bonus_claims b ON b.user_id = i.user_id
            """
        ).fetchall()

    for r in q_rows:
        uid = r["user_id"]
        q_pts = r["q_pts"] or 0
        q_cor = r["q_cor"] or 0
        if uid in merged:
            merged[uid]["points"] = max(merged[uid]["points"], q_pts)
            merged[uid]["correct"] = max(merged[uid]["correct"], q_cor)
            if merged[uid]["name"] == "Player" and r["name"]:
                merged[uid]["name"] = r["name"]
        else:
            merged[uid] = {
                "user_id": uid,
                "name": r["name"] or "Player",
                "points": q_pts,
                "correct": q_cor,
                "best_streak": 0,
            }

    ranked = sorted(
        merged.values(),
        key=lambda x: (x["points"], x["correct"], x["best_streak"]),
        reverse=True,
    )
    return ranked[:limit]


def get_user_merged_stats(user_id: int) -> dict:
    board = get_merged_global_leaderboard(limit=5000)
    rank = next((idx for idx, r in enumerate(board, 1) if r["user_id"] == user_id), None)
    entry = next((r for r in board if r["user_id"] == user_id), None)

    total_hist, right_hist = db.execute(
        "SELECT COUNT(*), COALESCE(SUM(correct), 0) FROM history WHERE user_id=?",
        (user_id,),
    ).fetchone()

    p_row = db.execute(
        "SELECT points, streak, best_streak, play_day FROM players WHERE id=?",
        (user_id,),
    ).fetchone()

    pts = entry["points"] if entry else (p_row["points"] if p_row else 0)
    correct = max(right_hist or 0, entry["correct"] if entry else 0)
    attempts = max(total_hist or 0, correct)
    cur_streak = (p_row["streak"] or 0) if (p_row and p_row["play_day"] in (today(), today(-1))) else 0
    best_streak = max((p_row["best_streak"] or 0) if p_row else 0, cur_streak)

    return {
        "points": pts,
        "global_rank": rank,
        "attempts": attempts,
        "correct": correct,
        "streak": cur_streak,
        "best_streak": best_streak,
        "has_50": database.has_claimed_bonus(user_id),
    }


def get_rank_badge(points: int) -> str:
    if points >= 1000:
        return "💎 Grand Legend"
    if points >= 500:
        return "👑 Quizora Master"
    if points >= 250:
        return "🎓 Scholar"
    if points >= 100:
        return "⚡ Challenger"
    if points >= 30:
        return "📘 Learner"
    return "🌱 Rookie"


def build_progress_bar(pct: int, width: int = 8) -> str:
    filled = max(0, min(width, round((pct / 100) * width)))
    return "🟩" * filled + "⬜" * (width - filled)


def build_global_leaderboard_text(user_id: Optional[int] = None, user=None) -> str:
    rows = get_merged_global_leaderboard(limit=15)
    if not rows:
        return (
            "🏆 <b>QUIZORA LEADERBOARD</b>\n\n"
            "ഇതുവരെ Leaderboard-ൽ ആരുമില്ല!\n"
            "ആദ്യത്തെ ശരിയുത്തരം നൽകി #1 ആകൂ! 🚀"
        )
    medals = ["🥇", "🥈", "🥉"]
    lines = [
        "┏━━━━━━━━━━━━━━━━━━━━━━┓",
        "┃  🌍 <b>GLOBAL LEADERBOARD</b>  ┃",
        "┗━━━━━━━━━━━━━━━━━━━━━━┛",
        "",
    ]
    for idx, row in enumerate(rows, 1):
        prefix = medals[idx - 1] if idx <= 3 else f"<b>{idx}.</b>"
        safe_name = html.escape(str(row["name"] or "Player"))
        lines.append(f"{prefix} {safe_name} — <b>{row['points']} pts</b>")

    if user_id is not None:
        st = get_user_merged_stats(user_id)
        if st["points"] > 0 or st["global_rank"]:
            my_name = html.escape(user.first_name or "You") if user else "You"
            rk = f"#{st['global_rank']}" if st["global_rank"] else "—"
            lines.append("")
            lines.append(f"📍 <b>{my_name}:</b> {rk} • {st['points']} pts")

    return "\n".join(lines)


def build_profile_text(user, chat_id: Optional[int], is_group: bool) -> str:
    player(user)
    st = get_user_merged_stats(user.id)
    dm_ok = is_dm_started(user.id)

    accuracy = round((st["correct"] / st["attempts"]) * 100) if st["attempts"] > 0 else 0
    bar = build_progress_bar(accuracy)
    rank_badge = get_rank_badge(st["points"])
    global_rank_str = f"#{st['global_rank']}" if st["global_rank"] else "—"

    group_line = ""
    if is_group and chat_id is not None:
        g_score = database.get_score(chat_id, user.id)
        grp_pts = g_score["points"] if g_score else 0
        grp_cor = g_score["correct_answers"] if g_score else 0
        with database.get_connection() as conn:
            g_rows = conn.execute(
                """
                SELECT s.user_id,
                       s.points + CASE WHEN b.user_id IS NULL THEN 0 ELSE 50 END AS points,
                       s.correct_answers
                FROM scores s LEFT JOIN bonus_claims b ON b.user_id = s.user_id
                WHERE s.chat_id = ?
                UNION ALL
                SELECT u.user_id, 50 AS points, 0 AS correct_answers
                FROM users u JOIN bonus_claims b ON b.user_id = u.user_id
                WHERE NOT EXISTS (SELECT 1 FROM scores s2 WHERE s2.chat_id = ? AND s2.user_id = u.user_id)
                ORDER BY points DESC, correct_answers DESC
                """,
                (chat_id, chat_id),
            ).fetchall()
        g_rank = next((i for i, r in enumerate(g_rows, 1) if r["user_id"] == user.id), None)
        g_rank_str = f"#{g_rank} • " if g_rank else ""
        group_line = f"🏅 Group: <b>{g_rank_str}{grp_pts} Pts</b> (✅ {grp_cor})\n"

    safe_name = html.escape(user.first_name or "Player")
    uname_line = f"@{html.escape(user.username)}" if user.username else "No Username"
    dm_status = "✅ Verified DM Member" if dm_ok else "🔒 DM Not Started (+50 Bonus!)"

    return (
        "┏━━━━━━━━━━━━━━━━━━━━━━┓\n"
        "┃   👤 <b>QUIZORA PROFILE</b>   ┃\n"
        "┗━━━━━━━━━━━━━━━━━━━━━━┛\n"
        f"🪪 <b>{safe_name}</b>  •  <code>{uname_line}</code>\n"
        f"🎖 Badge: <b>{rank_badge}</b>\n"
        f"📡 Status: {dm_status}\n\n"
        f"⭐ <b>Total Points: {st['points']}</b> (Global {global_rank_str})\n"
        f"{group_line}"
        f"🎁 +50 Welcome Bonus: <b>{'✅ Claimed' if st['has_50'] else '❌ Not Claimed'}</b>\n\n"
        f"📊 Accuracy: <b>{accuracy}%</b> ({st['correct']}/{st['attempts']})\n"
        f"{bar}\n"
        f"🔥 Streak: <b>{st['streak']}</b>  •  🏆 Best Streak: <b>{st['best_streak']}</b>"
    )


# ---------------------------------------------------------------------------
# DM Menu & Solo Category Quiz UI
# ---------------------------------------------------------------------------
def main_menu(bot_username: Optional[str] = None) -> InlineKeyboardMarkup:
    rows = [
        [
            colored_btn("🎮 Play Solo Quiz", callback_data="m:play:all", style="success"),
            colored_btn("📚 Categories", callback_data="m:cats", style="primary"),
        ],
        [
            colored_btn("🏆 Leaderboard", callback_data="m:board", style="primary"),
            colored_btn("👤 My Profile", callback_data="m:profile", style="primary"),
        ],
        [
            colored_btn("🎁 Daily Bonus (+20)", callback_data="m:bonus", style="success"),
            colored_btn("🔥 Daily Streak", callback_data="m:streak", style="primary"),
        ],
        [
            colored_btn("📊 Quiz History", callback_data="m:history", style="primary"),
            colored_btn("🎯 Challenge", callback_data="m:challenge", style="primary"),
        ],
        [colored_btn("🔔 Daily Reminder", callback_data="m:notify", style="primary")],
    ]
    if bot_username:
        rows.append(
            [
                colored_btn(
                    "➕ Add Quizora to Your Group",
                    url=f"https://t.me/{bot_username}?startgroup=true",
                    style="success",
                )
            ]
        )
    rows.append([colored_btn("📢 Channel Updates", url="https://t.me/quizoraupdates")])
    return InlineKeyboardMarkup(rows)


BACK = InlineKeyboardMarkup([[colored_btn("⬅️ Back to Menu", callback_data="m:home", style="primary")]])


def build_dm_home_text(user, newly_claimed: bool = False, from_group: bool = False) -> str:
    st = get_user_merged_stats(user.id)
    badge = get_rank_badge(st["points"])
    rank_str = f"#{st['global_rank']}" if st["global_rank"] else "Unranked"
    safe_name = html.escape(user.first_name or "Player")

    banner = ""
    if newly_claimed:
        banner = "🎉 <b>+50 Welcome Bonus നിങ്ങളുടെ അക്കൗണ്ടിൽ ചേർത്തു!</b>\n\n"
    elif from_group:
        banner = "✅ <b>DM Verified!</b> ഇനി Group-ലും DM-ലും ഒരുപോലെ കളിക്കാം!\n\n"

    return (
        "┏━━━━━━━━━━━━━━━━━━━━━━┓\n"
        "┃   ✨ <b>QUIZORA QUIZ HUB</b>   ┃\n"
        "┗━━━━━━━━━━━━━━━━━━━━━━┛\n"
        f"👋 സ്വാഗതം, <b>{safe_name}</b>!\n\n"
        f"{banner}"
        f"🎖 Rank: <b>{badge}</b> ({rank_str})\n"
        f"⭐ Total Points: <b>{st['points']}</b>\n"
        f"🔥 Daily Streak: <b>{st['streak']}</b>\n\n"
        "👇 <i>താഴെ നിന്നും ഒരു option തിരഞ്ഞെടുക്കൂ!</i>"
    )


async def send_quiz(context, chat_id: int, category: str) -> None:
    pool = POOLS.get(category) or POOLS["all"]
    if not pool:
        return
    question, options, correct = random.choice(pool)
    qid = database.save_question(chat_id, question, correct)
    cat_label = CATEGORIES.get(category, "🎲 Mixed")
    lang_tag = "🇮🇳 Malayalam" if question in ML_QUESTION_SET else "🌍 English"

    rows = build_option_rows(options, f"answer:{qid}")
    rows.append(
        [
            colored_btn("➡️ Next", callback_data=f"m:play:{category}", style="success"),
            colored_btn("⬅️ Menu", callback_data="m:home", style="primary"),
        ]
    )
    text = (
        "┏━━━━━━━━━━━━━━━━━━━━━━┓\n"
        "┃   🧠 <b>QUIZORA SOLO QUIZ</b>  ┃\n"
        "┗━━━━━━━━━━━━━━━━━━━━━━┛\n"
        f"{cat_label}  •  {lang_tag}  •  🏆 +{CORRECT_POINTS} Pts\n\n"
        f"<blockquote>❓ <b>{html.escape(question)}</b></blockquote>\n"
        "👇 <i>ശരിയായ ഉത്തരം തൊടൂ!</i>"
    )
    await safe_send(context.bot, chat_id, text, reply_markup=InlineKeyboardMarkup(rows))


async def start(update, context):
    user, chat = update.effective_user, update.effective_chat
    database.register_user(user.id, user.username, user.first_name)
    if chat.type in ("group", "supergroup"):
        database.register_group_for_broadcast(chat.id, chat.title or "Telegram Group")
        return

    arg = context.args[0] if context.args else ""
    newly_claimed = mark_dm_started(user)
    from_group = arg.startswith("grp_") or arg == "claim50"
    p = player(user)

    if arg.startswith("ch_") and arg[3:].isdigit() and int(arg[3:]) != user.id:
        rival = db.execute("SELECT id, name, points FROM players WHERE id=?", (int(arg[3:]),)).fetchone()
        if rival:
            await safe_reply(
                update.message,
                (
                    f"🎯 <b>{html.escape(rival['name'] or 'Friend')}</b> നിങ്ങളെ challenge ചെയ്തു!\n\n"
                    f"👤 {html.escape(rival['name'] or 'Friend')}: <b>{rival['points']} pts</b>\n"
                    f"⭐ നിങ്ങൾ: <b>{p['points']} pts</b>"
                ),
            )
            try:
                await context.bot.send_message(
                    rival["id"],
                    f"🎯 {user.first_name} നിങ്ങളുടെ challenge സ്വീകരിച്ചു!",
                )
            except TelegramError:
                pass

    await safe_reply(
        update.message,
        build_dm_home_text(user, newly_claimed=newly_claimed, from_group=from_group),
        reply_markup=main_menu(context.bot.username),
    )


async def menu(update, context):
    query = update.callback_query
    await query.answer()
    user, chat_id = query.from_user, query.message.chat_id
    mark_dm_started(user)
    p = player(user)
    _, action, *extra = query.data.split(":")
    markup = BACK

    if action == "play":
        await send_quiz(context, chat_id, extra[0] if extra else "all")
        return

    if action == "home":
        await safe_send(
            context.bot,
            chat_id,
            build_dm_home_text(user),
            reply_markup=main_menu(context.bot.username),
        )
        return

    if action == "cats":
        text = "📚 <b>വിഷയം തിരഞ്ഞെടുക്കൂ</b>\n\nനിങ്ങൾക്ക് ഇഷ്ടമുള്ള category തിരഞ്ഞെടുത്ത് കളിക്കാം 👇"
        cat_rows = [[colored_btn(n, callback_data=f"m:play:{k}", style="primary")] for k, n in CATEGORIES.items()]
        cat_rows.append([colored_btn("⬅️ Back to Menu", callback_data="m:home", style="success")])
        markup = InlineKeyboardMarkup(cat_rows)

    elif action == "board":
        text = build_global_leaderboard_text(user.id, user)

    elif action in ("profile", "points"):
        if action == "points":
            st = get_user_merged_stats(user.id)
            text = f"💰 നിങ്ങളുടെ Total Points: <b>{st['points']}</b>"
        else:
            text = build_profile_text(user, None, False)

    elif action == "bonus":
        if p["bonus_day"] == today():
            text = "🎁 ഇന്നത്തെ Daily Bonus കിട്ടിക്കഴിഞ്ഞു. നാളെ വീണ്ടും വരൂ!"
        else:
            with db:
                db.execute(
                    "UPDATE players SET points=points+?, bonus_day=? WHERE id=?",
                    (BONUS, today(), user.id),
                )
            text = f"🎉 <b>+{BONUS} Daily Bonus Points!</b>\n\nനിങ്ങളുടെ അക്കൗണ്ടിൽ ചേർത്തു!"

    elif action == "streak":
        alive = p["play_day"] in (today(), today(-1))
        text = f"🔥 <b>Daily Streak:</b> {p['streak'] if alive else 0} ദിവസം\n🏆 <b>Best Streak:</b> {p['best_streak']} ദിവസം"

    elif action == "history":
        rows = db.execute(
            "SELECT question, correct FROM history WHERE user_id=? ORDER BY n DESC LIMIT 10",
            (user.id,),
        ).fetchall()
        text = "📊 <b>അവസാന 10 ഉത്തരങ്ങൾ</b>\n\n" + (
            "\n".join(f"{'✅' if ok else '❌'} {html.escape((q or '')[:80])}" for q, ok in rows)
            or "ഇതുവരെ ഒന്നുമില്ല."
        )

    elif action == "challenge":
        link = f"https://t.me/{context.bot.username}?start=ch_{user.id}"
        text = f"🎯 <b>Friend-നെ Challenge ചെയ്യൂ!</b>\n\nഈ link share ചെയ്യൂ:\n<code>{link}</code>"

    elif action == "notify":
        value = 0 if p["notify"] else 1
        with db:
            db.execute("UPDATE players SET notify=? WHERE id=?", (value, user.id))
        text = (
            "🔔 <b>Notifications ON!</b>\nദിവസവും രാവിലെ 9 മണിക്ക് quiz reminder അയക്കാം."
            if value
            else "🔕 <b>Notifications OFF.</b>"
        )
    else:
        return

    await safe_send(context.bot, chat_id, text, reply_markup=markup)


async def daily_reminder(context):
    ids = db.execute("SELECT id FROM players WHERE notify=1").fetchall()
    bot_username = context.bot.username
    for (user_id,) in ids:
        try:
            await safe_send(
                context.bot,
                user_id,
                "🔔 <b>ഇന്നത്തെ Quizora Quiz തയ്യാർ!</b>\nവേഗം വന്ന് streak നിലനിർത്തൂ 🔥",
                reply_markup=main_menu(bot_username),
            )
        except TelegramError:
            pass


def setup(application):
    application.add_handler(CommandHandler(["start", "menu"], start))
    application.add_handler(CallbackQueryHandler(menu, pattern="^m:"))
    application.job_queue.run_daily(daily_reminder, time=dt.time(9, 0, tzinfo=IST))
