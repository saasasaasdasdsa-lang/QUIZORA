# -*- coding: utf-8 -*-
"""
main.py — QUIZORA Premium Multi-Language Telegram Quiz, Gaming & Community Platform

Upgrades the EXISTING QUIZORA project in place:
- Preserves existing BOT_TOKEN, OWNER_ID, database.py & features.py compatibility
- Never deletes or resets existing SQLite databases, users, scores, or history
- Strict 6-language native Telegram Quiz Polls (en, ml, hi, te, kn, ta) — ZERO mixing
- 15-minute independent per-group poll rotation using scheduled stop_poll + delete
- Complete 7-row Main Menu, Profiles, XP/Levels, Daily Rewards (IST), Daily Challenges,
  12 Achievements, 10 Mini-Games (incl. 2-player Battle Quiz), Weekly Tournaments,
  Group Welcome System, Group Admin Panel & 12-Section Owner Dashboard
"""

from __future__ import annotations

import asyncio
import html
import logging
import os
import time
from typing import Dict, Optional, Tuple

from dotenv import load_dotenv
from telegram import (
    BotCommand,
    BotCommandScopeAllGroupChats,
    BotCommandScopeAllPrivateChats,
    BotCommandScopeChat,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Poll,
    Update,
)
from telegram.constants import ChatMemberStatus, ChatType, ParseMode
from telegram.error import BadRequest, Forbidden, RetryAfter, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    ChatMemberHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    PollAnswerHandler,
    filters,
)

# Existing project modules (preserved — never replaced)
try:
    import database  # type: ignore
except ImportError:
    database = None  # pragma: no cover

try:
    import features  # type: ignore
except ImportError:
    features = None  # pragma: no cover

import quizora_admin as qadm
import quizora_db as qdb
import quizora_games as qgames
import quizora_ui as qui
from questions import SUPPORTED_LANGUAGES

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "0").strip() or "0")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)
logging.getLogger("httpx").setLevel(logging.WARNING)

# Short-lived in-memory caches (never holds persistent state)
DM_SOLO_SESSIONS: Dict[str, dict] = {}
WELCOME_DEDUP: Dict[Tuple[int, int], float] = {}


def is_owner(user_id: int) -> bool:
    return OWNER_ID != 0 and user_id == OWNER_ID


def track_legacy_group(chat) -> None:
    if database and chat and chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        try:
            database.register_group_for_broadcast(chat.id, chat.title or "Telegram Group")
        except Exception:
            logger.debug("legacy register_group_for_broadcast skipped", exc_info=True)


def track_update(update: Update) -> None:
    chat = update.effective_chat
    user = update.effective_user
    if chat and chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        qdb.register_group(chat.id, chat.title or "Telegram Group", str(chat.type))
        track_legacy_group(chat)
        if user and not user.is_bot:
            qdb.mark_group_member_seen(chat.id, user.id, user.username, user.first_name)
    elif user and not user.is_bot:
        qdb.ensure_user(user.id, user.username, user.first_name)


# ===========================================================================
# 1. SCHEDULER & NATIVE TELEGRAM QUIZ POLLS (15 MIN DEFAULT, STRICT LANGUAGE)
# ===========================================================================
def job_name(chat_id: int) -> str:
    return f"quizora_poll_{chat_id}"


def schedule_group_quiz(
    application: Application,
    chat_id: int,
    interval_seconds: int,
    first_delay: Optional[int] = None,
) -> None:
    """Cancel existing job(s) for chat_id and schedule a single clean repeating job."""
    name = job_name(chat_id)
    for job in application.job_queue.get_jobs_by_name(name):
        job.schedule_removal()
    # Also clear legacy job name if present so no duplicate polls fire
    for job in application.job_queue.get_jobs_by_name(f"quiz_{chat_id}"):
        job.schedule_removal()
    if interval_seconds <= 0:
        qdb.update_group_field(chat_id, "next_quiz_ts", 0, 0)
        return
    secs = max(60, int(interval_seconds))
    initial = secs if first_delay is None else max(15, min(secs, int(first_delay)))
    qdb.update_group_field(chat_id, "next_quiz_ts", qdb.now_ts() + initial, 0)
    application.job_queue.run_repeating(
        rotate_group_quiz_job,
        interval=secs,
        first=initial,
        data={"chat_id": chat_id},
        name=name,
    )


async def _safe_close_and_delete_previous(bot, chat_id: int) -> None:
    """Close old poll (stopPoll), delete old poll message and old leaderboard button message."""
    g = qdb.get_group(chat_id)
    old_poll_id = str(g.get("last_poll_id") or "")
    old_poll_msg_id = int(g.get("last_poll_msg_id") or 0)
    old_lb_msg_id = int(g.get("last_lb_msg_id") or 0)

    if old_poll_msg_id:
        try:
            await bot.stop_poll(chat_id=chat_id, message_id=old_poll_msg_id)
        except TelegramError as exc:
            logger.debug("stop_poll skipped for %s/%s: %s", chat_id, old_poll_msg_id, exc)
        try:
            await bot.delete_message(chat_id=chat_id, message_id=old_poll_msg_id)
        except TelegramError as exc:
            logger.info("Cannot delete old poll msg %s in %s: %s", old_poll_msg_id, chat_id, exc)

    if old_lb_msg_id:
        try:
            await bot.delete_message(chat_id=chat_id, message_id=old_lb_msg_id)
        except TelegramError as exc:
            logger.info("Cannot delete old lb msg %s in %s: %s", old_lb_msg_id, chat_id, exc)

    if old_poll_id:
        qdb.mark_poll_closed(old_poll_id)

    # Clear legacy stored message ID if present
    if database:
        try:
            database.clear_last_question_message(chat_id)
        except Exception:
            pass


