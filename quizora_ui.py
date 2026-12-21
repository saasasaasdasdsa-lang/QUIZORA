# -*- coding: utf-8 -*-
"""
quizora_ui.py — QUIZORA Premium Luxury Charcoal & Gold Message Formatting
Uses strictly standard Telegram Bot API inline keyboards (no unsupported color hacks).
"""

from __future__ import annotations

import datetime
import html
import re
from typing import Dict, List, Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import quizora_db as qdb
from questions import LANGUAGE_ORDER, SUPPORTED_LANGUAGES

GOLD_LINE = "━━━━━━━━━━━━━━━━━━━━"

# Localized status notices for strictly pure quiz language groups
LANG_NOTICES: Dict[str, Dict[str, str]] = {
    "en": {
        "quiz_header": "QUIZORA • AUTOMATIC QUIZ",
        "lb_btn": "🏆 Leaderboard",
        "lb_caption": "Live quiz is active above. Track your rank below.",
        "missing": "⚠️ No English quiz questions are currently available. Please notify the group administrator or bot owner.",
    },
    "ml": {
        "quiz_header": "QUIZORA • ഓട്ടോമാറ്റിക് ക്വിസ്",
        "lb_btn": "🏆 Leaderboard",
        "lb_caption": "മുകളിലുള്ള ക്വിസിൽ പങ്കെടുത്ത് നിങ്ങളുടെ റാങ്ക് താഴെ കാണാം.",
        "missing": "⚠️ മലയാളത്തിൽ നിലവിൽ ക്വിസ് ചോദ്യങ്ങൾ ലഭ്യമല്ല. ദയവായി ഗ്രൂപ്പ് അഡ്മിനെയോ ബോട്ട് ഉടമയെയോ അറിയിക്കുക.",
    },
    "hi": {
        "quiz_header": "QUIZORA • ऑटोमेटिक क्विज़",
        "lb_btn": "🏆 Leaderboard",
        "lb_caption": "ऊपर दिए गए क्विज़ में भाग लें और अपनी रैंक नीचे देखें।",
        "missing": "⚠️ हिन्दी में वर्तमान में कोई क्विज़ प्रश्न उपलब्ध नहीं हैं। कृपया ग्रुप एडमिन या बॉट ओनर को सूचित करें।",
    },
    "te": {
        "quiz_header": "QUIZORA • ఆటోమేటిక్ క్విజ్",
        "lb_btn": "🏆 Leaderboard",
        "lb_caption": "పైన ఉన్న క్విజ్‌లో పాల్గొని మీ ర్యాంక్‌ను క్రింద చూడండి.",
        "missing": "⚠️ తెలుగులో ప్రస్తుతం క్విజ్ ప్రశ్నలు అందుబాటులో లేవు. దయచేసి గ్రూప్ అడ్మిన్ లేదా బాట్ ఓనర్‌కు తెలియజేయండి.",
    },
    "kn": {
        "quiz_header": "QUIZORA • ಸ್ವಯಂಚಾಲಿತ ರಸಪ್ರಶ್ನೆ",
        "lb_btn": "🏆 Leaderboard",
        "lb_caption": "ಮೇಲಿನ ರಸಪ್ರಶ್ನೆಯಲ್ಲಿ ಭಾಗವಹಿಸಿ ನಿಮ್ಮ ಶ್ರೇಣಿಯನ್ನು ಕೆಳಗೆ ನೋಡಿ.",
        "missing": "⚠️ ಕನ್ನಡದಲ್ಲಿ ಪ್ರಸ್ತುತ ಯಾವುದೇ ರಸಪ್ರಶ್ನೆ ಪ್ರಶ್ನೆಗಳು ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಗುಂಪಿನ ಆಡ್ಮಿನ್ ಅಥವಾ ಬಾಟ್ ಮಾಲೀಕರಿಗೆ ತಿಳಿಸಿ.",
    },
    "ta": {
        "quiz_header": "QUIZORA • தானியங்கி வினாடி வினா",
        "lb_btn": "🏆 Leaderboard",
        "lb_caption": "மேலே உள்ள வினாடி வினாவில் பங்கேற்று உங்கள் தரவரிசையைக் கீழே காணலாம்.",
        "missing": "⚠️ தமிழில் தற்போது வினாடி வினா கேள்விகள் கிடைக்கவில்லை. தயவுசெய்து குழு நிர்வாகி அல்லது பாட் உரிமையாளருக்குத் தெரிவிக்கவும்.",
    },
}


