
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "quizora.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS groups (
                chat_id INTEGER PRIMARY KEY,
                title TEXT,
                active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS scores (
                chat_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                username TEXT,
                first_name TEXT,
                points INTEGER DEFAULT 0,
                correct_answers INTEGER DEFAULT 0,
                PRIMARY KEY (chat_id, user_id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS quiz_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                correct_option INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS answers (
                question_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                selected_option INTEGER NOT NULL,
                is_correct INTEGER NOT NULL,
                PRIMARY KEY (question_id, user_id)
            )
        """)

        # Users who started the bot privately
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def register_user(user_id, username, first_name):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO users (user_id, username, first_name)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                first_name = excluded.first_name
        """, (user_id, username, first_name))


def register_group_for_broadcast(chat_id, title):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO groups (chat_id, title, active)
            VALUES (?, ?, 0)
            ON CONFLICT(chat_id) DO UPDATE SET
                title = excluded.title
        """, (chat_id, title))


def register_group(chat_id, title):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO groups (chat_id, title, active)
            VALUES (?, ?, 1)
            ON CONFLICT(chat_id) DO UPDATE SET
                title = excluded.title,
                active = 1
        """, (chat_id, title))


def get_active_groups():
    with get_connection() as conn:
        return conn.execute("""
            SELECT chat_id, title
            FROM groups
            WHERE active = 1
        """).fetchall()


def get_broadcast_chats():
    with get_connection() as conn:
        users = conn.execute(
            "SELECT user_id FROM users"
        ).fetchall()

        groups = conn.execute(
            "SELECT chat_id FROM groups"
        ).fetchall()

        chat_ids = set()

        for user in users:
            chat_ids.add(user["user_id"])

        for group in groups:
            chat_ids.add(group["chat_id"])

        return list(chat_ids)


def get_stats():
    with get_connection() as conn:
        users = conn.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        groups = conn.execute(
            "SELECT COUNT(*) FROM groups"
        ).fetchone()[0]

        active = conn.execute(
            "SELECT COUNT(*) FROM groups WHERE active = 1"
        ).fetchone()[0]

        players = conn.execute(
            "SELECT COUNT(DISTINCT user_id) FROM scores"
        ).fetchone()[0]

        return {
            "users": users,
            "groups": groups,
            "active": active,
            "players": players,
        }


def save_question(chat_id, question, correct_option):
    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO quiz_history
            (chat_id, question, correct_option)
            VALUES (?, ?, ?)
        """, (chat_id, question, correct_option))

        return cursor.lastrowid


def submit_answer(
    question_id,
    chat_id,
    user_id,
    username,
    first_name,
    selected_option
):
    with get_connection() as conn:
        question = conn.execute("""
            SELECT correct_option
            FROM quiz_history
            WHERE id = ? AND chat_id = ?
        """, (question_id, chat_id)).fetchone()

        if question is None:
            return None

        correct = int(
            selected_option == question["correct_option"]
        )

        try:
            conn.execute("""
                INSERT INTO answers
                (question_id, user_id, selected_option, is_correct)
                VALUES (?, ?, ?, ?)
            """, (
                question_id,
                user_id,
                selected_option,
                correct
            ))

        except sqlite3.IntegrityError:
            return "already_answered"

        conn.execute("""
            INSERT INTO scores
            (chat_id, user_id, username, first_name, points, correct_answers)
            VALUES (?, ?, ?, ?, ?, ?)

            ON CONFLICT(chat_id, user_id) DO UPDATE SET
                username = excluded.username,
                first_name = excluded.first_name,
                points = scores.points + excluded.points,
                correct_answers =
                    scores.correct_answers + excluded.correct_answers
        """, (
            chat_id,
            user_id,
            username,
            first_name,
            10 if correct else 0,
            1 if correct else 0
        ))

        return "correct" if correct else "wrong"


def get_score(chat_id, user_id):
    with get_connection() as conn:
        return conn.execute("""
            SELECT points, correct_answers
            FROM scores
            WHERE chat_id = ? AND user_id = ?
        """, (chat_id, user_id)).fetchone()


def get_leaderboard(chat_id, limit=10):
    with get_connection() as conn:
        return conn.execute("""
            SELECT first_name, username, points, correct_answers
            FROM scores
            WHERE chat_id = ?
            ORDER BY points DESC, correct_answers DESC
            LIMIT ?
        """, (chat_id, limit)).fetchall()


def stop_group(chat_id):
    with get_connection() as conn:
        conn.execute("""
            UPDATE groups
            SET active = 0
            WHERE chat_id = ?
        """, (chat_id,))


if __name__ == "__main__":
    init_db()
    print("QUIZORA DATABASE READY!")
    print("Database:", DB_PATH)
