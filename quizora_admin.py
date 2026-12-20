# -*- coding: utf-8 -*-
"""
quizora_admin.py — Owner-Only 12-Section Dashboard & Group Administrator Panel

STRICT SECURITY:
- Every `own:*` action & callback verifies `user.id == OWNER_ID`.
- Every `gadm:*` action & callback verifies live Telegram administrator/creator
  status via `bot.get_chat_member(target_chat_id, user.id)` (or OWNER_ID).
- Ordinary group members can NEVER change a group's quiz language.
- One group's admin can NEVER modify another group's settings or language.
"""

from __future__ import annotations

import asyncio
import html
from typing import Any, Callable, Dict, List, Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatMemberStatus, ChatType, ParseMode
from telegram.error import Forbidden, RetryAfter, TelegramError
from telegram.ext import ContextTypes

import quizora_db as qdb
import quizora_ui as qui
from questions import LANGUAGE_ORDER, SUPPORTED_LANGUAGES

# Pending owner interactive text/file states (strictly keyed by OWNER_ID)
OWNER_PENDING: Dict[int, Dict[str, Any]] = {}


async def is_group_admin(bot, chat_id: int, user_id: int, owner_id: int) -> bool:
    if owner_id and user_id == owner_id:
        return True
    try:
        member = await bot.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.CREATOR)
    except Exception:
        return False


# ===========================================================================
# 1. GROUP ADMINISTRATOR PANEL (Limited to own group!)
# ===========================================================================
def group_admin_panel_text(chat_id: int) -> str:
    g = qdb.get_group(chat_id)
    mins = round(int(g.get("quiz_interval_seconds", 900)) / 60)
    return (
        f"◆ <b>GROUP ADMINISTRATOR PANEL</b>\n"
        f"<i>{html.escape(g.get('title') or 'Group')}</i>  (<code>{chat_id}</code>)\n"
        f"{qui.GOLD_LINE}\n"
        f"• Quiz Language: <b>{qui.lang_label(g.get('language', 'en'))}</b>\n"
        f"• Auto Quiz: <b>{'ON' if g.get('auto_quiz_enabled') else 'OFF'}</b> ({mins} min)\n"
        f"• Mini Games: <b>{'ON' if g.get('games_enabled') else 'OFF'}</b>\n"
        f"• Daily Challenges: <b>{'ON' if g.get('daily_challenges_enabled') else 'OFF'}</b>\n"
        f"• Welcome Messages: <b>{'ON' if g.get('welcome_enabled') else 'OFF'}</b>\n"
        f"• Total Quizzes / Answers: <b>{g.get('total_quizzes', 0)}</b> / <b>{g.get('total_answers', 0)}</b>\n"
        f"{qui.GOLD_LINE}\n"
        "<i>Only Telegram group admins and the bot owner may modify these settings.</i>"
    )


def group_admin_panel_markup(chat_id: int) -> InlineKeyboardMarkup:
    g = qdb.get_group(chat_id)
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🌐 Group Language", callback_data=f"gadm:langmenu:{chat_id}")],
        [
            InlineKeyboardButton(f"Auto Quiz: {'ON' if g.get('auto_quiz_enabled') else 'OFF'}", callback_data=f"gadm:tog:{chat_id}:auto_quiz_enabled"),
            InlineKeyboardButton(f"Games: {'ON' if g.get('games_enabled') else 'OFF'}", callback_data=f"gadm:tog:{chat_id}:games_enabled"),
        ],
        [
            InlineKeyboardButton(f"Challenges: {'ON' if g.get('daily_challenges_enabled') else 'OFF'}", callback_data=f"gadm:tog:{chat_id}:daily_challenges_enabled"),
            InlineKeyboardButton(f"Welcome: {'ON' if g.get('welcome_enabled') else 'OFF'}", callback_data=f"gadm:tog:{chat_id}:welcome_enabled"),
        ],
        [
            InlineKeyboardButton("⏱ 5m", callback_data=f"gadm:int:{chat_id}:300"),
            InlineKeyboardButton("⏱ 15m", callback_data=f"gadm:int:{chat_id}:900"),
            InlineKeyboardButton("⏱ 30m", callback_data=f"gadm:int:{chat_id}:1800"),
            InlineKeyboardButton("⏱ 60m", callback_data=f"gadm:int:{chat_id}:3600"),
        ],
        [
            InlineKeyboardButton("🏆 Leaderboard", callback_data=f"gadm:lb:{chat_id}"),
            InlineKeyboardButton("📖 Group Rules", callback_data=f"gadm:rules:{chat_id}"),
        ],
    ])


