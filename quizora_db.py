# -*- coding: utf-8 -*-
"""
quizora_db.py — Safe, Versioned SQLite Migration, Backup & Persistence Layer
Extends QUIZORA's existing `quizora_extras.db` without deleting or resetting
any existing users, scores, quiz history, or reward history.
"""

from __future__ import annotations

import csv
import datetime
import io
import json
import os
import random
import shutil
import sqlite3
import threading
import time
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

from questions import LANGUAGE_ORDER, SEED_QUESTIONS, SUPPORTED_LANGUAGES
from questions_data_expand import VIRTUAL_POOL_SIZE, get_virtual_question

EXTRAS_DB_PATH = os.getenv("QUIZORA_DB_PATH", "quizora_extras.db")
BACKUP_DIR = os.getenv("QUIZORA_BACKUP_DIR", "backups")
DEFAULT_TZ = ZoneInfo("Asia/Kolkata")
_LOCK = threading.RLock()

# Configurable Level Thresholds (XP separate from permanent points)
DEFAULT_LEVELS: List[Dict[str, Any]] = [
    {"level": 1, "name": "Rookie", "min_xp": 0},
    {"level": 2, "name": "Beginner", "min_xp": 100},
    {"level": 3, "name": "Player", "min_xp": 250},
    {"level": 4, "name": "Skilled", "min_xp": 500},
    {"level": 5, "name": "Pro", "min_xp": 900},
    {"level": 6, "name": "Expert", "min_xp": 1400},
    {"level": 7, "name": "Master", "min_xp": 2100},
    {"level": 8, "name": "Champion", "min_xp": 3000},
    {"level": 9, "name": "Legend", "min_xp": 4200},
    {"level": 10, "name": "Grandmaster", "min_xp": 6000},
]

DEFAULT_SETTINGS: Dict[str, Any] = {
    "quiz_interval_seconds": 900,      # 15 minutes default
    "poll_anonymous": True,            # True = hide voters & show percentage only
    "min_interval_seconds": 300,       # 5 min floor for group admins
    "max_interval_seconds": 7200,      # 2 hr ceiling for group admins
    "correct_points": 10,
    "wrong_points": 0,
    "daily_reward_points": 25,
    "welcome_bonus_points": 50,
    "xp_correct_quiz": 15,
    "xp_wrong_quiz": 2,
    "xp_daily_claim": 20,
    "xp_game_win": 25,
    "xp_game_play": 5,
    "xp_challenge_complete": 40,
    "streak_bonus_every": 3,
    "streak_bonus_points": 15,
    "game_cooldown_seconds": 15,
    "tournament_duration_days": 7,
    "tournament_winner_points": 200,
    "tournament_winner_xp": 150,
    "global_quizzes_enabled": True,
    "global_games_enabled": True,
    "disabled_games": [],
    "level_thresholds": DEFAULT_LEVELS,
}

ACHIEVEMENT_DEFS: List[Dict[str, Any]] = [
    {"key": "first_game", "name": "First Game", "icon": "🎮", "desc": "Play your first mini game", "metric": "games_played", "target": 1, "pts": 10, "xp": 15},
    {"key": "first_correct", "name": "First Correct Answer", "icon": "✨", "desc": "Answer 1 quiz question correctly", "metric": "total_correct", "target": 1, "pts": 10, "xp": 15},
    {"key": "quiz_master", "name": "Quiz Master", "icon": "🎓", "desc": "Answer 25 quizzes correctly", "metric": "total_correct", "target": 25, "pts": 50, "xp": 60},
    {"key": "correct_10", "name": "10 Correct Answers", "icon": "🔥", "desc": "Reach 10 correct answers", "metric": "total_correct", "target": 10, "pts": 25, "xp": 30},
    {"key": "correct_50", "name": "50 Correct Answers", "icon": "⚡", "desc": "Reach 50 correct answers", "metric": "total_correct", "target": 50, "pts": 100, "xp": 100},
    {"key": "correct_100", "name": "100 Correct Answers", "icon": "👑", "desc": "Reach 100 correct answers", "metric": "total_correct", "target": 100, "pts": 250, "xp": 200},
    {"key": "streak_master", "name": "Daily Streak Master", "icon": "📅", "desc": "Reach a 7-day daily reward streak", "metric": "best_daily_streak", "target": 7, "pts": 75, "xp": 80},
    {"key": "tournament_winner", "name": "Tournament Winner", "icon": "🏆", "desc": "Win a weekly group tournament", "metric": "tournament_wins", "target": 1, "pts": 100, "xp": 120},
    {"key": "word_expert", "name": "Word Puzzle Expert", "icon": "🔤", "desc": "Win 5 Word Puzzle games", "metric": "word_wins", "target": 5, "pts": 40, "xp": 50},
    {"key": "speed_champion", "name": "Speed Champion", "icon": "⏱", "desc": "Win 5 Speed Challenge games", "metric": "speed_wins", "target": 5, "pts": 40, "xp": 50},
    {"key": "multiplayer_champ", "name": "Multiplayer Champion", "icon": "⚔️", "desc": "Win 3 Battle Quiz matches", "metric": "battle_wins", "target": 3, "pts": 60, "xp": 75},
    {"key": "grandmaster", "name": "Grandmaster", "icon": "💎", "desc": "Reach Level 10 (Grandmaster)", "metric": "level", "target": 10, "pts": 500, "xp": 0},
]

DAILY_CHALLENGE_DEFS: List[Dict[str, Any]] = [
    {"key": "gk_5", "title": "Answer 5 GK questions", "metric": "gk_answered", "target": 5, "pts": 30, "xp": 40},
    {"key": "riddle_3", "title": "Solve 3 riddles", "metric": "riddles_won", "target": 3, "pts": 35, "xp": 45},
    {"key": "multi_1", "title": "Win 1 multiplayer game", "metric": "multi_won", "target": 1, "pts": 40, "xp": 50},
    {"key": "correct_5", "title": "Get 5 correct answers", "metric": "correct_today", "target": 5, "pts": 30, "xp": 40},
    {"key": "speed_1", "title": "Complete a speed challenge", "metric": "speed_done", "target": 1, "pts": 25, "xp": 35},
]


def now_ts() -> int:
    return int(time.time())


def today_ist() -> str:
    return datetime.datetime.now(DEFAULT_TZ).strftime("%Y-%m-%d")