async def publish_group_quiz_poll(context: ContextTypes.DEFAULT_TYPE, chat_id: int, force: bool = False) -> bool:
    """Publish a strict single-language native Telegram Quiz Poll + compact Leaderboard button."""
    if not force and not qdb.get_setting("global_quizzes_enabled", True):
        return False

    g = qdb.get_group(chat_id)
    if not force and (g.get("access_status") != "active" or not int(g.get("auto_quiz_enabled", 1))):
        return False

    lang = qdb.get_group_language(chat_id)
    q = qdb.pick_next_question(chat_id, lang)
    if not q:
        # STRICT RULE: NEVER fall back to another language!
        last_alert = int(g.get("missing_lang_notified_ts") or 0)
        if force or (qdb.now_ts() - last_alert > 3600):
            notice = qui.LANG_NOTICES.get(lang, qui.LANG_NOTICES["en"])["missing"]
            try:
                await context.bot.send_message(chat_id=chat_id, text=notice)
            except TelegramError:
                pass
            qdb.update_group_field(chat_id, "missing_lang_notified_ts", qdb.now_ts(), 0)
            qdb.log_activity(0, chat_id, "missing_lang_questions", f"No active questions for lang={lang}")
        return False

    # Close & remove previous quiz poll and leaderboard message
    await _safe_close_and_delete_previous(context.bot, chat_id)

    interval_s = int(g.get("quiz_interval_seconds") or qdb.get_setting("quiz_interval_seconds", 900))
    closes_at = qdb.now_ts() + interval_s
    q_num = qdb.next_group_q_number(chat_id)
    opts = [str(o)[:100] for o in q["options"]]
    question_title = f"Q#{q_num} [{q['category']}] {q['question']}"[:300]
    explanation = (q.get("explanation") or "")[:200]

    poll_anon = bool(qdb.get_setting("poll_anonymous", True))
    try:
        poll_msg = await context.bot.send_poll(
            chat_id=chat_id,
            question=question_title,
            options=opts,
            type=Poll.QUIZ,
            correct_option_id=int(q["correct_index"]),
            is_anonymous=poll_anon,
            explanation=explanation if explanation else None,
        )
    except Forbidden:
        qdb.update_group_field(chat_id, "access_status", "inaccessible", 0)
        schedule_group_quiz(context.application, chat_id, 0)
        qdb.log_activity(0, chat_id, "bot_removed", "Forbidden while sending poll; marked inaccessible")
        return False
    except RetryAfter as err:
        delay = err.retry_after.total_seconds() if hasattr(err.retry_after, "total_seconds") else float(err.retry_after)
        await asyncio.sleep(delay + 1)
        return False
    except TelegramError as exc:
        logger.warning("send_poll failed for %s: %s", chat_id, exc)
        qdb.log_activity(0, chat_id, "poll_error", str(exc)[:200])
        return False

    # Compact minimal "Leaderboard" button below the poll — opens strictly in Bot DM (never in group!)
    lb_btn = (
        InlineKeyboardButton("🏆 Leaderboard", url=f"https://t.me/{context.bot.username}?start=lb_{chat_id}")
        if context.bot.username
        else InlineKeyboardButton("🏆 Leaderboard", callback_data=f"glive:lb:{chat_id}")
    )
    lb_markup = InlineKeyboardMarkup([[lb_btn]])
    lb_msg_id = 0
    try:
        lb_msg = await context.bot.send_message(
            chat_id=chat_id,
            text="🏆 Leaderboard",
            reply_markup=lb_markup,
        )
        lb_msg_id = lb_msg.message_id
    except TelegramError as exc:
        logger.info("Compact LB message failed in %s: %s", chat_id, exc)

    qdb.register_poll(
        poll_id=poll_msg.poll.id,
        chat_id=chat_id,
        question_id=int(q["id"]),
        lang=lang,
        correct_index=int(q["correct_index"]),
        explanation=explanation,
        poll_msg_id=poll_msg.message_id,
        lb_msg_id=lb_msg_id,
        closes_at=closes_at,
        mode="poll",
    )
    qdb.update_group_field(chat_id, "next_quiz_ts", closes_at, 0)
    if database:
        try:
            database.save_last_question_message(chat_id, poll_msg.message_id)
        except Exception:
            pass
    return True


async def rotate_group_quiz_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = (context.job.data or {}).get("chat_id")
    if chat_id:
        await publish_group_quiz_poll(context, int(chat_id), force=False)


async def handle_poll_answer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    ans = update.poll_answer
    if not ans or not ans.user or not ans.option_ids:
        return
    user = ans.user
    selected = int(ans.option_ids[0])
    res = qdb.record_poll_answer(
        poll_id=ans.poll_id,
        user_id=user.id,
        username=user.username,
        first_name=user.first_name,
        selected_option=selected,
    )
    if res.get("status") not in ("correct", "wrong"):
        return
    # Notify level-up in DM only if user started DM (keeps group chat clean)
    if res.get("leveled_up") and qdb.has_dm(user.id):
        lvl = res["level_info"]
        try:
            await context.bot.send_message(
                chat_id=user.id,
                text=f"🎉 <b>LEVEL UP!</b>\nYou reached <b>Level {lvl['level']} — {lvl['name']}</b> ({lvl['xp']} XP)!",
                parse_mode=ParseMode.HTML,
            )
        except TelegramError:
            pass
    for b in res.get("new_badges") or []:
        if qdb.has_dm(user.id):
            try:
                await context.bot.send_message(
                    chat_id=user.id,
                    text=f"🏅 <b>Achievement Unlocked!</b>\n{b['icon']} <b>{b['name']}</b> (+{b['pts']} pts, +{b['xp']} XP)",
                    parse_mode=ParseMode.HTML,
                )
            except TelegramError:
                pass


async def tournament_tick_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    winners = qdb.finalize_expired_tournaments()
    for wi in winners:
        try:
            await context.bot.send_message(
                chat_id=wi["chat_id"],
                text=(
                    f"◆ <b>WEEKLY TOURNAMENT CHAMPION</b>  •  <code>{wi['week_key']}</code>\n"
                    f"{qui.GOLD_LINE}\n"
                    f"🏆 Winner: <b>{html.escape(wi['winner_name'])}</b>\n"
                    f"Score: <b>{wi['score']} t-pts</b>\n"
                    f"Reward: <b>+{wi['pts']} permanent pts</b>, +{wi['xp']} XP &amp; Champion Badge!\n"
                    f"<i>Permanent points &amp; lifetime XP are preserved.</i>"
                ),
                parse_mode=ParseMode.HTML,
            )
        except TelegramError:
            pass


