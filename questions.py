import html
import json
import random
import threading
import urllib.request

from db import is_q_asked, mark_q_asked

# GK Categories on OpenTDB: 9=General Knowledge, 22=Geography, 23=History, 17=Science, 21=Sports
GK_CATEGORIES = [9, 22, 23, 17, 21]

# Offline GK Backup Pool (Capitals, Kerala GK, India GK, Science GK)
COUNTRY_CAPITALS = [
    ("Japan", "Tokyo"), ("France", "Paris"), ("Australia", "Canberra"), ("Canada", "Ottawa"),
    ("Brazil", "Brasilia"), ("Germany", "Berlin"), ("Italy", "Rome"), ("Egypt", "Cairo"),
    ("Russia", "Moscow"), ("Spain", "Madrid"), ("Thailand", "Bangkok"), ("Nepal", "Kathmandu"),
    ("Sri Lanka", "Colombo"), ("UAE", "Abu Dhabi"), ("UK", "London"), ("South Korea", "Seoul"),
    ("China", "Beijing"), ("Argentina", "Buenos Aires"), ("Switzerland", "Bern"), ("Norway", "Oslo"),
]

LOCAL_GK = [
    ("Keralathinte samskara thalasseri ennu ariyappedunna jilla?", ["Kochi", "Thrissur", "Kozhikode", "Kollam"], 1),
    ("Keralathile ettavum valiya nadi ethanu?", ["Bharathapuzha", "Pamba", "Periyar", "Chaliyar"], 2),
    ("Keralathile aadyathe Chief Minister aaru?", ["K. Karunakaran", "E.M.S. Namboodiripad", "A.K. Antony", "Pinarayi Vijayan"], 1),
    ("India-yude national game ethanu?", ["Cricket", "Football", "Kabaddi", "Hockey"], 3),
    ("India-yile ettavum valiya samsthanam (area)?", ["Maharashtra", "Uttar Pradesh", "Rajasthan", "Madhya Pradesh"], 2),
    ("Surya-nod ettavum aduthulla graham?", ["Mercury", "Earth", "Mars", "Venus"], 0),
    ("Human body-il ettavum valiya organ?", ["Heart", "Liver", "Brain", "Skin"], 3),
    ("World-ile ettavum valiya maha-sagaram?", ["Atlantic", "Indian", "Pacific", "Arctic"], 2),
    ("ISRO headquarters evide aanu?", ["Chennai", "Hyderabad", "Bengaluru", "Thiruvananthapuram"], 2),
    ("Keralathile ettavum valiya jilla (area)?", ["Palakkad", "Idukki", "Ernakulam", "Malappuram"], 0),
    ("Which gas do plants absorb for photosynthesis?", ["Oxygen", "Nitrogen", "Carbon Dioxide", "Hydrogen"], 2),
    ("Who wrote India's National Anthem?", ["Bankim Chandra", "Rabindranath Tagore", "Sarojini Naidu", "Subhash Bose"], 1),
]

TRIVIA_BUFFER: list[tuple] = []
_TOKEN = ""
_FETCHING = False
_LOCK = threading.Lock()


def _get_token() -> str:
    global _TOKEN
    if _TOKEN:
        return _TOKEN
    try:
        req = urllib.request.Request("https://opentdb.com/api_token.php?command=request", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=4) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("response_code") == 0:
            _TOKEN = data.get("token", "")
    except Exception:
        pass
    return _TOKEN


def _fetch_online_gk():
    global _FETCHING, _TOKEN
    try:
        cat = random.choice(GK_CATEGORIES)
        tok = _get_token()
        url = f"https://opentdb.com/api.php?amount=20&category={cat}&type=multiple"
        if tok:
            url += f"&token={tok}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        code = data.get("response_code")
        if code in (3, 4):  # Token expired or exhausted
            _TOKEN = ""
            return
        if code != 0:
            return

        added = []
        for item in data.get("results", []):
            q = html.unescape(item["question"]).strip()
            corr = html.unescape(item["correct_answer"]).strip()
            wrongs = [html.unescape(x).strip() for x in item["incorrect_answers"]]
            opts = wrongs + [corr]
            if len(q) <= 102 and all(len(o) <= 20 for o in opts) and not is_q_asked(q):
                random.shuffle(opts)
                added.append((q, opts, opts.index(corr)))
        with _LOCK:
            TRIVIA_BUFFER.extend(added)
    except Exception:
        pass
    finally:
        _FETCHING = False


def _ensure_gk_bg():
    global _FETCHING
    if len(TRIVIA_BUFFER) < 8 and not _FETCHING:
        _FETCHING = True
        threading.Thread(target=_fetch_online_gk, daemon=True).start()


_ensure_gk_bg()


def _gen_capital_gk():
    all_caps = [c for _, c in COUNTRY_CAPITALS]
    unused = [(country, cap) for country, cap in COUNTRY_CAPITALS if not is_q_asked(f"What is the capital of {country}?")]
    if not unused:
        return None
    country, cap = random.choice(unused)
    q = f"What is the capital of {country}?"
    wrongs = random.sample([c for c in all_caps if c != cap], 3)
    opts = wrongs + [cap]
    random.shuffle(opts)
    return q, opts, opts.index(cap)


def _gen_math_gk():
    while True:
        a, b = random.randint(12, 45), random.randint(3, 14)
        c = random.randint(5, 30)
        ans = a * b - c
        q = f"Quick GK Math: ({a} x {b}) - {c} = ?"
        if not is_q_asked(q):
            break
    wrongs = set()
    while len(wrongs) < 3:
        cand = ans + random.choice([-12, -10, -6, -4, -2, 2, 4, 6, 10, 14])
        if cand != ans and cand > 0:
            wrongs.add(cand)
    opts = [str(x) for x in list(wrongs) + [ans]]
    random.shuffle(opts)
    return q, opts, opts.index(str(ans))


def get_random_mcq():
    _ensure_gk_bg()
    choice = None

    # 1. Try fresh online GK question never asked before
    with _LOCK:
        while TRIVIA_BUFFER:
            cand = TRIVIA_BUFFER.pop(0)
            if not is_q_asked(cand[0]):
                choice = cand
                break

    # 2. Try unused Local Kerala/India GK or Country Capital GK
    if choice is None:
        fresh_local = [x for x in LOCAL_GK if not is_q_asked(x[0])]
        if fresh_local and random.random() < 0.6:
            q, opts, idx = random.choice(fresh_local)
            corr = opts[idx]
            sh = opts[:]
            random.shuffle(sh)
            choice = (q, sh, sh.index(corr))
        else:
            choice = _gen_capital_gk()

    # 3. Infinite unique GK Math fallback (never repeats)
    if choice is None:
        choice = _gen_math_gk()

    mark_q_asked(choice[0])
    q, opts, idx = choice
    return {"kind": "MCQ", "title": "GK VIDEO QUIZ!", "prompt": q, "options": opts, "answer": str(idx), "pts": 500}


def generate_drop():
    # 30-min auto drops-um 100% fresh non-repeating GK Video Quiz aakkunnu
    return get_random_mcq()
