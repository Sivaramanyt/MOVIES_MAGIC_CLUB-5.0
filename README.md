# 🎬 Movie Magic Club 5.0 — Auto Filter Bot

Telegram movie filter bot written in **Python** with
[`python-telegram-bot`](https://python-telegram-bot.org) (pure Bot API — **no
Pyrogram, no Telethon, no userbot**) and **MongoDB**.

## How it works for users

1. A user sends a movie name in your group — e.g. `Leo`
2. The bot shows matching movies with year: `🎬 Leo (2023)` / `🎬 Leo (2002)`
3. User taps a movie → bot shows available **languages** 🗣
4. User picks a language → bot shows available **qualities** 📺
5. User picks a quality → bot shows a **📩 Get File (PM)** button
6. Tapping it opens the bot's PM and the **file arrives there** ✅

> If a movie has only one language or one quality, that step is skipped
> automatically.

## Why no Pyrogram?

Everything this bot needs works through the official Bot API:

* The bot indexes your storage channel **as an admin** (receives every new post)
* Files are delivered with their stored `file_id` — instant, no re-uploading
* Deep links (`t.me/<bot>?start=...`) solve the "bots can't PM first" rule

No `API_ID` / `API_HASH` / phone login needed. Just a bot token.

---

## 🛠 Setup

### 1. Create / configure the bot with @BotFather

* `/newbot` → copy the **token**
* **IMPORTANT:** send `/setprivacy` → choose your bot → **Disable**
  (otherwise the bot can't read normal group messages, and search won't work)

### 2. Add the bot to your chats

* **Storage channel:** add the bot as **admin** (it auto-indexes every file posted there)
* **Movie group:** add the bot as a member (admin recommended so it can delete/clean up)

### 3. MongoDB

Use your existing MongoDB Atlas cluster. Copy the connection string
(`mongodb+srv://...`) — the bot uses its own database name
(`movie_magic_club` by default), nothing else in the cluster is touched.

### 4. Environment variables

Copy `.env.example` → `.env` and fill it in (or set vars in your host's panel):

| Variable | Required | Description |
|---|---|---|
| `BOT_TOKEN` | ✅ | Token from @BotFather |
| `CHANNEL_ID` | ✅ | Storage channel id, starts with `-100…` (forward a channel message to @userinfobot to get it) |
| `MONGO_URI` | ✅ | MongoDB connection string |
| `ADMINS` | ✅ | Your Telegram user id(s), space separated |
| `DB_NAME` | ➖ | Mongo database name (default `movie_magic_club`) |
| `NO_RESULTS_REPLY` | ➖ | `true/false` — reply when nothing is found (default `true`) |
| `MAX_RESULTS` | ➖ | Max movies shown per search (default `10`) |
| `CUSTOM_CAPTION` | ➖ | Line appended to every file caption in PM (your group link etc.) |
| `SESSION_TTL` | ➖ | Seconds before search buttons expire (default `1800`) |

### 5. Run it

**Locally / VPS**
```bash
pip install -r requirements.txt
python bot.py
```

**Docker**
```bash
docker build -t mmc5 .
docker run --env-file .env mmc5
```

**Koyeb / Render / Railway**
* Build from this repo (Dockerfile or Procfile is included)
* Start command: `python bot.py`
* Add the environment variables in the dashboard
* Use a **worker / background** service type (no web port needed — the bot polls)

---

## 📥 Indexing your movies

* **New files:** post them in the storage channel — indexed instantly.
* **Old files (already in the channel):** forward them to the bot's **PM**
  (from your admin account). You can forward batches — every file is confirmed
  with `✅ Indexed`. Duplicates are skipped automatically.
* File names should look like `Leo 2023 Tamil 1080p WEB-DL.mkv` — the parser
  extracts **title / year / language / quality** automatically. If the name is
  messy it still gets indexed; search matches on the whole name.

Supported languages out of the box: Tamil, Telugu, Hindi, Malayalam, Kannada,
English, + more (see `utils/parser.py` — easy to extend).

## 🎛 Admin commands (in PM or group)

| Command | What it does |
|---|---|
| `/stats` | Files indexed, movies, bot users |
| `/broadcast` | Reply to any message → sends it to all bot users |
| `/dbdelete <name>` | Delete every indexed file matching `<name>` |

## 📁 Project layout

```
bot.py                entry point — registers handlers
config.py             environment variables
database/db.py        MongoDB (motor) — files / sessions / users
plugins/start.py      /start, /help, PM file delivery (deep links)
plugins/search.py     group text search
plugins/callbacks.py  movie → language → quality button flow
plugins/index.py      channel auto-index + PM manual index
plugins/admin.py      stats / broadcast / dbdelete
utils/parser.py       file name → title/year/language/quality
utils/helpers.py      keyboards, formatting
```

## ⚠️ Notes

* Users must **/start the bot once** before Telegram allows it to PM them —
  the *Get File* button does this automatically.
* Search sessions expire after 30 min (buttons stop working) — just search again.
* Keep `BOT_TOKEN` and `MONGO_URI` secret. Never commit `.env`.