# ===========================================================================
# 2. COMMAND HANDLERS (MEMBER, GROUP ADMIN, OWNER)
# ===========================================================================
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_update(update)
    chat = update.effective_chat
    user = update.effective_user
    if chat.type == ChatType.PRIVATE:
        newly = qdb.mark_dm_started(user.id, user.username, user.first_name)
        # Deep-link from group quiz poll "Leaderboard" button -> open group leaderboard ONLY in bot DM
        if context.args and context.args[0].startswith("lb_"):
            raw_cid = context.args[0][3:]
            try:
                target_cid = int(raw_cid)
            except ValueError:
                target_cid = 0
            if target_cid < 0:
                g = qdb.get_group(target_cid)
                await update.message.reply_text(
                    qui.group_leaderboard_text(target_cid, g.get("title") or "Group", user.id),
                    parse_mode=ParseMode.HTML,
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("🔄 Refresh", callback_data=f"glive:lb_dm:{target_cid}")],
                        [InlineKeyboardButton("🏆 Global Leaderboard", callback_data="nav:leaderboard"), InlineKeyboardButton("🏠 Home", callback_data="nav:home")],
                    ]),
                )
                return
        txt = qui.main_menu_text(user)
        if newly:
            txt = f"🎁 <b>+{qdb.get_setting('welcome_bonus_points', 50)} Welcome Bonus Claimed!</b>\n\n" + txt
        await update.message.reply_text(
            txt,
            parse_mode=ParseMode.HTML,
            reply_markup=qui.main_menu_markup(context.bot.username, is_owner(user.id)),
        )
        return

    lb_group_btn = (
        InlineKeyboardButton("🏆 Leaderboard", url=f"https://t.me/{context.bot.username}?start=lb_{chat.id}")
        if context.bot.username
        else InlineKeyboardButton("🏆 Leaderboard", callback_data=f"glive:lb:{chat.id}")
    )
    rows = [
        [InlineKeyboardButton("🧠 Start Auto Quiz", callback_data=f"glive:start:{chat.id}")],
        [
            InlineKeyboardButton("⚙️ Admin Panel", callback_data=f"gadm:home:{chat.id}"),
            lb_group_btn,
        ],
    ]
    if context.bot.username:
        rows.append([InlineKeyboardButton("🚀 Open QUIZORA DM", url=f"https://t.me/{context.bot.username}?start=grp_{chat.id}")])
    await update.message.reply_text(
        f"◆ <b>QUIZORA</b>\n{qui.GOLD_LINE}\n"
        f"Active Language: <b>{qui.lang_label(qdb.get_group_language(chat.id))}</b>\n"
        "Use <code>/panel</code> for group admin settings or <code>/quiz</code> to start native quiz polls.",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(rows),
    )


async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_update(update)
    chat = update.effective_chat
    is_grp = chat.type in (ChatType.GROUP, ChatType.SUPERGROUP)
    await update.message.reply_text(
        qui.profile_text(update.effective_user, chat.id if is_grp else None, is_grp),
        parse_mode=ParseMode.HTML,
        reply_markup=qui.profile_markup(is_owner(update.effective_user.id)) if not is_grp else None,
    )


async def mystats_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update.effective_user.id):
        return
    track_update(update)
    await update.message.reply_text(
        qui.stats_text(update.effective_user),
        parse_mode=ParseMode.HTML,
        reply_markup=qui.home_back_markup("nav:settings") if update.effective_chat.type == ChatType.PRIVATE else None,
    )


async def rank_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_update(update)
    chat = update.effective_chat
    user = update.effective_user
    is_grp = chat.type in (ChatType.GROUP, ChatType.SUPERGROUP)
    p = qdb.get_full_profile(user.id, chat.id if is_grp else None)
    lvl = p["level_info"]
    lines = [
        "◆ <b>YOUR QUIZORA RANK</b>",
        qui.GOLD_LINE,
        f"• Global Rank: <b>#{p['global_rank']}</b> / {p['total_players']} ({p['total_points']} pts)",
        f"• Level: <b>{lvl['level']} — {lvl['name']}</b> ({lvl['xp']} XP)",
    ]
    if is_grp:
        gr = f"#{p['group_rank']}" if p.get("group_rank") else "Unranked"
        lines.append(f"• Group Rank: <b>{gr}</b> ({p['group_points']} g-pts)")
    lines.append(qui.GOLD_LINE)
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.HTML)


async def top_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_update(update)
    chat = update.effective_chat
    if chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        txt = qui.group_leaderboard_text(chat.id, chat.title or "Group", update.effective_user.id)
        markup = InlineKeyboardMarkup([[InlineKeyboardButton("🔄 Refresh", callback_data=f"glive:lb:{chat.id}")]])
    else:
        txt = qui.global_leaderboard_text(update.effective_user.id)
        markup = qui.home_back_markup()
    await update.message.reply_text(txt, parse_mode=ParseMode.HTML, reply_markup=markup)


async def daily_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_update(update)
    user = update.effective_user
    res = qdb.claim_daily_reward(user.id, user.username, user.first_name)
    if res["claimed"]:
        extra = f"\n🔥 Streak Bonus: <b>+{res['streak_bonus']}</b>" if res["streak_bonus"] else ""
        mile = f"\n👑 Milestone Bonus: <b>+{res['milestone_bonus']}</b>" if res["milestone_bonus"] else ""
        txt = (
            f"◆ <b>DAILY REWARD CLAIMED</b>\n{qui.GOLD_LINE}\n"
            f"• Reward: <b>+{res['points']} pts</b> &amp; <b>+{res['xp']} XP</b>{extra}{mile}\n"
            f"• Daily Streak: <b>{res['daily_streak']} days</b>  (Best: {res['best_daily_streak']})\n"
            f"• Next Reward In: <b>{qui.fmt_duration(res['seconds_until_next'])}</b>"
        )
    else:
        txt = (
            f"◆ <b>DAILY REWARD</b>\n{qui.GOLD_LINE}\n"
            f"Already claimed today (Asia/Kolkata).\n"
            f"• Current Daily Streak: <b>{res['daily_streak']} days</b>\n"
            f"• Next Claim In: <b>{qui.fmt_duration(res['seconds_until_next'])}</b>"
        )
    markup = qui.home_back_markup() if update.effective_chat.type == ChatType.PRIVATE else None
    await update.message.reply_text(txt, parse_mode=ParseMode.HTML, reply_markup=markup)


