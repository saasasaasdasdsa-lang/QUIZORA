# -*- coding: utf-8 -*-
"""
quizora_games.py — All 10 Real Playable QUIZORA Mini-Games
1. GK Quiz        6. Sports Quiz
2. Word Puzzle    7. Riddle Challenge
3. Math Challenge 8. Speed Challenge
4. Guess Answer   9. Emoji Guess
5. Movie Guess   10. Battle Quiz (2-Player Multiplayer)

Enforces group-isolated session state, instructions, timeout, cancellation,
cooldowns, duplicate prevention, points, XP, and game history persistence.
"""

from __future__ import annotations

import html
import json
import random
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatType, ParseMode
from telegram.ext import ContextTypes

import quizora_db as qdb
import quizora_ui as qui
from emoji_data import EMOJI_PUZZLES

GAME_DEFS: List[Dict[str, str]] = [
    {"key": "gk", "label": "🧠 GK Quiz", "desc": "Strict group-language GK question."},
    {"key": "word", "label": "🔤 Word Puzzle", "desc": "Unscramble the hidden word."},
    {"key": "math", "label": "🔢 Math Challenge", "desc": "Solve the mental math equation fast."},
    {"key": "guess", "label": "🎯 Guess the Answer", "desc": "Classic clue-based trivia challenge."},
    {"key": "movie", "label": "🎬 Movie Guess", "desc": "Identify the movie from its clue."},
    {"key": "sports", "label": "⚽ Sports Quiz", "desc": "Test your sports knowledge."},
    {"key": "riddle", "label": "🧩 Riddle Challenge", "desc": "Solve the clever brain riddle."},
    {"key": "speed", "label": "⚡ Speed Challenge", "desc": "15-second rapid-fire sprint!"},
    {"key": "emoji", "label": "😀 Emoji Guess", "desc": "Decode the emoji combination."},
    {"key": "battle", "label": "⚔️ Battle Quiz", "desc": "2-player live head-to-head duel!"},
]

GAME_CONTENT: Dict[str, List[Tuple[str, List[str], int]]] = {
    "word": [
        ("Unscramble: T E A N P L", ["PLATE", "PLANET", "PETAL", "PLANT"], 1),
        ("Unscramble: N O E C A", ["CANOE", "OCEAN", "ACONE", "CONAE"], 1),
        ("Unscramble: L I S N A D", ["INLAND", "SLAND", "ISLAND", "DIALNS"], 2),
        ("Unscramble: T R O F E S", ["SOFTER", "FOREST", "FORSTER", "FORTES"], 1),
        ("Unscramble: G A L X A Y", ["GALAXY", "AXAGLY", "GAYLAX", "LAYGAX"], 0),
        ("Unscramble: P R O T S S", ["PORTS", "STROP", "SPORTS", "POSTS"], 2),
    ],
    "guess": [
        ("Clue: I have cities, but no houses; rivers, but no water.", ["Desert", "Map", "Globe", "Shadow"], 1),
        ("Clue: The more you take away, the larger I become.", ["Mountain", "Hole", "Bucket", "Cloud"], 1),
        ("Clue: I am tall when young, and short when old.", ["Tree", "Candle", "River", "Clock"], 1),
        ("Clue: I fly without wings and cry without eyes.", ["Wind", "Cloud", "Eagle", "Echo"], 1),
    ],
    "movie": [
        ("Clue: A boy discovers he is a wizard and attends Hogwarts.", ["Narnia", "Harry Potter", "Percy Jackson", "Avatar"], 1),
        ("Clue: A young lion cub reclaims his kingdom in Pride Lands.", ["Jungle Book", "Tarzan", "The Lion King", "Madagascar"], 2),
        ("Clue: A sunken ocean liner hosts a famous love story.", ["Poseidon", "Titanic", "Jaws", "Dunkirk"], 1),
        ("Clue: Dream-within-a-dream sci-fi thriller directed by Nolan.", ["Interstellar", "Tenet", "Inception", "Matrix"], 2),
        ("Clue: Superheroes assemble to stop Thanos from snapping.", ["Justice League", "Avengers: Endgame", "X-Men", "Eternals"], 1),
    ],
    "sports": [
        ("How many players are on a football (soccer) team on the pitch?", ["9", "10", "11", "12"], 2),
        ("Which country won the first Cricket World Cup in 1975?", ["Australia", "West Indies", "England", "India"], 1),
        ("In which sport is the term 'Love' used for zero?", ["Cricket", "Tennis", "Chess", "Boxing"], 1),
        ("How many rings appear on the Olympic flag?", ["Four", "Five", "Six", "Seven"], 1),
        ("How many squares are on a standard chessboard?", ["48", "56", "64", "72"], 2),
    ],
    "riddle": [
        ("What has keys that cannot open locks?", ["Chest", "Piano", "Door", "Phone"], 1),
        ("What gets wetter the more it dries?", ["Sponge", "Towel", "Soap", "Glass"], 1),
        ("What has hands but cannot clap?", ["Robot", "Clock", "Statue", "Glove"], 1),
        ("What has a neck but no head?", ["Vase", "Bottle", "Spoon", "Chair"], 1),
        ("What travels around the world while staying in a corner?", ["Stamp", "Plane", "Compass", "Coin"], 0),
    ],
    "emoji": EMOJI_PUZZLES,
}

