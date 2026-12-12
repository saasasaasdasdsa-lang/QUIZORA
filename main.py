import os
import random
import asyncio
import logging

from dotenv import load_dotenv
from telegram import (
    BotCommand,
    BotCommandScopeAllGroupChats,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)
from telegram.error import (
    Forbidden,
    TelegramError,
    RetryAfter,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ChatMemberHandler,
    ContextTypes,
)

import database
import features
from questions import QUESTIONS_ML, QUESTIONS_EN

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

CHANNEL_URL = "https://t.me/quizoraupdates"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)
logging.getLogger("httpx").setLevel(logging.WARNING)


BASIC_QUESTIONS = [
    ("ഇന്ത്യയുടെ തലസ്ഥാനം ഏതാണ്?",
     ["Mumbai", "New Delhi", "Kolkata", "Chennai"], 1),

    ("കേരളത്തിന്റെ തലസ്ഥാനം ഏതാണ്?",
     ["Kochi", "Kozhikode", "Thiruvananthapuram", "Kannur"], 2),

    ("ഇന്ത്യയുടെ ദേശീയ മൃഗം ഏതാണ്?",
     ["Lion", "Tiger", "Elephant", "Leopard"], 1),

    ("ലോകത്തിലെ ഏറ്റവും വലിയ സമുദ്രം ഏതാണ്?",
     ["Indian Ocean", "Atlantic Ocean", "Pacific Ocean", "Arctic Ocean"], 2),

    ("ഇന്ത്യയുടെ ദേശീയ പക്ഷി ഏതാണ്?",
     ["Parrot", "Peacock", "Eagle", "Sparrow"], 1),

    ("സൗരയൂഥത്തിലെ ഏറ്റവും വലിയ ഗ്രഹം ഏതാണ്?",
     ["Earth", "Mars", "Jupiter", "Venus"], 2),

    ("കേരളം രൂപം കൊണ്ട വർഷം ഏതാണ്?",
     ["1947", "1956", "1960", "1950"], 1),

    ("ഇന്ത്യയുടെ ആദ്യ പ്രധാനമന്ത്രി ആരായിരുന്നു?",
     ["Mahatma Gandhi", "Jawaharlal Nehru", "Sardar Patel", "Rajendra Prasad"], 1),

    ("മനുഷ്യ ശരീരത്തിലെ ഏറ്റവും വലിയ അവയവം ഏതാണ്?",
     ["Heart", "Liver", "Skin", "Brain"], 2),

    ("ജപ്പാന്റെ തലസ്ഥാനം ഏതാണ്?",
     ["Seoul", "Beijing", "Tokyo", "Bangkok"], 2),

    ("ഇന്ത്യയുടെ ദേശീയ പുഷ്പം ഏതാണ്?",
     ["Rose", "Lotus", "Sunflower", "Jasmine"], 1),

    ("ചന്ദ്രനിൽ ആദ്യമായി കാലുകുത്തിയ വ്യക്തി ആരാണ്?",
     ["Yuri Gagarin", "Neil Armstrong", "Buzz Aldrin", "Michael Collins"], 1),

    ("ലോകത്തിലെ ഏറ്റവും ഉയരം കൂടിയ പർവതം ഏതാണ്?",
     ["K2", "Kilimanjaro", "Mount Everest", "Kanchenjunga"], 2),

    ("ഇന്ത്യയുടെ ദേശീയ ഗാനം രചിച്ചത് ആരാണ്?",
     ["Bankim Chandra", "Rabindranath Tagore", "Kalidasa", "Premchand"], 1),

    ("ഒരു ആഴ്ചയിൽ എത്ര ദിവസങ്ങളുണ്ട്?",
     ["5", "6", "7", "8"], 2),
]

QUESTIONS = BASIC_QUESTIONS + QUESTIONS_ML + QUESTIONS_EN


def is_owner(user_id):
    return OWNER_ID != 0 and user_id == OWNER_ID


def track_group(update):
    chat = update.effective_chat

    if chat and chat.type in ("group", "supergroup"):
        database.register_group_for_broadcast(
            chat.id,
            chat.title or "Telegram Group"
        )