async def streak_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_update(update)
    p = qdb.get_full_profile(update.effective_user.id)
    await update.message.reply_text(
        f"◆ <b>YOUR STREAKS</b>\n{qui.GOLD_LINE}\n"
        f"• Daily Reward Streak: <b>{p['daily_streak']}</b>  (Best: <b>{p['best_daily_streak']}</b>)\n"
        f"• Quiz Answer Streak: <b>{p['current_streak']}</b>  (Best: <b>{p['best_streak']}</b>)\n"
        f"{qui.GOLD_LINE}",
        parse_mode=ParseMode.HTML,
        reply_markup=qui.home_back_markup() if update.effective_chat.type == ChatType.PRIVATE else None,
    )


async def challenges_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_update(update)
    await update.message.reply_text(
        qui.challenges_text(update.effective_user.id),
        parse_mode=ParseMode.HTML,
        reply_markup=qui.home_back_markup() if update.effective_chat.type == ChatType.PRIVATE else None,
    )


async def achievements_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_update(update)
    await update.message.reply_text(
        qui.achievements_text(update.effective_user.id),
        parse_mode=ParseMode.HTML,
        reply_markup=qui.home_back_markup() if update.effective_chat.type == ChatType.PRIVATE else None,
    )


async def tournament_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_update(update)
    chat = update.effective_chat
    await update.message.reply_text(
        qui.tournament_text(chat.id if chat.type != ChatType.PRIVATE else None, update.effective_user.id),
        parse_mode=ParseMode.HTML,
        reply_markup=qui.home_back_markup() if chat.type == ChatType.PRIVATE else None,
    )


async def games_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_update(update)
    chat = update.effective_chat
    await update.message.reply_text(
        qgames.games_menu_text(chat.id),
        parse_mode=ParseMode.HTML,
        reply_markup=qgames.games_menu_markup(chat.type == ChatType.PRIVATE),
    )


async def rules_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(qui.rules_text(), parse_mode=ParseMode.HTML, reply_markup=qui.home_back_markup() if update.effective_chat.type == ChatType.PRIVATE else None)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        qui.help_text(is_owner(update.effective_user.id)),
        parse_mode=ParseMode.HTML,
        reply_markup=qui.home_back_markup() if update.effective_chat.type == ChatType.PRIVATE else None,
    )


async def panel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_update(update)
    chat = update.effective_chat
    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        await update.message.reply_text("Use <code>/panel</code> inside a Telegram group to configure that group.", parse_mode=ParseMode.HTML)
        return
    if not await qadm.is_group_admin(context.bot, chat.id, update.effective_user.id, OWNER_ID):
        await update.message.reply_text("⛔ Only group administrators and the bot owner can access the group admin panel.")
        return
    await update.message.reply_text(
        qadm.group_admin_panel_text(chat.id),
        parse_mode=ParseMode.HTML,
        reply_markup=qadm.group_admin_panel_markup(chat.id),
    )


async def quiz_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_update(update)
    chat = update.effective_chat
    if chat.type == ChatType.PRIVATE:
        await update.message.reply_text(
            "Use <code>/quiz</code> inside a group for 15-min Auto Polls, or play Mini-Games here!",
            parse_mode=ParseMode.HTML,
            reply_markup=qgames.games_menu_markup(True),
        )
        return
    if not await qadm.is_group_admin(context.bot, chat.id, update.effective_user.id, OWNER_ID):
        await update.message.reply_text("⛔ Only group administrators can start or configure auto-quizzes.")
        return
    qdb.update_group_field(chat.id, "auto_quiz_enabled", 1, update.effective_user.id)
    if database:
        try:
            database.register_group(chat.id, chat.title or "Group")
        except Exception:
            pass
    interval_s = int(qdb.get_group(chat.id).get("quiz_interval_seconds") or 900)
    schedule_group_quiz(context.application, chat.id, interval_s)
    ok = await publish_group_quiz_poll(context, chat.id, force=True)
    if ok:
        await update.message.reply_text(f"✅ Auto Quiz started! Rotating every <b>{interval_s // 60} minutes</b> in {qui.lang_label(qdb.get_group_language(chat.id))}.", parse_mode=ParseMode.HTML)


async def nextq_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_update(update)
    chat = update.effective_chat
    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return
    if not await qadm.is_group_admin(context.bot, chat.id, update.effective_user.id, OWNER_ID):
        await update.message.reply_text("⛔ Group administrators only.")
        return
    await publish_group_quiz_poll(context, chat.id, force=True)


async def stopquiz_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    track_update(update)
    chat = update.effective_chat
    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return
    if not await qadm.is_group_admin(context.bot, chat.id, update.effective_user.id, OWNER_ID):
        await update.message.reply_text("⛔ Group administrators only.")
        return
    qdb.update_group_field(chat.id, "auto_quiz_enabled", 0, update.effective_user.id)
    schedule_group_quiz(context.application, chat.id, 0)
    await _safe_close_and_delete_previous(context.bot, chat.id)
    if database:
        try:
            database.stop_group(chat.id)
        except Exception:
            pass
    await update.message.reply_text("🛑 Automatic Quiz stopped for this group. Use <code>/quiz</code> to restart.", parse_mode=ParseMode.HTML)


async def owner_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update.effective_user.id):
        return
    await update.message.reply_text(
        qadm.owner_home_text(),
        parse_mode=ParseMode.HTML,
        reply_markup=qadm.owner_home_markup(),
    )


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update.effective_user.id):
        return
    await update.message.reply_text(qadm.owner_home_text(), parse_mode=ParseMode.HTML, reply_markup=qadm.owner_home_markup())