# Active runtime cache (persisted in q_game_sessions as well for restart visibility)
ACTIVE_SESSIONS: Dict[str, Dict[str, Any]] = {}
USER_COOLDOWNS: Dict[Tuple[int, int], float] = {}
RECENT_EMOJI: Dict[int, List[int]] = {}


def _gen_math() -> Tuple[str, List[str], int]:
    op = random.choice(["+", "-", "*"])
    if op == "+":
        a, b = random.randint(14, 99), random.randint(11, 89)
        ans = a + b
    elif op == "-":
        a = random.randint(45, 140)
        b = random.randint(10, a - 5)
        ans = a - b
    else:
        a, b = random.randint(4, 15), random.randint(3, 12)
        ans = a * b
    choices = {ans}
    while len(choices) < 4:
        offset = random.choice([-12, -7, -5, -3, -2, -1, 1, 2, 3, 5, 7, 11])
        cand = ans + offset
        if cand >= 0:
            choices.add(cand)
    opts = list(choices)
    random.shuffle(opts)
    return (f"Solve: {a} {op} {b} = ?", [str(x) for x in opts], opts.index(ans))


def games_menu_text(chat_id: int) -> str:
    disabled = set(qdb.get_setting("disabled_games", []))
    lines = [f"◆ {qui.bold_serif('QUIZORA MINI-GAMES ARENA')}", qui.GOLD_LINE, ""]
    for g in GAME_DEFS:
        flag = " (Disabled)" if g["key"] in disabled else ""
        extra = f" ({len(EMOJI_PUZZLES)}+)" if g["key"] == "emoji" else ""
        lines.append(f"• {qui.bold_serif(g['label'])}{qui.small_caps(extra + flag)} — {qui.small_caps(g['desc'])}")
    lines.extend(["", qui.GOLD_LINE, qui.small_caps("Select a game below to start playing:")])
    return "\n".join(lines)


def games_menu_markup(is_private: bool = False) -> InlineKeyboardMarkup:
    disabled = set(qdb.get_setting("disabled_games", []))
    rows: List[List[InlineKeyboardButton]] = []
    pair: List[InlineKeyboardButton] = []
    for g in GAME_DEFS:
        if g["key"] in disabled:
            continue
        if is_private and g["key"] == "battle":
            continue
        pair.append(InlineKeyboardButton(g["label"], callback_data=f"gm:new:{g['key']}"))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)
    if is_private:
        rows.append([InlineKeyboardButton("🏠 Home", callback_data="nav:home")])
    return InlineKeyboardMarkup(rows)


def _persist_db_session(sess: Dict[str, Any], status: str = "active") -> None:
    """Mirror session metadata into q_game_sessions so restarts can mark stale sessions closed."""
    try:
        safe_state = {
            "type": sess.get("type"),
            "p1": sess.get("p1", sess.get("host_id", 0)),
            "p2": sess.get("p2", 0),
            "started": bool(sess.get("started", True)),
        }
        now_i = qdb.now_ts()
        with qdb._LOCK:
            conn = qdb._connect()
            conn.execute(
                """
                INSERT INTO q_game_sessions (session_id, chat_id, game_type, lang, host_id, state_json, status, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET state_json=excluded.state_json, status=excluded.status, expires_at=excluded.expires_at
                """,
                (
                    sess["id"],
                    int(sess["chat_id"]),
                    str(sess["type"]),
                    str(sess.get("lang", "en")),
                    int(sess.get("host_id") or sess.get("p1") or 0),
                    json.dumps(safe_state),
                    status,
                    int(sess.get("created_at") or now_i),
                    int(sess.get("expires_at") or (now_i + 120)),
                ),
            )
            conn.commit()
            conn.close()
    except Exception:
        pass


