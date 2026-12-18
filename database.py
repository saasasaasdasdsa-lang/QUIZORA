import os
import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(os.getenv("DB_PATH") or Path(__file__).resolve().parent / "quizora.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _columns(conn, table):
    return {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS groups (
            chat_id INTEGER PRIMARY KEY, title TEXT, active INTEGER DEFAULT 0,
            created_at TEXT)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS scores (
            chat_id INTEGER, user_id INTEGER, username TEXT, first_name TEXT,
            points INTEGER DEFAULT 0, correct_answers INTEGER DEFAULT 0,
            PRIMARY KEY (chat_id, user_id))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS quiz_history (
            question_id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER,
            question TEXT, correct_option INTEGER, created_at TEXT)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS answers (
            question_id INTEGER, user_id INTEGER, selected_option INTEGER,
            is_correct INTEGER, PRIMARY KEY (question_id, user_id))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT,
            created_at TEXT)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS broadcast_groups (
            chat_id INTEGER PRIMARY KEY, title TEXT, added_at TEXT)""")
        # New additive tables: existing scores and answers are never reset.
        conn.execute("""CREATE TABLE IF NOT EXISTS bonus_claims (
            user_id INTEGER PRIMARY KEY, claimed_at TEXT NOT NULL)""")

        # Add last quiz message tracking without rebuilding or deleting groups.
        if "last_question_message_id" not in _columns(conn, "groups"):
            conn.execute("ALTER TABLE groups ADD COLUMN last_question_message_id INTEGER")
        conn.commit()


def register_user(user_id, username=None, first_name=None):
    with get_connection() as conn:
        conn.execute("""INSERT INTO users(user_id, username, first_name, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
            username=excluded.username, first_name=excluded.first_name""",
            (user_id, username, first_name, datetime.now().isoformat()))


def register_group(chat_id, title):
    with get_connection() as conn:
        conn.execute("""INSERT INTO groups(chat_id, title, active, created_at)
            VALUES (?, ?, 1, ?)
            ON CONFLICT(chat_id) DO UPDATE SET title=excluded.title, active=1""",
            (chat_id, title, datetime.now().isoformat()))
        conn.execute("""INSERT INTO broadcast_groups(chat_id, title, added_at)
            VALUES (?, ?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET title=excluded.title""",
            (chat_id, title, datetime.now().isoformat()))


def register_group_for_broadcast(chat_id, title):
    with get_connection() as conn:
        conn.execute("""INSERT INTO broadcast_groups(chat_id, title, added_at)
            VALUES (?, ?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET title=excluded.title""",
            (chat_id, title, datetime.now().isoformat()))


def remove_group_for_broadcast(chat_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM broadcast_groups WHERE chat_id=?", (chat_id,))


def get_broadcast_chats():
    with get_connection() as conn:
        users = conn.execute("SELECT user_id FROM users").fetchall()
        groups = conn.execute("SELECT chat_id FROM broadcast_groups").fetchall()
    return list({row["user_id"] for row in users} | {row["chat_id"] for row in groups})


def save_question(chat_id, question, correct_option):
    with get_connection() as conn:
        cur = conn.execute("""INSERT INTO quiz_history(chat_id, question, correct_option, created_at)
            VALUES (?, ?, ?, ?)""",
            (chat_id, question, correct_option, datetime.now().isoformat()))
        return cur.lastrowid


def save_last_question_message(chat_id, message_id):
    with get_connection() as conn:
        conn.execute("""INSERT INTO groups(chat_id, title, active, created_at, last_question_message_id)
            VALUES (?, ?, 1, ?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET last_question_message_id=excluded.last_question_message_id""",
            (chat_id, "Telegram Group", datetime.now().isoformat(), message_id))


def get_last_question_message(chat_id):
    with get_connection() as conn:
        row = conn.execute("SELECT last_question_message_id FROM groups WHERE chat_id=?",
                           (chat_id,)).fetchone()
        return row["last_question_message_id"] if row else None


def clear_last_question_message(chat_id):
    with get_connection() as conn:
        conn.execute("UPDATE groups SET last_question_message_id=NULL WHERE chat_id=?", (chat_id,))


def submit_answer(question_id, chat_id, user_id, username, first_name, selected_option):
    with get_connection() as conn:
        question = conn.execute("""SELECT correct_option FROM quiz_history
            WHERE question_id=? AND chat_id=?""", (question_id, chat_id)).fetchone()
        if not question:
            return "not_found"
        previous = conn.execute("SELECT 1 FROM answers WHERE question_id=? AND user_id=?",
                                 (question_id, user_id)).fetchone()
        if previous:
            return "already_answered"
        is_correct = int(selected_option == question["correct_option"])
        conn.execute("""INSERT INTO answers(question_id, user_id, selected_option, is_correct)
            VALUES (?, ?, ?, ?)""", (question_id, user_id, selected_option, is_correct))
        conn.execute("""INSERT INTO scores(chat_id, user_id, username, first_name, points, correct_answers)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(chat_id, user_id) DO UPDATE SET
            username=excluded.username, first_name=excluded.first_name,
            points=points+excluded.points, correct_answers=correct_answers+excluded.correct_answers""",
            (chat_id, user_id, username, first_name, 10 if is_correct else 0, 1 if is_correct else 0))
        conn.execute("""INSERT INTO users(user_id, username, first_name, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET username=excluded.username, first_name=excluded.first_name""",
            (user_id, username, first_name, datetime.now().isoformat()))
        return "correct" if is_correct else "wrong"


def claim_bonus(user_id):
    """Returns True only for the first successful 50-point claim for this Telegram user."""
    with get_connection() as conn:
        cur = conn.execute("INSERT OR IGNORE INTO bonus_claims(user_id, claimed_at) VALUES (?, ?)",
                           (user_id, datetime.now().isoformat()))
        return cur.rowcount == 1


def has_claimed_bonus(user_id):
    with get_connection() as conn:
        return conn.execute("SELECT 1 FROM bonus_claims WHERE user_id=?", (user_id,)).fetchone() is not None


def get_score(chat_id, user_id):
    with get_connection() as conn:
        row = conn.execute("""SELECT
            COALESCE(s.points, 0) + CASE WHEN b.user_id IS NULL THEN 0 ELSE 50 END AS points,
            COALESCE(s.correct_answers, 0) AS correct_answers
            FROM (SELECT 1) x
            LEFT JOIN scores s ON s.chat_id=? AND s.user_id=?
            LEFT JOIN bonus_claims b ON b.user_id=?
            WHERE s.user_id IS NOT NULL OR b.user_id IS NOT NULL""",
            (chat_id, user_id, user_id)).fetchone()
        return row


def get_leaderboard(chat_id, limit=10):
    with get_connection() as conn:
        return conn.execute("""SELECT s.username, s.first_name,
            s.points + CASE WHEN b.user_id IS NULL THEN 0 ELSE 50 END AS points,
            s.correct_answers
            FROM scores s LEFT JOIN bonus_claims b ON b.user_id=s.user_id
            WHERE s.chat_id=?
            UNION ALL
            SELECT u.username, u.first_name, 50 AS points, 0 AS correct_answers
            FROM users u JOIN bonus_claims b ON b.user_id=u.user_id
            WHERE NOT EXISTS (SELECT 1 FROM scores s2 WHERE s2.chat_id=? AND s2.user_id=u.user_id)
            ORDER BY points DESC, correct_answers DESC LIMIT ?""",
            (chat_id, chat_id, limit)).fetchall()


def stop_group(chat_id):
    with get_connection() as conn:
        conn.execute("UPDATE groups SET active=0 WHERE chat_id=?", (chat_id,))
        conn.execute("UPDATE groups SET last_question_message_id=NULL WHERE chat_id=?", (chat_id,))


def get_active_groups():
    with get_connection() as conn:
        return conn.execute("SELECT chat_id FROM groups WHERE active=1").fetchall()


def get_stats():
    with get_connection() as conn:
        users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        groups = conn.execute("SELECT COUNT(*) FROM broadcast_groups").fetchone()[0]
        active = conn.execute("SELECT COUNT(*) FROM groups WHERE active=1").fetchone()[0]
        players = conn.execute("SELECT COUNT(DISTINCT user_id) FROM scores").fetchone()[0]
    return {"users": users, "groups": groups, "active": active, "players": players}