async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update.effective_user.id):
        return
    if not context.args:
        await update.message.reply_text("Usage: <code>/broadcast Your message</code> (or use <code>/owner</code> → Broadcast for media support).", parse_mode=ParseMode.HTML)
        return
    msg_text = " ".join(context.args)
    recipients = qdb.get_broadcast_recipients()
    sent = failed = 0
    status = await update.message.reply_text(f"📢 Broadcasting to {len(recipients)} recipients...")
    for cid in recipients:
        try:
            await context.bot.send_message(chat_id=cid, text=msg_text)
            sent += 1
        except RetryAfter as err:
            delay = err.retry_after.total_seconds() if hasattr(err.retry_after, "total_seconds") else float(err.retry_after)
            await asyncio.sleep(delay + 1)
            try:
                await context.bot.send_message(chat_id=cid, text=msg_text)
                sent += 1
            except TelegramError:
                failed += 1
        except (Forbidden, TelegramError):
            failed += 1
        await asyncio.sleep(0.05)
    qdb.log_activity(update.effective_user.id, 0, "broadcast", f"Text broadcast Sent={sent} Failed={failed}")
    await status.edit_text(f"✅ Broadcast complete: Sent <b>{sent}</b>, Failed <b>{failed}</b>.", parse_mode=ParseMode.HTML)


# ===========================================================================
# 3. WELCOME SYSTEM & BOT MEMBERSHIP DISCOVERY
# ===========================================================================
async def my_chat_member_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    change = update.my_chat_member
    if not change:
        return
    chat = change.chat
    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return
    new_status = change.new_chat_member.status
    if new_status in (ChatMemberStatus.LEFT, ChatMemberStatus.BANNED):
        qdb.update_group_field(chat.id, "access_status", "inaccessible", 0)
        schedule_group_quiz(context.application, chat.id, 0)
        qdb.log_activity(0, chat.id, "bot_removed", f"Status changed to {new_status}")
        return

    if new_status in (ChatMemberStatus.MEMBER, ChatMemberStatus.ADMINISTRATOR):
        try:
            mc = await context.bot.get_chat_member_count(chat.id)
        except TelegramError:
            mc = None
        qdb.register_group(chat.id, chat.title or "Telegram Group", str(chat.type), mc)
        track_legacy_group(chat)
        qdb.log_activity(0, chat.id, "group_registered", f"Registered {chat.title}")
        try:
            await context.bot.send_message(
                chat_id=chat.id,
                text=(
                    f"◆ <b>QUIZORA ACTIVATED</b>\n{qui.GOLD_LINE}\n"
                    "Group administrators: please select this group's quiz language.\n"
                    "<i>Only Telegram group administrators can change this setting.</i>"
                ),
                parse_mode=ParseMode.HTML,
                reply_markup=qui.language_select_markup(f"gadm:lang:{chat.id}", qdb.get_group_language(chat.id), back_cb=f"gadm:home:{chat.id}"),
            )
        except TelegramError as exc:
            logger.info("Activation message skipped in %s: %s", chat.id, exc)


async def new_member_welcome(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.message
    chat = update.effective_chat
    if not msg or not msg.new_chat_members or chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return
    g = qdb.register_group(chat.id, chat.title or "Telegram Group", str(chat.type))
    if not int(g.get("welcome_enabled", 1)):
        return
    now = time.time()
    for member in msg.new_chat_members:
        if member.is_bot:
            continue
        key = (chat.id, member.id)
        if now - WELCOME_DEDUP.get(key, 0.0) < 60:
            continue
        WELCOME_DEDUP[key] = now
        qdb.mark_group_member_seen(chat.id, member.id, member.username, member.first_name)
        btn = InlineKeyboardMarkup([[InlineKeyboardButton("🚀 Start QUIZORA", url=f"https://t.me/{context.bot.username}?start=welcome")]]) if context.bot.username else None
        await msg.reply_text(
            f"◆ <b>Welcome to {html.escape(chat.title or 'the group')}, {html.escape(member.first_name or 'Player')}!</b>\n"
            f"{qui.GOLD_LINE}\n"
            "This group plays <b>QUIZORA</b> — quizzes, battles, daily challenges &amp; weekly tournaments.\n\n"
            "Try: <code>/games</code> • <code>/profile</code> • <code>/top</code> • <code>/daily</code>",
            parse_mode=ParseMode.HTML,
            reply_markup=btn,
        )


# ===========================================================================
# 4. UNIFIED NAVIGATION & CALLBACK ROUTER
# ===========================================================================
async def _get_user_admin_active_groups(bot, user_id: int) -> list[dict]:
    """Return ONLY active registered groups where bot is present AND user_id is ADMIN/OWNER."""
    admin_groups: list[dict] = []
    for g in qdb.list_groups():
        if g.get("access_status") != "active":
            continue
        cid = int(g["chat_id"])
        if cid >= 0:
            continue
        try:
            member = await bot.get_chat_member(cid, user_id)
            if member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
                admin_groups.append(g)
        except (Forbidden, BadRequest, TelegramError):
            # Bot removed, no access, or chat unreachable — never expose in admin list
            continue
    return admin_groups


async def _is_live_group_admin_or_owner(bot, chat_id: int, user_id: int) -> bool:
    if is_owner(user_id):
        return True
    try:
        member = await bot.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER)
    except (Forbidden, BadRequest, TelegramError):
        return False