async def handle_group_admin_callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    owner_id: int,
    reschedule_fn: Callable[[Any, int, int], None],
) -> None:
    query = update.callback_query
    parts = (query.data or "").split(":")
    act = parts[1] if len(parts) > 1 else ""
    target_chat_id = int(parts[2]) if len(parts) > 2 else 0
    user = query.from_user

    # Cross-group protection: must be clicked inside the target group (unless global owner)
    if query.message and query.message.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        if query.message.chat.id != target_chat_id and user.id != owner_id:
            await query.answer("⛔ You cannot control another group's settings.", show_alert=True)
            return

    if not await is_group_admin(context.bot, target_chat_id, user.id, owner_id):
        await query.answer("⛔ Only group administrators can change this group's quiz settings or language.", show_alert=True)
        return

    if act == "home":
        await query.answer()
        await query.message.edit_text(group_admin_panel_text(target_chat_id), parse_mode=ParseMode.HTML, reply_markup=group_admin_panel_markup(target_chat_id))
        return

    if act == "langmenu":
        await query.answer()
        active_lang = qdb.get_group_language(target_chat_id)
        await query.message.edit_text(
            qui.language_info_text(user.id, target_chat_id, is_group=True),
            parse_mode=ParseMode.HTML,
            reply_markup=qui.language_select_markup(f"gadm:lang:{target_chat_id}", active_lang, back_cb=f"gadm:home:{target_chat_id}"),
        )
        return

    if act == "lang":
        code = parts[3] if len(parts) > 3 else ""
        if not qdb.set_group_language(target_chat_id, code, user.id):
            await query.answer("Invalid language.", show_alert=True)
            return
        cnt = qdb.count_questions_by_lang().get(code, 0)
        note = f" ({cnt} questions ready)" if cnt > 0 else " (⚠️ 0 questions — notify owner!)"
        await query.answer(f"✅ Group language set to {SUPPORTED_LANGUAGES[code]['name']}{note}", show_alert=True)
        await query.message.edit_text(
            group_admin_panel_text(target_chat_id),
            parse_mode=ParseMode.HTML,
            reply_markup=group_admin_panel_markup(target_chat_id),
        )
        return

    if act == "tog":
        field = parts[3]
        if field not in ("auto_quiz_enabled", "games_enabled", "daily_challenges_enabled", "welcome_enabled"):
            await query.answer("Invalid setting.", show_alert=True)
            return
        g = qdb.get_group(target_chat_id)
        new_val = 0 if int(g.get(field, 1)) else 1
        qdb.update_group_field(target_chat_id, field, new_val, user.id)
        if field == "auto_quiz_enabled":
            reschedule_fn(context.application, target_chat_id, int(g.get("quiz_interval_seconds", 900)) if new_val else 0)
        await query.answer(f"✅ Updated {field} → {'ON' if new_val else 'OFF'}")
        await query.message.edit_text(group_admin_panel_text(target_chat_id), parse_mode=ParseMode.HTML, reply_markup=group_admin_panel_markup(target_chat_id))
        return

    if act == "int":
        req_s = int(parts[3])
        min_s = int(qdb.get_setting("min_interval_seconds", 300))
        max_s = int(qdb.get_setting("max_interval_seconds", 7200))
        clamped = max(min_s, min(max_s, req_s))
        qdb.update_group_field(target_chat_id, "quiz_interval_seconds", clamped, user.id)
        g = qdb.get_group(target_chat_id)
        if int(g.get("auto_quiz_enabled", 1)):
            reschedule_fn(context.application, target_chat_id, clamped)
        await query.answer(f"⏱ Quiz interval set to {clamped // 60} min!")
        await query.message.edit_text(group_admin_panel_text(target_chat_id), parse_mode=ParseMode.HTML, reply_markup=group_admin_panel_markup(target_chat_id))
        return

    if act == "lb":
        await query.answer()
        g = qdb.get_group(target_chat_id)
        await query.message.edit_text(
            qui.group_leaderboard_text(target_chat_id, g.get("title") or "Group", user.id),
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back to Panel", callback_data=f"gadm:home:{target_chat_id}")]]),
        )
        return

    if act == "rules":
        await query.answer()
        await query.message.edit_text(
            qui.rules_text(),
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back to Panel", callback_data=f"gadm:home:{target_chat_id}")]]),
        )
        return


# ===========================================================================
# 2. OWNER-ONLY 12-SECTION DASHBOARD
# ===========================================================================
def owner_home_text() -> str:
    a = qdb.get_owner_analytics()
    return (
        f"◆ <b>QUIZORA OWNER DASHBOARD</b>\n"
        f"{qui.GOLD_LINE}\n"
        f"• Users: <b>{a['total_users']}</b>  (DM: {a['dm_users']} • DAU: {a['dau']})\n"
        f"• Groups: <b>{a['total_groups']}</b>  (Active: {a['active_groups']} • Auto ON: {a['auto_on']})\n"
        f"• Quizzes / Answers: <b>{a['total_quizzes']}</b> / <b>{a['total_answers']}</b> (✅ {a['total_correct']})\n"
        f"• Points / XP Awarded: <b>{a['total_points']}</b> / <b>{a['total_xp']}</b>\n"
        f"• Games Played / Won: <b>{a['games_played']}</b> / <b>{a['games_won']}</b>\n"
        f"{qui.GOLD_LINE}\n"
        "Select a management module below:"
    )


def owner_home_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📊 Overview", callback_data="own:overview"), InlineKeyboardButton("👥 Groups", callback_data="own:groups:0")],
        [InlineKeyboardButton("👤 Members", callback_data="own:members"), InlineKeyboardButton("📢 Broadcast", callback_data="own:broadcast")],
        [InlineKeyboardButton("🎮 Quiz Mgmt", callback_data="own:quizzes"), InlineKeyboardButton("🕹️ Game Mgmt", callback_data="own:games")],
        [InlineKeyboardButton("🏆 Tournaments", callback_data="own:tournaments"), InlineKeyboardButton("🌐 Languages", callback_data="own:langs")],
        [InlineKeyboardButton("📈 Analytics", callback_data="own:analytics"), InlineKeyboardButton("⚙️ Bot Settings", callback_data="own:settings")],
        [InlineKeyboardButton("🗂️ DB & Backup", callback_data="own:backup"), InlineKeyboardButton("📋 Activity Logs", callback_data="own:logs")],
        [InlineKeyboardButton("🏠 Home", callback_data="nav:home")],
    ])


