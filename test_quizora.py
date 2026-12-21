# -*- coding: utf-8 -*-
"""
test_quizora.py — Automated Offline Verification Suite for QUIZORA Master Upgrade
Run: python3 test_quizora.py
"""
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SCRIPT_RANGES = {
    "ml": re.compile(r"[\u0D00-\u0D7F]"),
    "hi": re.compile(r"[\u0900-\u097F]"),
    "te": re.compile(r"[\u0C00-\u0C7F]"),
    "kn": re.compile(r"[\u0C80-\u0CFF]"),
    "ta": re.compile(r"[\u0B80-\u0BFF]"),
}


def run_tests() -> None:
    tmp = tempfile.mkdtemp(prefix="quizora_test_")
    try:
        db_path = os.path.join(tmp, "quizora_extras.db")
        bk_dir = os.path.join(tmp, "backups")
        os.environ["QUIZORA_DB_PATH"] = db_path
        os.environ["QUIZORA_BACKUP_DIR"] = bk_dir

        # 1. Seed a legacy user_extras DB before migration to prove zero data loss!
        legacy = sqlite3.connect(db_path)
        legacy.execute("""
            CREATE TABLE user_extras (
                user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT,
                dm_started INTEGER DEFAULT 0, welcome_claimed INTEGER DEFAULT 0,
                bonus_points INTEGER DEFAULT 0, solo_points INTEGER DEFAULT 0,
                total_attempts INTEGER DEFAULT 0, total_correct INTEGER DEFAULT 0,
                current_streak INTEGER DEFAULT 0, best_streak INTEGER DEFAULT 0,
                last_daily_ts INTEGER DEFAULT 0, joined_ts INTEGER DEFAULT 0
            )
        """)
        legacy.execute("""
            INSERT INTO user_extras VALUES
            (101, 'alice', 'Alice', 1, 1, 75, 40, 6, 4, 2, 3, 0, 1700000000)
        """)
        legacy.execute("CREATE TABLE group_counters (chat_id INTEGER PRIMARY KEY, q_number INTEGER DEFAULT 0)")
        legacy.execute("INSERT INTO group_counters VALUES (-1001, 12)")
        legacy.commit()
        legacy.close()

        import types
        if "telegram" not in sys.modules:
            try:
                import telegram  # noqa: F401
            except ImportError:
                tg = types.ModuleType("telegram")
                tg.InlineKeyboardButton = lambda *a, **k: None
                tg.InlineKeyboardMarkup = lambda *a, **k: None
                tg.Update = object
                sys.modules["telegram"] = tg
                tgc = types.ModuleType("telegram.constants")
                tgc.ChatType = type("ChatType", (), {"PRIVATE": "private", "GROUP": "group", "SUPERGROUP": "supergroup"})
                tgc.ParseMode = type("ParseMode", (), {"HTML": "HTML"})
                sys.modules["telegram.constants"] = tgc
                tge = types.ModuleType("telegram.ext")
                tge.ContextTypes = type("ContextTypes", (), {"DEFAULT_TYPE": object})
                sys.modules["telegram.ext"] = tge

        import questions
        import quizora_db as qdb
        import quizora_games as qgames

        qdb.EXTRAS_DB_PATH = db_path
        qdb.BACKUP_DIR = bk_dir

        # 2. Verify legacy exports for features.py compatibility
        assert len(questions.QUESTIONS_ML) >= 20, "QUESTIONS_ML too small"
        assert len(questions.QUESTIONS_EN) >= 20, "QUESTIONS_EN too small"
        for q, opts, idx in questions.QUESTIONS_ML + questions.QUESTIONS_EN:
            assert len(opts) == 4 and 0 <= idx <= 3

        # 3. Verify strict purity & exact 500 unique questions per language (3,000 total!)
        all_langs = ("en", "ml", "hi", "te", "kn", "ta")
        counts_seed = {}
        seen_qs = {l: set() for l in all_langs}
        for lang, q, opts, idx, exp, cat, diff in questions.SEED_QUESTIONS:
            counts_seed[lang] = counts_seed.get(lang, 0) + 1
            assert lang in all_langs
            assert q.strip().lower() not in seen_qs[lang], f"Duplicate {lang} Q: {q}"
            seen_qs[lang].add(q.strip().lower())
            assert len(opts) == 4 and len(set(opts)) == 4 and 0 <= idx <= 3, f"Bad options for {lang} Q: {q} -> {opts}"
            assert exp.strip() != "" and cat.strip() != ""
            if lang in SCRIPT_RANGES:
                pat = SCRIPT_RANGES[lang]
                foreign_pats = {k: v for k, v in SCRIPT_RANGES.items() if k != lang}
                assert pat.search(q), f"{lang} question missing native script: {q}"
                assert pat.search(exp), f"{lang} explanation missing native script: {exp}"
                assert pat.search(cat), f"{lang} category missing native script: {cat}"
                assert not re.search(r"[A-Za-z]", q), f"English leaked into {lang} Q: {q}"
                assert not re.search(r"[A-Za-z]", exp), f"English leaked into {lang} exp: {exp}"
                assert not re.search(r"[A-Za-z]", cat), f"English leaked into {lang} cat: {cat}"
                for fk, fpat in foreign_pats.items():
                    assert not fpat.search(q), f"{fk} leaked into {lang} Q: {q}"
                    assert not fpat.search(exp), f"{fk} leaked into {lang} exp: {exp}"
                    assert not fpat.search(cat), f"{fk} leaked into {lang} cat: {cat}"
                for o in opts:
                    assert not re.search(r"[A-Za-z]", o), f"English leaked into {lang} opt: {o}"
                    for fk, fpat in foreign_pats.items():
                        assert not fpat.search(o), f"{fk} leaked into {lang} opt: {o}"
                    if not o.strip().isdigit():
                        assert pat.search(o), f"{lang} option missing native script: {o}"
        for lang in all_langs:
            assert counts_seed.get(lang) == 500, f"Expected 500 {lang} questions, got {counts_seed.get(lang)}"
        assert len(questions.QUESTIONS_ML) == 500 and len(questions.QUESTIONS_EN) == 500 and len(questions.QUESTIONS_TA) == 500
        print("[PASS] 6-language pure 500x6 seed check (3,000 unique Qs):", counts_seed)

        # 4. Run migration & verify automatic pre-migration backup + data preservation
        mig = qdb.init_and_migrate()
        assert len(mig["backups"]) >= 1, "Pre-migration backup was not created!"
        assert os.path.exists(mig["backups"][0])
        assert 2 in mig["migrations_applied"] and 3 in mig["migrations_applied"]
        # Re-run must be idempotent
        mig2 = qdb.init_and_migrate()
        assert mig2["migrations_applied"] == []

        alice = qdb.get_full_profile(101)
        assert alice["bonus_points"] == 75 and alice["solo_points"] == 40
        assert alice["total_points"] == 115
        assert alice["total_correct"] == 4 and alice["total_attempts"] == 6
        assert qdb.next_group_q_number(-1001) == 13
        print("[PASS] Pre-migration backup, idempotency & legacy data preservation")

        # 5. Per-group language isolation + private preference separation
        qdb.register_group(-1001, "Kerala Group", "supergroup", 50)
        qdb.register_group(-1002, "English Group", "supergroup", 80)
        qdb.register_group(-1003, "Hindi Group", "supergroup", 40)
        qdb.register_group(-1004, "Telugu Group", "supergroup", 40)
        qdb.register_group(-1005, "Kannada Group", "supergroup", 40)
        qdb.register_group(-1006, "Tamil Group", "supergroup", 60)
        qdb.set_group_language(-1001, "ml", 999)
        qdb.set_group_language(-1002, "en", 999)
        qdb.set_group_language(-1003, "hi", 999)
        qdb.set_group_language(-1004, "te", 999)
        qdb.set_group_language(-1005, "kn", 999)
        qdb.set_group_language(-1006, "ta", 999)

        # Private language must NOT modify any group language
        qdb.set_private_lang(101, "hi")
        assert qdb.get_group_language(-1001) == "ml"
        assert qdb.get_group_language(-1002) == "en"
        assert qdb.get_group_language(-1006) == "ta"

        for cid, expected_lang in [(-1001, "ml"), (-1002, "en"), (-1003, "hi"), (-1004, "te"), (-1005, "kn"), (-1006, "ta")]:
            for _ in range(5):
                q = qdb.pick_next_question(cid, qdb.get_group_language(cid))
                assert q is not None and q["lang"] == expected_lang
        print("[PASS] Strict per-group 6-language selection & isolation")

        # 6. No silent fallback when a language pool has 0 active questions
        with qdb._connect() as c:
            c.execute("UPDATE q_questions SET is_active=0 WHERE lang IN ('kn', 'ta')")
            c.commit()
        assert qdb.pick_next_question(-1005, "kn") is None, "Must NOT fall back to another language!"
        assert qdb.pick_next_question(-1006, "ta") is None, "Must NOT fall back from Tamil to another language!"
        with qdb._connect() as c:
            c.execute("UPDATE q_questions SET is_active=1 WHERE lang IN ('kn', 'ta')")
            c.commit()
        print("[PASS] Zero cross-language fallback verified (incl. Tamil)")

        # 7. Native PollAnswer duplicate prevention + XP/Level separation
        q_ml = qdb.pick_next_question(-1001, "ml")
        qdb.register_poll("poll_1", -1001, q_ml["id"], "ml", q_ml["correct_index"], q_ml["explanation"], 55, 56, qdb.now_ts() + 900)
        r1 = qdb.record_poll_answer("poll_1", 101, "alice", "Alice", q_ml["correct_index"])
        r2 = qdb.record_poll_answer("poll_1", 101, "alice", "Alice", q_ml["correct_index"])
        assert r1["status"] == "correct" and r1["points"] == 10
        assert r2["status"] == "already_answered"
        dup_xp = qdb.award_xp(101, 500, "test", "poll:poll_1:101")
        assert dup_xp["granted"] is False
        print("[PASS] Duplicate poll answer & duplicate XP blocked")

        # 8. Daily Reward IST duplicate block
        d1 = qdb.claim_daily_reward(101, "alice", "Alice")
        d2 = qdb.claim_daily_reward(101, "alice", "Alice")
        assert d1["claimed"] is True and d1["points"] == 25
        assert d2["claimed"] is False
        print("[PASS] Daily reward (Asia/Kolkata) & duplicate prevention")

        # 9. Daily Challenges & Achievements
        ch = qdb.get_daily_challenges_status(101)
        assert len(ch) == 5
        prof = qdb.get_full_profile(101, -1001)
        assert "first_correct" in prof["unlocked_badges"]
        print("[PASS] Daily challenges & achievements unlocked")

        # 10. Weekly Tournament finalization preserves permanent points & XP
        before_pts = qdb.get_full_profile(101)["total_points"]
        before_xp = qdb.get_full_profile(101)["xp"]
        t = qdb.get_or_create_tournament(-1001)
        with qdb._connect() as c:
            c.execute("UPDATE q_tournaments SET ends_at=? WHERE id=?", (qdb.now_ts() - 5, t["id"]))
            c.commit()
        winners = qdb.finalize_expired_tournaments()
        assert len(winners) == 1 and winners[0]["winner_id"] == 101
        after = qdb.get_full_profile(101)
        assert after["total_points"] >= before_pts + 200
        assert after["xp"] >= before_xp + 150
        assert after["tournament_wins"] == 1
        print("[PASS] Weekly tournament preserves permanent points & awards winner")

        # 11. JSON & CSV imports
        j_res = qdb.import_questions_json(json.dumps([
            {"lang": "en", "question": "Test capital of France?", "options": ["Rome", "Paris", "Berlin", "Madrid"], "correct_index": 1, "explanation": "Paris is the capital.", "category": "Geo", "difficulty": "Easy"},
            {"lang": "xx", "question": "Bad lang", "options": ["A", "B", "C", "D"], "correct_index": 0},
        ]), 999)
        assert j_res["added"] == 1 and j_res["skipped"] == 1
        c_res = qdb.import_questions_csv("lang,question,opt1,opt2,opt3,opt4,correct_index,explanation,category,difficulty\nen,CSV test Q?,1,2,3,4,2,Three is index 2,Test,Easy\n", 999)
        assert c_res["added"] == 1
        print("[PASS] JSON & CSV question import validation")

        # 12. All 10 mini-games present + 1,000+ unique Emoji Guess + monospace language prompt + math & session cleanup
        assert len(qgames.GAME_DEFS) == 10
        emojis = qgames.GAME_CONTENT["emoji"]
        assert len(emojis) >= 1000, f"Expected 1,000+ emoji puzzles, got {len(emojis)}"
        seen_em = set()
        for clue, eopts, eidx in emojis:
            assert clue not in seen_em, f"Duplicate emoji clue: {clue}"
            seen_em.add(clue)
            assert len(eopts) == 4 and len(set(eopts)) == 4 and 0 <= eidx <= 3
        picked_em = {qgames._pick_emoji_puzzle(-9999)[0] for _ in range(50)}
        assert len(picked_em) == 50, "Emoji picker repeated within 50 draws!"
        import quizora_ui as qui
        assert qui.language_info_text(101) == qui.small_caps("Select your sweety language ✨")
        assert "&amp;" in qui.small_caps("Tom &amp; Jerry ✨")
        assert "&amp;" in qui.bold_serif("Q &amp; A")
        assert "தமிழ்" in qui.small_caps("தமிழ் മലയാളം")
        p, opts, c_idx = qgames._gen_math()
        assert len(opts) == 4 and 0 <= c_idx <= 3
        qgames._persist_db_session({"id": "sess_t1", "chat_id": -1001, "type": "battle", "lang": "ml", "p1": 101}, "active")
        assert qgames.close_stale_db_sessions() >= 1
        print(f"[PASS] All 10 mini-games, {len(emojis)} unique Emoji Guess puzzles, Bold Serif + Small Caps & session cleanup verified")

        print("\nALL 12 AUTOMATED QUIZORA VERIFICATION SUITES PASSED!")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    run_tests()
