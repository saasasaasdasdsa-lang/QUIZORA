import asyncio
import html
import logging
import os
import random
import time
from typing import Optional

from dotenv import load_dotenv
from telegram import (
    BotCommand,
    BotCommandScopeAllGroupChats,
    BotCommandScopeAllPrivateChats,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)
from telegram.constants import ChatType, ParseMode
from telegram.error import BadRequest, Forbidden, RetryAfter, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    ChatMemberHandler,
    CommandHandler,
    ContextTypes,
)

import database
import features
from questions import QUESTIONS_EN, QUESTIONS_ML

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
CHANNEL_URL = "https://t.me/quizoraupdates"

# True ആക്കിയാൽ Group-ൽ ഉത്തരം നൽകാൻ ആദ്യം Bot DM-ൽ /start അടിച്ചിരിക്കണം.
REQUIRE_DM_START = True

QUIZ_INTERVAL_SECONDS = 1800  # 30 minutes
WELCOME_BONUS_POINTS = 50
DAILY_BONUS_POINTS = 25
CORRECT_POINTS = 10

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)
logging.getLogger("httpx").setLevel(logging.WARNING)

BASIC_QUESTIONS = [
    ("ഇന്ത്യയുടെ തലസ്ഥാനം ഏതാണ്?", ["Mumbai", "New Delhi", "Kolkata", "Chennai"], 1),
    ("കേരളത്തിന്റെ തലസ്ഥാനം ഏതാണ്?", ["Kochi", "Kozhikode", "Thiruvananthapuram", "Kannur"], 2),
    ("ഇന്ത്യയുടെ ദേശീയ മൃഗം ഏതാണ്?", ["Lion", "Tiger", "Elephant", "Leopard"], 1),
    ("ലോകത്തിലെ ഏറ്റവും വലിയ സമുദ്രം ഏതാണ്?", ["Indian Ocean", "Atlantic Ocean", "Pacific Ocean", "Arctic Ocean"], 2),
    ("ഇന്ത്യയുടെ ദേശീയ പക്ഷി ഏതാണ്?", ["Parrot", "Peacock", "Eagle", "Sparrow"], 1),
    ("സൗരയൂഥത്തിലെ ഏറ്റവും വലിയ ഗ്രഹം ഏതാണ്?", ["Earth", "Mars", "Jupiter", "Venus"], 2),
    ("കേരളം രൂപം കൊണ്ട വർഷം ഏതാണ്?", ["1947", "1956", "1960", "1950"], 1),
    ("ഇന്ത്യയുടെ ആദ്യ പ്രധാനമന്ത്രി ആരായിരുന്നു?", ["Mahatma Gandhi", "Jawaharlal Nehru", "Sardar Patel", "Rajendra Prasad"], 1),
    ("മനുഷ്യ ശരീരത്തിലെ ഏറ്റവും വലിയ അവയവം ഏതാണ്?", ["Heart", "Liver", "Skin", "Brain"], 2),
    ("ജപ്പാന്റെ തലസ്ഥാനം ഏതാണ്?", ["Seoul", "Beijing", "Tokyo", "Bangkok"], 2),
    ("ഇന്ത്യയുടെ ദേശീയ പുഷ്പം ഏതാണ്?", ["Rose", "Lotus", "Sunflower", "Jasmine"], 1),
    ("ചന്ദ്രനിൽ ആദ്യമായി കാലുകുത്തിയ വ്യക്തി ആരാണ്?", ["Yuri Gagarin", "Neil Armstrong", "Buzz Aldrin", "Michael Collins"], 1),
    ("ലോകത്തിലെ ഏറ്റവും ഉയരം കൂടിയ പർവതം ഏതാണ്?", ["K2", "Kilimanjaro", "Mount Everest", "Kanchenjunga"], 2),
    ("ഇന്ത്യയുടെ ദേശീയ ഗാനം രചിച്ചത് ആരാണ്?", ["Bankim Chandra", "Rabindranath Tagore", "Kalidasa", "Premchand"], 1),
    ("ഒരു ആഴ്ചയിൽ എത്ര ദിവസങ്ങളുണ്ട്?", ["5", "6", "7", "8"], 2),
]

QUESTIONS = BASIC_QUESTIONS + QUESTIONS_ML + QUESTIONS_EN
ML_QUESTION_SET = {q[0] for q in (BASIC_QUESTIONS + QUESTIONS_ML)}

OPTION_BADGES = ["🔵 A", "🟢 B", "🔴 C", "🟣 D"]
OPTION_PLAIN_LETTERS = ["A", "B", "C", "D"]
OPTION_STYLES = ["primary", "success", "danger", "primary"]

GROUP_Q_META: dict[int, dict] = {}
DM_SOLO_SESSIONS: dict[int, dict] = {}
DM_SOLO_COUNTER = 0