def progress_bar(pct: int, width: int = 10) -> str:
    pct = max(0, min(100, int(pct)))
    filled = round((pct / 100) * width)
    return "▰" * filled + "▱" * (width - filled)


def fmt_duration(seconds: int) -> str:
    seconds = max(0, int(seconds))
    hrs = seconds // 3600
    mins = (seconds % 3600) // 60
    if hrs > 0:
        return f"{hrs}h {mins}m"
    return f"{mins}m"


def fmt_ts(ts: int) -> str:
    if not ts:
        return "Never"
    return datetime.datetime.fromtimestamp(int(ts), tz=qdb.DEFAULT_TZ).strftime("%d %b %Y, %I:%M %p")


def fmt_date(ts: int) -> str:
    if not ts:
        return "Unknown"
    return datetime.datetime.fromtimestamp(int(ts), tz=qdb.DEFAULT_TZ).strftime("%d %b %Y")


def lang_label(code: str) -> str:
    info = SUPPORTED_LANGUAGES.get(code)
    return info["label"] if info else "🇬🇧 English"


_SMALL_CAPS_MAP = str.maketrans({
    "a": "ᴀ", "b": "ʙ", "c": "ᴄ", "d": "ᴅ", "e": "ᴇ", "f": "ꜰ", "g": "ɢ",
    "h": "ʜ", "i": "ɪ", "j": "ᴊ", "k": "ᴋ", "l": "ʟ", "m": "ᴍ", "n": "ɴ",
    "o": "ᴏ", "p": "ᴘ", "q": "ǫ", "r": "ʀ", "s": "ꜱ", "t": "ᴛ", "u": "ᴜ",
    "v": "ᴠ", "w": "ᴡ", "x": "x", "y": "ʏ", "z": "ᴢ",
})


_HTML_ENTITY_RE = re.compile(r"(&[a-zA-Z0-9#]+;)")


def _apply_preserving_entities(text: str, fn) -> str:
    parts = _HTML_ENTITY_RE.split(text)
    return "".join(p if (i % 2 == 1) else fn(p) for i, p in enumerate(parts))


def bold_serif(text: str) -> str:
    """Convert ASCII letters & digits to Unicode Mathematical Bold Serif (preserves HTML entities, emojis & Indic scripts)."""
    def _conv(seg: str) -> str:
        out: List[str] = []
        for ch in seg:
            o = ord(ch)
            if 65 <= o <= 90:  # A-Z
                out.append(chr(0x1D400 + (o - 65)))
            elif 97 <= o <= 122:  # a-z
                out.append(chr(0x1D41A + (o - 97)))
            elif 48 <= o <= 57:  # 0-9
                out.append(chr(0x1D7CE + (o - 48)))
            else:
                out.append(ch)
        return "".join(out)
    return _apply_preserving_entities(text, _conv)


def small_caps(text: str) -> str:
    """Luxury Bold Serif capitals + Unicode Small Caps lowercase (preserves HTML entities, emojis, punctuation & Indic scripts)."""
    def _conv(seg: str) -> str:
        out: List[str] = []
        for ch in seg:
            o = ord(ch)
            if 65 <= o <= 90:  # A-Z -> Bold Serif capital
                out.append(chr(0x1D400 + (o - 65)))
            elif 97 <= o <= 122:  # a-z -> Small Caps
                out.append(ch.translate(_SMALL_CAPS_MAP))
            else:
                out.append(ch)
        return "".join(out)
    return _apply_preserving_entities(text, _conv)


def main_menu_text(user) -> str:
    name = html.escape(user.first_name or "Player")
    return (
        f"◆ {bold_serif('QUIZORA')}  |  {small_caps('Knowledge & Gaming Arena')}\n"
        f"{GOLD_LINE}\n\n"
        f"{small_caps('Welcome to')} {bold_serif('QUIZORA')}, <b>{name}</b>!\n\n"
        f"{small_caps('Your Ultimate Knowledge')} &amp; {small_caps('Gaming Arena.')}\n\n"
        f"{small_caps('Play exciting quizzes, challenge your friends, earn points, unlock achievements, level up, and become a champion.')}\n\n"
        f"{GOLD_LINE}"
    )


