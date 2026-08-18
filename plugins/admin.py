"""Admin commands: /stats, /broadcast, /dbdelete (by file name search)."""
import asyncio
import logging

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from database import db
from utils.helpers import esc

log = logging.getLogger(__name__)


def _is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    user = update.effective_user
    return bool(user) and user.id in context.application.bot_data["ADMINS"]


async def stats_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_admin(update, context):
        return
    files = await db.count_files()
    movies = await db.count_movies()
    users = await db.count_users()
    await update.effective_message.reply_text(
        f"📊 <b>Bot Stats</b>\n\n"
        f"📁 Files indexed : <b>{files}</b>\n"
        f"🎬 Movies          : <b>{movies}</b>\n"
        f"👥 Bot users       : <b>{users}</b>",
        parse_mode=ParseMode.HTML,
    )


async def broadcast_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_admin(update, context):
        return
    msg = update.effective_message
    source = msg.reply_to_message
    if not source:
        await msg.reply_text("Reply to the message you want to broadcast "
                             "with /broadcast")
        return

    user_ids = await db.all_user_ids()
    status = await msg.reply_text(f"📣 Broadcasting to {len(user_ids)} users…")

    ok, fail = 0, 0
    for uid in user_ids:
        try:
            await context.bot.copy_message(
                chat_id=uid, from_chat_id=source.chat_id,
                message_id=source.message_id)
            ok += 1
        except Exception:
            fail += 1
        await asyncio.sleep(0.05)          # stay inside Telegram rate limits

    await status.edit_text(f"📣 Broadcast done\n✅ Sent: {ok}\n❌ Failed: {fail}")


async def delete_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/dbdelete <name> — delete every indexed file matching <name>."""
    if not _is_admin(update, context):
        return
    query = " ".join(context.args or []).strip()
    if not query:
        await update.effective_message.reply_text("Usage: /dbdelete <movie name>")
        return
    result = await db.files.delete_many(db._query_filter(query))
    await update.effective_message.reply_text(
        f"🗑 Deleted <b>{result.deleted_count}</b> file(s) matching "
        f"<b>{esc(query)}</b>", parse_mode=ParseMode.HTML)
