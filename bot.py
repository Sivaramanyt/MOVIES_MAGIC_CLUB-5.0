"""Movie Magic Club 5.0 — Telegram auto-filter bot.

python-telegram-bot (Bot API) + MongoDB. No Pyrogram / no userbot needed:
the bot indexes your storage channel as an admin and delivers files with
their stored file_id.

Run:  python bot.py
"""
import logging

from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters,
)

import config
from database import db
from plugins import start, index, search, callbacks, admin

logging.basicConfig(
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    level=logging.INFO,
)
log = logging.getLogger(__name__)

MEDIA_FILTER = filters.Document.ALL | filters.VIDEO


async def post_init(app: Application) -> None:
    me = await app.bot.get_me()
    app.bot_data["username"] = me.username
    app.bot_data["ADMINS"] = config.ADMINS
    await db.init_indexes()
    log.info("Bot started as @%s | admins: %s | channel: %s",
             me.username, config.ADMINS, config.CHANNEL_ID)


def main() -> None:
    app = (
        Application.builder()
        .token(config.BOT_TOKEN)
        .post_init(post_init)
        .build()
    )

    # ── commands ──────────────────────────────────────────────────────────
    app.add_handler(CommandHandler("start", start.start_handler))
    app.add_handler(CommandHandler("help", start.help_handler))
    app.add_handler(CommandHandler("stats", admin.stats_handler))
    app.add_handler(CommandHandler("broadcast", admin.broadcast_handler))
    app.add_handler(CommandHandler("dbdelete", admin.delete_handler))

    # ── indexing ──────────────────────────────────────────────────────────
    app.add_handler(MessageHandler(
        filters.ChatType.CHANNEL & filters.Chat(chat_id=config.CHANNEL_ID)
        & MEDIA_FILTER,
        index.channel_post_handler,
    ))
    app.add_handler(MessageHandler(
        filters.ChatType.PRIVATE & MEDIA_FILTER,
        index.pm_index_handler,
    ))

    # ── group search (plain text messages in groups) ──────────────────────
    app.add_handler(MessageHandler(
        filters.ChatType.GROUPS & filters.TEXT & ~filters.COMMAND,
        search.group_search_handler,
    ))

    # ── button navigation ─────────────────────────────────────────────────
    app.add_handler(CallbackQueryHandler(callbacks.callback_handler))

    log.info("Polling started…")
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == "__main__":
    main()