def close_stale_db_sessions() -> int:
    """Mark any leftover active sessions from before a bot restart as expired."""
    try:
        with qdb._LOCK:
            conn = qdb._connect()
            cur = conn.execute("UPDATE q_game_sessions SET status='expired' WHERE status='active'")
            changed = cur.rowcount
            conn.commit()
            conn.close()
            return changed
    except Exception:
        return 0


def _save_session(sess: Dict[str, Any]) -> None:
    ACTIVE_SESSIONS[sess["id"]] = sess
    if len(ACTIVE_SESSIONS) > 500:
        ACTIVE_SESSIONS.pop(next(iter(ACTIVE_SESSIONS)), None)
    _persist_db_session(sess, "active")


def _finish_session(sid: str, sess: Dict[str, Any], status: str = "closed") -> None:
    sess["done"] = True
    ACTIVE_SESSIONS.pop(sid, None)
    _persist_db_session(sess, status)


def _pick_emoji_puzzle(chat_id: int) -> Tuple[str, List[str], int]:
    pool = GAME_CONTENT["emoji"]
    total = len(pool)
    seen = RECENT_EMOJI.setdefault(chat_id, [])
    if len(seen) >= total:
        seen.clear()
    seen_set = set(seen)
    candidates = [i for i in range(total) if i not in seen_set]
    idx = random.choice(candidates)
    seen.append(idx)
    if len(seen) > total:
        del seen[0]
    return pool[idx]


def _build_question_for_game(chat_id: int, game_type: str) -> Optional[Dict[str, Any]]:
    lang = qdb.get_group_language(chat_id) if chat_id < 0 else "en"
    if game_type in ("gk", "speed", "battle"):
        q = qdb.pick_next_question(chat_id, lang)
        if not q:
            return None
        return {"prompt": html.escape(q["question"]), "options": q["options"], "correct": q["correct_index"], "explanation": q["explanation"], "lang": lang}
    if game_type == "math":
        p, opts, c = _gen_math()
        return {"prompt": html.escape(p), "options": opts, "correct": c, "explanation": f"Answer: {opts[c]}", "lang": "en"}
    if game_type == "emoji":
        p, opts, c = _pick_emoji_puzzle(chat_id)
        return {"prompt": html.escape(p), "options": opts, "correct": c, "explanation": f"Answer: {opts[c]}", "lang": "en"}
    pool = GAME_CONTENT.get(game_type, GAME_CONTENT["riddle"])
    p, opts, c = random.choice(pool)
    return {"prompt": html.escape(p), "options": opts, "correct": c, "explanation": f"Answer: {opts[c]}", "lang": "en"}


async def _expire_game_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    sid = (context.job.data or {}).get("sid")
    sess = ACTIVE_SESSIONS.get(sid)
    if not sess or sess.get("done"):
        return
    _finish_session(sid, sess, "expired")
    if sess.get("type") == "battle" and not sess.get("started"):
        txt = f"⏰ {qui.small_caps('Battle Quiz Lobby Expired. No second player joined in time.')}"
    else:
        ans_esc = html.escape(str(sess["options"][sess["correct"]]))
        txt = f"⏰ {qui.bold_serif('Game Timed Out!')}\n✅ {qui.small_caps('Answer was:')} {qui.bold_serif(ans_esc)}"
    try:
        await context.bot.send_message(
            chat_id=sess["chat_id"],
            text=txt,
            parse_mode=ParseMode.HTML,
        )
    except Exception:
        pass


def _option_markup(sid: str, options: List[str], include_cancel: bool = True) -> InlineKeyboardMarkup:
    letters = ["A", "B", "C", "D"]
    rows = [
        [
            InlineKeyboardButton(f"{letters[0]}. {options[0][:28]}", callback_data=f"gm:ans:{sid}:0"),
            InlineKeyboardButton(f"{letters[1]}. {options[1][:28]}", callback_data=f"gm:ans:{sid}:1"),
        ],
        [
            InlineKeyboardButton(f"{letters[2]}. {options[2][:28]}", callback_data=f"gm:ans:{sid}:2"),
            InlineKeyboardButton(f"{letters[3]}. {options[3][:28]}", callback_data=f"gm:ans:{sid}:3"),
        ],
    ]
    if include_cancel:
        rows.append([InlineKeyboardButton("❌ Cancel", callback_data=f"gm:cancel:{sid}")])
    return InlineKeyboardMarkup(rows)


