"""Small shared helpers: formatting, keyboards, sizes."""
import html
from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def esc(text) -> str:
    """HTML-escape user/file-controlled text."""
    return html.escape(str(text), quote=False)


def human_size(num: int | None) -> str:
    if not num:
        return "Unknown"
    size = float(num)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.2f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024
    return f"{size:.2f} TB"


def movie_label(title: str, year: int | None) -> str:
    return f"{title} ({year})" if year else title


QUALITY_ORDER = ["144p", "240p", "360p", "480p", "720p", "1080p", "1440p",
                 "2160p", "2K", "4K", "8K", "Unknown"]


def quality_sort_key(q: str) -> int:
    try:
        return QUALITY_ORDER.index(q)
    except ValueError:
        return len(QUALITY_ORDER) - 1


# ── Keyboards (callback payloads stay well under Telegram's 64-byte limit) ──

def movies_keyboard(sid: str, results: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for i, r in enumerate(results):
        n = r.get("count", 1)
        suffix = f"  •  {n} files" if n > 1 else ""
        rows.append([InlineKeyboardButton(
            f"🎬 {movie_label(r['title'], r.get('year'))}{suffix}",
            callback_data=f"m|{sid}|{i}",
        )])
    rows.append([InlineKeyboardButton("❌ Close", callback_data=f"x|{sid}")])
    return InlineKeyboardMarkup(rows)


def languages_keyboard(sid: str, langs: list[str]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(f"🗣 {l}", callback_data=f"l|{sid}|{i}")]
            for i, l in enumerate(langs)]
    rows.append([InlineKeyboardButton("⬅️ Back", callback_data=f"s|{sid}"),
                 InlineKeyboardButton("❌ Close", callback_data=f"x|{sid}")])
    return InlineKeyboardMarkup(rows)


def qualities_keyboard(sid: str, quals: list[str]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(f"📺 {q}", callback_data=f"q|{sid}|{i}")]
            for i, q in enumerate(sorted(quals, key=quality_sort_key))]
    rows.append([InlineKeyboardButton("⬅️ Back", callback_data=f"k|{sid}"),
                 InlineKeyboardButton("❌ Close", callback_data=f"x|{sid}")])
    return InlineKeyboardMarkup(rows)


def get_file_keyboard(url: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("📩 Get File (PM)", url=url)]])
