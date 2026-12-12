import html
import random
import sqlite3
import datetime as dt

from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup as Markup
from telegram.error import TelegramError
from telegram.ext import CommandHandler, CallbackQueryHandler

import database
from questions import QUESTIONS_ML, QUESTIONS_EN

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
BONUS = 20

db = sqlite3.connect("features.db")
db.executescript("""
CREATE TABLE IF NOT EXISTS players(id INTEGER PRIMARY KEY, name TEXT,
  points INTEGER DEFAULT 0, bonus_day TEXT, play_day TEXT,
  streak INTEGER DEFAULT 0, notify INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS history(n INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER, question TEXT, correct INTEGER, day TEXT);
""")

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


def category_of(question):
    for key, words in KEYWORDS.items():
        if any(w in question for w in words):
            return key
    return "country"


POOLS = {key: [] for key in CATEGORIES}
for item in QUESTIONS_ML + QUESTIONS_EN:
    POOLS["all"].append(item)
    POOLS[category_of(item[0])].append(item)


def today(offset=0):
    return str(dt.datetime.now(IST).date() + dt.timedelta(days=offset))


def player(user):
    with db:
        db.execute("INSERT OR IGNORE INTO players(id) VALUES(?)", (user.id,))
        db.execute("UPDATE players SET name=? WHERE id=?",
                   (user.first_name or "Player", user.id))
    row = db.execute("SELECT points, bonus_day, play_day, streak, notify "
                     "FROM players WHERE id=?", (user.id,)).fetchone()
    return dict(zip(("points", "bonus_day", "play_day", "streak", "notify"), row))


def record_answer(query, result):
    """Call this from answer_question in main.py."""
    if result not in ("correct", "wrong"):
        return
    user = query.from_user
    p = player(user)
    lines = (query.message.text or "").splitlines()
    question = next((l[2:] for l in lines if l.startswith("❓ ")), "")
    streak = p["streak"]
    if p["play_day"] != today():
        streak = streak + 1 if p["play_day"] == today(-1) else 1
    with db:
        db.execute("UPDATE players SET points=points+?, play_day=?, streak=? WHERE id=?",
                   (10 if result == "correct" else 0, today(), streak, user.id))
        db.execute("INSERT INTO history(user_id, question, correct, day) VALUES(?,?,?,?)",
                   (user.id, question, result == "correct", today()))


def main_menu():
    items = [
        ("🎮 Play Quiz", "play:all"), ("📚 Categories", "cats"),
        ("🏆 Leaderboard", "board"), ("👤 My Profile", "profile"),
        ("💰 Points", "points"), ("🎁 Daily Bonus", "bonus"),
        ("🔥 Daily Streak", "streak"), ("📊 Quiz History", "history"),
        ("🎯 Challenge", "challenge"), ("🔔 Notifications", "notify"),
    ]
    buttons = [Btn(text, callback_data=f"m:{data}") for text, data in items]
    return Markup([buttons[i:i + 2] for i in range(0, len(buttons), 2)])


BACK = Markup([[Btn("⬅️ Menu", callback_data="m:home")]])


async def send_quiz(context, chat_id, category):
    question, options, correct = random.choice(POOLS[category])
    qid = database.save_question(chat_id, question, correct)
    rows = [[Btn(o, callback_data=f"answer:{qid}:{i}")] for i, o in enumerate(options)]
    rows.append([Btn("➡️ Next", callback_data=f"m:play:{category}"),
                 Btn("⬅️ Menu", callback_data="m:home")])
    await context.bot.send_message(
        chat_id, f"🧠 QUIZORA GK QUIZ\n\n❓ {question}", reply_markup=Markup(rows))


async def start(update, context):
    user, chat = update.effective_user, update.effective_chat
    database.register_user(user.id, user.username, user.first_name)
    if chat.type in ("group", "supergroup"):
        database.register_group_for_broadcast(chat.id, chat.title or "Telegram Group")
    p = player(user)

    arg = context.args[0] if context.args else ""
    if arg.startswith("ch_") and arg[3:].isdigit() and int(arg[3:]) != user.id:
        rival = db.execute("SELECT id, name, points FROM players WHERE id=?",
                           (int(arg[3:]),)).fetchone()
        if rival:
            await update.message.reply_text(
                f"🎯 {rival[1]} നിങ്ങളെ challenge ചെയ്തു!\n\n"
                f"{rival[1]}: {rival[2]} points\nനിങ്ങൾ: {p['points']} points")
            try:
                await context.bot.send_message(
                    rival[0], f"🎯 {user.first_name} നിങ്ങളുടെ challenge സ്വീകരിച്ചു!")
            except TelegramError:
                pass

    await update.message.reply_text(
        "🧠 QUIZORA GK QUIZ\n\nഒരു option തിരഞ്ഞെടുക്കൂ 👇",
        reply_markup=Markup(list(main_menu().inline_keyboard) + [
            [Btn("➕ Add me to your group",
                 url=f"https://t.me/{context.bot.username}?startgroup=true")],
            [Btn("📢 Channel Updates", url="https://t.me/quizoraupdates")],
        ]))


