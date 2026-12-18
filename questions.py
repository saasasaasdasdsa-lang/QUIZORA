import hashlib
import json
import logging
import random
import sqlite3
import time
import urllib.parse
import urllib.request
from typing import Optional

logger = logging.getLogger(__name__)

# "mixed" = Auto-Generated Live GK + Malayalam/English local GK (Non-repeating)
# "auto_en" = Pure Live Auto-Generated English GK
GK_MODE = "mixed"

_OPENTDB_TOKEN: Optional[str] = None
_LIVE_POOL: list[tuple[str, list[str], int, str]] = []

_COUNTRY_CAPITALS = [
    ("India", "New Delhi"), ("Japan", "Tokyo"), ("France", "Paris"), ("Germany", "Berlin"),
    ("Australia", "Canberra"), ("Canada", "Ottawa"), ("Brazil", "Brasilia"), ("Egypt", "Cairo"),
    ("Italy", "Rome"), ("Spain", "Madrid"), ("South Korea", "Seoul"), ("China", "Beijing"),
    ("Thailand", "Bangkok"), ("Indonesia", "Jakarta"), ("Turkey", "Ankara"), ("Norway", "Oslo"),
    ("Sweden", "Stockholm"), ("Switzerland", "Bern"), ("Argentina", "Buenos Aires"), ("Kenya", "Nairobi"),
    ("Nepal", "Kathmandu"), ("Sri Lanka", "Sri Jayawardenepura Kotte"), ("Bangladesh", "Dhaka"),
    ("United Arab Emirates", "Abu Dhabi"), ("Saudi Arabia", "Riyadh"), ("Portugal", "Lisbon"),
    ("Greece", "Athens"), ("Austria", "Vienna"), ("Poland", "Warsaw"), ("New Zealand", "Wellington"),
]

_INDIAN_STATES_CAPITALS = [
    ("Kerala", "Thiruvananthapuram"), ("Tamil Nadu", "Chennai"), ("Karnataka", "Bengaluru"),
    ("Maharashtra", "Mumbai"), ("Gujarat", "Gandhinagar"), ("Rajasthan", "Jaipur"),
    ("Punjab", "Chandigarh"), ("West Bengal", "Kolkata"), ("Bihar", "Patna"),
    ("Assam", "Dispur"), ("Odisha", "Bhubaneswar"), ("Telangana", "Hyderabad"),
    ("Goa", "Panaji"), ("Himachal Pradesh", "Shimla"), ("Uttarakhand", "Dehradun"),
    ("Madhya Pradesh", "Bhopal"), ("Uttar Pradesh", "Lucknow"), ("Jharkhand", "Ranchi"),
]

_ELEMENTS = [
    ("Gold", "Au"), ("Silver", "Ag"), ("Iron", "Fe"), ("Sodium", "Na"),
    ("Potassium", "K"), ("Oxygen", "O"), ("Hydrogen", "H"), ("Carbon", "C"),
    ("Nitrogen", "N"), ("Copper", "Cu"), ("Mercury", "Hg"), ("Lead", "Pb"),
    ("Calcium", "Ca"), ("Helium", "He"), ("Neon", "Ne"), ("Platinum", "Pt"),
]

_INVENTORS = [
    ("Telephone", "Alexander Graham Bell"), ("Light Bulb", "Thomas Edison"),
    ("Airplane", "Wright Brothers"), ("World Wide Web", "Tim Berners-Lee"),
    ("Printing Press", "Johannes Gutenberg"), ("Penicillin", "Alexander Fleming"),
    ("Radio", "Guglielmo Marconi"), ("Television", "John Logie Baird"),
    ("Steam Engine", "James Watt"), ("Computer", "Charles Babbage"),
    ("Dynamite", "Alfred Nobel"), ("X-Ray", "Wilhelm Roentgen"),
]

