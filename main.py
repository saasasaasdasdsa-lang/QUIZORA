
import os
import random
import logging

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

import database

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

# Starter GK question bank
QUESTIONS = [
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


def job_exists(application, chat_id):
    name = f"quiz_{chat_id}"
    return bool(application.job_queue.get_jobs_by_name(name))


async def send_question(context: ContextTypes.DEFAULT_TYPE):
    chat_id = context.job.data

    question, options, correct = random.choice(QUESTIONS)

    question_id = database.save_question(
        chat_id, question, correct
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
        InlineKeyboardButton("QUIZORA GK QUIZ", callback_data="info")
    ])

    text = (
        "🧠 QUIZORA GK QUIZ\n\n"
        f"❓ {question}\n\n"
        "👇 ശരിയായ ഉത്തരം തിരഞ്ഞെടുക്കൂ!\n\n"
        "🏆 Correct Answer = +10 Points"
    )

    try:
        await context.bot.send_message(
            chat_id=chat_id,
            text=text,
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
    except Exception:
        logging.exception("Could not send quiz to %s", chat_id)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🧠 Welcome to QUIZORA!\n\n"
        "GK Quiz Bot ആണ് ഞാൻ.\n\n"
        "ഗ്രൂപ്പിൽ എന്നെ add ചെയ്ത് /quiz കൊടുത്ത് Quiz തുടങ്ങാം.\n\n"
        "/score - നിങ്ങളുടെ points\n"
        "/top - Leaderboard"
    )


async def quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat

    if chat.type not in ("group", "supergroup"):
        await update.message.reply_text(
            "ഗ്രൂപ്പിൽ /quiz ഉപയോഗിക്കൂ."
        )
        return

    database.register_group(chat.id, chat.title or "Telegram Group")

    if job_exists(context.application, chat.id):
        await update.message.reply_text(
            "✅ QUIZORA Quiz ഇതിനകം പ്രവർത്തിക്കുന്നുണ്ട്!"
        )
        return

    context.job_queue.run_repeating(
        send_question,
        interval=3600,
        first=0,
        data=chat.id,
        name=f"quiz_{chat.id}",
    )

    await update.message.reply_text(
        "🎉 QUIZORA QUIZ STARTED!\n\n"
        "ഇനി ഓരോ മണിക്കൂറിലും പുതിയ GK Question വരും.\n"
        "ശരിയുത്തരത്തിന് +10 Points ലഭിക്കും!"
    )


async def stopquiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    member = await context.bot.get_chat_member(
        chat.id, update.effective_user.id
    )

    if member.status not in ("administrator", "creator"):
        await update.message.reply_text(
            "❌ ഈ command ഉപയോഗിക്കാൻ Group Admin ആയിരിക്കണം."
        )
        return

    jobs = context.job_queue.get_jobs_by_name(f"quiz_{chat.id}")

    for job in jobs:
        job.schedule_removal()

    database.stop_group(chat.id)

    await update.message.reply_text(
        "🛑 QUIZORA Quiz stopped!"
    )


async def answer_question(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    await query.answer()

    if not query.data.startswith("answer:"):
        await query.answer("QUIZORA GK QUIZ", show_alert=True)
        return

    try:
        _, question_id, selected = query.data.split(":")
        question_id = int(question_id)
        selected = int(selected)

        result = database.submit_answer(
            question_id=question_id,
            chat_id=query.message.chat_id,
            user_id=query.from_user.id,
            username=query.from_user.username,
            first_name=query.from_user.first_name,
            selected_option=selected,
        )

        if result == "correct":
            await query.answer(
                "🎉 Correct Answer! +10 Points",
                show_alert=True,
            )
        elif result == "wrong":
            await query.answer(
                "❌ Wrong Answer! Better luck next time.",
                show_alert=True,
            )
        elif result == "already_answered":
            await query.answer(
                "⚠️ ഈ ചോദ്യത്തിന് നിങ്ങൾ ഉത്തരം നൽകി കഴിഞ്ഞു!",
                show_alert=True,
            )
        else:
            await query.answer(
                "Question not found.",
                show_alert=True,
            )

    except Exception:
        logging.exception("Answer error")
        await query.answer("Something went wrong.", show_alert=True)


async def score(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id

    result = database.get_score(chat_id, user_id)

    if result is None:
        await update.message.reply_text(
            "നിങ്ങൾക്ക് ഇതുവരെ points ലഭിച്ചിട്ടില്ല. Quiz കളിക്കൂ! 😊"
        )
        return

    await update.message.reply_text(
        f"🏆 YOUR QUIZORA SCORE\n\n"
        f"👤 {update.effective_user.first_name}\n"
        f"⭐ Points: {result['points']}\n"
        f"✅ Correct Answers: {result['correct_answers']}"
    )


async def top(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = database.get_leaderboard(update.effective_chat.id)

    if not rows:
        await update.message.reply_text(
            "ഇതുവരെ Leaderboard-ൽ ആരുമില്ല!"
        )
        return

    text = "🏆 QUIZORA LEADERBOARD\n\n"

    for index, row in enumerate(rows, start=1):
        name = row["first_name"] or row["username"] or "Player"
        text += (
            f"{index}. {name} — {row['points']} Points\n"
        )

    await update.message.reply_text(text)


async def restore_quizzes(application: Application):
    # Existing active groups resume with the next question in one hour.
    for group in database.get_active_groups():
        chat_id = group["chat_id"]

        if not job_exists(application, chat_id):
            application.job_queue.run_repeating(
                send_question,
                interval=3600,
                first=3600,
                data=chat_id,
                name=f"quiz_{chat_id}",
            )


def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN missing in .env file")

    database.init_db()

    application = (
        Application.builder()
        .token(BOT_TOKEN)
        .post_init(restore_quizzes)
        .build()
    )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("quiz", quiz))
    application.add_handler(CommandHandler("stopquiz", stopquiz))
    application.add_handler(CommandHandler("score", score))
    application.add_handler(CommandHandler("top", top))
    application.add_handler(
        CallbackQueryHandler(answer_question)
    )

    print("QUIZORA BOT STARTING...")
    application.run_polling()


if __name__ == "__main__":
    main()