def week_key_ist(dt: Optional[datetime.datetime] = None) -> str:
    d = dt or datetime.datetime.now(DEFAULT_TZ)
    iso = d.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(EXTRAS_DB_PATH, check_same_thread=False, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def backup_database(reason: str = "manual") -> List[str]:
    """Create atomic SQLite backups of QUIZORA DB(s) inside BACKUP_DIR."""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = datetime.datetime.now(DEFAULT_TZ).strftime("%Y%m%d_%H%M%S")
    created: List[str] = []

    candidates = {EXTRAS_DB_PATH}
    for extra in ("quizora.db", "bot.db", "database.db"):
        if os.path.exists(extra):
            candidates.add(extra)

    with _LOCK:
        for src in sorted(candidates):
            if not os.path.exists(src) or os.path.getsize(src) == 0:
                continue
            base = os.path.splitext(os.path.basename(src))[0]
            dest = os.path.join(BACKUP_DIR, f"{base}_{stamp}_{reason}.bak.db")
            try:
                src_conn = sqlite3.connect(src)
                dst_conn = sqlite3.connect(dest)
                src_conn.backup(dst_conn)
                dst_conn.close()
                src_conn.close()
                created.append(dest)
            except Exception:
                shutil.copy2(src, dest)
                created.append(dest)
    return created


def list_backups() -> List[Dict[str, Any]]:
    if not os.path.isdir(BACKUP_DIR):
        return []
    items = []
    for name in sorted(os.listdir(BACKUP_DIR), reverse=True):
        if name.endswith(".bak.db"):
            path = os.path.join(BACKUP_DIR, name)
            items.append({
                "name": name,
                "path": path,
                "size_kb": round(os.path.getsize(path) / 1024, 1),
                "mtime": int(os.path.getmtime(path)),
            })
    return items[:20]


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_and_migrate() -> Dict[str, Any]:
    """
    Backup existing DB files (if present) and run safe, idempotent, versioned migrations.
    Preserves all legacy `user_extras` and `group_counters` records.
    """
    backups_made: List[str] = []
    if os.path.exists(EXTRAS_DB_PATH) and os.path.getsize(EXTRAS_DB_PATH) > 0:
        backups_made = backup_database("pre_migration")

    applied: List[int] = []
    with _LOCK:
        conn = _connect()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    applied_at INTEGER NOT NULL
                )
                """
            )
            done_versions = {
                int(r["version"]) for r in conn.execute("SELECT version FROM schema_migrations").fetchall()
            }

            # Migration 1: Legacy-compatible base tables (user_extras, group_counters)
            if 1 not in done_versions:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS user_extras (
                        user_id INTEGER PRIMARY KEY,
                        username TEXT,
                        first_name TEXT,
                        dm_started INTEGER DEFAULT 0,
                        welcome_claimed INTEGER DEFAULT 0,
                        bonus_points INTEGER DEFAULT 0,
                        solo_points INTEGER DEFAULT 0,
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
                conn.execute(
                    "INSERT INTO schema_migrations (version, name, applied_at) VALUES (1, 'base_legacy_compat', ?)",
                    (now_ts(),),
                )
                applied.append(1)

            # Migration 2: Safe additive columns on user_extras (zero data loss)
            if 2 not in done_versions:
                new_cols = [
                    ("quiz_points", "INTEGER DEFAULT 0"),
                    ("game_points", "INTEGER DEFAULT 0"),
                    ("tournament_bonus_points", "INTEGER DEFAULT 0"),
                    ("xp", "INTEGER DEFAULT 0"),
                    ("level", "INTEGER DEFAULT 1"),
                    ("total_wrong", "INTEGER DEFAULT 0"),
                    ("games_played", "INTEGER DEFAULT 0"),
                    ("games_won", "INTEGER DEFAULT 0"),
                    ("daily_streak", "INTEGER DEFAULT 0"),
                    ("best_daily_streak", "INTEGER DEFAULT 0"),
                    ("last_daily_date", "TEXT DEFAULT ''"),
                    ("rewards_claimed", "INTEGER DEFAULT 0"),
                    ("tournament_wins", "INTEGER DEFAULT 0"),
                    ("word_wins", "INTEGER DEFAULT 0"),
                    ("speed_wins", "INTEGER DEFAULT 0"),
                    ("battle_wins", "INTEGER DEFAULT 0"),
                    ("private_lang", "TEXT DEFAULT 'en'"),
                    ("last_active_ts", "INTEGER DEFAULT 0"),
                    ("is_active", "INTEGER DEFAULT 1"),
                ]
                for col, defn in new_cols:
                    _ensure_column(conn, "user_extras", col, defn)
                conn.execute(
                    "INSERT INTO schema_migrations (version, name, applied_at) VALUES (2, 'extend_user_extras', ?)",
                    (now_ts(),),
                )
                applied.append(2)

            # Migration 3: Full multilingual platform schema
            if 3 not in done_versions:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS q_bot_settings (
                        key TEXT PRIMARY KEY,
                        value_json TEXT NOT NULL,
                        updated_at INTEGER NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS q_groups (
                        chat_id INTEGER PRIMARY KEY,
                        title TEXT DEFAULT 'Telegram Group',
                        chat_type TEXT DEFAULT 'supergroup',
                        member_count INTEGER DEFAULT 0,
                        access_status TEXT DEFAULT 'active',
                        language TEXT DEFAULT 'en',
                        auto_quiz_enabled INTEGER DEFAULT 1,
                        games_enabled INTEGER DEFAULT 1,
                        daily_challenges_enabled INTEGER DEFAULT 1,
                        welcome_enabled INTEGER DEFAULT 1,
                        quiz_interval_seconds INTEGER DEFAULT 900,
                        total_quizzes INTEGER DEFAULT 0,
                        total_answers INTEGER DEFAULT 0,
                        last_poll_id TEXT DEFAULT '',
                        last_poll_msg_id INTEGER DEFAULT 0,
                        last_lb_msg_id INTEGER DEFAULT 0,
                        last_quiz_ts INTEGER DEFAULT 0,
                        next_quiz_ts INTEGER DEFAULT 0,
                        last_activity_ts INTEGER DEFAULT 0,
                        registered_ts INTEGER DEFAULT 0,
                        missing_lang_notified_ts INTEGER DEFAULT 0
                    );

                    CREATE TABLE IF NOT EXISTS q_group_members (
                        chat_id INTEGER NOT NULL,
                        user_id INTEGER NOT NULL,
                        group_points INTEGER DEFAULT 0,
                        group_xp INTEGER DEFAULT 0,
                        correct_answers INTEGER DEFAULT 0,
                        wrong_answers INTEGER DEFAULT 0,
                        games_played INTEGER DEFAULT 0,
                        games_won INTEGER DEFAULT 0,
                        last_active_ts INTEGER DEFAULT 0,
                        joined_ts INTEGER DEFAULT 0,
                        PRIMARY KEY (chat_id, user_id)
                    );

                    CREATE TABLE IF NOT EXISTS q_questions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        lang TEXT NOT NULL,
                        question TEXT NOT NULL,
                        options_json TEXT NOT NULL,
                        correct_index INTEGER NOT NULL,
                        explanation TEXT NOT NULL DEFAULT '',
                        category TEXT NOT NULL DEFAULT 'General',
                        difficulty TEXT NOT NULL DEFAULT 'Easy',
                        is_active INTEGER NOT NULL DEFAULT 1,
                        used_count INTEGER NOT NULL DEFAULT 0,
                        created_at INTEGER NOT NULL,
                        UNIQUE (lang, question)
                    );

                    CREATE TABLE IF NOT EXISTS q_question_usage (
                        chat_id INTEGER NOT NULL,
                        question_id INTEGER NOT NULL,
                        lang TEXT NOT NULL,
                        used_at INTEGER NOT NULL,
                        PRIMARY KEY (chat_id, question_id)
                    );

                    CREATE TABLE IF NOT EXISTS q_polls (
                        poll_id TEXT PRIMARY KEY,
                        chat_id INTEGER NOT NULL,
                        question_id INTEGER,
                        lang TEXT NOT NULL,
                        correct_index INTEGER NOT NULL,
                        explanation TEXT DEFAULT '',
                        poll_msg_id INTEGER DEFAULT 0,
                        lb_msg_id INTEGER DEFAULT 0,
                        opened_at INTEGER NOT NULL,
                        closes_at INTEGER NOT NULL,
                        closed INTEGER DEFAULT 0,
                        mode TEXT DEFAULT 'poll'
                    );

                    CREATE TABLE IF NOT EXISTS q_poll_answers (
                        poll_id TEXT NOT NULL,
                        user_id INTEGER NOT NULL,
                        chat_id INTEGER NOT NULL,
                        selected_option INTEGER NOT NULL,
                        is_correct INTEGER NOT NULL,
                        points_awarded INTEGER DEFAULT 0,
                        xp_awarded INTEGER DEFAULT 0,
                        answered_at INTEGER NOT NULL,
                        PRIMARY KEY (poll_id, user_id)
                    );

                    CREATE TABLE IF NOT EXISTS q_xp_events (
                        event_key TEXT PRIMARY KEY,
                        user_id INTEGER NOT NULL,
                        xp_delta INTEGER NOT NULL,
                        source TEXT NOT NULL,
                        created_at INTEGER NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS q_rewards_log (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        reward_type TEXT NOT NULL,
                        reward_date TEXT DEFAULT '',
                        points INTEGER NOT NULL,
                        xp INTEGER NOT NULL,
                        meta_json TEXT DEFAULT '{}',
                        created_at INTEGER NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS q_daily_claims (
                        user_id INTEGER NOT NULL,
                        reward_date TEXT NOT NULL,
                        points INTEGER NOT NULL,
                        streak_after INTEGER NOT NULL,
                        claimed_at INTEGER NOT NULL,
                        PRIMARY KEY (user_id, reward_date)
                    );

                    CREATE TABLE IF NOT EXISTS q_daily_challenges (
                        user_id INTEGER NOT NULL,
                        challenge_date TEXT NOT NULL,
                        challenge_key TEXT NOT NULL,
                        progress INTEGER DEFAULT 0,
                        completed INTEGER DEFAULT 0,
                        rewarded INTEGER DEFAULT 0,
                        updated_at INTEGER NOT NULL,
                        PRIMARY KEY (user_id, challenge_date, challenge_key)
                    );

                    CREATE TABLE IF NOT EXISTS q_achievements (
                        user_id INTEGER NOT NULL,
                        badge_key TEXT NOT NULL,
                        unlocked_at INTEGER NOT NULL,
                        PRIMARY KEY (user_id, badge_key)
                    );

                    CREATE TABLE IF NOT EXISTS q_tournaments (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        chat_id INTEGER NOT NULL,
                        week_key TEXT NOT NULL,
                        started_at INTEGER NOT NULL,
                        ends_at INTEGER NOT NULL,
                        status TEXT DEFAULT 'active',
                        winner_user_id INTEGER DEFAULT 0,
                        winner_name TEXT DEFAULT '',
                        winner_score INTEGER DEFAULT 0,
                        UNIQUE (chat_id, week_key)
                    );

                    CREATE TABLE IF NOT EXISTS q_tournament_scores (
                        tournament_id INTEGER NOT NULL,
                        user_id INTEGER NOT NULL,
                        display_name TEXT DEFAULT 'Player',
                        score INTEGER DEFAULT 0,
                        wins INTEGER DEFAULT 0,
                        updated_at INTEGER NOT NULL,
                        PRIMARY KEY (tournament_id, user_id)
                    );

                    CREATE TABLE IF NOT EXISTS q_game_sessions (
                        session_id TEXT PRIMARY KEY,
                        chat_id INTEGER NOT NULL,
                        game_type TEXT NOT NULL,
                        lang TEXT DEFAULT 'en',
                        host_id INTEGER NOT NULL,
                        state_json TEXT NOT NULL,
                        status TEXT DEFAULT 'active',
                        created_at INTEGER NOT NULL,
                        expires_at INTEGER NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS q_game_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        chat_id INTEGER NOT NULL,
                        game_type TEXT NOT NULL,
                        winner_id INTEGER DEFAULT 0,
                        participants_json TEXT DEFAULT '[]',
                        points_awarded INTEGER DEFAULT 0,
                        xp_awarded INTEGER DEFAULT 0,
                        created_at INTEGER NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS q_activity_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        actor_id INTEGER DEFAULT 0,
                        chat_id INTEGER DEFAULT 0,
                        event_type TEXT NOT NULL,
                        detail TEXT NOT NULL,
                        created_at INTEGER NOT NULL
                    );

                    CREATE INDEX IF NOT EXISTS idx_q_questions_lang_active ON q_questions(lang, is_active);
                    CREATE INDEX IF NOT EXISTS idx_q_group_members_rank ON q_group_members(chat_id, group_points DESC);
                    CREATE INDEX IF NOT EXISTS idx_q_activity_created ON q_activity_logs(created_at DESC);
                    CREATE INDEX IF NOT EXISTS idx_q_polls_chat_closed ON q_polls(chat_id, closed);
                    """
                )
                conn.execute(
                    "INSERT INTO schema_migrations (version, name, applied_at) VALUES (3, 'multilingual_platform_schema', ?)",
                    (now_ts(),),
                )
                applied.append(3)

            # Seed default settings idempotently
            for k, v in DEFAULT_SETTINGS.items():
                conn.execute(
                    "INSERT OR IGNORE INTO q_bot_settings (key, value_json, updated_at) VALUES (?, ?, ?)",
                    (k, json.dumps(v), now_ts()),
                )

            # Seed strict 6-language question bank idempotently (batched for fast 10k+ startup)
            ts = now_ts()
            batch = [
                (lang, q.strip(), json.dumps(opts, ensure_ascii=False), idx, exp.strip(), cat.strip(), diff.strip(), ts)
                for lang, q, opts, idx, exp, cat, diff in SEED_QUESTIONS
                if lang in SUPPORTED_LANGUAGES and len(opts) == 4 and 0 <= idx <= 3
            ]
            conn.executemany(
                """
                INSERT OR IGNORE INTO q_questions
                    (lang, question, options_json, correct_index, explanation, category, difficulty, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                batch,
            )

            conn.commit()
        finally:
            conn.close()

    return {"backups": backups_made, "migrations_applied": applied}


# ===========================================================================
# SETTINGS & LOGS
# ===========================================================================
def get_setting(key: str, default: Any = None) -> Any:
    with _LOCK:
        conn = _connect()
        row = conn.execute("SELECT value_json FROM q_bot_settings WHERE key=?", (key,)).fetchone()
        conn.close()
    if row is None:
        return DEFAULT_SETTINGS.get(key, default)
    try:
        return json.loads(row["value_json"])
    except Exception:
        return DEFAULT_SETTINGS.get(key, default)


def set_setting(key: str, value: Any, actor_id: int = 0) -> None:
    with _LOCK:
        conn = _connect()
        conn.execute(
            """
            INSERT INTO q_bot_settings (key, value_json, updated_at) VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json, updated_at=excluded.updated_at
            """,
            (key, json.dumps(value), now_ts()),
        )
        conn.commit()
        conn.close()
    log_activity(actor_id, 0, "setting_change", f"{key} updated")


def log_activity(actor_id: int, chat_id: int, event_type: str, detail: str) -> None:
    safe_detail = str(detail or "")[:400]
    with _LOCK:
        conn = _connect()
        conn.execute(
            "INSERT INTO q_activity_logs (actor_id, chat_id, event_type, detail, created_at) VALUES (?, ?, ?, ?, ?)",
            (int(actor_id or 0), int(chat_id or 0), str(event_type)[:60], safe_detail, now_ts()),
        )
        conn.commit()
        conn.close()


def get_activity_logs(limit: int = 20) -> List[Dict[str, Any]]:
    with _LOCK:
        conn = _connect()
        rows = conn.execute(
            "SELECT * FROM q_activity_logs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        conn.close()
    return [dict(r) for r in rows]


# ===========================================================================
# LEVELS & XP (SEPARATE FROM PERMANENT POINTS)
# ===========================================================================
def get_level_thresholds() -> List[Dict[str, Any]]:
    raw = get_setting("level_thresholds", DEFAULT_LEVELS)
    if not isinstance(raw, list) or not raw:
        return DEFAULT_LEVELS
    return sorted(raw, key=lambda x: int(x.get("min_xp", 0)))


def calc_level_info(xp: int) -> Dict[str, Any]:
    thresholds = get_level_thresholds()
    cur = thresholds[0]
    nxt = None
    for idx, t in enumerate(thresholds):
        if xp >= int(t["min_xp"]):
            cur = t
            nxt = thresholds[idx + 1] if idx + 1 < len(thresholds) else None
    cur_min = int(cur["min_xp"])
    if nxt:
        span = max(1, int(nxt["min_xp"]) - cur_min)
        prog = max(0, min(100, round(((xp - cur_min) / span) * 100)))
        xp_needed = max(0, int(nxt["min_xp"]) - xp)
    else:
        prog = 100
        xp_needed = 0
    return {
        "level": int(cur["level"]),
        "name": str(cur["name"]),
        "xp": xp,
        "xp_needed": xp_needed,
        "next_name": str(nxt["name"]) if nxt else "MAX",
        "progress_pct": prog,
    }


def total_user_points(row: Dict[str, Any]) -> int:
    return (
        int(row.get("bonus_points") or 0)
        + int(row.get("solo_points") or 0)
        + int(row.get("quiz_points") or 0)
        + int(row.get("game_points") or 0)
        + int(row.get("tournament_bonus_points") or 0)
    )


# ===========================================================================
# USERS & PROFILES
# ===========================================================================
def ensure_user(user_id: int, username: Optional[str] = None, first_name: Optional[str] = None) -> Dict[str, Any]:
    ts = now_ts()
    with _LOCK:
        conn = _connect()
        row = conn.execute("SELECT * FROM user_extras WHERE user_id=?", (user_id,)).fetchone()
        if row is None:
            conn.execute(
                """
                INSERT INTO user_extras (user_id, username, first_name, joined_ts, last_active_ts, is_active)
                VALUES (?, ?, ?, ?, ?, 1)
                """,
                (user_id, username, first_name or "Player", ts, ts),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM user_extras WHERE user_id=?", (user_id,)).fetchone()
        else:
            conn.execute(
                """
                UPDATE user_extras
                SET username = COALESCE(?, username),
                    first_name = COALESCE(?, first_name),
                    last_active_ts = ?,
                    is_active = 1
                WHERE user_id = ?
                """,
                (username, first_name, ts, user_id),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM user_extras WHERE user_id=?", (user_id,)).fetchone()
        conn.close()
    return dict(row)


def mark_dm_started(user_id: int, username: Optional[str], first_name: Optional[str]) -> bool:
    ensure_user(user_id, username, first_name)
    welcome_pts = int(get_setting("welcome_bonus_points", 50))
    ts = now_ts()
    with _LOCK:
        conn = _connect()
        row = conn.execute("SELECT dm_started, welcome_claimed FROM user_extras WHERE user_id=?", (user_id,)).fetchone()
        newly = False
        if row and int(row["welcome_claimed"]) == 0:
            conn.execute(
                """
                UPDATE user_extras
                SET dm_started=1, welcome_claimed=1, bonus_points=bonus_points+?,
                    rewards_claimed=rewards_claimed+1,
                    joined_ts=CASE WHEN joined_ts=0 THEN ? ELSE joined_ts END
                WHERE user_id=?
                """,
                (welcome_pts, ts, user_id),
            )
            conn.execute(
                "INSERT INTO q_rewards_log (user_id, reward_type, reward_date, points, xp, created_at) VALUES (?, 'welcome', ?, ?, 0, ?)",
                (user_id, today_ist(), welcome_pts, ts),
            )
            newly = True
        else:
            conn.execute("UPDATE user_extras SET dm_started=1 WHERE user_id=?", (user_id,))
        conn.commit()
        conn.close()
    if newly:
        log_activity(user_id, 0, "welcome_bonus", f"Claimed +{welcome_pts} welcome bonus")
    return newly


def has_dm(user_id: int) -> bool:
    with _LOCK:
        conn = _connect()
        row = conn.execute("SELECT dm_started FROM user_extras WHERE user_id=?", (user_id,)).fetchone()
        conn.close()
    return bool(row and int(row["dm_started"]) == 1)


def set_private_lang(user_id: int, lang: str) -> bool:
    """Sets user's independent PRIVATE interface preference. Never modifies any group language."""
    if lang not in SUPPORTED_LANGUAGES:
        return False
    ensure_user(user_id)
    with _LOCK:
        conn = _connect()
        conn.execute("UPDATE user_extras SET private_lang=? WHERE user_id=?", (lang, user_id))
        conn.commit()
        conn.close()
    return True


def award_xp(user_id: int, xp_delta: int, source: str, event_key: str, chat_id: Optional[int] = None) -> Dict[str, Any]:
    """Idempotent XP grant. Duplicate event_key is rejected cleanly."""
    if xp_delta <= 0:
        return {"granted": False, "leveled_up": False, "level_info": calc_level_info(int(ensure_user(user_id)["xp"]))}
    ensure_user(user_id)
    with _LOCK:
        conn = _connect()
        cur = conn.execute(
            "INSERT OR IGNORE INTO q_xp_events (event_key, user_id, xp_delta, source, created_at) VALUES (?, ?, ?, ?, ?)",
            (event_key, user_id, xp_delta, source, now_ts()),
        )
        if cur.rowcount == 0:
            row = conn.execute("SELECT xp FROM user_extras WHERE user_id=?", (user_id,)).fetchone()
            conn.close()
            return {"granted": False, "leveled_up": False, "level_info": calc_level_info(int(row["xp"]))}

        row = conn.execute("SELECT xp, level FROM user_extras WHERE user_id=?", (user_id,)).fetchone()
        old_lvl = int(row["level"] or 1)
        new_xp = int(row["xp"] or 0) + xp_delta
        info = calc_level_info(new_xp)
        conn.execute("UPDATE user_extras SET xp=?, level=? WHERE user_id=?", (new_xp, info["level"], user_id))
        if chat_id is not None:
            conn.execute(
                "INSERT OR IGNORE INTO q_group_members (chat_id, user_id, joined_ts, last_active_ts) VALUES (?, ?, ?, ?)",
                (chat_id, user_id, now_ts(), now_ts()),
            )
            conn.execute(
                "UPDATE q_group_members SET group_xp=group_xp+?, last_active_ts=? WHERE chat_id=? AND user_id=?",
                (xp_delta, now_ts(), chat_id, user_id),
            )
        conn.commit()
        conn.close()

    leveled_up = info["level"] > old_lvl
    if leveled_up and info["level"] >= 10:
        check_and_unlock_achievements(user_id)
    return {"granted": True, "leveled_up": leveled_up, "old_level": old_lvl, "level_info": info}


def get_full_profile(user_id: int, chat_id: Optional[int] = None) -> Dict[str, Any]:
    u = ensure_user(user_id)
    pts = total_user_points(u)
    lvl = calc_level_info(int(u.get("xp") or 0))
    attempts = int(u.get("total_attempts") or 0)
    correct = int(u.get("total_correct") or 0)
    wrong = int(u.get("total_wrong") or max(0, attempts - correct))
    acc = round((correct / attempts) * 100, 1) if attempts > 0 else 0.0

    with _LOCK:
        conn = _connect()
        all_rows = conn.execute(
            "SELECT user_id, (bonus_points + solo_points + quiz_points + game_points + tournament_bonus_points) AS pts, xp FROM user_extras ORDER BY pts DESC, xp DESC, user_id ASC"
        ).fetchall()
        global_rank = next((i + 1 for i, r in enumerate(all_rows) if int(r["user_id"]) == user_id), len(all_rows) or 1)

        group_rank = None
        group_pts = 0
        group_xp = 0
        if chat_id is not None:
            g_rows = conn.execute(
                "SELECT user_id, group_points, group_xp FROM q_group_members WHERE chat_id=? ORDER BY group_points DESC, group_xp DESC",
                (chat_id,),
            ).fetchall()
            for i, r in enumerate(g_rows, 1):
                if int(r["user_id"]) == user_id:
                    group_rank = i
                    group_pts = int(r["group_points"])
                    group_xp = int(r["group_xp"])
                    break
        unlocked = {
            r["badge_key"]: int(r["unlocked_at"])
            for r in conn.execute("SELECT badge_key, unlocked_at FROM q_achievements WHERE user_id=?", (user_id,)).fetchall()
        }
        conn.close()

    return {
        **u,
        "total_points": pts,
        "level_info": lvl,
        "global_rank": global_rank,
        "total_players": len(all_rows),
        "group_rank": group_rank,
        "group_points": group_pts,
        "group_xp": group_xp,
        "total_wrong": wrong,
        "accuracy": acc,
        "unlocked_badges": unlocked,
    }


def search_users(query: str, limit: int = 15) -> List[Dict[str, Any]]:
    q = (query or "").strip().lstrip("@")
    with _LOCK:
        conn = _connect()
        if q.isdigit():
            rows = conn.execute("SELECT * FROM user_extras WHERE user_id=?", (int(q),)).fetchall()
        else:
            like = f"%{q}%"
            rows = conn.execute(
                "SELECT * FROM user_extras WHERE username LIKE ? OR first_name LIKE ? ORDER BY last_active_ts DESC LIMIT ?",
                (like, like, limit),
            ).fetchall()
        conn.close()
    res = []
    for r in rows:
        d = dict(r)
        d["total_points"] = total_user_points(d)
        res.append(d)
    return res


def get_member_history_summary(user_id: int) -> Dict[str, Any]:
    with _LOCK:
        conn = _connect()
        polls = conn.execute(
            "SELECT COUNT(*) AS n, SUM(is_correct) AS ok FROM q_poll_answers WHERE user_id=?",
            (user_id,),
        ).fetchone()
        recent_games = conn.execute(
            "SELECT game_type, winner_id, points_awarded, created_at FROM q_game_history WHERE participants_json LIKE ? ORDER BY id DESC LIMIT 5",
            (f"%{user_id}%",),
        ).fetchall()
        rewards = conn.execute(
            "SELECT reward_type, points, xp, created_at FROM q_rewards_log WHERE user_id=? ORDER BY id DESC LIMIT 5",
            (user_id,),
        ).fetchall()
        group_ranks = conn.execute(
            """
            SELECT g.title, gm.chat_id, gm.group_points, gm.group_xp, gm.correct_answers
            FROM q_group_members gm
            LEFT JOIN q_groups g ON g.chat_id = gm.chat_id
            WHERE gm.user_id = ?
            ORDER BY gm.group_points DESC LIMIT 10
            """,
            (user_id,),
        ).fetchall()
        conn.close()
    return {
        "poll_answers": int(polls["n"] or 0),
        "poll_correct": int(polls["ok"] or 0),
        "recent_games": [dict(r) for r in recent_games],
        "recent_rewards": [dict(r) for r in rewards],
        "group_ranks": [dict(r) for r in group_ranks],
    }


# ===========================================================================
# GROUPS & STRICT PER-GROUP LANGUAGE
# ===========================================================================
def register_group(chat_id: int, title: Optional[str] = None, chat_type: str = "supergroup", member_count: Optional[int] = None) -> Dict[str, Any]:
    ts = now_ts()
    default_interval = int(get_setting("quiz_interval_seconds", 900))
    with _LOCK:
        conn = _connect()
        row = conn.execute("SELECT * FROM q_groups WHERE chat_id=?", (chat_id,)).fetchone()
        if row is None:
            conn.execute(
                """
                INSERT INTO q_groups (chat_id, title, chat_type, member_count, access_status, language, quiz_interval_seconds, registered_ts, last_activity_ts)
                VALUES (?, ?, ?, ?, 'active', 'en', ?, ?, ?)
                """,
                (chat_id, title or "Telegram Group", chat_type, member_count or 0, default_interval, ts, ts),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM q_groups WHERE chat_id=?", (chat_id,)).fetchone()
        else:
            conn.execute(
                """
                UPDATE q_groups
                SET title = COALESCE(?, title),
                    chat_type = COALESCE(?, chat_type),
                    member_count = CASE WHEN ? IS NOT NULL THEN ? ELSE member_count END,
                    access_status = 'active',
                    last_activity_ts = ?
                WHERE chat_id = ?
                """,
                (title, chat_type, member_count, member_count, ts, chat_id),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM q_groups WHERE chat_id=?", (chat_id,)).fetchone()
        conn.close()
    return dict(row)


def get_group(chat_id: int) -> Dict[str, Any]:
    return register_group(chat_id)


def get_group_language(chat_id: int) -> str:
    g = get_group(chat_id)
    lang = str(g.get("language") or "en")
    return lang if lang in SUPPORTED_LANGUAGES else "en"


def set_group_language(chat_id: int, lang: str, actor_id: int) -> bool:
    if lang not in SUPPORTED_LANGUAGES:
        return False
    register_group(chat_id)
    with _LOCK:
        conn = _connect()
        conn.execute("UPDATE q_groups SET language=?, missing_lang_notified_ts=0 WHERE chat_id=?", (lang, chat_id))
        conn.commit()
        conn.close()
    log_activity(actor_id, chat_id, "group_lang_change", f"Group language set to {lang}")
    return True


def update_group_field(chat_id: int, field: str, value: Any, actor_id: int = 0) -> None:
    allowed = {
        "auto_quiz_enabled", "games_enabled", "daily_challenges_enabled",
        "welcome_enabled", "quiz_interval_seconds", "access_status",
        "member_count", "last_poll_id", "last_poll_msg_id", "last_lb_msg_id",
        "last_quiz_ts", "next_quiz_ts", "missing_lang_notified_ts", "title",
    }
    if field not in allowed:
        raise ValueError(f"Disallowed group field: {field}")
    register_group(chat_id)
    with _LOCK:
        conn = _connect()
        conn.execute(f"UPDATE q_groups SET {field}=? WHERE chat_id=?", (value, chat_id))
        conn.commit()
        conn.close()
    if field in ("auto_quiz_enabled", "games_enabled", "welcome_enabled", "daily_challenges_enabled", "quiz_interval_seconds", "access_status"):
        log_activity(actor_id, chat_id, "group_setting", f"{field}={value}")


def list_groups() -> List[Dict[str, Any]]:
    with _LOCK:
        conn = _connect()
        rows = conn.execute(
            """
            SELECT g.*,
                   (SELECT COUNT(*) FROM q_group_members gm WHERE gm.chat_id = g.chat_id) AS participants
            FROM q_groups g
            ORDER BY g.last_activity_ts DESC
            """
        ).fetchall()
        conn.close()
    return [dict(r) for r in rows]


def get_group_members(chat_id: int, limit: int = 20) -> List[Dict[str, Any]]:
    with _LOCK:
        conn = _connect()
        rows = conn.execute(
            """
            SELECT gm.*, u.first_name, u.username, u.level, u.xp
            FROM q_group_members gm
            LEFT JOIN user_extras u ON u.user_id = gm.user_id
            WHERE gm.chat_id = ?
            ORDER BY gm.group_points DESC, gm.group_xp DESC
            LIMIT ?
            """,
            (chat_id, limit),
        ).fetchall()
        conn.close()
    return [dict(r) for r in rows]


def get_active_quiz_groups() -> List[Dict[str, Any]]:
    with _LOCK:
        conn = _connect()
        rows = conn.execute(
            "SELECT * FROM q_groups WHERE auto_quiz_enabled=1 AND access_status='active'"
        ).fetchall()
        conn.close()
    return [dict(r) for r in rows]


def mark_group_member_seen(chat_id: int, user_id: int, username: Optional[str] = None, first_name: Optional[str] = None) -> None:
    ensure_user(user_id, username, first_name)
    ts = now_ts()
    with _LOCK:
        conn = _connect()
        conn.execute(
            "INSERT OR IGNORE INTO q_group_members (chat_id, user_id, joined_ts, last_active_ts) VALUES (?, ?, ?, ?)",
            (chat_id, user_id, ts, ts),
        )
        conn.execute("UPDATE q_group_members SET last_active_ts=? WHERE chat_id=? AND user_id=?", (ts, chat_id, user_id))
        conn.execute("UPDATE q_groups SET last_activity_ts=? WHERE chat_id=?", (ts, chat_id))
        conn.commit()
        conn.close()


# ===========================================================================
# STRICT FIVE-LANGUAGE QUESTION BANK & IMPORT/EXPORT
# ===========================================================================
def count_questions_by_lang() -> Dict[str, int]:
    counts = {code: 0 for code in LANGUAGE_ORDER}
    with _LOCK:
        conn = _connect()
        rows = conn.execute("SELECT lang, COUNT(*) AS n FROM q_questions WHERE is_active=1 GROUP BY lang").fetchall()
        conn.close()
    for r in rows:
        if r["lang"] in counts and int(r["n"]) > 0:
            counts[r["lang"]] = int(r["n"]) + VIRTUAL_POOL_SIZE
    return counts


def list_questions(lang: str, limit: int = 15, offset: int = 0) -> List[Dict[str, Any]]:
    with _LOCK:
        conn = _connect()
        rows = conn.execute(
            "SELECT * FROM q_questions WHERE lang=? AND is_active=1 ORDER BY id DESC LIMIT ? OFFSET ?",
            (lang, limit, offset),
        ).fetchall()
        conn.close()
    out = []
    for r in rows:
        d = dict(r)
        d["options"] = json.loads(d["options_json"])
        out.append(d)
    return out


def add_question(
    lang: str,
    question: str,
    options: List[str],
    correct_index: int,
    explanation: str = "",
    category: str = "General",
    difficulty: str = "Easy",
    actor_id: int = 0,
) -> Tuple[bool, str]:
    lang = (lang or "").strip().lower()
    if lang not in SUPPORTED_LANGUAGES:
        return False, f"Invalid language code: {lang}"
    q_text = (question or "").strip()
    opts = [str(o).strip() for o in (options or []) if str(o).strip()]
    if not q_text:
        return False, "Question text is empty"
    if len(opts) != 4:
        return False, "Exactly 4 answer options are required"
    if not (0 <= int(correct_index) <= 3):
        return False, "correct_index must be between 0 and 3"

    with _LOCK:
        conn = _connect()
        try:
            conn.execute(
                """
                INSERT INTO q_questions (lang, question, options_json, correct_index, explanation, category, difficulty, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (lang, q_text, json.dumps(opts, ensure_ascii=False), int(correct_index), (explanation or "").strip(), (category or "General").strip(), (difficulty or "Easy").strip(), now_ts()),
            )
            conn.commit()
            qid = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            conn.close()
        except sqlite3.IntegrityError:
            conn.close()
            return False, "Duplicate question already exists in this language"
    log_activity(actor_id, 0, "question_add", f"Added Q#{qid} ({lang})")
    return True, f"Added Q#{qid}"


def delete_question(question_id: int, actor_id: int = 0) -> bool:
    with _LOCK:
        conn = _connect()
        cur = conn.execute("UPDATE q_questions SET is_active=0 WHERE id=?", (int(question_id),))
        conn.commit()
        changed = cur.rowcount > 0
        conn.close()
    if changed:
        log_activity(actor_id, 0, "question_delete", f"Deactivated Q#{question_id}")
    return changed


def edit_question_text(question_id: int, new_text: str, actor_id: int = 0) -> bool:
    if not (new_text or "").strip():
        return False
    with _LOCK:
        conn = _connect()
        cur = conn.execute("UPDATE q_questions SET question=? WHERE id=?", (new_text.strip(), int(question_id)))
        conn.commit()
        changed = cur.rowcount > 0
        conn.close()
    if changed:
        log_activity(actor_id, 0, "question_edit", f"Edited Q#{question_id}")
    return changed


def import_questions_json(raw_json: str, actor_id: int = 0) -> Dict[str, Any]:
    data = json.loads(raw_json)
    if not isinstance(data, list):
        raise ValueError("JSON root must be an array of question objects")
    added = skipped = 0
    errors: List[str] = []
    for idx, row in enumerate(data, 1):
        ok, msg = add_question(
            lang=row.get("lang", ""),
            question=row.get("question", ""),
            options=row.get("options", []),
            correct_index=int(row.get("correct_index", -1)),
            explanation=row.get("explanation", ""),
            category=row.get("category", "General"),
            difficulty=row.get("difficulty", "Easy"),
            actor_id=actor_id,
        )
        if ok:
            added += 1
        else:
            skipped += 1
            if len(errors) < 5:
                errors.append(f"Row {idx}: {msg}")
    return {"added": added, "skipped": skipped, "errors": errors}


def import_questions_csv(raw_csv: str, actor_id: int = 0) -> Dict[str, Any]:
    reader = csv.DictReader(io.StringIO(raw_csv))
    added = skipped = 0
    errors: List[str] = []
    for idx, row in enumerate(reader, 1):
        try:
            opts = [row.get("opt1", ""), row.get("opt2", ""), row.get("opt3", ""), row.get("opt4", "")]
            ok, msg = add_question(
                lang=row.get("lang", ""),
                question=row.get("question", ""),
                options=opts,
                correct_index=int(row.get("correct_index", -1)),
                explanation=row.get("explanation", ""),
                category=row.get("category", "General"),
                difficulty=row.get("difficulty", "Easy"),
                actor_id=actor_id,
            )
            if ok:
                added += 1
            else:
                skipped += 1
                if len(errors) < 5:
                    errors.append(f"Row {idx}: {msg}")
        except Exception as exc:
            skipped += 1
            if len(errors) < 5:
                errors.append(f"Row {idx}: {exc}")
    return {"added": added, "skipped": skipped, "errors": errors}


def _pick_unused_virtual(conn: sqlite3.Connection, chat_id: int, lang: str) -> Optional[Dict[str, Any]]:
    """Fast O(1)-average non-repeating picker across the 88,200/lang virtual bank."""
    if VIRTUAL_POOL_SIZE <= 0:
        return None
    vidx: Optional[int] = None
    for _ in range(16):
        cand = random.randrange(VIRTUAL_POOL_SIZE)
        exists = conn.execute(
            "SELECT 1 FROM q_question_usage WHERE chat_id=? AND question_id=? AND lang=? LIMIT 1",
            (chat_id, -(cand + 1), lang),
        ).fetchone()
        if exists is None:
            vidx = cand
            break
    if vidx is None:
        used_rows = conn.execute(
            "SELECT question_id FROM q_question_usage WHERE chat_id=? AND lang=? AND question_id < 0",
            (chat_id, lang),
        ).fetchall()
        used_set = {-int(r["question_id"]) - 1 for r in used_rows}
        if len(used_set) >= VIRTUAL_POOL_SIZE:
            return None
        start = random.randrange(VIRTUAL_POOL_SIZE)
        for offset in range(VIRTUAL_POOL_SIZE):
            cand = (start + offset) % VIRTUAL_POOL_SIZE
            if cand not in used_set:
                vidx = cand
                break
    if vidx is None:
        return None
    _l, q_txt, opts, c_idx, exp, cat, diff = get_virtual_question(lang, vidx)
    qid = -(vidx + 1)
    conn.execute(
        "INSERT OR REPLACE INTO q_question_usage (chat_id, question_id, lang, used_at) VALUES (?, ?, ?, ?)",
        (chat_id, qid, lang, now_ts()),
    )
    conn.commit()
    return {
        "id": qid,
        "lang": lang,
        "question": q_txt,
        "options": opts,
        "correct_index": int(c_idx),
        "explanation": exp,
        "category": cat,
        "difficulty": diff,
    }


def pick_next_question(chat_id: int, lang: str, category: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """
    STRICT LANGUAGE FILTER (90,000 UNIQUE PURE QUESTIONS PER ACTIVE LANGUAGE):
    Combines 1,800 SQLite GK/Core rows + 88,200 O(1) verified virtual pool items
    matching `lang` strictly. NEVER falls back to any other language.
    Returns None immediately if SQLite active count for `lang` is 0.
    """
    if lang not in SUPPORTED_LANGUAGES:
        return None
    with _LOCK:
        conn = _connect()
        active_lang_cnt = int(
            conn.execute(
                "SELECT COUNT(*) AS n FROM q_questions WHERE lang=? AND is_active=1",
                (lang,),
            ).fetchone()["n"]
        )
        if active_lang_cnt == 0:
            conn.close()
            return None

        # Prefer rich SQLite GK/Core ~65% of the time when no category filter is given;
        # serve varied exact Math/Algebra/Geometry/Science from the 88,200 virtual bank otherwise.
        if not category and random.random() >= 0.65:
            virt = _pick_unused_virtual(conn, chat_id, lang)
            if virt is not None:
                conn.close()
                return virt

        params: List[Any] = [lang, chat_id]
        cat_sql = ""
        if category:
            cat_sql = "AND q.category = ?"
            params = [lang, category, chat_id]

        sql = f"""
            SELECT q.* FROM q_questions q
            WHERE q.lang = ? AND q.is_active = 1 {cat_sql}
              AND q.id NOT IN (SELECT question_id FROM q_question_usage WHERE chat_id = ? AND lang = q.lang AND question_id > 0)
            ORDER BY RANDOM() LIMIT 1
        """
        row = conn.execute(sql, params).fetchone()

        if row is None and not category:
            # All SQLite GK/Core used once — draw from remaining 88,200 virtual pool before resetting!
            virt = _pick_unused_virtual(conn, chat_id, lang)
            if virt is not None:
                conn.close()
                return virt

        if row is None:
            # Check if ANY active questions exist in this EXACT language/category (never switch language!)
            total_params: List[Any] = [lang]
            total_cat = ""
            if category:
                total_cat = "AND category = ?"
                total_params.append(category)
            cnt = conn.execute(
                f"SELECT COUNT(*) AS n FROM q_questions WHERE lang=? AND is_active=1 {total_cat}",
                total_params,
            ).fetchone()["n"]
            if int(cnt) == 0:
                conn.close()
                return None
            # Reset usage history for ONLY this group + this language (all 90,000 exhausted!)
            conn.execute("DELETE FROM q_question_usage WHERE chat_id=? AND lang=?", (chat_id, lang))
            row = conn.execute(
                f"SELECT * FROM q_questions WHERE lang=? AND is_active=1 {total_cat} ORDER BY RANDOM() LIMIT 1",
                total_params,
            ).fetchone()

        if row is None:
            conn.close()
            return None

        qid = int(row["id"])
        conn.execute(
            "INSERT OR REPLACE INTO q_question_usage (chat_id, question_id, lang, used_at) VALUES (?, ?, ?, ?)",
            (chat_id, qid, lang, now_ts()),
        )
        conn.execute("UPDATE q_questions SET used_count=used_count+1 WHERE id=?", (qid,))
        conn.commit()
        conn.close()

    return {
        "id": qid,
        "lang": str(row["lang"]),
        "question": str(row["question"]),
        "options": json.loads(row["options_json"]),
        "correct_index": int(row["correct_index"]),
        "explanation": str(row["explanation"] or ""),
        "category": str(row["category"] or "General"),
        "difficulty": str(row["difficulty"] or "Easy"),
    }


def next_group_q_number(chat_id: int) -> int:
    with _LOCK:
        conn = _connect()
        row = conn.execute("SELECT q_number FROM group_counters WHERE chat_id=?", (chat_id,)).fetchone()
        nxt = (int(row["q_number"]) + 1) if row else 1
        conn.execute(
            "INSERT INTO group_counters (chat_id, q_number) VALUES (?, ?) ON CONFLICT(chat_id) DO UPDATE SET q_number=excluded.q_number",
            (chat_id, nxt),
        )
        conn.commit()
        conn.close()
    return nxt


# ===========================================================================
# POLLS & DUPLICATE-SAFE SCORING
# ===========================================================================
def register_poll(
    poll_id: str,
    chat_id: int,
    question_id: int,
    lang: str,
    correct_index: int,
    explanation: str,
    poll_msg_id: int,
    lb_msg_id: int,
    closes_at: int,
    mode: str = "poll",
) -> None:
    ts = now_ts()
    with _LOCK:
        conn = _connect()
        conn.execute(
            """
            INSERT OR REPLACE INTO q_polls
                (poll_id, chat_id, question_id, lang, correct_index, explanation, poll_msg_id, lb_msg_id, opened_at, closes_at, closed, mode)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
            """,
            (poll_id, chat_id, question_id, lang, correct_index, explanation, poll_msg_id, lb_msg_id, ts, closes_at, mode),
        )
        conn.execute(
            """
            UPDATE q_groups
            SET total_quizzes = total_quizzes + 1,
                last_poll_id = ?,
                last_poll_msg_id = ?,
                last_lb_msg_id = ?,
                last_quiz_ts = ?,
                next_quiz_ts = ?
            WHERE chat_id = ?
            """,
            (poll_id, poll_msg_id, lb_msg_id, ts, closes_at, chat_id),
        )
        conn.commit()
        conn.close()


def get_poll(poll_id: str) -> Optional[Dict[str, Any]]:
    with _LOCK:
        conn = _connect()
        row = conn.execute("SELECT * FROM q_polls WHERE poll_id=?", (poll_id,)).fetchone()
        conn.close()
    return dict(row) if row else None


def mark_poll_closed(poll_id: str) -> None:
    with _LOCK:
        conn = _connect()
        conn.execute("UPDATE q_polls SET closed=1 WHERE poll_id=?", (poll_id,))
        conn.commit()
        conn.close()


def record_poll_answer(
    poll_id: str,
    user_id: int,
    username: Optional[str],
    first_name: Optional[str],
    selected_option: int,
) -> Dict[str, Any]:
    """
    Strictly prevents duplicate scoring for the same (poll_id, user_id).
    Updates global points, group points, XP, streak, daily challenges, tournaments & achievements.
    """
    poll = get_poll(poll_id)
    if not poll:
        return {"status": "not_found"}

    chat_id = int(poll["chat_id"])
    is_correct = int(selected_option) == int(poll["correct_index"])
    correct_pts = int(get_setting("correct_points", 10))
    wrong_pts = int(get_setting("wrong_points", 0))
    pts = correct_pts if is_correct else wrong_pts
    xp = int(get_setting("xp_correct_quiz", 15)) if is_correct else int(get_setting("xp_wrong_quiz", 2))

    ensure_user(user_id, username, first_name)
    mark_group_member_seen(chat_id, user_id, username, first_name)
    ts = now_ts()

    with _LOCK:
        conn = _connect()
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO q_poll_answers
                (poll_id, user_id, chat_id, selected_option, is_correct, points_awarded, xp_awarded, answered_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (poll_id, user_id, chat_id, selected_option, 1 if is_correct else 0, pts, xp, ts),
        )
        if cur.rowcount == 0:
            conn.close()
            return {"status": "already_answered"}

        row = conn.execute("SELECT current_streak, best_streak FROM user_extras WHERE user_id=?", (user_id,)).fetchone()
        new_streak = (int(row["current_streak"] or 0) + 1) if is_correct else 0
        best_streak = max(int(row["best_streak"] or 0), new_streak)

        conn.execute(
            """
            UPDATE user_extras
            SET quiz_points = quiz_points + ?,
                total_attempts = total_attempts + 1,
                total_correct = total_correct + ?,
                total_wrong = total_wrong + ?,
                current_streak = ?,
                best_streak = ?
            WHERE user_id = ?
            """,
            (pts, 1 if is_correct else 0, 0 if is_correct else 1, new_streak, best_streak, user_id),
        )
        conn.execute(
            """
            UPDATE q_group_members
            SET group_points = group_points + ?,
                correct_answers = correct_answers + ?,
                wrong_answers = wrong_answers + ?,
                last_active_ts = ?
            WHERE chat_id = ? AND user_id = ?
            """,
            (pts, 1 if is_correct else 0, 0 if is_correct else 1, ts, chat_id, user_id),
        )
        conn.execute("UPDATE q_groups SET total_answers=total_answers+1, last_activity_ts=? WHERE chat_id=?", (ts, chat_id))
        conn.commit()
        conn.close()

    xp_res = award_xp(user_id, xp, "quiz_poll", f"poll:{poll_id}:{user_id}", chat_id=chat_id)
    if is_correct:
        add_tournament_score(chat_id, user_id, first_name or "Player", pts, won=True)
        increment_daily_challenge(user_id, "correct_today", 1)
    increment_daily_challenge(user_id, "gk_answered", 1)
    new_badges = check_and_unlock_achievements(user_id)

    return {
        "status": "correct" if is_correct else "wrong",
        "chat_id": chat_id,
        "points": pts,
        "xp": xp,
        "streak": new_streak,
        "leveled_up": xp_res["leveled_up"],
        "level_info": xp_res["level_info"],
        "new_badges": new_badges,
    }


def record_solo_answer(user_id: int, username: Optional[str], first_name: Optional[str], is_correct: bool, q_key: str) -> Dict[str, Any]:
    ensure_user(user_id, username, first_name)
    pts = int(get_setting("correct_points", 10)) if is_correct else 0
    xp = int(get_setting("xp_correct_quiz", 15)) if is_correct else int(get_setting("xp_wrong_quiz", 2))
    with _LOCK:
        conn = _connect()
        row = conn.execute("SELECT current_streak, best_streak FROM user_extras WHERE user_id=?", (user_id,)).fetchone()
        new_streak = (int(row["current_streak"] or 0) + 1) if is_correct else 0
        best_streak = max(int(row["best_streak"] or 0), new_streak)
        conn.execute(
            """
            UPDATE user_extras
            SET solo_points = solo_points + ?,
                total_attempts = total_attempts + 1,
                total_correct = total_correct + ?,
                total_wrong = total_wrong + ?,
                current_streak = ?,
                best_streak = ?
            WHERE user_id = ?
            """,
            (pts, 1 if is_correct else 0, 0 if is_correct else 1, new_streak, best_streak, user_id),
        )
        conn.commit()
        conn.close()
    xp_res = award_xp(user_id, xp, "solo_quiz", f"solo:{q_key}:{user_id}")
    if is_correct:
        increment_daily_challenge(user_id, "correct_today", 1)
    increment_daily_challenge(user_id, "gk_answered", 1)
    new_badges = check_and_unlock_achievements(user_id)
    return {"points": pts, "xp": xp, "streak": new_streak, "leveled_up": xp_res["leveled_up"], "level_info": xp_res["level_info"], "new_badges": new_badges}


# ===========================================================================
# DAILY REWARDS (Asia/Kolkata) & STREAKS
# ===========================================================================
def claim_daily_reward(user_id: int, username: Optional[str], first_name: Optional[str]) -> Dict[str, Any]:
    ensure_user(user_id, username, first_name)
    now_dt = datetime.datetime.now(DEFAULT_TZ)
    today = now_dt.strftime("%Y-%m-%d")
    yesterday = (now_dt - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    base_pts = int(get_setting("daily_reward_points", 25))
    xp_gain = int(get_setting("xp_daily_claim", 20))
    every_n = max(1, int(get_setting("streak_bonus_every", 3)))
    streak_bonus_val = int(get_setting("streak_bonus_points", 15))

    next_midnight = (now_dt + datetime.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    secs_left = max(60, int((next_midnight - now_dt).total_seconds()))

    with _LOCK:
        conn = _connect()
        cur = conn.execute(
            "INSERT OR IGNORE INTO q_daily_claims (user_id, reward_date, points, streak_after, claimed_at) VALUES (?, ?, 0, 0, ?)",
            (user_id, today, now_ts()),
        )
        if cur.rowcount == 0:
            row = conn.execute("SELECT daily_streak, best_daily_streak FROM user_extras WHERE user_id=?", (user_id,)).fetchone()
            conn.close()
            return {
                "claimed": False,
                "seconds_until_next": secs_left,
                "daily_streak": int(row["daily_streak"] or 0),
                "best_daily_streak": int(row["best_daily_streak"] or 0),
            }

        row = conn.execute("SELECT last_daily_date, daily_streak, best_daily_streak FROM user_extras WHERE user_id=?", (user_id,)).fetchone()
        last_date = str(row["last_daily_date"] or "")
        new_streak = (int(row["daily_streak"] or 0) + 1) if last_date == yesterday else 1
        best_ds = max(int(row["best_daily_streak"] or 0), new_streak)

        streak_bonus = streak_bonus_val if (new_streak % every_n == 0) else 0
        milestone_bonus = 100 if new_streak == 7 else (250 if new_streak == 30 else 0)
        total_pts = base_pts + streak_bonus + milestone_bonus

        conn.execute("UPDATE q_daily_claims SET points=?, streak_after=? WHERE user_id=? AND reward_date=?", (total_pts, new_streak, user_id, today))
        conn.execute(
            """
            UPDATE user_extras
            SET bonus_points = bonus_points + ?,
                daily_streak = ?,
                best_daily_streak = ?,
                last_daily_date = ?,
                last_daily_ts = ?,
                rewards_claimed = rewards_claimed + 1
            WHERE user_id = ?
            """,
            (total_pts, new_streak, best_ds, today, now_ts(), user_id),
        )
        conn.execute(
            "INSERT INTO q_rewards_log (user_id, reward_type, reward_date, points, xp, meta_json, created_at) VALUES (?, 'daily', ?, ?, ?, ?, ?)",
            (user_id, today, total_pts, xp_gain, json.dumps({"streak": new_streak, "milestone": milestone_bonus}), now_ts()),
        )
        conn.commit()
        conn.close()

    xp_res = award_xp(user_id, xp_gain, "daily_reward", f"daily:{today}:{user_id}")
    new_badges = check_and_unlock_achievements(user_id)
    return {
        "claimed": True,
        "points": total_pts,
        "base_points": base_pts,
        "streak_bonus": streak_bonus,
        "milestone_bonus": milestone_bonus,
        "xp": xp_gain,
        "daily_streak": new_streak,
        "best_daily_streak": best_ds,
        "seconds_until_next": secs_left,
        "leveled_up": xp_res["leveled_up"],
        "level_info": xp_res["level_info"],
        "new_badges": new_badges,
    }


# ===========================================================================
# DAILY CHALLENGES & ACHIEVEMENTS
# ===========================================================================
def increment_daily_challenge(user_id: int, metric: str, amount: int = 1) -> List[Dict[str, Any]]:
    date_key = today_ist()
    completed_now: List[Dict[str, Any]] = []
    matching = [c for c in DAILY_CHALLENGE_DEFS if c["metric"] == metric]
    if not matching:
        return completed_now

    with _LOCK:
        conn = _connect()
        for ch in matching:
            conn.execute(
                "INSERT OR IGNORE INTO q_daily_challenges (user_id, challenge_date, challenge_key, progress, completed, rewarded, updated_at) VALUES (?, ?, ?, 0, 0, 0, ?)",
                (user_id, date_key, ch["key"], now_ts()),
            )
            row = conn.execute(
                "SELECT progress, completed, rewarded FROM q_daily_challenges WHERE user_id=? AND challenge_date=? AND challenge_key=?",
                (user_id, date_key, ch["key"]),
            ).fetchone()
            new_prog = min(ch["target"], int(row["progress"]) + amount)
            done = 1 if new_prog >= ch["target"] else 0
            rewarded = int(row["rewarded"])
            if done and not rewarded:
                conn.execute(
                    "UPDATE q_daily_challenges SET progress=?, completed=1, rewarded=1, updated_at=? WHERE user_id=? AND challenge_date=? AND challenge_key=?",
                    (new_prog, now_ts(), user_id, date_key, ch["key"]),
                )
                conn.execute(
                    "UPDATE user_extras SET bonus_points=bonus_points+?, rewards_claimed=rewards_claimed+1 WHERE user_id=?",
                    (ch["pts"], user_id),
                )
                conn.execute(
                    "INSERT INTO q_rewards_log (user_id, reward_type, reward_date, points, xp, meta_json, created_at) VALUES (?, 'challenge', ?, ?, ?, ?, ?)",
                    (user_id, date_key, ch["pts"], ch["xp"], json.dumps({"challenge": ch["key"]}), now_ts()),
                )
                completed_now.append(ch)
            else:
                conn.execute(
                    "UPDATE q_daily_challenges SET progress=?, updated_at=? WHERE user_id=? AND challenge_date=? AND challenge_key=?",
                    (new_prog, now_ts(), user_id, date_key, ch["key"]),
                )
        conn.commit()
        conn.close()

    for ch in completed_now:
        award_xp(user_id, ch["xp"], "daily_challenge", f"ch:{date_key}:{ch['key']}:{user_id}")
    return completed_now


def get_daily_challenges_status(user_id: int) -> List[Dict[str, Any]]:
    date_key = today_ist()
    with _LOCK:
        conn = _connect()
        rows = conn.execute(
            "SELECT challenge_key, progress, completed FROM q_daily_challenges WHERE user_id=? AND challenge_date=?",
            (user_id, date_key),
        ).fetchall()
        conn.close()
    pmap = {r["challenge_key"]: dict(r) for r in rows}
    out = []
    for ch in DAILY_CHALLENGE_DEFS:
        st = pmap.get(ch["key"], {"progress": 0, "completed": 0})
        out.append({**ch, "progress": int(st["progress"]), "completed": bool(st["completed"])})
    return out


def check_and_unlock_achievements(user_id: int) -> List[Dict[str, Any]]:
    u = ensure_user(user_id)
    newly: List[Dict[str, Any]] = []
    with _LOCK:
        conn = _connect()
        for a in ACHIEVEMENT_DEFS:
            val = int(u.get(a["metric"]) or 0)
            if val < int(a["target"]):
                continue
            cur = conn.execute(
                "INSERT OR IGNORE INTO q_achievements (user_id, badge_key, unlocked_at) VALUES (?, ?, ?)",
                (user_id, a["key"], now_ts()),
            )
            if cur.rowcount > 0:
                if int(a["pts"]) > 0:
                    conn.execute("UPDATE user_extras SET bonus_points=bonus_points+? WHERE user_id=?", (int(a["pts"]), user_id))
                conn.execute(
                    "INSERT INTO q_rewards_log (user_id, reward_type, reward_date, points, xp, meta_json, created_at) VALUES (?, 'achievement', ?, ?, ?, ?, ?)",
                    (user_id, today_ist(), int(a["pts"]), int(a["xp"]), json.dumps({"badge": a["key"]}), now_ts()),
                )
                newly.append(a)
        conn.commit()
        conn.close()
    for a in newly:
        if int(a["xp"]) > 0:
            award_xp(user_id, int(a["xp"]), "achievement", f"ach:{a['key']}:{user_id}")
    return newly


# ===========================================================================
# MINI-GAMES PERSISTENCE & STATS
# ===========================================================================
def record_game_result(
    chat_id: int,
    game_type: str,
    winner_id: int,
    participant_ids: List[int],
    points_awarded: int,
    xp_awarded: int,
    event_key: str,
    winner_name: str = "Player",
    is_multiplayer: bool = False,
) -> Dict[str, Any]:
    ts = now_ts()
    with _LOCK:
        conn = _connect()
        conn.execute(
            """
            INSERT INTO q_game_history (chat_id, game_type, winner_id, participants_json, points_awarded, xp_awarded, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (chat_id, game_type, winner_id, json.dumps(participant_ids), points_awarded, xp_awarded, ts),
        )
        for uid in set(participant_ids):
            conn.execute("INSERT OR IGNORE INTO user_extras (user_id, joined_ts, last_active_ts) VALUES (?, ?, ?)", (uid, ts, ts))
            conn.execute("UPDATE user_extras SET games_played=games_played+1, last_active_ts=? WHERE user_id=?", (ts, uid))
            if chat_id < 0:
                conn.execute("INSERT OR IGNORE INTO q_group_members (chat_id, user_id, joined_ts, last_active_ts) VALUES (?, ?, ?, ?)", (chat_id, uid, ts, ts))
                conn.execute("UPDATE q_group_members SET games_played=games_played+1, last_active_ts=? WHERE chat_id=? AND user_id=?", (ts, chat_id, uid))

        if winner_id > 0:
            extra_col = ""
            if game_type == "word":
                extra_col = ", word_wins = word_wins + 1"
            elif game_type == "speed":
                extra_col = ", speed_wins = speed_wins + 1"
            elif game_type == "battle":
                extra_col = ", battle_wins = battle_wins + 1"
            conn.execute(
                f"UPDATE user_extras SET games_won=games_won+1, game_points=game_points+? {extra_col} WHERE user_id=?",
                (points_awarded, winner_id),
            )
            if chat_id < 0:
                conn.execute(
                    "UPDATE q_group_members SET games_won=games_won+1, group_points=group_points+? WHERE chat_id=? AND user_id=?",
                    (points_awarded, chat_id, winner_id),
                )
        conn.commit()
        conn.close()

    xp_res = {"leveled_up": False, "level_info": None}
    badges: List[Dict[str, Any]] = []
    if winner_id > 0:
        xp_res = award_xp(winner_id, xp_awarded, f"game:{game_type}", f"{event_key}:w:{winner_id}", chat_id=chat_id if chat_id < 0 else None)
        if chat_id < 0:
            add_tournament_score(chat_id, winner_id, winner_name, points_awarded, won=True)
        if game_type == "riddle":
            increment_daily_challenge(winner_id, "riddles_won", 1)
        if game_type == "speed":
            increment_daily_challenge(winner_id, "speed_done", 1)
        if is_multiplayer:
            increment_daily_challenge(winner_id, "multi_won", 1)
        badges = check_and_unlock_achievements(winner_id)
    for uid in set(participant_ids):
        if uid != winner_id:
            award_xp(uid, int(get_setting("xp_game_play", 5)), f"play:{game_type}", f"{event_key}:p:{uid}", chat_id=chat_id if chat_id < 0 else None)
            if game_type == "speed":
                increment_daily_challenge(uid, "speed_done", 1)
            check_and_unlock_achievements(uid)
    return {"leveled_up": xp_res["leveled_up"], "level_info": xp_res["level_info"], "new_badges": badges}


# ===========================================================================
# WEEKLY TOURNAMENTS (SEPARATE FROM PERMANENT POINTS!)
# ===========================================================================
def get_or_create_tournament(chat_id: int) -> Dict[str, Any]:
    wk = week_key_ist()
    now_dt = datetime.datetime.now(DEFAULT_TZ)
    days_left = 7 - now_dt.weekday()
    ends_dt = (now_dt + datetime.timedelta(days=days_left)).replace(hour=0, minute=0, second=0, microsecond=0)
    with _LOCK:
        conn = _connect()
        row = conn.execute("SELECT * FROM q_tournaments WHERE chat_id=? AND week_key=?", (chat_id, wk)).fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO q_tournaments (chat_id, week_key, started_at, ends_at, status) VALUES (?, ?, ?, ?, 'active')",
                (chat_id, wk, now_ts(), int(ends_dt.timestamp())),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM q_tournaments WHERE chat_id=? AND week_key=?", (chat_id, wk)).fetchone()
        conn.close()
    return dict(row)


def add_tournament_score(chat_id: int, user_id: int, display_name: str, delta: int, won: bool = False) -> None:
    if chat_id >= 0 or delta <= 0:
        return
    t = get_or_create_tournament(chat_id)
    with _LOCK:
        conn = _connect()
        conn.execute(
            """
            INSERT INTO q_tournament_scores (tournament_id, user_id, display_name, score, wins, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(tournament_id, user_id) DO UPDATE SET
                display_name = excluded.display_name,
                score = score + excluded.score,
                wins = wins + excluded.wins,
                updated_at = excluded.updated_at
            """,
            (t["id"], user_id, display_name or "Player", delta, 1 if won else 0, now_ts()),
        )
        conn.commit()
        conn.close()


def get_tournament_leaderboard(chat_id: int, limit: int = 10) -> Tuple[Dict[str, Any], List[Dict[str, Any]], List[Dict[str, Any]]]:
    t = get_or_create_tournament(chat_id)
    with _LOCK:
        conn = _connect()
        board = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM q_tournament_scores WHERE tournament_id=? ORDER BY score DESC, wins DESC LIMIT ?",
                (t["id"], limit),
            ).fetchall()
        ]
        prev = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM q_tournaments WHERE chat_id=? AND status='completed' ORDER BY id DESC LIMIT 5",
                (chat_id,),
            ).fetchall()
        ]
        conn.close()
    return t, board, prev


