"""/start and /help — plus PM file delivery through deep links.

When a user taps "📩 Get File (PM)" in the group, Telegram opens the bot PM
with:  /start file_<file_db_id>   and the bot sends the movie file here.
"""
import logging

from bson import ObjectId
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

import config
from database import db
from utils.helpers import esc, human_size, movie_label

log = logging.getLogger(__name__)

WELCOME = (
    "👋 <b>Hi {name}!</b>\n\n"
    "I'm the <b>Movie Magic Club</b> bot 🎬\n"
    "Type any movie name in the group — I'll find the file and send it here in PM.\n\n"
    "• Search by name: <code>Leo</code>\n"
    "• With year: <code>Leo 2023</code>\n"
    "• By language: <code>Leo Tamil</code>"
)

HELP = (
    "<b>How to use</b>\n"
    "1️⃣ Send the movie name in the group (e.g. <code>Leo</code>)\n"
    "2️⃣ Pick the correct movie from the list\n"
    "3️⃣ Choose language 🗣\n"
    "4️⃣ Choose quality 📺\n"
    "5️⃣ Tap <b>📩 Get File (PM)</b> — the file arrives here\n\n"
    "⚠️ You must /start the bot once before I can send you files."
)


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.effective_message
    user = update.effective_user
    if not msg or not user:
        return

    # Group /start -> short pointer; PM /start -> welcome + maybe file
    if msg.chat.type != "private":
        await msg.reply_text(
            "🎬 Send a movie name here and I'll deliver the file to your PM!")
        return

    await db.add_user(user.id, user.full_name)

    payload = context.args[0] if context.args else ""
    if payload.startswith("file_"):
        await _send_file(msg, user, payload[5:])
    else:
        await msg.reply_text(WELCOME.format(name=esc(user.first_name)),
                             parse_mode=ParseMode.HTML)


async def help_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_message:
        await update.effective_message.reply_text(HELP, parse_mode=ParseMode.HTML)


async def _send_file(msg, user, oid_str: str) -> None:
    try:
        oid = ObjectId(oid_str)
    except Exception:
        await msg.reply_text("⚠️ Invalid file link.")
        return

    doc = await db.get_file_by_id(oid)
    if not doc:
        await msg.reply_text("⚠️ File not found — it may have been removed. "
                             "Search again in the group.")
        return

    caption = (
        f"🎬 <b>{esc(movie_label(doc['title'], doc.get('year')))}</b>\n\n"
        f"🗣 Language : {esc(doc.get('language', 'Unknown'))}\n"
        f"📺 Quality  : {esc(doc.get('quality', 'Unknown'))}\n"
        f"📦 Size       : {human_size(doc.get('size'))}"
    )
    if config.CUSTOM_CAPTION:
        caption += f"\n\n{config.CUSTOM_CAPTION}"

    try:
        await msg.reply_document(
            document=doc["file_id"],
            caption=caption,
            parse_mode=ParseMode.HTML,
        )
    except Exception as e:
        log.error("send_document failed: %s", e)
        await msg.reply_text("❌ Couldn't send the file. Please try again later.")
