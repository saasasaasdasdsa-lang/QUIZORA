# QUIZORA — Multi-Language Telegram Quiz & Gaming Upgrade

Upgrade package for your existing **QUIZORA** Telegram bot.  
Extract these files **alongside** your existing `database.py`, `features.py`, `.env`, and SQLite `.db` files — existing users, scores, history, `BOT_TOKEN`, and `OWNER_ID` are preserved automatically with pre-migration backups.

## Features

- **6 Pure Languages × 500 = 3,000 Unique Questions** (`en`, `ml`, `hi`, `te`, `kn`, `ta`) — zero cross-language mixing, zero silent fallback.
- **DM Group-Admin Language Selector** — In Bot DM, **Settings → Language** lists only active groups where the user is an Administrator/Owner and QUIZORA is added. Live permission check runs on every tap (compatible with `python-telegram-bot` v20/v21/v22 using `ChatMemberStatus.OWNER` and `ChatMemberStatus.BANNED`).
- **Bold Serif + Small Caps UI** — Language prompt displays `𝐒ᴇʟᴇᴄᴛ ʏᴏᴜʀ ꜱᴡᴇᴇᴛʏ ʟᴀɴɢᴜᴀɢᴇ ✨` in Unicode Bold Serif + Small Caps. Main menu, Settings, About, Rules, Help, Mini-Games menu, and game prompts/results use Bold Serif headings + Small Caps body text (keeping `/commands`, emojis, HTML entities, and Indic scripts intact). *(Telegram native Quiz Poll questions/options remain plain text.)*
- **10 Playable Mini-Games** — Including **1,246 unique Emoji Guess puzzles** (`emoji_data.py`) with 4 same-category options and non-repeating per-chat rotation, plus 2-player Battle Quiz.
- **Anonymous Native Quiz Polls** — Percentages only by default (`poll_anonymous: True`; toggleable in `/owner`). Minimal `🏆 Leaderboard` button below each poll opens strictly in Bot DM. *(Note: Telegram stops sending individual `PollAnswer` updates when native polls are anonymous.)*
- **Owner-Only Hidden Commands** — `/owner`, `/stats`, `/broadcast`, and `/mystats` are hidden from members' menus and `/help`, visible only in the `OWNER_ID` chat menu (`BotCommandScopeChat`), and silently ignored if typed by non-owners.
- **Progression & Management** — XP/Levels (1–10), Daily Rewards (IST), Daily Challenges, Achievements, Weekly Tournaments, Group Admin Panel (`/panel`), and 12-Section Owner Dashboard (`/owner`).

## Included Files (13)

| File | Purpose |
| --- | --- |
| `main.py` | Entry point, native polls, 15-min rotation, DM admin-group language flow, owner-hidden commands |
| `questions.py` | Strict 6-language 500×6 builder (3,000 unique Qs) + legacy `QUESTIONS_ML/EN/TA` |
| `questions_data_world.py` | World capitals, currencies & continents tables (`en`/`ml`/`hi`/`te`/`kn`) |
| `questions_data_gk.py` | India, science, history, books, landmarks, sports & rivers tables |
| `questions_data_ta.py` | Verified pure Tamil (`ta`) translation tables & 25 curated Tamil GK questions |
| `emoji_data.py` | 1,246 unique Emoji Guess puzzles grouped by category |
| `quizora_db.py` | Pre-migration backups, safe migrations, XP, rewards, tournaments & analytics |
| `quizora_ui.py` | Bold Serif + Small Caps menus, minimal language prompt & DM group picker |
| `quizora_games.py` | 10 mini-games incl. non-repeating 1,246-puzzle Emoji Guess & 2-player Battle |
| `quizora_admin.py` | Owner 12-section dashboard & scoped Group Admin panel (JSON/CSV import) |
| `requirements.txt` | Python dependencies (`python-telegram-bot[job-queue]`, `python-dotenv`, `tzdata`) |
| `test_quizora.py` | 12-suite offline verification script |
| `README.md` | Setup, upgrade & command reference |

## Setup / Upgrade

1. **Back up** your existing bot folder and SQLite `.db` files.
2. **Extract** all files from `quizora_bot_upgrade.zip` into your existing bot directory (keep your existing `database.py`, `features.py`, `.env`, and `.db` files).
3. **Ensure `.env` contains:**
   ```env
   BOT_TOKEN=your_telegram_bot_token
   OWNER_ID=your_numeric_telegram_user_id
   ```
4. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
5. **Run offline checks (optional):**
   ```bash
   python3 test_quizora.py
   ```
6. **Start the bot:**
   ```bash
   python3 main.py
   ```

> **Tip:** After restarting, send `/start` to your bot in DM once so Telegram registers your scoped Owner command menu (`/owner`, `/stats`, `/mystats`, `/broadcast`). Members will not see these commands.

## Commands

- **Members:** `/start`, `/profile`, `/rank`, `/top` (`/leaderboard`), `/daily`, `/streak`, `/challenges`, `/achievements`, `/games`, `/tournament`, `/rules`, `/help`
- **Group Admins:** `/panel`, `/quiz`, `/nextq`, `/stopquiz`
- **Owner Only (hidden from members):** `/owner`, `/stats`, `/mystats`, `/broadcast`
