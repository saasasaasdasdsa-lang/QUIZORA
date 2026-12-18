db.execute("CREATE TABLE IF NOT EXISTS asked_questions(qhash TEXT PRIMARY KEY, ts REAL)")
db.commit()


def _qhash(q: str) -> str:
    return hashlib.md5(q.strip().lower().encode("utf-8")).hexdigest()


def is_q_asked(q: str) -> bool:
    h = _qhash(q)
    with db_lock:
        return db.execute("SELECT 1 FROM asked_questions WHERE qhash=?", (h,)).fetchone() is not None


def mark_q_asked(q: str):
    h = _qhash(q)
    with db_lock:
        db.execute("INSERT OR IGNORE INTO asked_questions(qhash, ts) VALUES(?,?)", (h, time.time()))
        db.commit()