def _owner_back(cb: str = "own:home") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data=cb)]])


async def handle_owner_callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    owner_id: int,
    reschedule_fn: Callable[[Any, int, int], None],
) -> None:
    query = update.callback_query
    user = query.from_user
    if not owner_id or user.id != owner_id:
        await query.answer("⛔ Owner only access.", show_alert=True)
        return

    parts = (query.data or "").split(":")
    act = parts[1] if len(parts) > 1 else "home"

    if act in ("home", "overview"):
        await query.answer()
        await query.message.edit_text(owner_home_text(), parse_mode=ParseMode.HTML, reply_markup=owner_home_markup())
        return

    if act == "groups":
        page = int(parts[2]) if len(parts) > 2 else 0
        groups = qdb.list_groups()
        per = 6
        slice_g = groups[page * per : (page + 1) * per]
        active_n = sum(1 for g in groups if g["access_status"] == "active")
        auto_on = sum(1 for g in groups if g["access_status"] == "active" and g["auto_quiz_enabled"])
        lines = [
            "◆ <b>OWNER • GROUP MANAGEMENT</b>",
            qui.GOLD_LINE,
            f"Total Registered: <b>{len(groups)}</b>  |  Active: <b>{active_n}</b>  |  Auto Quiz ON: <b>{auto_on}</b>",
            "<i>Only groups where QUIZORA has been added/encountered appear below.</i>",
            "",
        ]
        rows: List[List[InlineKeyboardButton]] = []
        for g in slice_g:
            title = html.escape((g.get("title") or "Group")[:28])
            st = "🟢" if g["access_status"] == "active" else "🔴"
            lines.append(f"{st} <b>{title}</b> (<code>{g['chat_id']}</code>) — {g['language'].upper()} • {'ON' if g['auto_quiz_enabled'] else 'OFF'}")
            rows.append([InlineKeyboardButton(f"{st} {g.get('title', 'Group')[:24]} [{g['language'].upper()}]", callback_data=f"own:gview:{g['chat_id']}")])
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"own:groups:{page-1}"))
        if (page + 1) * per < len(groups):
            nav.append(InlineKeyboardButton("Next ➡️", callback_data=f"own:groups:{page+1}"))
        if nav:
            rows.append(nav)
        rows.append([InlineKeyboardButton("⬅️ Dashboard", callback_data="own:home")])
        await query.answer()
        await query.message.edit_text("\n".join(lines), parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(rows))
        return

    if act == "gview":
        cid = int(parts[2])
        g = qdb.get_group(cid)
        mems = qdb.get_group_members(cid, 5)
        txt = (
            f"◆ <b>GROUP DETAILS</b>\n{qui.GOLD_LINE}\n"
            f"• Name: <b>{html.escape(g.get('title') or 'Group')}</b>\n"
            f"• ID: <code>{cid}</code>  ({g.get('chat_type')})\n"
            f"• Members (TG): <b>{g.get('member_count') or 'Unknown'}</b>  |  Tracked: <b>{len(mems)}</b>+\n"
            f"• Access Status: <b>{g.get('access_status')}</b>\n"
            f"• Quiz Language: <b>{qui.lang_label(g.get('language', 'en'))}</b>\n"
            f"• Auto Quiz: <b>{'ON' if g.get('auto_quiz_enabled') else 'OFF'}</b> ({int(g.get('quiz_interval_seconds', 900)) // 60}m)\n"
            f"• Games: <b>{'ON' if g.get('games_enabled') else 'OFF'}</b>  |  Welcome: <b>{'ON' if g.get('welcome_enabled') else 'OFF'}</b>\n"
            f"• Quizzes / Answers: <b>{g.get('total_quizzes', 0)}</b> / <b>{g.get('total_answers', 0)}</b>\n"
            f"• Last Quiz: {qui.fmt_ts(int(g.get('last_quiz_ts') or 0))}\n"
            f"• Last Activity: {qui.fmt_ts(int(g.get('last_activity_ts') or 0))}\n"
            f"• Registered: {qui.fmt_date(int(g.get('registered_ts') or 0))}\n"
            f"{qui.GOLD_LINE}"
        )
        rows = [
            [InlineKeyboardButton("🌐 Change Language", callback_data=f"own:glangmenu:{cid}"), InlineKeyboardButton("🔄 Refresh Status", callback_data=f"own:gref:{cid}")],
            [
                InlineKeyboardButton(f"Quiz: {'ON' if g['auto_quiz_enabled'] else 'OFF'}", callback_data=f"own:gtog:{cid}:auto_quiz_enabled"),
                InlineKeyboardButton(f"Games: {'ON' if g['games_enabled'] else 'OFF'}", callback_data=f"own:gtog:{cid}:games_enabled"),
                InlineKeyboardButton(f"Welcome: {'ON' if g['welcome_enabled'] else 'OFF'}", callback_data=f"own:gtog:{cid}:welcome_enabled"),
            ],
            [InlineKeyboardButton("👥 View Members", callback_data=f"own:gmem:{cid}"), InlineKeyboardButton("🏆 Group Leaderboard", callback_data=f"own:glb:{cid}")],
            [InlineKeyboardButton("⬅️ Groups", callback_data="own:groups:0")],
        ]
        await query.answer()
        await query.message.edit_text(txt, parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(rows))
        return

    if act == "gref":
        cid = int(parts[2])
        try:
            chat_obj = await context.bot.get_chat(cid)
            cnt = await context.bot.get_chat_member_count(cid)
            qdb.register_group(cid, chat_obj.title or "Group", str(chat_obj.type), cnt)
            await query.answer("✅ Group status refreshed!")
        except Exception:
            qdb.update_group_field(cid, "access_status", "inaccessible", user.id)
            await query.answer("⚠️ Group inaccessible / bot removed.", show_alert=True)
        # Re-open detail view
        query.data = f"own:gview:{cid}"
        await handle_owner_callback(update, context, owner_id, reschedule_fn)
        return

    if act == "gtog":
        cid, field = int(parts[2]), parts[3]
        if field not in ("auto_quiz_enabled", "games_enabled", "daily_challenges_enabled", "welcome_enabled"):
            await query.answer("Invalid setting.", show_alert=True)
            return
        g = qdb.get_group(cid)
        new_val = 0 if int(g.get(field, 1)) else 1
        qdb.update_group_field(cid, field, new_val, user.id)
        if field == "auto_quiz_enabled":
            reschedule_fn(context.application, cid, int(g.get("quiz_interval_seconds", 900)) if new_val else 0)
        await query.answer(f"✅ Updated {field}")
        query.data = f"own:gview:{cid}"
        await handle_owner_callback(update, context, owner_id, reschedule_fn)
        return

    if act == "glangmenu":
        cid = int(parts[2])
        await query.answer()
        await query.message.edit_text(
            f"◆ <b>CHANGE GROUP LANGUAGE</b>\n<code>{cid}</code>\n{qui.GOLD_LINE}",
            parse_mode=ParseMode.HTML,
            reply_markup=qui.language_select_markup(f"own:glang:{cid}", qdb.get_group_language(cid), back_cb=f"own:gview:{cid}"),
        )
        return

    if act == "glang":
        cid, code = int(parts[2]), parts[3]
        qdb.set_group_language(cid, code, user.id)
        await query.answer(f"✅ Group language changed to {SUPPORTED_LANGUAGES[code]['name']}!", show_alert=True)
        query.data = f"own:gview:{cid}"
        await handle_owner_callback(update, context, owner_id, reschedule_fn)
        return

    if act == "gmem":
        cid = int(parts[2])
        mems = qdb.get_group_members(cid, 15)
        lines = [f"◆ <b>GROUP MEMBERS</b> (<code>{cid}</code>)", qui.GOLD_LINE, ""]
        if not mems:
            lines.append("No tracked members yet.")
        else:
            for m in mems:
                nm = html.escape(m.get("first_name") or m.get("username") or "Player")
                lines.append(f"• <b>{nm}</b> (<code>{m['user_id']}</code>) — {m['group_points']} g-pts • Lv.{m.get('level') or 1}")
        await query.answer()
        await query.message.edit_text("\n".join(lines), parse_mode=ParseMode.HTML, reply_markup=_owner_back(f"own:gview:{cid}"))
        return

    if act == "glb":
        cid = int(parts[2])
        g = qdb.get_group(cid)
        await query.answer()
        await query.message.edit_text(qui.group_leaderboard_text(cid, g.get("title") or "Group"), parse_mode=ParseMode.HTML, reply_markup=_owner_back(f"own:gview:{cid}"))
        return

    if act == "mview":
        uid = int(parts[2])
        hist = qdb.get_member_history_summary(uid)
        prof = qdb.get_full_profile(uid)
        txt = (
            f"◆ <b>MEMBER INSPECTION</b>\n{qui.GOLD_LINE}\n"
            f"• Name: <b>{html.escape(prof['first_name'] or 'Player')}</b>  (<code>{prof['user_id']}</code>)\n"
            f"• Username: @{html.escape(prof['username'] or 'none')}\n"
            f"• Points: <b>{prof['total_points']}</b>  |  XP: <b>{prof['xp']}</b> (Lv.{prof['level_info']['level']})\n"
            f"• Global Rank: <b>#{prof['global_rank']}</b>  |  Accuracy: <b>{prof['accuracy']}%</b>\n"
            f"• Poll Answers: <b>{hist['poll_answers']}</b> (✅ {hist['poll_correct']})\n"
            f"• Games Played/Won: <b>{prof['games_played']}</b> / <b>{prof['games_won']}</b>\n"
            f"• Badges: <b>{len(prof['unlocked_badges'])}</b>  |  Tournament Wins: <b>{prof['tournament_wins']}</b>\n"
            f"• Tracked Groups: <b>{len(hist['group_ranks'])}</b>"
        )
        await query.answer()
        await query.message.edit_text(txt, parse_mode=ParseMode.HTML, reply_markup=_owner_back("own:members"))
        return

    if act == "members":
        a = qdb.get_owner_analytics()
        OWNER_PENDING[user.id] = {"mode": "member_search"}
        await query.answer()
        await query.message.edit_text(
            f"◆ <b>OWNER • MEMBER MANAGEMENT</b>\n{qui.GOLD_LINE}\n"
            f"• Total Registered Users: <b>{a['total_users']}</b>\n"
            f"• DM Active Users: <b>{a['dm_users']}</b>  |  DAU (24h): <b>{a['dau']}</b>\n\n"
            "Send a <b>User ID</b>, <b>@username</b>, or <b>display name</b> to inspect their profile &amp; history.",
            parse_mode=ParseMode.HTML,
            reply_markup=_owner_back("own:home"),
        )
        return

    if act == "broadcast":
        OWNER_PENDING[user.id] = {"mode": "broadcast_draft"}
        cnt = len(qdb.get_broadcast_recipients())
        await query.answer()
        await query.message.edit_text(
            f"◆ <b>OWNER • BROADCAST</b>\n{qui.GOLD_LINE}\n"
            f"Eligible recipients (DM users + active groups): <b>{cnt}</b>\n\n"
            "Send the <b>text message</b> or <b>media (photo/video/document)</b> you want to broadcast.\n"
            "You will get a confirmation button before anything is sent.",
            parse_mode=ParseMode.HTML,
            reply_markup=_owner_back("own:home"),
        )
        return

    if act == "bc_send":
        draft = OWNER_PENDING.pop(user.id, None)
        if not draft or draft.get("mode") != "broadcast_confirm":
            await query.answer("No pending broadcast draft.", show_alert=True)
            return
        recipients = qdb.get_broadcast_recipients()
        await query.answer("📢 Broadcast started...")
        status_msg = await query.message.edit_text(f"📢 Sending broadcast to {len(recipients)} recipients...")
        sent = failed = 0
        for cid in recipients:
            try:
                await context.bot.copy_message(chat_id=cid, from_chat_id=draft["from_chat_id"], message_id=draft["message_id"])
                sent += 1
            except RetryAfter as err:
                delay = err.retry_after.total_seconds() if hasattr(err.retry_after, "total_seconds") else float(err.retry_after)
                await asyncio.sleep(delay + 1)
                try:
                    await context.bot.copy_message(chat_id=cid, from_chat_id=draft["from_chat_id"], message_id=draft["message_id"])
                    sent += 1
                except TelegramError:
                    failed += 1
            except (Forbidden, TelegramError):
                failed += 1
            await asyncio.sleep(0.05)
        qdb.log_activity(user.id, 0, "broadcast", f"Sent={sent} Failed={failed}")
        await status_msg.edit_text(
            f"✅ <b>BROADCAST COMPLETE</b>\n{qui.GOLD_LINE}\n• Sent: <b>{sent}</b>\n• Failed: <b>{failed}</b>\n• Total: <b>{len(recipients)}</b>",
            parse_mode=ParseMode.HTML,
            reply_markup=_owner_back("own:home"),
        )
        return

    if act == "quizzes":
        counts = qdb.count_questions_by_lang()
        lines = [f"◆ <b>OWNER • QUIZ MANAGEMENT</b>", qui.GOLD_LINE, "<b>Active Question Pool by Language:</b>"]
        for code in LANGUAGE_ORDER:
            lines.append(f"• {qui.lang_label(code)}: <b>{counts.get(code, 0)}</b> questions")
        lines.extend([
            "",
            "• Use <b>Add JSON/CSV</b> to send a JSON or CSV question batch.",
            "• Format CSV header: <code>lang,question,opt1,opt2,opt3,opt4,correct_index,explanation,category,difficulty</code>",
        ])
        rows = [
            [InlineKeyboardButton("➕ Add / Import JSON", callback_data="own:qimport:json"), InlineKeyboardButton("📥 Import CSV", callback_data="own:qimport:csv")],
            [
                InlineKeyboardButton("Browse EN", callback_data="own:qlist:en:0"),
                InlineKeyboardButton("ML", callback_data="own:qlist:ml:0"),
                InlineKeyboardButton("HI", callback_data="own:qlist:hi:0"),
                InlineKeyboardButton("TE", callback_data="own:qlist:te:0"),
                InlineKeyboardButton("KN", callback_data="own:qlist:kn:0"),
            ],
            [InlineKeyboardButton("⬅️ Dashboard", callback_data="own:home")],
        ]
        await query.answer()
        await query.message.edit_text("\n".join(lines), parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(rows))
        return

    if act == "qlist":
        lang = parts[2] if len(parts) > 2 else "en"
        page = int(parts[3]) if len(parts) > 3 else 0
        per = 6
        items = qdb.list_questions(lang, limit=per, offset=page * per)
        lines = [f"◆ <b>QUESTIONS — {qui.lang_label(lang)}</b>  (Page {page + 1})", qui.GOLD_LINE, ""]
        rows = []
        if not items:
            lines.append("No active questions on this page.")
        else:
            for item in items:
                lines.append(f"• <code>#{item['id']}</code> {html.escape(item['question'][:75])}")
                rows.append([InlineKeyboardButton(f"🗑 Delete #{item['id']}: {item['question'][:26]}", callback_data=f"own:qdel:{item['id']}:{lang}:{page}")])
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"own:qlist:{lang}:{page-1}"))
        if len(items) == per:
            nav.append(InlineKeyboardButton("Next ➡️", callback_data=f"own:qlist:{lang}:{page+1}"))
        if nav:
            rows.append(nav)
        rows.append([InlineKeyboardButton("⬅️ Quiz Mgmt", callback_data="own:quizzes")])
        await query.answer()
        await query.message.edit_text("\n".join(lines), parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(rows))
        return

    if act == "qdel":
        qid, lang, page = int(parts[2]), parts[3], int(parts[4])
        ok = qdb.delete_question(qid, user.id)
        await query.answer(f"Deleted question #{qid}." if ok else "Question not found.", show_alert=True)
        query.data = f"own:qlist:{lang}:{page}"
        await handle_owner_callback(update, context, owner_id, reschedule_fn)
        return

    if act == "qimport":
        fmt = parts[2]
        OWNER_PENDING[user.id] = {"mode": f"import_{fmt}"}
        await query.answer()
        example = (
            '[{"lang":"ml","question":"...","options":["A","B","C","D"],"correct_index":0,"explanation":"...","category":"GK","difficulty":"Easy"}]'
            if fmt == "json"
            else "lang,question,opt1,opt2,opt3,opt4,correct_index,explanation,category,difficulty"
        )
        await query.message.edit_text(
            f"◆ <b>IMPORT QUESTIONS ({fmt.upper()})</b>\n{qui.GOLD_LINE}\n"
            f"Paste your {fmt.upper()} text or upload a <code>.{fmt}</code> file now.\n\n"
            f"<code>{html.escape(example)}</code>",
            parse_mode=ParseMode.HTML,
            reply_markup=_owner_back("own:quizzes"),
        )
        return

    if act == "games":
        enabled = bool(qdb.get_setting("global_games_enabled", True))
        cd = int(qdb.get_setting("game_cooldown_seconds", 15))
        disabled = set(qdb.get_setting("disabled_games", []))
        game_keys = ["gk", "word", "math", "guess", "movie", "sports", "riddle", "speed", "emoji", "battle"]
        txt = (
            f"◆ <b>OWNER • GAME MANAGEMENT</b>\n{qui.GOLD_LINE}\n"
            f"• Global Mini-Games: <b>{'ON' if enabled else 'OFF'}</b>\n"
            f"• Cooldown: <b>{cd}s</b>\n"
            f"• Win XP: <b>{qdb.get_setting('xp_game_win', 25)} XP</b>\n\n"
            "Tap a game below to enable/disable it globally:"
        )
        rows = [
            [InlineKeyboardButton(f"Toggle Global Games ({'ON' if enabled else 'OFF'})", callback_data="own:gtoggle_global")],
            [
                InlineKeyboardButton("CD 5s", callback_data="own:setcd:5"),
                InlineKeyboardButton("CD 15s", callback_data="own:setcd:15"),
                InlineKeyboardButton("CD 30s", callback_data="own:setcd:30"),
            ],
        ]
        pair: List[InlineKeyboardButton] = []
        for gk in game_keys:
            mark = "🔴" if gk in disabled else "🟢"
            pair.append(InlineKeyboardButton(f"{mark} {gk.upper()}", callback_data=f"own:gametog:{gk}"))
            if len(pair) == 2:
                rows.append(pair)
                pair = []
        if pair:
            rows.append(pair)
        rows.append([InlineKeyboardButton("⬅️ Dashboard", callback_data="own:home")])
        await query.answer()
        await query.message.edit_text(txt, parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(rows))
        return

    if act == "gametog":
        gkey = parts[2]
        valid_keys = {"gk", "word", "math", "guess", "movie", "sports", "riddle", "speed", "emoji", "battle"}
        if gkey not in valid_keys:
            await query.answer("Invalid game.", show_alert=True)
            return
        disabled = set(qdb.get_setting("disabled_games", []))
        if gkey in disabled:
            disabled.remove(gkey)
            state = "ON"
        else:
            disabled.add(gkey)
            state = "OFF"
        qdb.set_setting("disabled_games", sorted(disabled), user.id)
        await query.answer(f"{gkey.upper()} → {state}")
        query.data = "own:games"
        await handle_owner_callback(update, context, owner_id, reschedule_fn)
        return

    if act == "gtoggle_global":
        cur = bool(qdb.get_setting("global_games_enabled", True))
        qdb.set_setting("global_games_enabled", not cur, user.id)
        await query.answer(f"Global games → {'OFF' if cur else 'ON'}")
        query.data = "own:games"
        await handle_owner_callback(update, context, owner_id, reschedule_fn)
        return

    if act == "setcd":
        qdb.set_setting("game_cooldown_seconds", int(parts[2]), user.id)
        await query.answer(f"Cooldown set to {parts[2]}s")
        query.data = "own:games"
        await handle_owner_callback(update, context, owner_id, reschedule_fn)
        return

    if act == "tournaments":
        a = qdb.get_owner_analytics()
        txt = (
            f"◆ <b>OWNER • TOURNAMENT MANAGEMENT</b>\n{qui.GOLD_LINE}\n"
            f"• Duration: <b>{qdb.get_setting('tournament_duration_days', 7)} days</b>\n"
            f"• Winner Points: <b>+{qdb.get_setting('tournament_winner_points', 200)}</b>\n"
            f"• Winner XP: <b>+{qdb.get_setting('tournament_winner_xp', 150)}</b>\n"
            f"• Unique Participants: <b>{a['tournament_participants']}</b>\n"
            f"<i>Permanent points and lifetime XP are never reset on tournament rotation.</i>"
        )
        await query.answer()
        await query.message.edit_text(txt, parse_mode=ParseMode.HTML, reply_markup=_owner_back("own:home"))
        return

    if act == "langs":
        a = qdb.get_owner_analytics()
        lines = [f"◆ <b>OWNER • LANGUAGE MANAGEMENT</b>", qui.GOLD_LINE, ""]
        for code in LANGUAGE_ORDER:
            qn = a["lang_questions"].get(code, 0)
            gn = a["lang_groups"].get(code, 0)
            warn = " ⚠️ LOW" if qn < 5 else ""
            lines.append(f"• {qui.lang_label(code)}: <b>{qn}</b> Qs{warn}  |  <b>{gn}</b> groups")
        lines.extend(["", "Use Quiz Management to import more questions for any language."])
        await query.answer()
        await query.message.edit_text(
            "\n".join(lines),
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("➕ Import Questions", callback_data="own:quizzes")],
                [InlineKeyboardButton("⬅️ Dashboard", callback_data="own:home")],
            ]),
        )
        return

    if act == "analytics":
        a = qdb.get_owner_analytics()
        acc = round((a["total_correct"] / max(1, a["total_correct"] + a["total_wrong"])) * 100, 1)
        txt = (
            f"◆ <b>OWNER • ANALYTICS</b>\n{qui.GOLD_LINE}\n"
            f"• Users: <b>{a['total_users']}</b>  (DM: {a['dm_users']} • DAU: {a['dau']})\n"
            f"• Groups: <b>{a['total_groups']}</b>  (Active: {a['active_groups']})\n"
            f"• Quizzes Sent: <b>{a['total_quizzes']}</b>  |  Answers: <b>{a['total_answers']}</b>\n"
            f"• Correct / Wrong: <b>{a['total_correct']}</b> / <b>{a['total_wrong']}</b> ({acc}%)\n"
            f"• Points / XP Awarded: <b>{a['total_points']}</b> / <b>{a['total_xp']}</b>\n"
            f"• Games Played / Won: <b>{a['games_played']}</b> / <b>{a['games_won']}</b>\n"
            f"• Rewards Claimed: <b>{a['rewards_claimed']}</b>\n"
            f"• Tournament Players: <b>{a['tournament_participants']}</b>\n"
            f"{qui.GOLD_LINE}"
        )
        await query.answer()
        await query.message.edit_text(txt, parse_mode=ParseMode.HTML, reply_markup=_owner_back("own:home"))
        return

    if act == "settings":
        gq = bool(qdb.get_setting("global_quizzes_enabled", True))
        pa = bool(qdb.get_setting("poll_anonymous", True))
        txt = (
            f"◆ <b>OWNER • BOT SETTINGS</b>\n{qui.GOLD_LINE}\n"
            f"• Global Quizzes: <b>{'ON' if gq else 'OFF'}</b>\n"
            f"• Anonymous Poll (Percentage Only): <b>{'ON' if pa else 'OFF'}</b>\n"
            f"• Default Interval: <b>{int(qdb.get_setting('quiz_interval_seconds', 900)) // 60} min</b>\n"
            f"• Correct Answer Pts: <b>+{qdb.get_setting('correct_points', 10)}</b>\n"
            f"• Daily Reward Pts: <b>+{qdb.get_setting('daily_reward_points', 25)}</b>\n"
            f"• Quiz Correct XP: <b>+{qdb.get_setting('xp_correct_quiz', 15)}</b>"
        )
        rows = [
            [InlineKeyboardButton(f"Global Quizzes: {'ON' if gq else 'OFF'}", callback_data="own:qtoggle_global")],
            [InlineKeyboardButton(f"Anonymous Poll: {'ON' if pa else 'OFF'}", callback_data="own:ptoggle_anon")],
            [
                InlineKeyboardButton("Correct +10", callback_data="own:setcp:10"),
                InlineKeyboardButton("Correct +15", callback_data="own:setcp:15"),
                InlineKeyboardButton("Daily +25", callback_data="own:setdp:25"),
                InlineKeyboardButton("Daily +50", callback_data="own:setdp:50"),
            ],
            [InlineKeyboardButton("⬅️ Dashboard", callback_data="own:home")],
        ]
        await query.answer()
        await query.message.edit_text(txt, parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(rows))
        return

    if act == "ptoggle_anon":
        cur = bool(qdb.get_setting("poll_anonymous", True))
        qdb.set_setting("poll_anonymous", not cur, user.id)
        await query.answer(f"Anonymous Poll → {'OFF (voters visible, PollAnswer tracked)' if cur else 'ON (percentage only)'}", show_alert=True)
        query.data = "own:settings"
        await handle_owner_callback(update, context, owner_id, reschedule_fn)
        return

    if act == "qtoggle_global":
        cur = bool(qdb.get_setting("global_quizzes_enabled", True))
        qdb.set_setting("global_quizzes_enabled", not cur, user.id)
        await query.answer(f"Global quizzes → {'OFF' if cur else 'ON'}")
        query.data = "own:settings"
        await handle_owner_callback(update, context, owner_id, reschedule_fn)
        return

    if act == "setcp":
        qdb.set_setting("correct_points", int(parts[2]), user.id)
        await query.answer(f"Correct points → +{parts[2]}")
        query.data = "own:settings"
        await handle_owner_callback(update, context, owner_id, reschedule_fn)
        return

    if act == "setdp":
        qdb.set_setting("daily_reward_points", int(parts[2]), user.id)
        await query.answer(f"Daily reward → +{parts[2]}")
        query.data = "own:settings"
        await handle_owner_callback(update, context, owner_id, reschedule_fn)
        return

    if act == "backup":
        bks = qdb.list_backups()
        lines = [f"◆ <b>OWNER • DATABASE &amp; BACKUPS</b>", qui.GOLD_LINE, f"DB File: <code>{qdb.EXTRAS_DB_PATH}</code>", ""]
        if not bks:
            lines.append("No backups created yet.")
        else:
            for b in bks[:8]:
                lines.append(f"• <code>{b['name']}</code> ({b['size_kb']} KB)")
        await query.answer()
        await query.message.edit_text(
            "\n".join(lines),
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("💾 Create Backup Now", callback_data="own:backup_now")],
                [InlineKeyboardButton("⬅️ Dashboard", callback_data="own:home")],
            ]),
        )
        return

    if act == "backup_now":
        created = qdb.backup_database("owner_manual")
        qdb.log_activity(user.id, 0, "backup", f"Created {len(created)} backup(s)")
        await query.answer(f"💾 Created {len(created)} backup(s)!", show_alert=True)
        query.data = "own:backup"
        await handle_owner_callback(update, context, owner_id, reschedule_fn)
        return

    if act == "logs":
        logs = qdb.get_activity_logs(15)
        lines = [f"◆ <b>OWNER • ACTIVITY LOGS</b>", qui.GOLD_LINE, ""]
        if not logs:
            lines.append("No activity logged yet.")
        else:
            for lg in logs:
                lines.append(f"• <code>{lg['event_type']}</code> — {html.escape(lg['detail'][:80])}")
        await query.answer()
        await query.message.edit_text("\n".join(lines), parse_mode=ParseMode.HTML, reply_markup=_owner_back("own:home"))
        return