_CURRENCIES = [
    ("Japan", "Yen"), ("United Kingdom", "Pound Sterling"), ("Russia", "Ruble"),
    ("China", "Yuan / Renminbi"), ("South Korea", "Won"), ("Thailand", "Baht"),
    ("United Arab Emirates", "Dirham"), ("Saudi Arabia", "Riyal"), ("Switzerland", "Swiss Franc"),
    ("Bangladesh", "Taka"), ("Malaysia", "Ringgit"), ("Singapore", "Singapore Dollar"),
]


def _q_hash(question_text: str) -> str:
    norm = " ".join(question_text.lower().split())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:24]


def init_gk_tables(db_path: str) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS asked_questions (
                scope_key TEXT NOT NULL,
                q_hash TEXT NOT NULL,
                asked_ts INTEGER NOT NULL,
                PRIMARY KEY (scope_key, q_hash)
            )
            """
        )
        conn.commit()


def _is_asked(db_path: str, scope_key: str, q_hash: str) -> bool:
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT 1 FROM asked_questions WHERE scope_key = ? AND q_hash = ?",
            (scope_key, q_hash),
        ).fetchone()
        return row is not None


def _mark_asked(db_path: str, scope_key: str, q_hash: str) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO asked_questions (scope_key, q_hash, asked_ts)
            VALUES (?, ?, ?)
            """,
            (scope_key, q_hash, int(time.time())),
        )
        conn.commit()


def _clear_scope_history(db_path: str, scope_key: str) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute("DELETE FROM asked_questions WHERE scope_key = ?", (scope_key,))
        conn.commit()