def job_exists(application, chat_id):
    return bool(
        application.job_queue.get_jobs_by_name(
            f"quiz_{chat_id}"
        )
    )


async def send_question(context, chat_id=None):
    if chat_id is None:
        if context.job is None:
            return False
        chat_id = context.job.data

    question, options, correct = random.choice(QUESTIONS)

    question_id = database.save_question(
        chat_id,
        question,
        correct
    )

    keyboard = []

    for index, option in enumerate(options):
        keyboard.append([
            InlineKeyboardButton(
                option,
                callback_data=f"answer:{question_id}:{index}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "QUIZORA GK QUIZ",
            callback_data="info"
        )
    ])

    message = (
        "🧠 QUIZORA GK QUIZ\n\n"
        f"❓ {question}\n\n"
        "👇 ശരിയായ ഉത്തരം തിരഞ്ഞെടുക്കൂ!\n\n"
        "🏆 Correct Answer = +10 Points"
    )

    try:
        await context.bot.send_message(
            chat_id=chat_id,
            text=message,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

        logger.info("Question sent to %s", chat_id)
        return True

    except Exception:
        logger.exception("Question sending failed: %s", chat_id)
        return False


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_group(update)

    message = (
        "❓ QUIZORA HELP & COMMANDS\n\n"
        "🧠 /quiz - Start GK Quiz\n"
        "🛑 /stopquiz - Stop Quiz (Group Admin)\n"
        "⭐ /score - Your Points\n"
        "🏆 /top - Group Leaderboard\n"
        "❓ /help - Help Menu\n\n"
        "📌 Quiz Rules:\n"
        "• ഓരോ ചോദ്യത്തിനും ഒരു answer മാത്രം.\n"
        "• ശരിയുത്തരത്തിന് +10 Points.\n"
        "• ഓരോ മണിക്കൂറിലും പുതിയ ചോദ്യം.\n\n"
        "📢 Channel: @quizoraupdates"
    )

    await update.message.reply_text(message)


async def start_quiz_in_chat(context, chat):
    """Shared by /quiz command and the Start Quiz button."""
    if job_exists(context.application, chat.id):
        return False

    database.register_group(
        chat.id,
        chat.title or "Telegram Group"
    )

    await context.bot.send_message(
        chat_id=chat.id,
        text=(
            "🎉 QUIZORA QUIZ STARTED!\n\n"
            "ആദ്യത്തെ ചോദ്യം ഇതാ! 🧠\n"
            "ഇനി ഓരോ മണിക്കൂറിലും പുതിയ ചോദ്യം വരും.\n"
            "ശരിയുത്തരത്തിന് +10 Points!"
        ),
    )

    await send_question(context, chat.id)

    context.job_queue.run_repeating(
        send_question,
        interval=3600,
        first=3600,
        data=chat.id,
        name=f"quiz_{chat.id}"
    )

    return True


async def quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat

    if chat.type not in ("group", "supergroup"):
        await update.message.reply_text(
            "ഗ്രൂപ്പിൽ /quiz ഉപയോഗിക്കൂ."
        )
        return

    started = await start_quiz_in_chat(context, chat)

    if not started:
        await update.message.reply_text(
            "✅ QUIZORA Quiz ഇതിനകം പ്രവർത്തിക്കുന്നുണ്ട്!"
        )


async def bot_added(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Runs when the bot itself is added to a group."""
    change = update.my_chat_member
    chat = change.chat

    if chat.type not in ("group", "supergroup"):
        return

    was_out = change.old_chat_member.status in ("left", "kicked")
    is_in = change.new_chat_member.status in ("member", "administrator")

    if not (was_out and is_in):
        return

    database.register_group_for_broadcast(
        chat.id,
        chat.title or "Telegram Group"
    )

    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton(
            "🧠 Quiz Start ചെയ്യൂ",
            callback_data="startquiz"
        )
    ]])

    try:
        await context.bot.send_message(
            chat_id=chat.id,
            text=(
                "👋 QUIZORA GK QUIZ BOT\n\n"
                "ഈ ഗ്രൂപ്പിൽ Quiz തുടങ്ങാൻ താഴെയുള്ള ബട്ടൺ അമർത്തൂ "
                "അല്ലെങ്കിൽ /quiz എന്ന് type ചെയ്യൂ! 🧠\n\n"
                "🏆 ശരിയുത്തരത്തിന് +10 Points\n"
                "⏰ ഓരോ മണിക്കൂറിലും പുതിയ ചോദ്യം"
            ),
            reply_markup=keyboard,
        )
    except TelegramError:
        logger.exception("Welcome alert failed: %s", chat.id)


async def stopquiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    track_group(update)

    if chat.type not in ("group", "supergroup"):
        await update.message.reply_text(
            "ഗ്രൂപ്പിൽ മാത്രം ഈ command ഉപയോഗിക്കാം."
        )
        return

    member = await context.bot.get_chat_member(
        chat.id,
        update.effective_user.id
    )

    if member.status not in ("administrator", "creator"):
        await update.message.reply_text(
            "❌ ഈ command ഉപയോഗിക്കാൻ Group Admin ആയിരിക്കണം."
        )
        return

    jobs = context.job_queue.get_jobs_by_name(
        f"quiz_{chat.id}"
    )

    for job in jobs:
        job.schedule_removal()

    database.stop_group(chat.id)

    await update.message.reply_text(
        "🛑 QUIZORA Quiz stopped!"
    )


async def answer_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query

    if query.data == "help":
        await query.answer()
        await query.message.reply_text(
            "❓ QUIZORA HELP\n\n"
            "/quiz - Start Quiz\n"
            "/stopquiz - Stop Quiz\n"
            "/score - Your Points\n"
            "/top - Leaderboard\n"
            "/help - Help Menu\n\n"
            "Correct Answer = +10 Points"
        )
        return

    if query.data == "startquiz":
        chat = query.message.chat

        if await start_quiz_in_chat(context, chat):
            await query.answer("Quiz started! 🎉")
        else:
            await query.answer(
                "✅ Quiz ഇതിനകം പ്രവർത്തിക്കുന്നുണ്ട്!",
                show_alert=True
            )
        return

    if query.data == "info":
        await query.answer(
            "🧠 QUIZORA GK QUIZ",
            show_alert=True
        )
        return

    if not query.data.startswith("answer:"):
        await query.answer()
        return

    try:
        _, question_id, selected = query.data.split(":")

        result = database.submit_answer(
            question_id=int(question_id),
            chat_id=query.message.chat_id,
            user_id=query.from_user.id,
            username=query.from_user.username,
            first_name=query.from_user.first_name,
            selected_option=int(selected)
        )

        features.record_answer(query, result)

        responses = {
            "correct": "🎉 Correct Answer! +10 Points",
            "wrong": "❌ Wrong Answer! Better luck next time.",
            "already_answered": "⚠️ നിങ്ങൾ ഈ ചോദ്യത്തിന് ഉത്തരം നൽകി കഴിഞ്ഞു!",
        }

        await query.answer(
            responses.get(result, "Question not found."),
            show_alert=True
        )

    except Exception:
        logger.exception("Answer error")

        try:
            await query.answer(
                "Something went wrong.",
                show_alert=True
            )
        except TelegramError:
            pass


async def score(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_group(update)

    result = database.get_score(
        update.effective_chat.id,
        update.effective_user.id
    )

    if result is None:
        await update.message.reply_text(
            "നിങ്ങൾക്ക് ഇതുവരെ points ലഭിച്ചിട്ടില്ല. Quiz കളിക്കൂ! 😊"
        )
        return

    await update.message.reply_text(
        "🏆 YOUR QUIZORA SCORE\n\n"
        f"👤 {update.effective_user.first_name}\n"
        f"⭐ Points: {result['points']}\n"
        f"✅ Correct Answers: {result['correct_answers']}"
    )


async def top(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_group(update)

    rows = database.get_leaderboard(
        update.effective_chat.id
    )

    if not rows:
        await update.message.reply_text(
            "ഇതുവരെ Leaderboard-ൽ ആരുമില്ല!"
        )
        return

    message = "🏆 QUIZORA LEADERBOARD\n\n"

    for index, row in enumerate(rows, start=1):
        name = row["first_name"] or row["username"] or "Player"

        message += (
            f"{index}. {name} — {row['points']} Points\n"
        )

    await update.message.reply_text(message)


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user.id):
        await update.message.reply_text(
            "🔒 Admins only!"
        )
        return

    data = database.get_stats()

    await update.message.reply_text(
        "📊 QUIZORA BOT STATISTICS\n\n"
        f"👥 Registered Users: {data['users']}\n"
        f"👥 Registered Groups: {data['groups']}\n"
        f"🟢 Active Quizzes: {data['active']}\n"
        f"🏆 Total Players: {data['players']}"
    )


async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user.id):
        await update.message.reply_text(
            "🔒 Admins only!\n\n"
            "Sorry, this is not an advertising bot. "
            "Only quizzes here. 🧠"
        )
        return

    if not context.args:
        await update.message.reply_text(
            "❗ Usage:\n/broadcast Your message here"
        )
        return

    message = " ".join(context.args)
    recipients = database.get_broadcast_chats()

    sent = 0
    failed = 0

    status = await update.message.reply_text(
        "📢 Broadcast started..."
    )

    for chat_id in recipients:
        try:
            await context.bot.send_message(
                chat_id=chat_id,
                text=message
            )
            sent += 1

        except RetryAfter as error:
            delay = error.retry_after
            if hasattr(delay, "total_seconds"):
                delay = delay.total_seconds()

            await asyncio.sleep(float(delay) + 1)

            try:
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=message
                )
                sent += 1
            except TelegramError:
                failed += 1

        except (Forbidden, TelegramError):
            failed += 1

        await asyncio.sleep(0.05)

    await status.edit_text(
        "✅ BROADCAST COMPLETED!\n\n"
        f"📨 Successfully sent: {sent}\n"
        f"❌ Failed: {failed}\n"
        f"👥 Total recipients: {len(recipients)}"
    )


async def restore_quizzes(application: Application):
    for group in database.get_active_groups():
        chat_id = group["chat_id"]

        if not job_exists(application, chat_id):
            application.job_queue.run_repeating(
                send_question,
                interval=3600,
                first=3600,
                data=chat_id,
                name=f"quiz_{chat_id}"
            )

            logger.info("Restored quiz for %s", chat_id)


async def post_init(application: Application):
    await restore_quizzes(application)

    # Command menu shown inside groups (no BotFather step needed)
    await application.bot.set_my_commands(
        [
            BotCommand("quiz", "Start GK Quiz"),
            BotCommand("stopquiz", "Stop Quiz (Admin)"),
            BotCommand("score", "Your Points"),
            BotCommand("top", "Leaderboard"),
            BotCommand("help", "Help Menu"),
        ],
        scope=BotCommandScopeAllGroupChats(),
    )


async def error_handler(update, context):
    logger.error(
        "Bot error:",
        exc_info=context.error
    )


def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN missing!")

    if not OWNER_ID:
        raise RuntimeError("OWNER_ID missing!")

    database.init_db()

    application = (
        Application.builder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .build()
    )

    # features must be registered first (menu and /start)
    features.setup(application)

    application.add_handler(
        ChatMemberHandler(bot_added, ChatMemberHandler.MY_CHAT_MEMBER)
    )

    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("quiz", quiz))
    application.add_handler(CommandHandler("stopquiz", stopquiz))
    application.add_handler(CommandHandler("score", score))
    application.add_handler(CommandHandler("top", top))

    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(CommandHandler("broadcast", broadcast))

    application.add_handler(
        CallbackQueryHandler(answer_question)
    )

    application.add_error_handler(error_handler)

    print("QUIZORA BOT STARTING...")
    application.run_polling(
        drop_pending_updates=True,
        allowed_updates=Update.ALL_TYPES,
    )


if __name__ == "__main__":
    main()