def main_menu_markup(bot_username: Optional[str], is_owner: bool = False) -> InlineKeyboardMarkup:
    add_btn = (
        InlineKeyboardButton("➕ Add Me", url=f"https://t.me/{bot_username}?startgroup=true")
        if bot_username
        else InlineKeyboardButton("➕ Add Me", callback_data="nav:addme")
    )
    rows = [
        [add_btn, InlineKeyboardButton("🎮 Games", callback_data="nav:games")],
        [InlineKeyboardButton("ℹ️ About", callback_data="nav:about"), InlineKeyboardButton("⚙️ Settings", callback_data="nav:settings")],
    ]
    if is_owner:
        rows.append([InlineKeyboardButton("👑 Owner Dashboard", callback_data="own:home")])
    return InlineKeyboardMarkup(rows)


def settings_menu_text() -> str:
    return (
        f"◆ {bold_serif('QUIZORA SETTINGS')} &amp; {bold_serif('MENU')}\n"
        f"{GOLD_LINE}\n\n"
        f"{small_caps('Access your profile, rewards, challenges, achievements, tournaments, language, and rules below.')}\n\n"
        f"{GOLD_LINE}"
    )


def settings_menu_markup(is_owner: bool = False) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton("👤 My Profile", callback_data="nav:profile"), InlineKeyboardButton("🎁 Daily Reward", callback_data="nav:daily")],
        [InlineKeyboardButton("📅 Daily Challenges", callback_data="nav:challenges"), InlineKeyboardButton("🏅 Achievements", callback_data="nav:achievements")],
        [InlineKeyboardButton("🏆 Tournament", callback_data="nav:tournament"), InlineKeyboardButton("🌐 Language", callback_data="nav:language")],
        [InlineKeyboardButton("🏆 Leaderboard", callback_data="nav:leaderboard"), InlineKeyboardButton("📖 Rules", callback_data="nav:rules")],
    ]
    if is_owner:
        rows.append([InlineKeyboardButton("📊 My Stats", callback_data="nav:stats"), InlineKeyboardButton("❓ Help", callback_data="nav:help")])
    else:
        rows.append([InlineKeyboardButton("❓ Help", callback_data="nav:help")])
    rows.append([InlineKeyboardButton("🏠 Home", callback_data="nav:home")])
    return InlineKeyboardMarkup(rows)


def home_back_markup(back_cb: str = "nav:home") -> InlineKeyboardMarkup:
    if back_cb == "nav:home":
        return InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Home", callback_data="nav:home")]])
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("⬅️ Back", callback_data=back_cb),
        InlineKeyboardButton("🏠 Home", callback_data="nav:home"),
    ]])


def profile_text(user, chat_id: Optional[int] = None, is_group: bool = False) -> str:
    p = qdb.get_full_profile(user.id, chat_id if is_group else None)
    lvl = p["level_info"]
    uname = f"@{html.escape(p['username'])}" if p.get("username") else "Not set"
    reg_date = fmt_date(int(p.get("joined_ts") or 0))
    g_rank_str = f"#{p['group_rank']} ({p['group_points']} pts)" if p.get("group_rank") else "Unranked"

    unlocked_count = len(p["unlocked_badges"])
    total_badges = len(qdb.ACHIEVEMENT_DEFS)
    badge_icons = " ".join(a["icon"] for a in qdb.ACHIEVEMENT_DEFS if a["key"] in p["unlocked_badges"]) or "None yet"

    return (
        f"◆ <b>QUIZORA PROFILE</b>\n"
        f"{GOLD_LINE}\n"
        f"<b>Personal Information</b>\n"
        f"• Name: <b>{html.escape(p.get('first_name') or 'Player')}</b>\n"
        f"• Username: <code>{uname}</code>\n"
        f"• User ID: <code>{p['user_id']}</code>\n"
        f"• Registered: {reg_date}\n\n"
        f"<b>Gaming &amp; Progression</b>\n"
        f"• Points: <b>{p['total_points']}</b>\n"
        f"• Level: <b>{lvl['level']} — {lvl['name']}</b>\n"
        f"• XP: <b>{lvl['xp']}</b>  (Next: {lvl['xp_needed']} XP to {lvl['next_name']})\n"
        f"• {progress_bar(lvl['progress_pct'])}  <code>{lvl['progress_pct']}%</code>\n"
        f"• Global Rank: <b>#{p['global_rank']}</b> / {p['total_players']}\n"
        f"• Group Rank: <b>{g_rank_str}</b>\n\n"
        f"<b>Performance</b>\n"
        f"• Quizzes Answered: <b>{p['total_attempts']}</b>  (✅ {p['total_correct']} | ❌ {p['total_wrong']})\n"
        f"• Accuracy: <b>{p['accuracy']}%</b>\n"
        f"• Games Played / Won: <b>{p['games_played']}</b> / <b>{p['games_won']}</b>\n"
        f"• Daily Streak: <b>{p['daily_streak']}</b>  (Best: <b>{p['best_daily_streak']}</b>)\n"
        f"• Quiz Streak: <b>{p['current_streak']}</b>  (Best: <b>{p['best_streak']}</b>)\n"
        f"• Rewards Claimed: <b>{p['rewards_claimed']}</b>  |  🏆 Tournament Wins: <b>{p['tournament_wins']}</b>\n\n"
        f"<b>Achievements ({unlocked_count}/{total_badges})</b>\n"
        f"{badge_icons}\n"
        f"{GOLD_LINE}"
    )