async def handle_nav_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    data = query.data or ""
    user = query.from_user
    chat = query.message.chat if query.message else None
    is_grp = bool(chat and chat.type in (ChatType.GROUP, ChatType.SUPERGROUP))

    if data.startswith("privlang:"):
        code = data.split(":", 1)[1]
        if qdb.set_private_lang(user.id, code):
            await query.answer(f"Private preference saved: {SUPPORTED_LANGUAGES[code]['name']} (groups unaffected)", show_alert=True)
            admin_groups = await _get_user_admin_active_groups(context.bot, user.id)
            await query.message.edit_text(
                qui.language_info_text(user.id, None, is_group=False),
                parse_mode=ParseMode.HTML,
                reply_markup=qui.dm_admin_groups_markup(admin_groups, context.bot.username, is_owner(user.id)),
            )
        return

    if data.startswith("dmgrp:"):
        parts = data.split(":")
        act = parts[1] if len(parts) > 1 else ""
        try:
            cid = int(parts[2]) if len(parts) > 2 else 0
        except ValueError:
            await query.answer("Invalid group ID.", show_alert=True)
            return
        if cid >= 0:
            await query.answer("Invalid group.", show_alert=True)
            return

        # Strict live admin re-verification on EVERY tap (never trust cached buttons!)
        if not await _is_live_group_admin_or_owner(context.bot, cid, user.id):
            await query.answer("⛔ Only active administrators of this group can change its quiz language.", show_alert=True)
            return

        g = qdb.get_group(cid)
        if g.get("access_status") != "active":
            await query.answer("⚠️ QUIZORA is no longer active in this group.", show_alert=True)
            return

        if act == "langmenu":
            await query.answer()
            active_lang = qdb.get_group_language(cid)
            title = html.escape(g.get("title") or f"Group {cid}")
            counts = qdb.count_questions_by_lang()
            await query.message.edit_text(
                f"◆ <b>GROUP QUIZ LANGUAGE</b>\n"
                f"<i>{title}</i>\n"
                f"{qui.GOLD_LINE}\n\n"
                f"Current Language: <b>{qui.lang_label(active_lang)}</b> ({counts.get(active_lang, 0)} Qs)\n\n"
                "Choose a language below. All future quiz polls, questions &amp; options in this group will strictly use <b>only</b> your selected language.",
                parse_mode=ParseMode.HTML,
                reply_markup=qui.language_select_markup(f"dmgrp:lang:{cid}", active_lang, back_cb="nav:language"),
            )
            return

        if act == "lang" and len(parts) > 3:
            code = parts[3]
            if code not in SUPPORTED_LANGUAGES:
                await query.answer("Unsupported language.", show_alert=True)
                return
            if not qdb.set_group_language(cid, code, user.id):
                await query.answer("Failed to save group language.", show_alert=True)
                return
            info = SUPPORTED_LANGUAGES[code]
            counts = qdb.count_questions_by_lang()
            q_count = counts.get(code, 0)
            title = html.escape(g.get("title") or f"Group {cid}")
            await query.answer(f"✅ Group language set to {info['name']} ({info['native']})!", show_alert=True)
            await query.message.edit_text(
                f"◆ <b>GROUP LANGUAGE UPDATED</b>\n"
                f"<i>{title}</i>\n"
                f"{qui.GOLD_LINE}\n\n"
                f"✅ Active Language: <b>{qui.lang_label(code)}</b>\n"
                f"📚 Available Pure Questions: <b>{q_count}</b>\n\n"
                f"All future quiz questions and options posted in <b>{title}</b> will strictly be in <b>{info['name']} ({info['native']})</b> only.",
                parse_mode=ParseMode.HTML,
                reply_markup=qui.language_select_markup(f"dmgrp:lang:{cid}", code, back_cb="nav:language"),
            )
            return

        await query.answer()
        return

    if data.startswith("glive:"):
        parts = data.split(":")
        act, cid = parts[1], int(parts[2])
        if act == "lb":
            # Never post leaderboard inside the group — send strictly to user's private DM!
            g = qdb.get_group(cid)
            try:
                await context.bot.send_message(
                    chat_id=user.id,
                    text=qui.group_leaderboard_text(cid, g.get("title") or "Group", user.id),
                    parse_mode=ParseMode.HTML,
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("🔄 Refresh", callback_data=f"glive:lb_dm:{cid}")],
                        [InlineKeyboardButton("🏠 Home", callback_data="nav:home")],
                    ]),
                )
                await query.answer("📩 Leaderboard opened in your bot DM!", show_alert=False)
            except TelegramError:
                await query.answer("Tap Start in my private DM first to view the Leaderboard!", show_alert=True)
            return
        if act == "lb_dm":
            await query.answer("Updated!")
            g = qdb.get_group(cid)
            await query.message.edit_text(
                qui.group_leaderboard_text(cid, g.get("title") or "Group", user.id),
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔄 Refresh", callback_data=f"glive:lb_dm:{cid}")],
                    [InlineKeyboardButton("🏆 Global Leaderboard", callback_data="nav:leaderboard"), InlineKeyboardButton("🏠 Home", callback_data="nav:home")],
                ]),
            )
            return
        if act == "start":
            if not await qadm.is_group_admin(context.bot, cid, user.id, OWNER_ID):
                await query.answer("⛔ Only group admins can start auto-quizzes.", show_alert=True)
                return
            await query.answer("Starting auto-quiz...")
            qdb.update_group_field(cid, "auto_quiz_enabled", 1, user.id)
            interval_s = int(qdb.get_group(cid).get("quiz_interval_seconds") or 900)
            schedule_group_quiz(context.application, cid, interval_s)
            await publish_group_quiz_poll(context, cid, force=True)
            return

    if data == "nav:home":
        await query.answer()
        await query.message.edit_text(qui.main_menu_text(user), parse_mode=ParseMode.HTML, reply_markup=qui.main_menu_markup(context.bot.username, is_owner(user.id)))
    elif data == "nav:settings":
        await query.answer()
        await query.message.edit_text(qui.settings_menu_text(), parse_mode=ParseMode.HTML, reply_markup=qui.settings_menu_markup(is_owner(user.id)))
    elif data == "nav:addme":
        await query.answer()
        await query.message.edit_text("➕ Open my profile in Telegram and tap <b>Add to Group or Channel</b> to add QUIZORA to your group.", parse_mode=ParseMode.HTML, reply_markup=qui.home_back_markup())
    elif data == "nav:leaderboard":
        await query.answer()
        await query.message.edit_text(qui.global_leaderboard_text(user.id), parse_mode=ParseMode.HTML, reply_markup=qui.home_back_markup("nav:settings"))
    elif data == "nav:profile":
        await query.answer()
        await query.message.edit_text(qui.profile_text(user, chat.id if is_grp else None, is_grp), parse_mode=ParseMode.HTML, reply_markup=qui.profile_markup(is_owner(user.id)))
    elif data == "nav:daily":
        res = qdb.claim_daily_reward(user.id, user.username, user.first_name)
        if res["claimed"]:
            await query.answer(f"🎁 +{res['points']} pts & +{res['xp']} XP claimed!", show_alert=True)
            extra = f"\n🔥 Streak Bonus: <b>+{res['streak_bonus']}</b>" if res.get("streak_bonus") else ""
            mile = f"\n👑 Milestone Bonus: <b>+{res['milestone_bonus']}</b>" if res.get("milestone_bonus") else ""
            txt = (
                f"◆ <b>DAILY REWARD CLAIMED</b>\n{qui.GOLD_LINE}\n"
                f"• Points: <b>+{res['points']}</b>  |  XP: <b>+{res['xp']}</b>{extra}{mile}\n"
                f"• Daily Streak: <b>{res['daily_streak']} days</b>  (Best: {res['best_daily_streak']})\n"
                f"• Next Claim: <b>{qui.fmt_duration(res['seconds_until_next'])}</b>"
            )
        else:
            await query.answer(f"Already claimed today! Next in {qui.fmt_duration(res['seconds_until_next'])}.", show_alert=True)
            txt = f"◆ <b>DAILY REWARD</b>\n{qui.GOLD_LINE}\nAlready claimed today (IST).\nNext claim in <b>{qui.fmt_duration(res['seconds_until_next'])}</b>."
        await query.message.edit_text(txt, parse_mode=ParseMode.HTML, reply_markup=qui.home_back_markup("nav:settings"))
    elif data == "nav:streak":
        await query.answer()
        p = qdb.get_full_profile(user.id)
        await query.message.edit_text(
            f"◆ <b>DAILY &amp; QUIZ STREAKS</b>\n{qui.GOLD_LINE}\n"
            f"• Daily Streak: <b>{p['daily_streak']}</b> (Best: {p['best_daily_streak']})\n"
            f"• Quiz Streak: <b>{p['current_streak']}</b> (Best: {p['best_streak']})",
            parse_mode=ParseMode.HTML,
            reply_markup=qui.home_back_markup("nav:profile"),
        )
    elif data == "nav:games":
        await query.answer()
        await query.message.edit_text(qgames.games_menu_text(chat.id), parse_mode=ParseMode.HTML, reply_markup=qgames.games_menu_markup(not is_grp))
    elif data == "nav:challenges":
        await query.answer()
        await query.message.edit_text(qui.challenges_text(user.id), parse_mode=ParseMode.HTML, reply_markup=qui.home_back_markup("nav:settings"))
    elif data == "nav:achievements":
        await query.answer()
        await query.message.edit_text(qui.achievements_text(user.id), parse_mode=ParseMode.HTML, reply_markup=qui.home_back_markup("nav:settings"))
    elif data == "nav:tournament":
        await query.answer()
        await query.message.edit_text(qui.tournament_text(chat.id if is_grp else None, user.id), parse_mode=ParseMode.HTML, reply_markup=qui.home_back_markup("nav:settings"))
    elif data == "nav:stats":
        if not is_owner(user.id):
            await query.answer("⛔ Owner only feature.", show_alert=True)
            return
        await query.answer()
        await query.message.edit_text(qui.stats_text(user), parse_mode=ParseMode.HTML, reply_markup=qui.home_back_markup("nav:settings"))
    elif data == "nav:language":
        await query.answer()
        if is_grp and chat is not None:
            markup = InlineKeyboardMarkup([
                [InlineKeyboardButton("⚙️ Admin Language Settings", callback_data=f"gadm:langmenu:{chat.id}")],
            ])
            await query.message.edit_text(
                qui.language_info_text(user.id, chat.id, is_group=True),
                parse_mode=ParseMode.HTML,
                reply_markup=markup,
            )
        else:
            admin_groups = await _get_user_admin_active_groups(context.bot, user.id)
            txt = qui.language_info_text(user.id, None, is_group=False)
            if not admin_groups:
                txt += (
                    "\n\n⚠️ <i>No active groups found where you are an Administrator and QUIZORA is added.</i>\n"
                    "Add QUIZORA to your group as Admin, then tap <b>Language</b> again."
                )
            await query.message.edit_text(
                txt,
                parse_mode=ParseMode.HTML,
                reply_markup=qui.dm_admin_groups_markup(admin_groups, context.bot.username, is_owner(user.id)),
            )
    elif data == "nav:about":
        await query.answer()
        await query.message.edit_text(qui.about_text(), parse_mode=ParseMode.HTML, reply_markup=qui.home_back_markup())
    elif data == "nav:rules":
        await query.answer()
        await query.message.edit_text(qui.rules_text(), parse_mode=ParseMode.HTML, reply_markup=qui.home_back_markup("nav:settings"))
    elif data == "nav:help":
        await query.answer()
        await query.message.edit_text(qui.help_text(is_owner(user.id)), parse_mode=ParseMode.HTML, reply_markup=qui.home_back_markup("nav:settings"))
    else:
        await query.answer()