async def menu(update, context):
    query = update.callback_query
    await query.answer()
    user, chat_id = query.from_user, query.message.chat_id
    p = player(user)
    _, action, *extra = query.data.split(":")
    markup = BACK

    if action == "play":
        await send_quiz(context, chat_id, extra[0])
        return
    if action == "home":
        text, markup = "ഒരു option തിരഞ്ഞെടുക്കൂ 👇", main_menu()
    elif action == "cats":
        text = "📚 വിഷയം തിരഞ്ഞെടുക്കൂ"
        markup = Markup([[Btn(n, callback_data=f"m:play:{k}")] for k, n in CATEGORIES.items()]
                        + list(BACK.inline_keyboard))
    elif action == "board":
        rows = db.execute("SELECT name, points FROM players WHERE points>0 "
                          "ORDER BY points DESC LIMIT 10").fetchall()
        text = "🏆 TOP PLAYERS\n\n" + ("\n".join(
            f"{i}. {html.escape(n)} — {pts}" for i, (n, pts) in enumerate(rows, 1))
            or "ഇതുവരെ ആരുമില്ല!")
    elif action in ("profile", "points"):
        total, right = db.execute(
            "SELECT COUNT(*), COALESCE(SUM(correct),0) FROM history WHERE user_id=?",
            (user.id,)).fetchone()
        rank = 1 + db.execute("SELECT COUNT(*) FROM players WHERE points>?",
                              (p["points"],)).fetchone()[0]
        if action == "points":
            text = f"💰 നിങ്ങളുടെ Points: {p['points']}"
        else:
            text = (f"👤 {html.escape(user.first_name)}\n\n💰 Points: {p['points']}\n"
                    f"🏅 Rank: {rank}\n📝 Answered: {total}\n✅ Correct: {right}")
    elif action == "bonus":
        if p["bonus_day"] == today():
            text = "🎁 ഇന്നത്തെ bonus കിട്ടിക്കഴിഞ്ഞു. നാളെ വരൂ!"
        else:
            with db:
                db.execute("UPDATE players SET points=points+?, bonus_day=? WHERE id=?",
                           (BONUS, today(), user.id))
            text = f"🎁 +{BONUS} bonus points!"
    elif action == "streak":
        alive = p["play_day"] in (today(), today(-1))
        text = f"🔥 Daily Streak: {p['streak'] if alive else 0} ദിവസം"
    elif action == "history":
        rows = db.execute("SELECT question, correct FROM history WHERE user_id=? "
                          "ORDER BY n DESC LIMIT 10", (user.id,)).fetchall()
        text = "📊 അവസാന 10 ഉത്തരങ്ങൾ\n\n" + ("\n".join(
            f"{'✅' if ok else '❌'} {html.escape(q[:80])}" for q, ok in rows)
            or "ഇതുവരെ ഒന്നുമില്ല.")
    elif action == "challenge":
        link = f"https://t.me/{context.bot.username}?start=ch_{user.id}"
        text = f"🎯 ഈ link friend-ന് അയക്കൂ:\n\n{link}"
    elif action == "notify":
        value = 0 if p["notify"] else 1
        with db:
            db.execute("UPDATE players SET notify=? WHERE id=?", (value, user.id))
        text = ("🔔 Notifications ON. ദിവസവും രാവിലെ 9-ന് അറിയിക്കാം."
                if value else "🔕 Notifications OFF.")
    else:
        return

    await context.bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup)


async def daily_reminder(context):
    for (user_id,) in db.execute("SELECT id FROM players WHERE notify=1").fetchall():
        try:
            await context.bot.send_message(
                user_id, "🔔 ഇന്നത്തെ quiz തയ്യാർ!", reply_markup=main_menu())
        except TelegramError:
            pass


def setup(application):
    """Call BEFORE the other add_handler lines in main.py."""
    application.add_handler(CommandHandler(["start", "menu"], start))
    application.add_handler(CallbackQueryHandler(menu, pattern="^m:"))
    application.job_queue.run_daily(daily_reminder, time=dt.time(9, 0, tzinfo=IST))