def profile_markup(is_owner: bool = False) -> InlineKeyboardMarkup:
    top_row = (
        [InlineKeyboardButton("🏆 View Rank", callback_data="nav:leaderboard"), InlineKeyboardButton("📊 My Stats", callback_data="nav:stats")]
        if is_owner
        else [InlineKeyboardButton("🏆 View Rank", callback_data="nav:leaderboard"), InlineKeyboardButton("🔥 Daily Streak", callback_data="nav:streak")]
    )
    rows = [top_row]
    if is_owner:
        rows.append([InlineKeyboardButton("⭐ Achievements", callback_data="nav:achievements"), InlineKeyboardButton("🔥 Daily Streak", callback_data="nav:streak")])
        rows.append([InlineKeyboardButton("🎁 Daily Reward", callback_data="nav:daily"), InlineKeyboardButton("⬅️ Settings", callback_data="nav:settings")])
    else:
        rows.append([InlineKeyboardButton("⭐ Achievements", callback_data="nav:achievements"), InlineKeyboardButton("🎁 Daily Reward", callback_data="nav:daily")])
        rows.append([InlineKeyboardButton("⬅️ Settings", callback_data="nav:settings"), InlineKeyboardButton("🏠 Home", callback_data="nav:home")])
        return InlineKeyboardMarkup(rows)
    rows.append([InlineKeyboardButton("🏠 Home", callback_data="nav:home")])
    return InlineKeyboardMarkup(rows)


def global_leaderboard_text(user_id: int) -> str:
    rows = qdb.get_global_leaderboard(10)
    me = qdb.get_full_profile(user_id)
    lines = [f"◆ <b>QUIZORA GLOBAL LEADERBOARD</b>", GOLD_LINE, ""]
    if not rows:
        lines.append("No players ranked yet. Play a quiz or game to claim #1.")
    else:
        medals = ["🥇", "🥈", "🥉"]
        for i, r in enumerate(rows, 1):
            rank_icon = medals[i - 1] if i <= 3 else f"<b>{i}.</b>"
            name = html.escape(r.get("first_name") or r.get("username") or "Player")
            lvl_info = qdb.calc_level_info(int(r.get("xp") or 0))
            lines.append(
                f"{rank_icon} <b>{name}</b> — <b>{r['total_points']} pts</b>\n"
                f"     Lv.{lvl_info['level']} {lvl_info['name']} • {r['xp']} XP • 🏅 {r['badge_count']}"
            )
    lines.extend([
        "",
        GOLD_LINE,
        f"📍 Your Global Rank: <b>#{me['global_rank']}</b> / {me['total_players']} ({me['total_points']} pts • Lv.{me['level_info']['level']})",
    ])
    return "\n".join(lines)