def finalize_expired_tournaments() -> List[Dict[str, Any]]:
    """Close past-week tournaments and award winners WITHOUT resetting permanent points or XP."""
    ts = now_ts()
    winners_info: List[Dict[str, Any]] = []
    win_pts = int(get_setting("tournament_winner_points", 200))
    win_xp = int(get_setting("tournament_winner_xp", 150))

    with _LOCK:
        conn = _connect()
        expired = conn.execute(
            "SELECT * FROM q_tournaments WHERE status='active' AND ends_at <= ?",
            (ts,),
        ).fetchall()
        for t in expired:
            top = conn.execute(
                "SELECT * FROM q_tournament_scores WHERE tournament_id=? ORDER BY score DESC, wins DESC LIMIT 1",
                (t["id"],),
            ).fetchone()
            w_uid = int(top["user_id"]) if top else 0
            w_name = str(top["display_name"]) if top else ""
            w_score = int(top["score"]) if top else 0
            conn.execute(
                "UPDATE q_tournaments SET status='completed', winner_user_id=?, winner_name=?, winner_score=? WHERE id=?",
                (w_uid, w_name, w_score, t["id"]),
            )
            if w_uid:
                conn.execute(
                    "UPDATE user_extras SET tournament_wins=tournament_wins+1, tournament_bonus_points=tournament_bonus_points+? WHERE user_id=?",
                    (win_pts, w_uid),
                )
                conn.execute(
                    "INSERT INTO q_rewards_log (user_id, reward_type, reward_date, points, xp, meta_json, created_at) VALUES (?, 'tournament', ?, ?, ?, ?, ?)",
                    (w_uid, today_ist(), win_pts, win_xp, json.dumps({"week": t["week_key"], "chat_id": t["chat_id"]}), ts),
                )
                winners_info.append({"chat_id": t["chat_id"], "week_key": t["week_key"], "winner_id": w_uid, "winner_name": w_name, "score": w_score, "pts": win_pts, "xp": win_xp})
        conn.commit()
        conn.close()

    for wi in winners_info:
        award_xp(wi["winner_id"], wi["xp"], "tournament", f"tourn:{wi['chat_id']}:{wi['week_key']}")
        check_and_unlock_achievements(wi["winner_id"])
        log_activity(0, wi["chat_id"], "tournament_end", f"Winner: {wi['winner_name']} ({wi['score']} pts)")
    return winners_info


