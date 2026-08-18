"""Group search: user types a movie name, bot replies with matching movies."""
import logging
import re

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

import config
from database import db
from utils.helpers import esc, movies_keyboard

log = logging.getLogger(__name__)

MIN_LEN, MAX_LEN = 2, 100
_SKIP_RE = re.compile(r"^(https?://|www\.)", re.IGNORECASE)


async def group_search_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.effective_message
    user = update.effective_user
    if not msg or not user:
        return

    query = (msg.text or "").strip()
    if not (MIN_LEN <= len(query) <= MAX_LEN):
        return
    if _SKIP_RE.match(query) or query.startswith(("#", "!", ".")):
        return

    results = await db.search_movies(query)

    if not results:
        if config.NO_RESULTS_REPLY:
            await msg.reply_text(
                f"❌ No movie found for <b>{esc(query)}</b>\n"
                "<i>Check the spelling or request it from the admins.</i>",
                parse_mode=ParseMode.HTML,
            )
        return

    sid = await db.create_session(user.id, msg.chat_id, query, results)

    text = (
        f"🔍 <b>{esc(query)}</b> — {len(results)} result(s)\n\n"
        "👇 Select your movie:"
    )
    await msg.reply_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=movies_keyboard(sid, results),
    )
