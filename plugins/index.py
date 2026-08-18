"""File indexing.

Two ways files enter the database:
1. AUTO   — the bot is admin in your storage channel; every new post is indexed.
2. MANUAL — an admin sends/forwards files to the bot in PM (use this for the
            files that were already in the channel before the bot existed).
"""
import logging

from telegram import Update
from telegram.ext import ContextTypes

from database import db
from utils.parser import parse_filename
from utils.helpers import esc, movie_label

log = logging.getLogger(__name__)


async def _extract_and_save(message) -> tuple[bool, dict | None]:
    """Save the media in a message. Returns (is_new, parsed_meta)."""
    media = message.document or message.video
    if not media:
        return False, None

    file_name = getattr(media, "file_name", None) or (message.caption or "")
    meta = parse_filename(file_name, message.caption or "")

    doc = {
        "file_id": media.file_id,
        "file_unique_id": media.file_unique_id,
        "file_name": file_name,
        "caption": message.caption or "",
        "size": getattr(media, "file_size", None),
        "msg_id": message.message_id,
        "chat_id": message.chat_id,
        **meta,
    }
    is_new = await db.save_file(doc)
    return is_new, meta


async def channel_post_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Auto-index everything posted in the storage channel."""
    msg = update.channel_post
    if not msg:
        return
    is_new, meta = await _extract_and_save(msg)
    if meta:
        log.info("Channel index %s: %s", "new" if is_new else "dup",
                 movie_label(meta["title"], meta["year"]))


async def pm_index_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Admins can send/forward files to the bot in PM to index them."""
    user = update.effective_user
    if user.id not in context.application.bot_data["ADMINS"]:
        return
    msg = update.effective_message
    is_new, meta = await _extract_and_save(msg)
    if not meta:
        return
    if is_new:
        await msg.reply_text(
            f"✅ <b>Indexed</b>\n\n"
            f"🎬 {esc(movie_label(meta['title'], meta['year']))}\n"
            f"🗣 {esc(meta['language'])}  |  📺 {esc(meta['quality'])}",
        )
    else:
        await msg.reply_text("⚠️ Already indexed (same file).")