async def handle_game_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    data = query.data or ""
    parts = data.split(":")
    act = parts[1] if len(parts) > 1 else ""
    user = query.from_user
    chat = query.message.chat if query.message else None
    if not chat:
        await query.answer()
        return

    if act == "menu":
        await query.answer()
        await query.message.edit_text(
            games_menu_text(chat.id),
            parse_mode=ParseMode.HTML,
            reply_markup=games_menu_markup(chat.type == ChatType.PRIVATE),
        )
        return

    if act == "new":
        game_type = parts[2]
        if not qdb.get_setting("global_games_enabled", True):
            await query.answer("🔒 Mini-games are temporarily disabled by the owner.", show_alert=True)
            return
        if game_type in set(qdb.get_setting("disabled_games", [])):
            await query.answer("🔒 This game is disabled right now.", show_alert=True)
            return
        if chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
            grp = qdb.get_group(chat.id)
            if not int(grp.get("games_enabled", 1)):
                await query.answer("🔒 Mini-games are disabled in this group.", show_alert=True)
                return

        cooldown = int(qdb.get_setting("game_cooldown_seconds", 15))
        key = (chat.id, user.id)
        now = time.time()
        last = USER_COOLDOWNS.get(key, 0.0)
        if now - last < cooldown:
            await query.answer(f"⏳ Please wait {int(cooldown - (now - last))}s before starting another game.", show_alert=True)
            return
        USER_COOLDOWNS[key] = now

        # Battle Quiz (2-player multiplayer lobby)
        if game_type == "battle":
            if chat.type == ChatType.PRIVATE:
                await query.answer("⚔️ Battle Quiz is a group multiplayer game!", show_alert=True)
                return
            sid = uuid.uuid4().hex[:10]
            sess = {
                "id": sid,
                "chat_id": chat.id,
                "type": "battle",
                "lang": qdb.get_group_language(chat.id),
                "p1": user.id,
                "p1_name": user.first_name or "Player 1",
                "p2": 0,
                "p2_name": "",
                "done": False,
                "started": False,
                "options": [],
                "correct": 0,
                "answered": {},
                "created_at": time.time(),
                "expires_at": time.time() + 120,
            }
            _save_session(sess)
            if context.job_queue:
                context.job_queue.run_once(_expire_game_job, 120, data={"sid": sid})
            await query.answer("⚔️ Battle lobby created!")
            markup = InlineKeyboardMarkup([
                [InlineKeyboardButton("⚔️ Join Battle!", callback_data=f"gm:bjoin:{sid}")],
                [InlineKeyboardButton("❌ Cancel", callback_data=f"gm:cancel:{sid}")],
            ])
            await query.message.reply_text(
                f"◆ <b>BATTLE QUIZ — 2-PLAYER DUEL</b>\n"
                f"{qui.GOLD_LINE}\n"
                f"Challenger: <b>{html.escape(user.first_name or 'Player 1')}</b>\n"
                f"Language: <b>{qui.lang_label(qdb.get_group_language(chat.id))}</b>\n\n"
                "Waiting for a second player to tap <b>Join Battle!</b> (2 min lobby timeout)\n"
                f"Winner earns <b>+25 pts</b> &amp; <b>+{qdb.get_setting('xp_game_win', 25)} XP</b>.",
                parse_mode=ParseMode.HTML,
                reply_markup=markup,
            )
            return

        qdata = _build_question_for_game(chat.id, game_type)
        if not qdata:
            lang = qdb.get_group_language(chat.id) if chat.id < 0 else "en"
            msg = qui.LANG_NOTICES.get(lang, qui.LANG_NOTICES["en"])["missing"]
            await query.answer("⚠️ No questions in this group's language!", show_alert=True)
            await query.message.reply_text(msg)
            qdb.log_activity(0, chat.id, "missing_lang_questions", f"No active questions for lang={lang}")
            return

        sid = uuid.uuid4().hex[:10]
        timeout_s = 15 if game_type == "speed" else 45
        sess = {
            "id": sid,
            "chat_id": chat.id,
            "type": game_type,
            "host_id": user.id,
            "prompt": qdata["prompt"],
            "options": qdata["options"],
            "correct": qdata["correct"],
            "explanation": qdata["explanation"],
            "answered_users": set(),
            "done": False,
            "created_at": time.time(),
            "expires_at": time.time() + timeout_s,
        }
        _save_session(sess)
        label = next((g["label"] for g in GAME_DEFS if g["key"] == game_type), game_type.upper())
        await query.answer(f"Starting {label}!")
        await query.message.reply_text(
            f"◆ {qui.bold_serif(label)}  •  ⏱ {timeout_s}s\n"
            f"{qui.GOLD_LINE}\n\n"
            f"{qui.small_caps(qdata['prompt'])}\n\n"
            f"{qui.small_caps('First player to pick the correct answer wins!')}",
            parse_mode=ParseMode.HTML,
            reply_markup=_option_markup(sid, qdata["options"]),
        )
        if context.job_queue:
            context.job_queue.run_once(_expire_game_job, timeout_s, data={"sid": sid})
        return

    if act == "bjoin":
        sid = parts[2]
        sess = ACTIVE_SESSIONS.get(sid)
        if not sess or sess.get("done") or sess.get("started"):
            await query.answer("⌛ Battle lobby is no longer open.", show_alert=True)
            return
        if sess["chat_id"] != chat.id:
            await query.answer("⚠️ Cross-group interference blocked.", show_alert=True)
            return
        if user.id == sess["p1"]:
            await query.answer("😅 Wait for another player to join!", show_alert=True)
            return
        qdata = _build_question_for_game(chat.id, "battle")
        if not qdata:
            lang = qdb.get_group_language(chat.id)
            await query.answer(qui.LANG_NOTICES.get(lang, qui.LANG_NOTICES["en"])["missing"], show_alert=True)
            return
        sess["p2"] = user.id
        sess["p2_name"] = user.first_name or "Player 2"
        sess["started"] = True
        sess["options"] = qdata["options"]
        sess["correct"] = qdata["correct"]
        sess["explanation"] = qdata["explanation"]
        await query.answer("⚔️ Battle started!")
        await query.message.edit_text(
            f"◆ {qui.bold_serif('BATTLE QUIZ LIVE!')}\n"
            f"{qui.bold_serif(html.escape(sess['p1_name']))}  {qui.small_caps('vs')}  {qui.bold_serif(html.escape(sess['p2_name']))}\n"
            f"{qui.GOLD_LINE}\n\n"
            f"{qui.small_caps(qdata['prompt'])}\n\n"
            f"{qui.small_caps('First fighter to answer correctly wins!')}",
            parse_mode=ParseMode.HTML,
            reply_markup=_option_markup(sid, qdata["options"], include_cancel=False),
        )
        if context.job_queue:
            context.job_queue.run_once(_expire_game_job, 45, data={"sid": sid})
        return

    if act == "cancel":
        sid = parts[2]
        sess = ACTIVE_SESSIONS.get(sid)
        if not sess or sess.get("done"):
            await query.answer("Game already ended.", show_alert=True)
            return
        owner_id = sess.get("host_id") or sess.get("p1")
        if user.id != owner_id:
            await query.answer("Only the player who started this game can cancel it.", show_alert=True)
            return
        _finish_session(sid, sess, "cancelled")
        await query.answer("Game cancelled.")
        await query.message.edit_text("✖️ <b>Game Cancelled.</b>", parse_mode=ParseMode.HTML)
        return

    if act == "ans":
        sid, sel_idx = parts[2], int(parts[3])
        sess = ACTIVE_SESSIONS.get(sid)
        if not sess or sess.get("done"):
            await query.answer("⌛ This round has already finished.", show_alert=True)
            return
        if sess["chat_id"] != chat.id:
            await query.answer("⚠️ Cross-group interference blocked.", show_alert=True)
            return

        # Battle Quiz restricts participation to P1 & P2
        if sess["type"] == "battle":
            if user.id not in (sess["p1"], sess["p2"]):
                await query.answer("Only the two duelists can answer this Battle Quiz!", show_alert=True)
                return
            if user.id in sess["answered"]:
                await query.answer("You already answered!", show_alert=True)
                return
            sess["answered"][user.id] = sel_idx
            is_correct = sel_idx == sess["correct"]
            if is_correct:
                _finish_session(sid, sess, "completed")
                pts = 25
                xp = int(qdb.get_setting("xp_game_win", 25))
                res = qdb.record_game_result(
                    chat.id, "battle", user.id, [sess["p1"], sess["p2"]],
                    pts, xp, f"battle:{sid}", winner_name=user.first_name or "Player", is_multiplayer=True,
                )
                await query.answer(f"🏆 Victory! +{pts} pts & +{xp} XP!", show_alert=True)
                lvl_note = f"\n🎉 {qui.bold_serif('LEVEL UP!')} {qui.small_caps('Lv.')}{res['level_info']['level']} {qui.small_caps(res['level_info']['name'])}" if res["leveled_up"] else ""
                await query.message.edit_text(
                    f"◆ {qui.bold_serif('BATTLE QUIZ RESULT')}\n{qui.GOLD_LINE}\n"
                    f"🏆 {qui.small_caps('Winner:')} {qui.bold_serif(html.escape(user.first_name or 'Player'))} (+{pts} pts, +{xp} XP)\n"
                    f"✅ {qui.small_caps('Answer:')} {qui.bold_serif(html.escape(str(sess['options'][sess['correct']])))}\n"
                    f"{qui.small_caps(html.escape(sess.get('explanation') or ''))}{lvl_note}",
                    parse_mode=ParseMode.HTML,
                )
            elif len(sess["answered"]) >= 2:
                _finish_session(sid, sess, "draw")
                qdb.record_game_result(chat.id, "battle", 0, [sess["p1"], sess["p2"]], 0, 0, f"battle:{sid}", is_multiplayer=True)
                await query.answer("❌ Both players missed!", show_alert=True)
                await query.message.edit_text(
                    f"◆ {qui.bold_serif('BATTLE QUIZ — DRAW')}\n{qui.GOLD_LINE}\n"
                    f"{qui.small_caps('Neither player answered correctly.')}\n"
                    f"✅ {qui.small_caps('Answer:')} {qui.bold_serif(html.escape(str(sess['options'][sess['correct']])))}",
                    parse_mode=ParseMode.HTML,
                )
            else:
                await query.answer("❌ Wrong answer! Your opponent still has a chance.", show_alert=True)
            return

        # Standard / Speed / Puzzle / Movie / Riddle / Emoji games
        if user.id in sess["answered_users"]:
            await query.answer("You already tried this round!", show_alert=True)
            return
        sess["answered_users"].add(user.id)
        is_correct = sel_idx == sess["correct"]
        if is_correct:
            _finish_session(sid, sess, "completed")
            pts = 15 if sess["type"] == "speed" else 12
            xp = int(qdb.get_setting("xp_game_win", 25))
            res = qdb.record_game_result(
                chat.id, sess["type"], user.id, list(sess["answered_users"]),
                pts, xp, f"gm:{sid}", winner_name=user.first_name or "Player", is_multiplayer=False,
            )
            await query.answer(f"🎉 Correct! +{pts} pts & +{xp} XP!", show_alert=True)
            lvl_note = f"\n🎉 {qui.bold_serif('LEVEL UP!')} {qui.small_caps('Lv.')}{res['level_info']['level']} {qui.small_caps(res['level_info']['name'])}" if res["leveled_up"] else ""
            await query.message.edit_text(
                f"◆ {qui.bold_serif('ROUND WON!')}\n{qui.GOLD_LINE}\n"
                f"🏆 {qui.small_caps('Winner:')} {qui.bold_serif(html.escape(user.first_name or 'Player'))} (+{pts} pts, +{xp} XP)\n"
                f"✅ {qui.small_caps('Answer:')} {qui.bold_serif(html.escape(str(sess['options'][sess['correct']])))}\n"
                f"{qui.small_caps(html.escape(sess.get('explanation') or ''))}{lvl_note}",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🎮 Play Another Game", callback_data="gm:menu")]]),
            )
        else:
            await query.answer("❌ Wrong! Try a different round or let another player answer.", show_alert=True)
            if chat.type == ChatType.PRIVATE:
                _finish_session(sid, sess, "completed")
                qdb.record_game_result(chat.id, sess["type"], 0, [user.id], 0, 0, f"gm:{sid}")
                await query.message.edit_text(
                    f"❌ {qui.bold_serif('Wrong Answer!')}\n"
                    f"✅ {qui.small_caps('Correct:')} {qui.bold_serif(html.escape(str(sess['options'][sess['correct']])))}\n"
                    f"{qui.small_caps(html.escape(sess.get('explanation') or ''))}",
                    parse_mode=ParseMode.HTML,
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🎮 Try Again", callback_data="gm:menu")]]),
                )
