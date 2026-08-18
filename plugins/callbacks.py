"""Button navigation: movie -> language -> quality -> PM deep link.

Callback payload format:  <action>|<session_id>|<index>
  m = pick movie   l = pick language   q = pick quality
  s = back to movies   k = back to languages   x = close
"""
import logging

from telegram import Update
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import ContextTypes

from database import db
from utils.helpers import (
    esc, human_size, movie_label,
    movies_keyboard, languages_keyboard, qualities_keyboard, get_file_keyboard,
)

log = logging.getLogger(__name__)


async def _edit(query, text: str, **kwargs) -> None:
    try:
        await query.edit_message_text(text, parse_mode=ParseMode.HTML, **kwargs)
    except BadRequest as e:
        if "not modified" not in str(e).lower():
            raise


async def _show_movies(query, sess: dict, sid: str) -> None:
    text = (f"🔍 <b>{esc(sess['query'])}</b> — {len(sess['results'])} result(s)\n\n"
            "👇 Select your movie:")
    await _edit(query, text, reply_markup=movies_keyboard(sid, sess["results"]))


async def _show_languages(query, sess: dict, sid: str) -> None:
    langs = await db.get_languages(sess["sel"]["title_key"], sess["sel"]["year"])
    if not langs:
        await query.answer("Nothing found — try again.", show_alert=True)
        return
    if len(langs) == 1:                      # only one language -> skip step
        sess["sel_lang"] = langs[0]
        await db.update_session(sid, {"sel_lang": langs[0]})
        await _show_qualities(query, sess, sid)
        return
    await db.update_session(sid, {"langs": langs})
    text = (f"🎬 <b>{esc(movie_label(sess['sel']['title'], sess['sel']['year']))}</b>\n\n"
            "🗣 Select language:")
    await _edit(query, text, reply_markup=languages_keyboard(sid, langs))


async def _show_qualities(query, sess: dict, sid: str) -> None:
    quals = await db.get_qualities(sess["sel"]["title_key"], sess["sel"]["year"],
                                   sess["sel_lang"])
    if not quals:
        await query.answer("Nothing found — try again.", show_alert=True)
        return
    if len(quals) == 1:                      # only one quality -> skip step
        await _show_final(query, sess, sid, quals[0])
        return
    await db.update_session(sid, {"quals": quals})
    text = (f"🎬 <b>{esc(movie_label(sess['sel']['title'], sess['sel']['year']))}</b>\n"
            f"🗣 {esc(sess['sel_lang'])}\n\n"
            "📺 Select quality:")
    await _edit(query, text, reply_markup=qualities_keyboard(sid, quals))


async def _show_final(query, sess: dict, sid: str, quality: str) -> None:
    file_doc = await db.get_file(sess["sel"]["title_key"], sess["sel"]["year"],
                                 sess["sel_lang"], quality)
    if not file_doc:
        await query.answer("File missing — try again.", show_alert=True)
        return
    bot_username = query.get_bot().username
    url = f"https://t.me/{bot_username}?start=file_{file_doc['_id']}"
    text = (
        f"✅ <b>{esc(movie_label(sess['sel']['title'], sess['sel']['year']))}</b>\n\n"
        f"🗣 Language : {esc(sess['sel_lang'])}\n"
        f"📺 Quality  : {esc(quality)}\n"
        f"📦 Size       : {human_size(file_doc.get('size'))}\n\n"
        "👇 Tap the button — the file comes in bot PM:"
    )
    await _edit(query, text, reply_markup=get_file_keyboard(url))


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    user = update.effective_user
    data = query.data or ""
    parts = data.split("|")

    if len(parts) < 2:
        await query.answer()
        return
    action, sid = parts[0], parts[1]

    sess = await db.get_session(sid)
    if not sess:
        await query.answer("⌛ Search expired — please search again.",
                           show_alert=True)
        return
    if sess["user_id"] != user.id:
        await query.answer("⚠️ This is not your search. Send the movie name "
                           "yourself 🙂", show_alert=True)
        return

    try:
        if action == "x":
            await query.answer("Closed")
            await query.message.delete()
            return

        if action == "s":                                  # back -> movies
            await _show_movies(query, sess, sid)
        elif action == "k":                                # back -> languages
            await _show_languages(query, sess, sid)
        elif action == "m":                                # picked a movie
            sel = sess["results"][int(parts[2])]
            sess["sel"] = sel
            await db.update_session(sid, {"sel": sel})
            await _show_languages(query, sess, sid)
        elif action == "l":                                # picked a language
            lang = sess.get("langs", [])[int(parts[2])]
            sess["sel_lang"] = lang
            await db.update_session(sid, {"sel_lang": lang})
            await _show_qualities(query, sess, sid)
        elif action == "q":                                # picked a quality
            quality = sess.get("quals", [])[int(parts[2])]
            await _show_final(query, sess, sid, quality)
        else:
            await query.answer()
            return
        try:
            await query.answer()
        except BadRequest:
            pass          # already answered inside a step — ignore
    except (IndexError, ValueError, KeyError):
        await query.answer("⌛ Search expired — please search again.",
                           show_alert=True)
    except BadRequest as e:
        log.warning("callback failed: %s", e)