# ---------------------------------------------------------------------------
# Additive Tables inside database.DB_PATH (quizora.db) — Old scores untouched!
# ---------------------------------------------------------------------------
def init_extras_db() -> None:
    with database.get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_extras (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                dm_started INTEGER DEFAULT 0,
                daily_points INTEGER DEFAULT 0,
                solo_points INTEGER DEFAULT 0,
                solo_correct INTEGER DEFAULT 0,
                total_attempts INTEGER DEFAULT 0,
                total_correct INTEGER DEFAULT 0,
                current_streak INTEGER DEFAULT 0,
                best_streak INTEGER DEFAULT 0,
                last_daily_ts INTEGER DEFAULT 0,
                joined_ts INTEGER DEFAULT 0
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS group_counters (
                chat_id INTEGER PRIMARY KEY,
                q_number INTEGER DEFAULT 0
            )
            """
        )
        conn.commit()


def extras_ensure_user(user_id: int, username: Optional[str], first_name: Optional[str]) -> None:
    now = int(time.time())
    with database.get_connection() as conn:
        row = conn.execute("SELECT user_id FROM user_extras WHERE user_id = ?", (user_id,)).fetchone()
        if row is None:
            conn.execute(
                """
                INSERT INTO user_extras (user_id, username, first_name, joined_ts)
                VALUES (?, ?, ?, ?)
                """,
                (user_id, username, first_name, now),
            )
        else:
            conn.execute(
                """
                UPDATE user_extras
                SET username = COALESCE(?, username),
                    first_name = COALESCE(?, first_name)
                WHERE user_id = ?
                """,
                (username, first_name, user_id),
            )
        conn.commit()


def extras_mark_dm_started(user_id: int, username: Optional[str], first_name: Optional[str]) -> bool:
    """Registers user in quizora.db, marks DM started, and claims one-time +50 bonus in bonus_claims."""
    database.register_user(user_id, username, first_name)
    extras_ensure_user(user_id, username, first_name)
    newly_claimed = database.claim_bonus(user_id)
    with database.get_connection() as conn:
        conn.execute("UPDATE user_extras SET dm_started = 1 WHERE user_id = ?", (user_id,))
        conn.commit()
    return newly_claimed


def extras_has_dm(user_id: int) -> bool:
    with database.get_connection() as conn:
        row = conn.execute("SELECT dm_started FROM user_extras WHERE user_id = ?", (user_id,)).fetchone()
        return bool(row and row["dm_started"] == 1)


def extras_get_user(user_id: int):
    with database.get_connection() as conn:
        return conn.execute("SELECT * FROM user_extras WHERE user_id = ?", (user_id,)).fetchone()


def extras_record_answer(
    user_id: int,
    username: Optional[str],
    first_name: Optional[str],
    is_correct: bool,
    solo_pts: int = 0,
    is_solo: bool = False,
) -> dict:
    extras_ensure_user(user_id, username, first_name)
    with database.get_connection() as conn:
        row = conn.execute(
            "SELECT current_streak, best_streak FROM user_extras WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        cur_streak = (row["current_streak"] + 1) if (row and is_correct) else 0
        best_streak = max(row["best_streak"] if row else 0, cur_streak)
        conn.execute(
            """
            UPDATE user_extras
            SET total_attempts = total_attempts + 1,
                total_correct = total_correct + ?,
                current_streak = ?,
                best_streak = ?,
                solo_points = solo_points + ?,
                solo_correct = solo_correct + ?
            WHERE user_id = ?
            """,
            (
                1 if is_correct else 0,
                cur_streak,
                best_streak,
                solo_pts,
                1 if (is_solo and is_correct) else 0,
                user_id,
            ),
        )
        conn.commit()
    return {"current_streak": cur_streak, "best_streak": best_streak}


def extras_claim_daily(user_id: int, username: Optional[str], first_name: Optional[str]) -> tuple[bool, int]:
    extras_ensure_user(user_id, username, first_name)
    now = int(time.time())
    cooldown = 86400
    with database.get_connection() as conn:
        row = conn.execute("SELECT last_daily_ts FROM user_extras WHERE user_id = ?", (user_id,)).fetchone()
        last_ts = row["last_daily_ts"] if row else 0
        elapsed = now - last_ts
        if elapsed < cooldown:
            return False, cooldown - elapsed
        conn.execute(
            """
            UPDATE user_extras
            SET daily_points = daily_points + ?,
                last_daily_ts = ?
            WHERE user_id = ?
            """,
            (DAILY_BONUS_POINTS, now, user_id),
        )
        conn.commit()
    return True, 0


def extras_next_q_number(chat_id: int) -> int:
    with database.get_connection() as conn:
        row = conn.execute("SELECT q_number FROM group_counters WHERE chat_id = ?", (chat_id,)).fetchone()
        next_num = (row["q_number"] + 1) if row else 1
        conn.execute(
            """
            INSERT INTO group_counters (chat_id, q_number) VALUES (?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET q_number = excluded.q_number
            """,
            (chat_id, next_num),
        )
        conn.commit()
        return next_num


def get_global_leaderboard_rows(limit: int = 15):
    """Reads ALL old scores + bonus_claims + users + solo/daily points straight from quizora.db."""
    with database.get_connection() as conn:
        return conn.execute(
            """
            WITH agg_scores AS (
                SELECT
                    user_id,
                    MAX(first_name) AS first_name,
                    MAX(username) AS username,
                    SUM(points) AS grp_pts,
                    SUM(correct_answers) AS grp_correct
                FROM scores
                GROUP BY user_id
            ),
            all_ids AS (
                SELECT user_id FROM agg_scores
                UNION
                SELECT user_id FROM bonus_claims
                UNION
                SELECT user_id FROM user_extras
            )
            SELECT
                a.user_id,
                COALESCE(
                    NULLIF(u.first_name, ''),
                    NULLIF(s.first_name, ''),
                    NULLIF(e.first_name, ''),
                    u.username,
                    s.username,
                    e.username,
                    'Player'
                ) AS name,
                COALESCE(s.grp_pts, 0)
                    + CASE WHEN b.user_id IS NOT NULL THEN 50 ELSE 0 END
                    + COALESCE(e.solo_points, 0)
                    + COALESCE(e.daily_points, 0) AS total_points,
                COALESCE(s.grp_correct, 0) + COALESCE(e.solo_correct, 0) AS total_correct,
                COALESCE(e.best_streak, 0) AS best_streak
            FROM all_ids a
            LEFT JOIN agg_scores s ON s.user_id = a.user_id
            LEFT JOIN users u ON u.user_id = a.user_id
            LEFT JOIN bonus_claims b ON b.user_id = a.user_id
            LEFT JOIN user_extras e ON e.user_id = a.user_id
            ORDER BY total_points DESC, total_correct DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()


def get_user_global_summary(user_id: int) -> dict:
    with database.get_connection() as conn:
        grp = conn.execute(
            "SELECT COALESCE(SUM(points), 0) AS pts, COALESCE(SUM(correct_answers), 0) AS cor FROM scores WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        has_50 = database.has_claimed_bonus(user_id)
        ex = extras_get_user(user_id)

        solo_pts = ex["solo_points"] if ex else 0
        daily_pts = ex["daily_points"] if ex else 0
        solo_cor = ex["solo_correct"] if ex else 0

        total_pts = grp["pts"] + (50 if has_50 else 0) + solo_pts + daily_pts
        total_cor = grp["cor"] + solo_cor

        all_rows = get_global_leaderboard_rows(limit=500)
        global_rank = next((idx for idx, r in enumerate(all_rows, 1) if r["user_id"] == user_id), None)

    return {
        "grp_pts": grp["pts"],
        "grp_correct": grp["cor"],
        "has_50": has_50,
        "solo_pts": solo_pts,
        "daily_pts": daily_pts,
        "total_pts": total_pts,
        "total_cor": total_cor,
        "global_rank": global_rank,
    }


def get_group_rank_for_user(chat_id: int, user_id: int) -> Optional[int]:
    with database.get_connection() as conn:
        rows = conn.execute(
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
        return next((idx for idx, r in enumerate(rows, 1) if r["user_id"] == user_id), None)


def extras_dm_count() -> int:
    with database.get_connection() as conn:
        row = conn.execute("SELECT COUNT(*) AS c FROM user_extras WHERE dm_started = 1").fetchone()
        return row["c"] if row else 0


# ---------------------------------------------------------------------------
# UI Helpers (Colored Buttons, Progress Bars, Safe HTML & Fallback Sending)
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
            parse_mode=ParseMode.HTML,
            reply_markup=reply_markup,
            disable_web_page_preview=True,
        )
    except BadRequest as exc:
        if "style" in str(exc).lower() and reply_markup is not None:
            return await bot.send_message(
                chat_id=chat_id,
                text=text,
                parse_mode=ParseMode.HTML,
                reply_markup=strip_button_styles(reply_markup),
                disable_web_page_preview=True,
            )
        raise


async def safe_reply(message, text: str, reply_markup: Optional[InlineKeyboardMarkup] = None):
    try:
        return await message.reply_text(
            text=text,
            parse_mode=ParseMode.HTML,
            reply_markup=reply_markup,
            disable_web_page_preview=True,
        )
    except BadRequest as exc:
        if "style" in str(exc).lower() and reply_markup is not None:
            return await message.reply_text(
                text=text,
                parse_mode=ParseMode.HTML,
                reply_markup=strip_button_styles(reply_markup),
                disable_web_page_preview=True,
            )
        raise


async def safe_edit(message, text: str, reply_markup: Optional[InlineKeyboardMarkup] = None):
    try:
        return await message.edit_text(
            text=text,
            parse_mode=ParseMode.HTML,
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
                parse_mode=ParseMode.HTML,
                reply_markup=strip_button_styles(reply_markup),
                disable_web_page_preview=True,
            )
        raise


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


def format_duration(seconds: int) -> str:
    hrs = seconds // 3600
    mins = (seconds % 3600) // 60
    return f"{hrs}h {mins}m"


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


def build_group_question_text(
    q_number: int,
    question: str,
    answered_count: int = 0,
    first_winner: Optional[str] = None,
) -> str:
    lang_tag = "🇮🇳 Malayalam GK" if question in ML_QUESTION_SET else "🌍 English GK"
    safe_q = html.escape(question)
    stats_line = (
        f"👥 Answered: <b>{answered_count}</b>"
        + (f"  •  ⚡ First: <b>{html.escape(first_winner)}</b>" if first_winner else "")
    )
    return (
        "┏━━━━━━━━━━━━━━━━━━━━━━┓\n"
        "┃   🧠 <b>QUIZORA GK QUIZ</b>   ┃\n"
        "┗━━━━━━━━━━━━━━━━━━━━━━┛\n"
        f"📌 <b>Q#{q_number}</b>  •  {lang_tag}  •  ⏱️ 30m Auto\n\n"
        f"<blockquote>❓ <b>{safe_q}</b></blockquote>\n"
        f"🏆 Correct: <b>+{CORRECT_POINTS} Pts</b>  •  🔥 Streak Active\n"
        f"{stats_line}\n"
        "👇 <i>താഴെയുള്ള ശരിയായ ഓപ്ഷൻ തിരഞ്ഞെടുക്കൂ!</i>"
    )


def build_group_question_markup(
    question_id: int,
    options: list[str],
    bot_username: Optional[str],
    chat_id: int,
) -> InlineKeyboardMarkup:
    rows = build_option_rows(options, f"answer:{question_id}")
    action_row = []
    if bot_username:
        action_row.append(
            colored_btn(
                "🚀 Start DM (+50 Bonus)",
                url=f"https://t.me/{bot_username}?start=grp_{chat_id}",
                style="success",
            )
        )
    action_row.append(colored_btn("🏆 Top", callback_data="quick_top", style="primary"))
    action_row.append(colored_btn("👤 Profile", callback_data="quick_profile", style="primary"))
    rows.append(action_row)
    return InlineKeyboardMarkup(rows)


def build_dm_home_text(user, newly_claimed: bool = False, from_group: bool = False) -> str:
    summary = get_user_global_summary(user.id)
    ex = extras_get_user(user.id)
    streak = ex["current_streak"] if ex else 0
    total_pts = summary["total_pts"]
    rank_title = get_rank_badge(total_pts)
    safe_name = html.escape(user.first_name or "Player")

    banner = ""
    if newly_claimed:
        banner = f"🎉 <b>+{WELCOME_BONUS_POINTS} Welcome Bonus Claimed!</b>\n\n"
    elif from_group:
        banner = "✅ <b>DM Verified!</b> ഇനി Group-ലും DM-ലും ഒരുപോലെ കളിക്കാം!\n\n"

    rank_pos = f"#{summary['global_rank']}" if summary["global_rank"] else "Unranked"

    return (
        "┏━━━━━━━━━━━━━━━━━━━━━━┓\n"
        "┃   ✨ <b>QUIZORA QUIZ HUB</b>   ┃\n"
        "┗━━━━━━━━━━━━━━━━━━━━━━┛\n"
        f"👋 സ്വാഗതം, <b>{safe_name}</b>!\n\n"
        f"{banner}"
        f"🎖 Rank: <b>{rank_title}</b> ({rank_pos})\n"
        f"⭐ Total Points: <b>{total_pts}</b>\n"
        f"🔥 Current Streak: <b>{streak}</b>\n\n"
        "📌 <b>നിങ്ങൾക്ക് ഇവിടെ എന്ത് ചെയ്യാം?</b>\n"
        "• 🧠 <b>Play Solo Quiz</b> — എപ്പോൾ വേണമെങ്കിലും DM-ൽ കളിക്കാം\n"
        "• 🎁 <b>Daily Bonus</b> — ദിവസവും +25 Points സ്വന്തമാക്കാം\n"
        "• 👤 <b>My Profile</b> — Rank, Accuracy &amp; Streak കാണാം\n"
        "• 👥 <b>Group Auto-Quiz</b> — 30 മിനിറ്റിൽ പുതിയ ചോദ്യങ്ങൾ!"
    )


def build_dm_home_markup(bot_username: Optional[str]) -> InlineKeyboardMarkup:
    rows = [
        [colored_btn("🧠 Play Solo Quiz", callback_data="solo_next", style="success")],
        [
            colored_btn("🎁 Daily Bonus (+25)", callback_data="daily_bonus", style="primary"),
            colored_btn("👤 My Profile", callback_data="menu_profile", style="primary"),
        ],
        [
            colored_btn("🏆 Global Top", callback_data="menu_global_top", style="primary"),
            colored_btn("❓ Rules & Help", callback_data="menu_help", style="primary"),
        ],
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
    rows.append([colored_btn("📢 Official Updates", url=CHANNEL_URL)])
    return InlineKeyboardMarkup(rows)


def build_profile_text(user, chat_id: Optional[int], is_group: bool) -> str:
    extras_ensure_user(user.id, user.username, user.first_name)
    ex = extras_get_user(user.id)
    summary = get_user_global_summary(user.id)

    group_score = database.get_score(chat_id, user.id) if (is_group and chat_id is not None) else None
    grp_pts = group_score["points"] if group_score else 0
    grp_correct = group_score["correct_answers"] if group_score else 0

    attempts = ex["total_attempts"] if ex else 0
    ext_correct = ex["total_correct"] if ex else 0
    cur_streak = ex["current_streak"] if ex else 0
    best_streak = ex["best_streak"] if ex else 0
    dm_ok = bool(ex and ex["dm_started"] == 1)

    display_correct = max(ext_correct, summary["total_cor"])
    display_attempts = max(attempts, display_correct)
    accuracy = round((display_correct / display_attempts) * 100) if display_attempts > 0 else 0
    bar = build_progress_bar(accuracy)
    rank_badge = get_rank_badge(summary["total_pts"])

    group_rank_line = ""
    if is_group and chat_id is not None:
        pos = get_group_rank_for_user(chat_id, user.id)
        if pos is not None:
            group_rank_line = f"🏅 Group Rank: <b>#{pos}</b> ({grp_pts} Group Pts • ✅ {grp_correct})\n"
        else:
            group_rank_line = f"🏅 Group Points: <b>{grp_pts}</b> (✅ {grp_correct} Correct)\n"

    global_rank_str = f"#{summary['global_rank']}" if summary["global_rank"] else "—"
    safe_name = html.escape(user.first_name or "Player")
    uname_line = f"@{html.escape(user.username)}" if user.username else "No Username"
    dm_status = "✅ Verified DM Member" if dm_ok else "🔒 DM Not Started (Claim +50!)"

    return (
        "┏━━━━━━━━━━━━━━━━━━━━━━┓\n"
        "┃   👤 <b>QUIZORA PROFILE</b>   ┃\n"
        "┗━━━━━━━━━━━━━━━━━━━━━━┛\n"
        f"🪪 <b>{safe_name}</b>  •  <code>{uname_line}</code>\n"
        f"🎖 Badge: <b>{rank_badge}</b>\n"
        f"📡 Status: {dm_status}\n\n"
        f"⭐ <b>Global Total: {summary['total_pts']} Points</b> (Rank {global_rank_str})\n"
        f"{group_rank_line}"
        f"🎁 Welcome (+50): <b>{'✅' if summary['has_50'] else '❌'}</b>  •  "
        f"🧠 Solo &amp; Daily: <b>{summary['solo_pts'] + summary['daily_pts']}</b>\n\n"
        f"📊 Accuracy: <b>{accuracy}%</b> ({display_correct} Correct)\n"
        f"{bar}\n"
        f"🔥 Streak: <b>{cur_streak}</b>  •  🏆 Best Streak: <b>{best_streak}</b>"
    )


def build_global_leaderboard_text(user_id: Optional[int] = None, user=None) -> str:
    rows = get_global_leaderboard_rows(limit=15)
    if not rows:
        return (
            "🏆 <b>QUIZORA GLOBAL LEADERBOARD</b>\n\n"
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
    for index, row in enumerate(rows, start=1):
        prefix = medals[index - 1] if index <= 3 else f"<b>{index}.</b>"
        safe_name = html.escape(str(row["name"] or "Player"))
        lines.append(f"{prefix} {safe_name} — <b>{row['total_points']} pts</b>")

    if user_id is not None:
        summary = get_user_global_summary(user_id)
        if summary["total_pts"] > 0 or summary["global_rank"]:
            my_name = html.escape(user.first_name or "You") if user else "You"
            rk = f"#{summary['global_rank']}" if summary["global_rank"] else "—"
            lines.append("")
            lines.append(f"📍 <b>{my_name}:</b> {rk} • {summary['total_pts']} pts")

    return "\n".join(lines)


def build_group_leaderboard_text(chat_id: int, user_id: Optional[int] = None, user=None) -> str:
    rows = database.get_leaderboard(chat_id, limit=15)
    if not rows:
        # Fallback to Global Leaderboard so old players are ALWAYS visible!
        return build_global_leaderboard_text(user_id, user)

    medals = ["🥇", "🥈", "🥉"]
    lines = [
        "┏━━━━━━━━━━━━━━━━━━━━━━┓",
        "┃  🏆 <b>GROUP LEADERBOARD</b>   ┃",
        "┗━━━━━━━━━━━━━━━━━━━━━━┛",
        "",
    ]
    for index, row in enumerate(rows, start=1):
        prefix = medals[index - 1] if index <= 3 else f"<b>{index}.</b>"
        raw_name = row["first_name"] or row["username"] or "Player"
        safe_name = html.escape(str(raw_name))
        lines.append(f"{prefix} {safe_name} — <b>{row['points']} pts</b>")

    if user_id is not None:
        my_score = database.get_score(chat_id, user_id)
        if my_score:
            my_name = html.escape(user.first_name or "You") if user else "You"
            pos = get_group_rank_for_user(chat_id, user_id)
            pos_txt = f"#{pos} • " if pos else ""
            lines.append("")
            lines.append(f"📍 <b>{my_name}:</b> {pos_txt}{my_score['points']} pts (✅ {my_score['correct_answers']})")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Helpers & Core Bot Flow
# ---------------------------------------------------------------------------
def is_owner(user_id: int) -> bool:
    return OWNER_ID != 0 and user_id == OWNER_ID


def track_group(update: Update) -> None:
    chat = update.effective_chat
    if chat and chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        database.register_group_for_broadcast(chat.id, chat.title or "Telegram Group")


def job_exists(application: Application, chat_id: int) -> bool:
    return bool(application.job_queue.get_jobs_by_name(f"quiz_{chat_id}"))


async def send_question(context: ContextTypes.DEFAULT_TYPE, chat_id: Optional[int] = None) -> bool:
    if chat_id is None:
        if context.job is None:
            return False
        chat_id = context.job.data

    old_message_id = database.get_last_question_message(chat_id)
    if old_message_id:
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=old_message_id)
        except TelegramError:
            logger.info("Previous quiz message already gone or cannot be deleted: %s", chat_id)
        finally:
            database.clear_last_question_message(chat_id)

    if not QUESTIONS:
        logger.error("Question bank is empty.")
        return False

    question, options, correct = random.choice(QUESTIONS)
    question_id = database.save_question(chat_id, question, correct)
    q_number = extras_next_q_number(chat_id)

    GROUP_Q_META[question_id] = {
        "question": question,
        "options": options,
        "correct": correct,
        "q_number": q_number,
        "chat_id": chat_id,
        "answered_users": set(),
        "first_winner": None,
        "last_edit": 0.0,
    }
    if len(GROUP_Q_META) > 500:
        oldest_key = next(iter(GROUP_Q_META))
        GROUP_Q_META.pop(oldest_key, None)

    text = build_group_question_text(q_number, question)
    markup = build_group_question_markup(question_id, options, context.bot.username, chat_id)

    try:
        sent = await safe_send(context.bot, chat_id, text, reply_markup=markup)
        database.save_last_question_message(chat_id, sent.message_id)
        logger.info("Question #%s sent to %s", q_number, chat_id)
        return True
    except Exception:
        logger.exception("Question sending failed: %s", chat_id)
        return False


async def start_quiz_in_chat(context: ContextTypes.DEFAULT_TYPE, chat) -> bool:
    if job_exists(context.application, chat.id):
        return False
    database.register_group(chat.id, chat.title or "Telegram Group")

    bot_username = context.bot.username
    start_markup = None
    if bot_username:
        start_markup = InlineKeyboardMarkup(
            [[colored_btn("🚀 Start Bot DM (+50 Bonus)", url=f"https://t.me/{bot_username}?start=grp_{chat.id}", style="success")]]
        )

    await safe_send(
        context.bot,
        chat.id,
        (
            "🎉 <b>QUIZORA QUIZ STARTED!</b>\n\n"
            "ആദ്യത്തെ ചോദ്യം ഇതാ വരുന്നു! 🧠\n"
            "⏰ ഇനി ഓരോ <b>30 മിനിറ്റിലും</b> പുതിയ ചോദ്യം വരും.\n"
            f"🏆 ശരിയുത്തരത്തിന് <b>+{CORRECT_POINTS} Points</b>!"
        ),
        reply_markup=start_markup,
    )
    await send_question(context, chat.id)
    context.job_queue.run_repeating(
        send_question,
        interval=QUIZ_INTERVAL_SECONDS,
        first=QUIZ_INTERVAL_SECONDS,
        data=chat.id,
        name=f"quiz_{chat.id}",
    )
    return True


# ---------------------------------------------------------------------------
# Command Handlers
# ---------------------------------------------------------------------------
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    user = update.effective_user
    track_group(update)

    if chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        bot_username = context.bot.username
        rows = [[colored_btn("🧠 Start Group Quiz", callback_data="startquiz", style="success")]]
        if bot_username:
            rows.append(
                [
                    colored_btn(
                        "🚀 Open DM & Claim +50 Bonus",
                        url=f"https://t.me/{bot_username}?start=grp_{chat.id}",
                        style="primary",
                    )
                ]
            )
        await safe_reply(
            update.message,
            (
                "👋 <b>QUIZORA GK QUIZ BOT</b>\n\n"
                "ഗ്രൂപ്പിൽ Quiz തുടങ്ങാൻ താഴെയുള്ള ബട്ടൺ അമർത്തൂ!\n"
                "🎁 Bot DM-ൽ പോയി /start അടിച്ചാൽ <b>+50 Welcome Bonus</b> ലഭിക്കും!"
            ),
            reply_markup=InlineKeyboardMarkup(rows),
        )
        return

    newly_claimed = extras_mark_dm_started(user.id, user.username, user.first_name)
    arg = context.args[0] if context.args else ""
    from_group = arg.startswith("grp_") or arg == "claim50"

    await safe_reply(
        update.message,
        build_dm_home_text(user, newly_claimed=newly_claimed, from_group=from_group),
        reply_markup=build_dm_home_markup(context.bot.username),
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_group(update)
    bot_username = context.bot.username
    rows = []
    if update.effective_chat.type == ChatType.PRIVATE:
        rows.append([colored_btn("🧠 Play Solo Quiz", callback_data="solo_next", style="success")])
        rows.append([colored_btn("🏠 Back to Hub", callback_data="menu_home", style="primary")])
    elif bot_username:
        rows.append(
            [
                colored_btn(
                    "🚀 Start Bot DM (+50 Bonus)",
                    url=f"https://t.me/{bot_username}?start=help",
                    style="success",
                )
            ]
        )

    await safe_reply(
        update.message,
        (
            "❓ <b>QUIZORA HELP &amp; COMMANDS</b>\n\n"
            "🧠 /quiz — Start 30-Min Auto Quiz (Group)\n"
            "⚡ /nextq — Send Next Question Now (Admin)\n"
            "🛑 /stopquiz — Stop Auto Quiz (Admin)\n"
            "👤 /profile — Your Full Rank &amp; Stats\n"
            "⭐ /score — Quick Score Check\n"
            "🏆 /top — Group &amp; Global Leaderboard\n"
            "🎁 /daily — Claim Daily +25 Bonus (DM)\n\n"
            "📌 <b>Quiz Rules:</b>\n"
            "• ഓരോ ചോദ്യത്തിനും ഒരിക്കൽ മാത്രം ഉത്തരം നൽകാം.\n"
            f"• ശരിയുത്തരത്തിന് <b>+{CORRECT_POINTS} Points</b> + 🔥 Streak.\n"
            "• ഓരോ 30 മിനിറ്റിലും പുതിയ ചോദ്യം വരും.\n"
            f"📢 Channel: {CHANNEL_URL}"
        ),
        reply_markup=InlineKeyboardMarkup(rows) if rows else None,
    )


async def quiz(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        await safe_reply(
            update.message,
            "🧠 ഗ്രൂപ്പിൽ <code>/quiz</code> ഉപയോഗിക്കൂ — അല്ലെങ്കിൽ DM-ൽ <b>Solo Quiz</b> കളിക്കാം!",
            reply_markup=InlineKeyboardMarkup(
                [[colored_btn("🧠 Play Solo Quiz Now", callback_data="solo_next", style="success")]]
            ),
        )
        return
    if not await start_quiz_in_chat(context, chat):
        await safe_reply(update.message, "✅ <b>QUIZORA Quiz</b> ഇതിനകം ഈ ഗ്രൂപ്പിൽ പ്രവർത്തിക്കുന്നുണ്ട്!")


async def nextq(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    track_group(update)
    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        await safe_reply(update.message, "ഗ്രൂപ്പിൽ മാത്രം ഈ command ഉപയോഗിക്കാം.")
        return
    member = await context.bot.get_chat_member(chat.id, update.effective_user.id)
    if member.status not in ("administrator", "creator") and not is_owner(update.effective_user.id):
        await safe_reply(update.message, "❌ അടുത്ത ചോദ്യം ഉടൻ ഇടാൻ Group Admin ആയിരിക്കണം.")
        return
    await send_question(context, chat.id)


async def stopquiz(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    track_group(update)
    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        await safe_reply(update.message, "ഗ്രൂപ്പിൽ മാത്രം ഈ command ഉപയോഗിക്കാം.")
        return
    member = await context.bot.get_chat_member(chat.id, update.effective_user.id)
    if member.status not in ("administrator", "creator") and not is_owner(update.effective_user.id):
        await safe_reply(update.message, "❌ ഈ command ഉപയോഗിക്കാൻ Group Admin ആയിരിക്കണം.")
        return
    for job in context.job_queue.get_jobs_by_name(f"quiz_{chat.id}"):
        job.schedule_removal()
    old_message_id = database.get_last_question_message(chat.id)
    if old_message_id:
        try:
            await context.bot.delete_message(chat.id, old_message_id)
        except TelegramError:
            pass
    database.stop_group(chat.id)
    await safe_reply(update.message, "🛑 <b>QUIZORA Quiz stopped!</b> വീണ്ടും തുടങ്ങാൻ /quiz അയക്കൂ.")


async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_group(update)
    chat = update.effective_chat
    user = update.effective_user
    is_group = chat.type in (ChatType.GROUP, ChatType.SUPERGROUP)

    if not is_group:
        extras_mark_dm_started(user.id, user.username, user.first_name)

    rows = []
    if is_group and context.bot.username and not extras_has_dm(user.id):
        rows.append(
            [
                colored_btn(
                    "🚀 Start Bot DM (+50 Bonus)",
                    url=f"https://t.me/{context.bot.username}?start=grp_{chat.id}",
                    style="success",
                )
            ]
        )
    elif not is_group:
        rows.append([colored_btn("🧠 Play Solo Quiz", callback_data="solo_next", style="success")])
        rows.append([colored_btn("🏠 Main Hub", callback_data="menu_home", style="primary")])

    await safe_reply(
        update.message,
        build_profile_text(user, chat.id, is_group),
        reply_markup=InlineKeyboardMarkup(rows) if rows else None,
    )


async def score(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await profile_command(update, context)


async def top(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_group(update)
    chat = update.effective_chat
    user = update.effective_user
    if chat.type == ChatType.PRIVATE:
        await safe_reply(
            update.message,
            build_global_leaderboard_text(user.id, user),
            reply_markup=InlineKeyboardMarkup(
                [
                    [colored_btn("🧠 Play Solo Quiz", callback_data="solo_next", style="success")],
                    [colored_btn("🏠 Back to Hub", callback_data="menu_home", style="primary")],
                ]
            ),
        )
        return

    text = build_group_leaderboard_text(chat.id, user.id, user)
    rows = [
        [
            colored_btn("🔄 Refresh", callback_data="quick_top", style="primary"),
            colored_btn("🌍 Global Top", callback_data="quick_global_top", style="primary"),
            colored_btn("👤 Profile", callback_data="quick_profile", style="success"),
        ]
    ]
    await safe_reply(update.message, text, reply_markup=InlineKeyboardMarkup(rows))


async def daily_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    chat = update.effective_chat
    if chat.type != ChatType.PRIVATE:
        if context.bot.username:
            await safe_reply(
                update.message,
                "🎁 Daily Bonus (+25 Pts) claim ചെയ്യാൻ Bot DM-ലേക്ക് വരൂ!",
                reply_markup=InlineKeyboardMarkup(
                    [[colored_btn("🎁 Claim in DM", url=f"https://t.me/{context.bot.username}?start=daily", style="success")]]
                ),
            )
        return

    extras_mark_dm_started(user.id, user.username, user.first_name)
    claimed, remaining = extras_claim_daily(user.id, user.username, user.first_name)
    if claimed:
        msg = f"🎁 <b>Daily Bonus Claimed!</b>\n\n✅ നിങ്ങൾക്ക് <b>+{DAILY_BONUS_POINTS} Points</b> ലഭിച്ചു!"
    else:
        msg = f"⏳ <b>Already Claimed Today!</b>\n\nഅടുത്ത Daily Bonus-ന് ഇനി <b>{format_duration(remaining)}</b> കാത്തിരിക്കൂ."

    await safe_reply(
        update.message,
        msg,
        reply_markup=InlineKeyboardMarkup(
            [
                [colored_btn("🧠 Play Solo Quiz", callback_data="solo_next", style="success")],
                [colored_btn("🏠 Back to Hub", callback_data="menu_home", style="primary")],
            ]
        ),
    )


async def bot_added(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    change = update.my_chat_member
    chat = change.chat
    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return
    was_out = change.old_chat_member.status in ("left", "kicked")
    is_in = change.new_chat_member.status in ("member", "administrator")
    if not (was_out and is_in):
        return
    database.register_group_for_broadcast(chat.id, chat.title or "Telegram Group")

    rows = [[colored_btn("🧠 Quiz Start ചെയ്യൂ", callback_data="startquiz", style="success")]]
    if context.bot.username:
        rows.append(
            [
                colored_btn(
                    "🚀 Start Bot DM (+50 Bonus)",
                    url=f"https://t.me/{context.bot.username}?start=grp_{chat.id}",
                    style="primary",
                )
            ]
        )
    try:
        await safe_send(
            context.bot,
            chat.id,
            (
                "👋 <b>QUIZORA GK QUIZ BOT</b>\n\n"
                "ഈ ഗ്രൂപ്പിൽ Quiz തുടങ്ങാൻ താഴെയുള്ള ബട്ടൺ അമർത്തൂ "
                "അല്ലെങ്കിൽ <code>/quiz</code> എന്ന് type ചെയ്യൂ! 🧠\n\n"
                f"🏆 ശരിയുത്തരത്തിന് <b>+{CORRECT_POINTS} Points</b>\n"
                "⏰ ഓരോ 30 മിനിറ്റിലും പുതിയ ചോദ്യം\n"
                "🎁 DM-ൽ Start അടിച്ചാൽ <b>+50 Bonus Points</b>!"
            ),
            reply_markup=InlineKeyboardMarkup(rows),
        )
    except TelegramError:
        logger.exception("Welcome alert failed: %s", chat.id)


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update.effective_user.id):
        await safe_reply(update.message, "🔒 Admins only!")
        return
    data = database.get_stats()
    dm_count = extras_dm_count()
    await safe_reply(
        update.message,
        (
            "📊 <b>QUIZORA BOT STATISTICS</b>\n\n"
            f"👥 Registered Users: <b>{data['users']}</b>\n"
            f"💬 DM Started Users: <b>{dm_count}</b>\n"
            f"👥 Registered Groups: <b>{data['groups']}</b>\n"
            f"🟢 Active Quizzes: <b>{data['active']}</b>\n"
            f"🏆 Total Group Players: <b>{data['players']}</b>"
        ),
    )


async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update.effective_user.id):
        await safe_reply(
            update.message,
            "🔒 Admins only!\n\nSorry, this is not an advertising bot. Only quizzes here. 🧠",
        )
        return
    if not context.args:
        await safe_reply(update.message, "❗ Usage:\n<code>/broadcast Your message here</code>")
        return
    message = " ".join(context.args)
    recipients = database.get_broadcast_chats()
    sent = failed = 0
    status = await update.message.reply_text("📢 Broadcast started...")
    for chat_id in recipients:
        try:
            await context.bot.send_message(chat_id=chat_id, text=message)
            sent += 1
        except RetryAfter as error:
            delay = (
                error.retry_after.total_seconds()
                if hasattr(error.retry_after, "total_seconds")
                else float(error.retry_after)
            )
            await asyncio.sleep(delay + 1)
            try:
                await context.bot.send_message(chat_id=chat_id, text=message)
                sent += 1
            except TelegramError:
                failed += 1
        except (Forbidden, TelegramError):
            failed += 1
        await asyncio.sleep(0.05)
    await status.edit_text(
        f"✅ BROADCAST COMPLETED!\n\n📨 Successfully sent: {sent}\n❌ Failed: {failed}\n👥 Total recipients: {len(recipients)}"
    )


# ---------------------------------------------------------------------------
# Callback Handlers
# ---------------------------------------------------------------------------
async def send_or_edit_solo_question(query, user) -> None:
    global DM_SOLO_COUNTER
    DM_SOLO_COUNTER += 1
    qid = DM_SOLO_COUNTER
    question, options, correct = random.choice(QUESTIONS)
    DM_SOLO_SESSIONS[qid] = {
        "user_id": user.id,
        "question": question,
        "options": options,
        "correct": correct,
    }
    if len(DM_SOLO_SESSIONS) > 1000:
        oldest = next(iter(DM_SOLO_SESSIONS))
        DM_SOLO_SESSIONS.pop(oldest, None)

    lang_tag = "🇮🇳 Malayalam GK" if question in ML_QUESTION_SET else "🌍 English GK"
    text = (
        "┏━━━━━━━━━━━━━━━━━━━━━━┓\n"
        "┃   🧠 <b>SOLO DM QUIZ</b>   ┃\n"
        "┗━━━━━━━━━━━━━━━━━━━━━━┛\n"
        f"{lang_tag}  •  🏆 +{CORRECT_POINTS} Pts\n\n"
        f"<blockquote>❓ <b>{html.escape(question)}</b></blockquote>\n"
        "👇 <i>ശരിയായ ഉത്തരം തിരഞ്ഞെടുക്കൂ!</i>"
    )
    rows = build_option_rows(options, f"solo_ans:{qid}")
    rows.append([colored_btn("🏠 Back to Hub", callback_data="menu_home", style="primary")])
    await safe_edit(query.message, text, reply_markup=InlineKeyboardMarkup(rows))


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    data = query.data or ""
    user = query.from_user
    chat = query.message.chat if query.message else None

    if data == "startquiz":
        if chat and await start_quiz_in_chat(context, chat):
            await query.answer("Quiz started! 🎉")
        else:
            await query.answer("✅ Quiz ഇതിനകം പ്രവർത്തിക്കുന്നുണ്ട്!", show_alert=True)
        return

    if data == "info":
        await query.answer("🧠 QUIZORA GK QUIZ — 30-Min Auto Quiz!", show_alert=True)
        return

    if data == "quick_top" and chat:
        await query.answer()
        text = build_group_leaderboard_text(chat.id, user.id, user)
        rows = [
            [
                colored_btn("🔄 Refresh", callback_data="quick_top", style="primary"),
                colored_btn("🌍 Global Top", callback_data="quick_global_top", style="primary"),
            ]
        ]
        await safe_send(context.bot, chat.id, text, reply_markup=InlineKeyboardMarkup(rows))
        return

    if data == "quick_global_top" and chat:
        await query.answer()
        text = build_global_leaderboard_text(user.id, user)
        rows = [
            [
                colored_btn("🏅 Group Top", callback_data="quick_top", style="primary"),
                colored_btn("🔄 Refresh", callback_data="quick_global_top", style="primary"),
            ]
        ]
        await safe_send(context.bot, chat.id, text, reply_markup=InlineKeyboardMarkup(rows))
        return

    if data == "quick_profile" and chat:
        if REQUIRE_DM_START and not extras_has_dm(user.id):
            await query.answer(
                "🔒 നിങ്ങളുടെ Full Profile & +50 Bonus കാണാൻ Bot DM-ൽ /start അടിക്കൂ!\n"
                "താഴെയുള്ള '🚀 Start DM' ബട്ടൺ അമർത്തൂ 👇",
                show_alert=True,
            )
            return
        await query.answer()
        await safe_send(context.bot, chat.id, build_profile_text(user, chat.id, True))
        return

    if data == "menu_home":
        await query.answer()
        extras_mark_dm_started(user.id, user.username, user.first_name)
        await safe_edit(
            query.message,
            build_dm_home_text(user),
            reply_markup=build_dm_home_markup(context.bot.username),
        )
        return

    if data == "menu_profile":
        await query.answer()
        extras_mark_dm_started(user.id, user.username, user.first_name)
        await safe_edit(
            query.message,
            build_profile_text(user, None, False),
            reply_markup=InlineKeyboardMarkup(
                [
                    [colored_btn("🧠 Play Solo Quiz", callback_data="solo_next", style="success")],
                    [colored_btn("🏠 Back to Hub", callback_data="menu_home", style="primary")],
                ]
            ),
        )
        return

    if data == "menu_global_top":
        await query.answer()
        await safe_edit(
            query.message,
            build_global_leaderboard_text(user.id, user),
            reply_markup=InlineKeyboardMarkup(
                [
                    [colored_btn("🧠 Play Solo Quiz", callback_data="solo_next", style="success")],
                    [colored_btn("🏠 Back to Hub", callback_data="menu_home", style="primary")],
                ]
            ),
        )
        return

    if data == "menu_help":
        await query.answer()
        await safe_edit(
            query.message,
            (
                "❓ <b>QUIZORA RULES &amp; REWARDS</b>\n\n"
                f"🎁 Welcome Bonus: <b>+{WELCOME_BONUS_POINTS} Points</b>\n"
                f"📅 Daily Check-In: <b>+{DAILY_BONUS_POINTS} Points</b>\n"
                f"✅ Correct Answer: <b>+{CORRECT_POINTS} Points</b>\n"
                "⏰ Group Auto-Quiz: <b>Every 30 Minutes</b>\n\n"
                "ഗ്രൂപ്പിലും DM-ലും ഒരേപോലെ കളിച്ച് <b>💎 Grand Legend</b> ആകൂ!"
            ),
            reply_markup=InlineKeyboardMarkup(
                [
                    [colored_btn("🧠 Play Solo Quiz", callback_data="solo_next", style="success")],
                    [colored_btn("🏠 Back to Hub", callback_data="menu_home", style="primary")],
                ]
            ),
        )
        return

    if data == "daily_bonus":
        claimed, remaining = extras_claim_daily(user.id, user.username, user.first_name)
        if claimed:
            await query.answer(f"🎁 +{DAILY_BONUS_POINTS} Daily Bonus Added!", show_alert=True)
            await safe_edit(
                query.message,
                build_dm_home_text(user),
                reply_markup=build_dm_home_markup(context.bot.username),
            )
        else:
            await query.answer(f"⏳ അടുത്ത Bonus-ന് {format_duration(remaining)} കൂടി കാത്തിരിക്കൂ!", show_alert=True)
        return

    if data == "solo_next":
        await query.answer()
        extras_mark_dm_started(user.id, user.username, user.first_name)
        await send_or_edit_solo_question(query, user)
        return

    if data.startswith("solo_ans:"):
        try:
            _, qid_str, sel_str = data.split(":")
            qid, selected = int(qid_str), int(sel_str)
            session = DM_SOLO_SESSIONS.pop(qid, None)
            if not session or session["user_id"] != user.id:
                await query.answer("⌛ ഈ ചോദ്യം പഴയതാണ്. Next തൊടൂ!", show_alert=True)
                return

            correct_idx = session["correct"]
            options = session["options"]
            is_correct = selected == correct_idx
            st = extras_record_answer(
                user.id,
                user.username,
                user.first_name,
                is_correct=is_correct,
                solo_pts=CORRECT_POINTS if is_correct else 0,
                is_solo=True,
            )

            correct_text = html.escape(str(options[correct_idx]))
            selected_text = html.escape(str(options[selected]))
            if is_correct:
                await query.answer(f"🎉 Correct! +{CORRECT_POINTS} Pts • 🔥 {st['current_streak']}", show_alert=False)
                result_block = (
                    f"🎉 <b>ശരിയുത്തരം! (+{CORRECT_POINTS} Points)</b>\n"
                    f"✅ {OPTION_PLAIN_LETTERS[correct_idx]}. <b>{correct_text}</b>\n"
                    f"🔥 Current Streak: <b>{st['current_streak']}</b>"
                )
            else:
                await query.answer("❌ Wrong Answer!", show_alert=False)
                result_block = (
                    "❌ <b>തെറ്റായ ഉത്തരം!</b>\n"
                    f"നിങ്ങളുടെ ഉത്തരം: <s>{selected_text}</s>\n"
                    f"✅ ശരിയുത്തരം: <b>{OPTION_PLAIN_LETTERS[correct_idx]}. {correct_text}</b>"
                )

            await safe_edit(
                query.message,
                (
                    f"<blockquote>❓ <b>{html.escape(session['question'])}</b></blockquote>\n\n"
                    f"{result_block}"
                ),
                reply_markup=InlineKeyboardMarkup(
                    [
                        [colored_btn("➡️ Next Question", callback_data="solo_next", style="success")],
                        [
                            colored_btn("👤 My Profile", callback_data="menu_profile", style="primary"),
                            colored_btn("🏠 Hub", callback_data="menu_home", style="primary"),
                        ],
                    ]
                ),
            )
        except Exception:
            logger.exception("Solo answer error")
            await query.answer("Something went wrong.", show_alert=True)
        return

    if not data.startswith("answer:"):
        await query.answer()
        return

    try:
        _, qid_str, sel_str = data.split(":")
        question_id = int(qid_str)
        selected = int(sel_str)

        if REQUIRE_DM_START and not extras_has_dm(user.id):
            await query.answer(
                "🔒 ആദ്യം Bot DM-ൽ /start അടിക്കൂ!\n\n"
                "🎁 +50 Welcome Bonus + Neat Profile + Streak Unlock ആകും.\n"
                "താഴെയുള്ള '🚀 Start DM (+50 Bonus)' ബട്ടൺ അമർത്തൂ 👇",
                show_alert=True,
            )
            return

        result = database.submit_answer(
            question_id=question_id,
            chat_id=query.message.chat_id,
            user_id=user.id,
            username=user.username,
            first_name=user.first_name,
            selected_option=selected,
        )

        try:
            features.record_answer(query, result)
        except Exception:
            logger.debug("features.record_answer skipped", exc_info=True)

        if result in ("correct", "wrong"):
            st = extras_record_answer(
                user.id,
                user.username,
                user.first_name,
                is_correct=(result == "correct"),
            )
            if result == "correct":
                await query.answer(
                    f"🎉 Correct Answer! +{CORRECT_POINTS} Points\n🔥 Streak: {st['current_streak']}",
                    show_alert=True,
                )
            else:
                await query.answer(
                    "❌ Wrong Answer! അടുത്ത ചോദ്യത്തിൽ ശ്രമിക്കൂ 💪",
                    show_alert=True,
                )

            meta = GROUP_Q_META.get(question_id)
            if meta is not None:
                meta["answered_users"].add(user.id)
                if result == "correct" and meta["first_winner"] is None:
                    meta["first_winner"] = user.first_name or user.username or "Player"
                    force_edit = True
                else:
                    force_edit = False

                now = time.time()
                if force_edit or (now - meta["last_edit"] >= 4.0):
                    meta["last_edit"] = now
                    try:
                        updated_text = build_group_question_text(
                            meta["q_number"],
                            meta["question"],
                            answered_count=len(meta["answered_users"]),
                            first_winner=meta["first_winner"],
                        )
                        updated_markup = build_group_question_markup(
                            question_id,
                            meta["options"],
                            context.bot.username,
                            meta["chat_id"],
                        )
                        await safe_edit(query.message, updated_text, reply_markup=updated_markup)
                    except TelegramError:
                        pass
            return

        responses = {
            "already_answered": "⚠️ നിങ്ങൾ ഈ ചോദ്യത്തിന് ഉത്തരം നൽകി കഴിഞ്ഞു!",
            "not_found": "⌛ ഈ ചോദ്യം ഇനി ലഭ്യമല്ല.",
        }
        await query.answer(responses.get(result, "Question not found."), show_alert=True)
    except Exception:
        logger.exception("Answer error")
        try:
            await query.answer("Something went wrong.", show_alert=True)
        except TelegramError:
            pass


# ---------------------------------------------------------------------------
# Startup & Job Restoration
# ---------------------------------------------------------------------------
async def restore_quizzes(application: Application) -> None:
    for group in database.get_active_groups():
        chat_id = group["chat_id"]
        if not job_exists(application, chat_id):
            application.job_queue.run_repeating(
                send_question,
                interval=QUIZ_INTERVAL_SECONDS,
                first=QUIZ_INTERVAL_SECONDS,
                data=chat_id,
                name=f"quiz_{chat_id}",
            )
            logger.info("Restored quiz for %s", chat_id)


async def post_init(application: Application) -> None:
    await restore_quizzes(application)
    await application.bot.set_my_commands(
        [
            BotCommand("quiz", "Start 30m GK Quiz"),
            BotCommand("nextq", "Next Question (Admin)"),
            BotCommand("stopquiz", "Stop Quiz (Admin)"),
            BotCommand("profile", "Your Profile & Rank"),
            BotCommand("score", "Your Points"),
            BotCommand("top", "Group & Global Leaderboard"),
            BotCommand("help", "Help Menu"),
        ],
        scope=BotCommandScopeAllGroupChats(),
    )
    await application.bot.set_my_commands(
        [
            BotCommand("start", "Open Quizora Hub"),
            BotCommand("quiz", "Play Solo Quiz"),
            BotCommand("daily", "Claim Daily +25 Bonus"),
            BotCommand("profile", "My Profile & Streak"),
            BotCommand("top", "Global Top Players"),
            BotCommand("help", "Rules & Help"),
        ],
        scope=BotCommandScopeAllPrivateChats(),
    )


async def error_handler(update, context) -> None:
    logger.error("Bot error:", exc_info=context.error)


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN missing!")
    if not OWNER_ID:
        raise RuntimeError("OWNER_ID missing!")

    database.init_db()
    init_extras_db()

    application = Application.builder().token(BOT_TOKEN).post_init(post_init).build()

    application.add_handler(ChatMemberHandler(bot_added, ChatMemberHandler.MY_CHAT_MEMBER))
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("menu", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("quiz", quiz))
    application.add_handler(CommandHandler("nextq", nextq))
    application.add_handler(CommandHandler("stopquiz", stopquiz))
    application.add_handler(CommandHandler("profile", profile_command))
    application.add_handler(CommandHandler("score", score))
    application.add_handler(CommandHandler("top", top))
    application.add_handler(CommandHandler("daily", daily_command))
    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(CommandHandler("broadcast", broadcast))
    application.add_handler(
        CallbackQueryHandler(
            handle_callback,
            pattern=r"^(answer:|startquiz|info|quick_top|quick_global_top|quick_profile|menu_|daily_bonus|solo_)",
        )
    )

    features.setup(application)
    application.add_error_handler(error_handler)

    print("QUIZORA BOT STARTING...")
    application.run_polling(drop_pending_updates=True, allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