async def handle_owner_input(update: Update, context: ContextTypes.DEFAULT_TYPE, owner_id: int) -> bool:
    """Process pending interactive owner input (member search, broadcast draft, JSON/CSV import)."""
    user = update.effective_user
    if not user or not owner_id or user.id != owner_id:
        return False
    pending = OWNER_PENDING.get(user.id)
    if not pending or update.effective_chat.type != ChatType.PRIVATE:
        return False

    mode = pending.get("mode")
    msg = update.message

    if mode == "member_search" and msg.text:
        OWNER_PENDING.pop(user.id, None)
        hits = qdb.search_users(msg.text)
        if not hits:
            await msg.reply_text("No matching members found.", reply_markup=_owner_back("own:members"))
            return True
        if len(hits) == 1:
            top_u = hits[0]
            hist = qdb.get_member_history_summary(top_u["user_id"])
            prof = qdb.get_full_profile(top_u["user_id"])
            txt = (
                f"◆ <b>MEMBER INSPECTION</b>\n{qui.GOLD_LINE}\n"
                f"• Name: <b>{html.escape(prof['first_name'] or 'Player')}</b>  (<code>{prof['user_id']}</code>)\n"
                f"• Username: @{html.escape(prof['username'] or 'none')}\n"
                f"• Points: <b>{prof['total_points']}</b>  |  XP: <b>{prof['xp']}</b> (Lv.{prof['level_info']['level']})\n"
                f"• Global Rank: <b>#{prof['global_rank']}</b>  |  Accuracy: <b>{prof['accuracy']}%</b>\n"
                f"• Poll Answers: <b>{hist['poll_answers']}</b> (✅ {hist['poll_correct']})\n"
                f"• Games Played/Won: <b>{prof['games_played']}</b> / <b>{prof['games_won']}</b>\n"
                f"• Badges: <b>{len(prof['unlocked_badges'])}</b>  |  Tournament Wins: <b>{prof['tournament_wins']}</b>\n"
                f"• Tracked Groups: <b>{len(hist['group_ranks'])}</b>"
            )
            await msg.reply_text(txt, parse_mode=ParseMode.HTML, reply_markup=_owner_back("own:members"))
        else:
            rows = []
            for h in hits[:8]:
                nm = (h.get("first_name") or h.get("username") or "Player")[:24]
                rows.append([InlineKeyboardButton(f"{nm} ({h['user_id']})", callback_data=f"own:mview:{h['user_id']}")])
            rows.append([InlineKeyboardButton("⬅️ Back", callback_data="own:members")])
            await msg.reply_text(
                f"Found <b>{len(hits)}</b> matching members. Select one to inspect:",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup(rows),
            )
        return True

    if mode == "broadcast_draft":
        OWNER_PENDING[user.id] = {
            "mode": "broadcast_confirm",
            "from_chat_id": msg.chat_id,
            "message_id": msg.message_id,
        }
        cnt = len(qdb.get_broadcast_recipients())
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton(f"✅ Confirm Send ({cnt})", callback_data="own:bc_send")],
            [InlineKeyboardButton("❌ Cancel", callback_data="own:home")],
        ])
        await msg.reply_text(
            f"📢 Ready to broadcast this message to <b>{cnt}</b> eligible recipients?",
            parse_mode=ParseMode.HTML,
            reply_markup=markup,
        )
        return True

    if mode in ("import_json", "import_csv"):
        OWNER_PENDING.pop(user.id, None)
        raw = msg.text or ""
        if msg.document:
            f = await msg.document.get_file()
            data = await f.download_as_bytearray()
            raw = data.decode("utf-8", errors="ignore")
        try:
            res = qdb.import_questions_json(raw, user.id) if mode == "import_json" else qdb.import_questions_csv(raw, user.id)
            err_txt = ("\n".join(f"• {html.escape(e)}" for e in res["errors"])) if res["errors"] else "None"
            await msg.reply_text(
                f"✅ <b>IMPORT COMPLETE</b>\n• Added: <b>{res['added']}</b>\n• Skipped: <b>{res['skipped']}</b>\n• Sample Errors:\n{err_txt}",
                parse_mode=ParseMode.HTML,
                reply_markup=_owner_back("own:quizzes"),
            )
        except Exception as exc:
            await msg.reply_text(f"❌ Import failed: {html.escape(str(exc))}", parse_mode=ParseMode.HTML, reply_markup=_owner_back("own:quizzes"))
        return True

    return False