# ===========================================================================
# LEADERBOARDS & ANALYTICS
# ===========================================================================
def get_global_leaderboard(limit: int = 10) -> List[Dict[str, Any]]:
    with _LOCK:
        conn = _connect()
        rows = conn.execute(
            """
            SELECT u.user_id, u.first_name, u.username, u.xp, u.level,
                   (u.bonus_points + u.solo_points + u.quiz_points + u.game_points + u.tournament_bonus_points) AS total_points,
                   (SELECT COUNT(*) FROM q_achievements a WHERE a.user_id = u.user_id) AS badge_count
            FROM user_extras u
            ORDER BY total_points DESC, u.xp DESC, u.user_id ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        conn.close()
    return [dict(r) for r in rows]


def get_group_leaderboard(chat_id: int, limit: int = 10) -> List[Dict[str, Any]]:
    with _LOCK:
        conn = _connect()
        rows = conn.execute(
            """
            SELECT gm.*, u.first_name, u.username, u.level
            FROM q_group_members gm
            LEFT JOIN user_extras u ON u.user_id = gm.user_id
            WHERE gm.chat_id = ?
            ORDER BY gm.group_points DESC, gm.group_xp DESC, gm.correct_answers DESC
            LIMIT ?
            """,
            (chat_id, limit),
        ).fetchall()
        conn.close()
    return [dict(r) for r in rows]


def get_owner_analytics() -> Dict[str, Any]:
    day_ago = now_ts() - 86400
    with _LOCK:
        conn = _connect()
        u = conn.execute(
            """
            SELECT COUNT(*) AS total_users,
                   SUM(CASE WHEN dm_started=1 THEN 1 ELSE 0 END) AS dm_users,
                   SUM(CASE WHEN last_active_ts>=? THEN 1 ELSE 0 END) AS dau,
                   SUM(bonus_points+solo_points+quiz_points+game_points+tournament_bonus_points) AS total_pts,
                   SUM(xp) AS total_xp,
                   SUM(total_correct) AS total_correct,
                   SUM(total_wrong) AS total_wrong,
                   SUM(games_played) AS games_played,
                   SUM(games_won) AS games_won,
                   SUM(rewards_claimed) AS rewards_claimed
            FROM user_extras
            """,
            (day_ago,),
        ).fetchone()
        g = conn.execute(
            """
            SELECT COUNT(*) AS total_groups,
                   SUM(CASE WHEN access_status='active' THEN 1 ELSE 0 END) AS active_groups,
                   SUM(CASE WHEN auto_quiz_enabled=1 AND access_status='active' THEN 1 ELSE 0 END) AS auto_on,
                   SUM(CASE WHEN auto_quiz_enabled=0 OR access_status!='active' THEN 1 ELSE 0 END) AS auto_off,
                   SUM(total_quizzes) AS total_quizzes,
                   SUM(total_answers) AS total_answers
            FROM q_groups
            """
        ).fetchone()
        lang_groups = {
            r["language"]: int(r["n"])
            for r in conn.execute("SELECT language, COUNT(*) AS n FROM q_groups GROUP BY language").fetchall()
        }
        t_parts = conn.execute("SELECT COUNT(DISTINCT user_id) AS n FROM q_tournament_scores").fetchone()["n"]
        conn.close()
    return {
        "total_users": int(u["total_users"] or 0),
        "dm_users": int(u["dm_users"] or 0),
        "dau": int(u["dau"] or 0),
        "total_points": int(u["total_pts"] or 0),
        "total_xp": int(u["total_xp"] or 0),
        "total_correct": int(u["total_correct"] or 0),
        "total_wrong": int(u["total_wrong"] or 0),
        "games_played": int(u["games_played"] or 0),
        "games_won": int(u["games_won"] or 0),
        "rewards_claimed": int(u["rewards_claimed"] or 0),
        "total_groups": int(g["total_groups"] or 0),
        "active_groups": int(g["active_groups"] or 0),
        "auto_on": int(g["auto_on"] or 0),
        "auto_off": int(g["auto_off"] or 0),
        "total_quizzes": int(g["total_quizzes"] or 0),
        "total_answers": int(g["total_answers"] or 0),
        "tournament_participants": int(t_parts or 0),
        "lang_groups": lang_groups,
        "lang_questions": count_questions_by_lang(),
    }


def get_broadcast_recipients() -> List[int]:
    with _LOCK:
        conn = _connect()
        users = [int(r["user_id"]) for r in conn.execute("SELECT user_id FROM user_extras WHERE dm_started=1").fetchall()]
        groups = [int(r["chat_id"]) for r in conn.execute("SELECT chat_id FROM q_groups WHERE access_status='active'").fetchall()]
        conn.close()
    return list(dict.fromkeys(users + groups))
    