async def owner_input_router(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await qadm.handle_owner_input(update, context, OWNER_ID)


async def restore_all_schedules(application: Application) -> None:
    """Restore independent per-group quiz schedules, clear stale game sessions & schedule hourly tournament finalizer."""
    now = qdb.now_ts()
    qgames.close_stale_db_sessions()
    for g in qdb.get_active_quiz_groups():
        cid = int(g["chat_id"])
        interval_s = int(g.get("quiz_interval_seconds") or 900)
        next_ts = int(g.get("next_quiz_ts") or 0)
        remaining = max(20, next_ts - now) if next_ts > 0 else interval_s
        schedule_group_quiz(application, cid, interval_s, first_delay=min(interval_s, remaining))
    # Also ensure legacy active groups from database.py are registered without losing history
    if database:
        try:
            for lg in database.get_active_groups():
                cid = int(lg["chat_id"])
                if not application.job_queue.get_jobs_by_name(job_name(cid)):
                    qdb.register_group(cid, lg.get("title") or "Telegram Group")
                    schedule_group_quiz(application, cid, int(qdb.get_group(cid).get("quiz_interval_seconds") or 900))
        except Exception:
            logger.debug("Legacy active group restore skipped", exc_info=True)
    # Schedule weekly tournament checker hourly (no duplicate jobs)
    for j in application.job_queue.get_jobs_by_name("tournament_checker"):
        j.schedule_removal()
    application.job_queue.run_repeating(tournament_tick_job, interval=3600, first=120, name="tournament_checker")


async def post_init(application: Application) -> None:
    await restore_all_schedules(application)
    await application.bot.set_my_commands(
        [
            BotCommand("quiz", "Start 15m Auto Quiz (Admin)"),
            BotCommand("nextq", "Next Quiz Now (Admin)"),
            BotCommand("stopquiz", "Stop Auto Quiz (Admin)"),
            BotCommand("panel", "Group Admin Panel"),
            BotCommand("games", "Play 10 Mini-Games"),
            BotCommand("profile", "My Profile & Level"),
            BotCommand("rank", "My Global & Group Rank"),
            BotCommand("top", "Group Leaderboard"),
            BotCommand("tournament", "Weekly Tournament"),
            BotCommand("daily", "Claim Daily Reward"),
            BotCommand("achievements", "Badges & Progress"),
            BotCommand("help", "Help & Rules"),
        ],
        scope=BotCommandScopeAllGroupChats(),
    )
    private_member_cmds = [
        BotCommand("start", "Open QUIZORA Hub"),
        BotCommand("profile", "My Profile & Level"),
        BotCommand("games", "Play Mini-Games"),
        BotCommand("daily", "Claim Daily Reward"),
        BotCommand("challenges", "Daily Challenges"),
        BotCommand("achievements", "My Badges"),
        BotCommand("top", "Global Leaderboard"),
        BotCommand("help", "Help & Commands"),
    ]
    await application.bot.set_my_commands(
        private_member_cmds,
        scope=BotCommandScopeAllPrivateChats(),
    )
    if OWNER_ID:
        try:
            await application.bot.set_my_commands(
                private_member_cmds + [
                    BotCommand("owner", "Owner Dashboard"),
                    BotCommand("stats", "Bot Statistics"),
                    BotCommand("mystats", "My Statistics"),
                    BotCommand("broadcast", "Broadcast Message"),
                ],
                scope=BotCommandScopeChat(chat_id=OWNER_ID),
            )
        except TelegramError as exc:
            logger.info("Owner scoped commands skipped (start bot DM first): %s", exc)


async def error_handler(update, context) -> None:
    logger.error("QUIZORA error:", exc_info=context.error)


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN missing in .env!")
    if not OWNER_ID:
        raise RuntimeError("OWNER_ID missing in .env!")

    # Preserve legacy DB and run safe backup + versioned migrations
    if database:
        try:
            database.init_db()
        except Exception:
            logger.exception("Legacy database.init_db warning")
    mig = qdb.init_and_migrate()
    logger.info("QUIZORA DB ready | Backups: %s | Migrations: %s", mig["backups"], mig["migrations_applied"])

    try:
        asyncio.get_event_loop()
    except RuntimeError:
        asyncio.set_event_loop(asyncio.new_event_loop())

    application = Application.builder().token(BOT_TOKEN).post_init(post_init).build()

    # Membership & Welcome
    application.add_handler(ChatMemberHandler(my_chat_member_handler, ChatMemberHandler.MY_CHAT_MEMBER))
    application.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, new_member_welcome))

    # Native Quiz Poll Answer Tracking
    application.add_handler(PollAnswerHandler(handle_poll_answer))

    # Commands
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("menu", start_command))
    application.add_handler(CommandHandler("profile", profile_command))
    application.add_handler(CommandHandler("score", profile_command))
    application.add_handler(CommandHandler("mystats", mystats_command))
    application.add_handler(CommandHandler("rank", rank_command))
    application.add_handler(CommandHandler("top", top_command))
    application.add_handler(CommandHandler("leaderboard", top_command))
    application.add_handler(CommandHandler("daily", daily_command))
    application.add_handler(CommandHandler("streak", streak_command))
    application.add_handler(CommandHandler("challenges", challenges_command))
    application.add_handler(CommandHandler("achievements", achievements_command))
    application.add_handler(CommandHandler("tournament", tournament_command))
    application.add_handler(CommandHandler("games", games_command))
    application.add_handler(CommandHandler("rules", rules_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("panel", panel_command))
    application.add_handler(CommandHandler("quiz", quiz_command))
    application.add_handler(CommandHandler("nextq", nextq_command))
    application.add_handler(CommandHandler("stopquiz", stopquiz_command))
    application.add_handler(CommandHandler("owner", owner_command))
    application.add_handler(CommandHandler("stats", stats_command))
    application.add_handler(CommandHandler("broadcast", broadcast_command))

    # Callback Routers
    application.add_handler(CallbackQueryHandler(lambda u, c: qadm.handle_owner_callback(u, c, OWNER_ID, schedule_group_quiz), pattern=r"^own:"))
    application.add_handler(CallbackQueryHandler(lambda u, c: qadm.handle_group_admin_callback(u, c, OWNER_ID, schedule_group_quiz), pattern=r"^gadm:"))
    application.add_handler(CallbackQueryHandler(qgames.handle_game_callback, pattern=r"^gm:"))
    application.add_handler(CallbackQueryHandler(handle_nav_callback, pattern=r"^(nav:|privlang:|glive:|dmgrp:)"))

    # Owner interactive text/file inputs in DM
    application.add_handler(MessageHandler(filters.ChatType.PRIVATE & ~filters.COMMAND & (filters.TEXT | filters.PHOTO | filters.VIDEO | filters.Document.ALL), owner_input_router))

    # Keep existing features.py wired cleanly
    if features:
        try:
            features.setup(application)
        except Exception:
            logger.exception("features.setup warning")

    application.add_error_handler(error_handler)
    print("QUIZORA MULTILINGUAL PLATFORM STARTING...")
    application.run_polling(drop_pending_updates=True, allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