def group_leaderboard_text(chat_id: int, chat_title: str, user_id: Optional[int] = None) -> str:
    rows = qdb.get_group_leaderboard(chat_id, 10)
    lang = qdb.get_group_language(chat_id)
    lines = [
        f"◆ <b>GROUP LEADERBOARD</b>",
        f"<i>{html.escape(chat_title or 'Group')}</i>  •  {lang_label(lang)}",
        GOLD_LINE,
        "",
    ]
    if not rows:
        lines.append("No group scores yet. Answer the next quiz to rank first.")
    else:
        medals = ["🥇", "🥈", "🥉"]
        for i, r in enumerate(rows, 1):
            icon = medals[i - 1] if i <= 3 else f"<b>{i}.</b>"
            name = html.escape(r.get("first_name") or r.get("username") or "Player")
            lines.append(
                f"{icon} <b>{name}</b> — <b>{r['group_points']} g-pts</b>  (Lv.{r.get('level') or 1})\n"
                f"     {r['group_xp']} XP • ✅ {r['correct_answers']} • 🎮 {r['games_played']}P/{r['games_won']}W"
            )
    if user_id is not None:
        me = qdb.get_full_profile(user_id, chat_id)
        gr = f"#{me['group_rank']}" if me.get("group_rank") else "Unranked"
        lines.extend(["", GOLD_LINE, f"📍 Group Rank: <b>{gr}</b> ({me['group_points']} g-pts)  |  Global: <b>#{me['global_rank']}</b> ({me['total_points']} pts)"])
    return "\n".join(lines)


def stats_text(user) -> str:
    p = qdb.get_full_profile(user.id)
    lvl = p["level_info"]
    return (
        f"◆ <b>PERSONAL STATISTICS</b>\n"
        f"{GOLD_LINE}\n"
        f"• Total Permanent Points: <b>{p['total_points']}</b>\n"
        f"• Bonus Points: {p['bonus_points']}  |  Quiz Points: {p['quiz_points']}\n"
        f"• Solo Quiz Points: {p['solo_points']}  |  Game Points: {p['game_points']}\n"
        f"• Tournament Bonus: {p['tournament_bonus_points']}\n\n"
        f"• Level: <b>{lvl['level']} — {lvl['name']}</b> ({lvl['xp']} XP)\n"
        f"• {progress_bar(lvl['progress_pct'])}  <code>{lvl['progress_pct']}%</code>\n\n"
        f"• Quiz Attempts: <b>{p['total_attempts']}</b>  (✅ {p['total_correct']} | ❌ {p['total_wrong']})\n"
        f"• Accuracy: <b>{p['accuracy']}%</b>\n"
        f"• Games: <b>{p['games_played']}</b> played, <b>{p['games_won']}</b> won\n"
        f"• Word Wins: {p['word_wins']}  |  Speed Wins: {p['speed_wins']}  |  Battle Wins: {p['battle_wins']}\n"
        f"• Current Quiz Streak: <b>{p['current_streak']}</b>  (Best: <b>{p['best_streak']}</b>)\n"
        f"• Daily Reward Streak: <b>{p['daily_streak']}</b>  (Best: <b>{p['best_daily_streak']}</b>)\n"
        f"{GOLD_LINE}"
    )


def challenges_text(user_id: int) -> str:
    items = qdb.get_daily_challenges_status(user_id)
    lines = [f"◆ <b>DAILY CHALLENGES</b>  <i>(Asia/Kolkata)</i>", GOLD_LINE, ""]
    for c in items:
        status = "✅ Completed" if c["completed"] else f"{c['progress']}/{c['target']}"
        pct = round((c["progress"] / max(1, c["target"])) * 100)
        lines.append(
            f"{'✅' if c['completed'] else '▫️'} <b>{c['title']}</b> — <code>{status}</code>\n"
            f"     {progress_bar(pct, 8)}  Reward: <b>+{c['pts']} pts</b>, +{c['xp']} XP"
        )
    lines.extend(["", GOLD_LINE, "Resets daily at 12:00 AM IST."])
    return "\n".join(lines)


def achievements_text(user_id: int) -> str:
    p = qdb.get_full_profile(user_id)
    unlocked = p["unlocked_badges"]
    lines = [f"◆ <b>ACHIEVEMENTS &amp; BADGES</b>  ({len(unlocked)}/{len(qdb.ACHIEVEMENT_DEFS)})", GOLD_LINE, ""]
    for a in qdb.ACHIEVEMENT_DEFS:
        val = min(int(a["target"]), int(p.get(a["metric"]) or 0))
        is_open = a["key"] in unlocked
        mark = f"{a['icon']} <b>{a['name']}</b> — <i>Unlocked</i>" if is_open else f"🔒 <b>{a['name']}</b> — <code>{val}/{a['target']}</code>"
        lines.append(f"{mark}\n     {a['desc']}  (+{a['pts']} pts, +{a['xp']} XP)")
    lines.append(GOLD_LINE)
    return "\n".join(lines)