def _http_get_json(url: str, timeout: float = 5.0) -> Optional[dict | list]:
    req = urllib.request.Request(url, headers={"User-Agent": "QuizoraGKBot/2.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fetch_opentdb_batch() -> list[tuple[str, list[str], int, str]]:
    global _OPENTDB_TOKEN
    out: list[tuple[str, list[str], int, str]] = []
    try:
        if _OPENTDB_TOKEN is None:
            tok_data = _http_get_json("https://opentdb.com/api_token.php?command=request")
            if isinstance(tok_data, dict) and tok_data.get("response_code") == 0:
                _OPENTDB_TOKEN = tok_data.get("token")

        cat = random.choice([9, 17, 18, 22, 23])
        url = f"https://opentdb.com/api.php?amount=25&category={cat}&type=multiple&encode=url3986"
        if _OPENTDB_TOKEN:
            url += f"&token={_OPENTDB_TOKEN}"

        data = _http_get_json(url)
        if not isinstance(data, dict):
            return out

        code = data.get("response_code")
        if code in (3, 4):
            _OPENTDB_TOKEN = None
            return out

        for item in data.get("results", []):
            q = urllib.parse.unquote(item["question"]).strip()
            ans = urllib.parse.unquote(item["correct_answer"]).strip()
            wrongs = [urllib.parse.unquote(w).strip() for w in item["incorrect_answers"]]
            opts = [ans] + wrongs[:3]
            if len(opts) != 4:
                continue
            random.shuffle(opts)
            correct_idx = opts.index(ans)
            out.append((q, opts, correct_idx, "EN"))
    except Exception as exc:
        logger.debug("OpenTDB fetch skipped: %s", exc)
    return out


def _fetch_trivia_api_batch() -> list[tuple[str, list[str], int, str]]:
    out: list[tuple[str, list[str], int, str]] = []
    try:
        url = (
            "https://the-trivia-api.com/v2/questions"
            "?limit=20&categories=general_knowledge,geography,history,science"
        )
        data = _http_get_json(url)
        if not isinstance(data, list):
            return out
        for item in data:
            q_obj = item.get("question") or {}
            q = str(q_obj.get("text", "")).strip()
            ans = str(item.get("correctAnswer", "")).strip()
            wrongs = [str(w).strip() for w in item.get("incorrectAnswers", [])]
            if not q or not ans or len(wrongs) < 3:
                continue
            opts = [ans] + wrongs[:3]
            random.shuffle(opts)
            out.append((q, opts, opts.index(ans), "EN"))
    except Exception as exc:
        logger.debug("Trivia API fetch skipped: %s", exc)
    return out


def _generate_procedural_gk(count: int = 20) -> list[tuple[str, list[str], int, str]]:
    generated: list[tuple[str, list[str], int, str]] = []
    templates = ["cap", "ind", "elem", "inv", "cur"]
    for _ in range(count):
        kind = random.choice(templates)
        if kind == "cap":
            country, cap = random.choice(_COUNTRY_CAPITALS)
            pool = [c for _, c in _COUNTRY_CAPITALS if c != cap]
            opts = [cap] + random.sample(pool, 3)
            q = f"What is the capital city of {country}?"
        elif kind == "ind":
            state, cap = random.choice(_INDIAN_STATES_CAPITALS)
            pool = [c for _, c in _INDIAN_STATES_CAPITALS if c != cap]
            opts = [cap] + random.sample(pool, 3)
            q = f"Which city is the capital of {state}?"
        elif kind == "elem":
            elem, sym = random.choice(_ELEMENTS)
            pool = [s for _, s in _ELEMENTS if s != sym]
            opts = [sym] + random.sample(pool, 3)
            q = f"What is the chemical symbol for {elem}?"
        elif kind == "inv":
            inv, person = random.choice(_INVENTORS)
            pool = [p for _, p in _INVENTORS if p != person]
            opts = [person] + random.sample(pool, 3)
            q = f"Who is credited with inventing the {inv}?"
        else:
            country, cur = random.choice(_CURRENCIES)
            pool = [c for _, c in _CURRENCIES if c != cur]
            opts = [cur] + random.sample(pool, 3)
            q = f"What is the official currency of {country}?"

        ans = opts[0]
        random.shuffle(opts)
        generated.append((q, opts, opts.index(ans), "EN"))
    return generated


def _refill_live_pool() -> None:
    batch = _fetch_opentdb_batch()
    if len(batch) < 8:
        batch.extend(_fetch_trivia_api_batch())
    if not batch:
        batch.extend(_generate_procedural_gk(25))
    random.shuffle(batch)
    _LIVE_POOL.extend(batch)


def get_next_unique_question(
    db_path: str,
    scope_key: str,
    ml_questions: list[tuple[str, list[str], int]],
    en_questions: list[tuple[str, list[str], int]],
) -> tuple[str, list[str], int, str]:
    init_gk_tables(db_path)

    if len(_LIVE_POOL) < 6:
        _refill_live_pool()

    candidates: list[tuple[str, list[str], int, str]] = []

    prefer_live = (GK_MODE == "auto_en") or (random.random() < 0.65)
    if prefer_live and _LIVE_POOL:
        for _ in range(min(15, len(_LIVE_POOL))):
            candidates.append(_LIVE_POOL.pop(0))

    if GK_MODE != "auto_en":
        local_ml = [(q, opts, corr, "ML") for q, opts, corr in ml_questions]
        local_en = [(q, opts, corr, "EN") for q, opts, corr in en_questions]
        random.shuffle(local_ml)
        random.shuffle(local_en)
        candidates.extend(local_ml[:20])
        candidates.extend(local_en[:20])

    while _LIVE_POOL and len(candidates) < 60:
        candidates.append(_LIVE_POOL.pop(0))

    for q, opts, corr, lang in candidates:
        qh = _q_hash(q)
        if not _is_asked(db_path, scope_key, qh):
            _mark_asked(db_path, scope_key, qh)
            return q, opts, corr, lang

    fresh = _fetch_opentdb_batch() or _fetch_trivia_api_batch() or _generate_procedural_gk(40)
    for q, opts, corr, lang in fresh:
        qh = _q_hash(q)
        if not _is_asked(db_path, scope_key, qh):
            _mark_asked(db_path, scope_key, qh)
            return q, opts, corr, lang

    _clear_scope_history(db_path, scope_key)
    q, opts, corr, lang = fresh[0]
    _mark_asked(db_path, scope_key, _q_hash(q))
    return q, opts, corr, lang