def tournament_text(chat_id: Optional[int], user_id: int) -> str:
    if chat_id is None or chat_id >= 0:
        # Private view: show summary of user's group tournaments
        hist = qdb.get_member_history_summary(user_id)
        lines = [
            "◆ <b>WEEKLY TOURNAMENTS</b>",
            GOLD_LINE,
            "",
            "Weekly tournaments run independently in every Telegram group.",
            "Permanent points and lifetime XP are never reset.",
            "",
            f"• Winner Bonus: <b>+{qdb.get_setting('tournament_winner_points', 200)} pts</b> &amp; <b>+{qdb.get_setting('tournament_winner_xp', 150)} XP</b>",
            f"• Your Tournament Wins: <b>{qdb.ensure_user(user_id).get('tournament_wins', 0)}</b>",
            "",
            "Use <code>/tournament</code> inside a group to see that group's live weekly bracket.",
        ]
        if hist["group_ranks"]:
            lines.append("\n<b>Your Active Groups:</b>")
            for gr in hist["group_ranks"][:5]:
                lines.append(f"• {html.escape(gr['title'] or 'Group')} — {gr['group_points']} g-pts")
        lines.append(GOLD_LINE)
        return "\n".join(lines)

    t, board, prev = qdb.get_tournament_leaderboard(chat_id, 10)
    ends = fmt_ts(int(t["ends_at"]))
    lines = [
        f"◆ <b>WEEKLY TOURNAMENT</b>  •  <code>{t['week_key']}</code>",
        GOLD_LINE,
        f"Ends: <b>{ends} IST</b>",
        f"Reward: <b>+{qdb.get_setting('tournament_winner_points', 200)} pts</b>, +{qdb.get_setting('tournament_winner_xp', 150)} XP &amp; Badge",
        "",
    ]
    if not board:
        lines.append("No tournament entries this week yet. Answer quizzes or win games!")
    else:
        medals = ["🥇", "🥈", "🥉"]
        for i, r in enumerate(board, 1):
            icon = medals[i - 1] if i <= 3 else f"<b>{i}.</b>"
            lines.append(f"{icon} <b>{html.escape(r['display_name'])}</b> — <b>{r['score']} t-pts</b> ({r['wins']}W)")
    if prev:
        lines.append("\n<b>Previous Winners:</b>")
        for pr in prev:
            w = html.escape(pr["winner_name"] or "No winner")
            lines.append(f"• <code>{pr['week_key']}</code>: <b>{w}</b> ({pr['winner_score']} t-pts)")
    lines.append(GOLD_LINE)
    return "\n".join(lines)


def language_info_text(user_id: int, chat_id: Optional[int] = None, is_group: bool = False) -> str:
    return small_caps("Select your sweety language ✨")


def dm_admin_groups_markup(
    admin_groups: List[dict],
    bot_username: Optional[str],
    is_owner: bool = False,
) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    for g in admin_groups:
        cid = int(g["chat_id"])
        title = (g.get("title") or f"Group {cid}")[:32]
        code = str(g.get("language") or "en")
        info = SUPPORTED_LANGUAGES.get(code, SUPPORTED_LANGUAGES["en"])
        rows.append([
            InlineKeyboardButton(
                f"👥 {title}  [{info['flag']} {code.upper()}]",
                callback_data=f"dmgrp:langmenu:{cid}",
            )
        ])
    if not admin_groups:
        if bot_username:
            rows.append([InlineKeyboardButton("➕ Add Me to Your Group", url=f"https://t.me/{bot_username}?startgroup=true")])
        else:
            rows.append([InlineKeyboardButton("➕ Add Me to Your Group", callback_data="nav:addme")])
    if is_owner:
        rows.append([InlineKeyboardButton("👑 Manage All Groups (Owner)", callback_data="own:groups:0")])
    rows.append([InlineKeyboardButton("⬅️ Back", callback_data="nav:settings"), InlineKeyboardButton("🏠 Home", callback_data="nav:home")])
    return InlineKeyboardMarkup(rows)


def language_select_markup(prefix: str, active_code: str, back_cb: str = "nav:home") -> InlineKeyboardMarkup:
    """prefix e.g. 'dmgrp:lang:<chat_id>' or 'gadm:lang:<chat_id>' or 'own:glang:<chat_id>'."""
    rows = []
    pair: List[InlineKeyboardButton] = []
    for code in LANGUAGE_ORDER:
        info = SUPPORTED_LANGUAGES[code]
        mark = " ✓" if code == active_code else ""
        pair.append(InlineKeyboardButton(f"{info['label']}{mark}", callback_data=f"{prefix}:{code}"))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)
    rows.append([InlineKeyboardButton("⬅️ Back", callback_data=back_cb), InlineKeyboardButton("🏠 Home", callback_data="nav:home")])
    return InlineKeyboardMarkup(rows)


def about_text() -> str:
    return (
        f"◆ {bold_serif('ABOUT QUIZORA')}\n"
        f"{GOLD_LINE}\n\n"
        f"{small_caps('QUIZORA is a premium multilingual Telegram quiz, gaming, and community platform.')}\n\n"
        f"• {small_caps('Strictly isolated 6-language quizzes (EN, ML, HI, TE, KN, TA)')}\n"
        f"• {small_caps('15-minute automated native Telegram Quiz Polls')}\n"
        f"• {small_caps('Separate XP progression (10 levels: Rookie → Grandmaster)')}\n"
        f"• {small_caps('10 mini-games incl. 1,200+ Emoji Guess')} &amp; {small_caps('2-player Battle')}\n"
        f"• {small_caps('Daily rewards, challenges, achievements')} &amp; {small_caps('tournaments')}\n\n"
        f"{GOLD_LINE}"
    )


def rules_text() -> str:
    cp = qdb.get_setting("correct_points", 10)
    dp = qdb.get_setting("daily_reward_points", 25)
    mins = round(int(qdb.get_setting("quiz_interval_seconds", 900)) / 60)
    return (
        f"◆ {bold_serif('QUIZORA RULES')}\n"
        f"{GOLD_LINE}\n\n"
        f"1. {small_caps(f'Correct quiz answer: +{cp} points (Wrong: 0).')}\n"
        f"2. {small_caps(f'Auto group quizzes rotate every {mins} minutes.')}\n"
        f"3. {small_caps('Duplicate scoring')} &amp; {small_caps('XP farming are blocked.')}\n"
        f"4. {small_caps('Each group uses its admin-selected language only.')}\n"
        f"5. {small_caps('Polls are anonymous by default (percentages only).')}\n"
        f"6. {small_caps(f'Daily Reward (+{dp} pts) resets daily (IST).')}\n"
        f"7. {small_caps('Weekly tournaments never reset permanent points.')}\n"
        f"8. {small_caps('Fair play is required — no spam or abuse.')}\n\n"
        f"{GOLD_LINE}"
    )


def help_text(is_owner: bool = False) -> str:
    txt = (
        f"◆ {bold_serif('QUIZORA HELP')} &amp; {bold_serif('COMMANDS')}\n"
        f"{GOLD_LINE}\n\n"
        f"{bold_serif('Member Commands')}\n"
        f"• /start — {small_caps('Open Main Menu')}\n"
        f"• /profile — {small_caps('Profile')} &amp; {small_caps('Badges')}\n"
        f"• /rank — {small_caps('Global')} &amp; {small_caps('Group Rank')}\n"
        f"• /top or /leaderboard — {small_caps('Rankings')}\n"
        f"• /daily — {small_caps('Daily Reward (IST)')}\n"
        f"• /streak — {small_caps('Daily')} &amp; {small_caps('Quiz Streaks')}\n"
        f"• /challenges — {small_caps('Daily Challenges')}\n"
        f"• /achievements — {small_caps('Badges')}\n"
        f"• /games — {small_caps('Play 10 Mini-Games')}\n"
        f"• /tournament — {small_caps('Weekly Tournament')}\n"
        "• /rules • /help\n\n"
        f"{bold_serif('Group Admin Commands')}\n"
        f"• /panel — {small_caps('Group Admin Panel')}\n"
        f"• /quiz — {small_caps('Start Auto Quiz')}\n"
        f"• /nextq — {small_caps('Next Quiz Now')}\n"
        f"• /stopquiz — {small_caps('Stop Auto Quiz')}\n"
    )
    if is_owner:
        txt += (
            f"\n{bold_serif('Owner Commands')}\n"
            f"• /owner — {small_caps('Owner Dashboard')}\n"
            "• /mystats • /stats • /broadcast\n"
        )
    txt += GOLD_LINE
    return txt
