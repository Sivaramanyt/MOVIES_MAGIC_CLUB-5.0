"""Parse a raw Telegram file name / caption into movie metadata.

Example:
    "Leo.2023.Tamil.1080p.WEB-DL.x265.ESub.mkv"
        -> title="Leo", year=2023, language="Tamil", quality="1080p"
"""
import re

YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")
QUALITY_RE = re.compile(
    r"\b(2160p|1440p|1080p|720p|576p|480p|360p|240p|144p|8k|4k|2k)\b", re.IGNORECASE
)

# Token -> canonical language name
LANGUAGES = {
    "tamil": "Tamil", "tam": "Tamil",
    "telugu": "Telugu", "tel": "Telugu",
    "hindi": "Hindi", "hin": "Hindi",
    "malayalam": "Malayalam", "mal": "Malayalam", "mallu": "Malayalam",
    "kannada": "Kannada", "kan": "Kannada",
    "english": "English", "eng": "English",
    "bengali": "Bengali", "ben": "Bengali",
    "marathi": "Marathi",
    "punjabi": "Punjabi", "panjabi": "Punjabi",
    "gujarati": "Gujarati",
    "urdu": "Urdu",
    "korean": "Korean", "kor": "Korean",
    "japanese": "Japanese", "jpn": "Japanese",
    "chinese": "Chinese", "chn": "Chinese",
    "spanish": "Spanish", "spa": "Spanish",
    "french": "French", "fre": "French",
    "german": "German", "ger": "German",
    "russian": "Russian", "rus": "Russian",
    "arabic": "Arabic",
    "turkish": "Turkish",
    "thai": "Thai",
}

# Release-tag junk that must never be part of the title
JUNK_TOKENS = {
    "hdrip", "hd-rip", "webrip", "web-dl", "webdl", "web", "bluray", "blu-ray",
    "brrip", "bdrip", "dvdrip", "dvdscr", "dvd", "predvd", "pre-dvd", "camrip",
    "cam", "hdcam", "hdts", "hd-ts", "ts", "telesync", "tc", "hdtv", "pdtv",
    "x264", "x265", "h264", "h265", "hevc", "avc", "10bit", "8bit", "bit",
    "aac", "ac3", "eac3", "mp3", "dts", "ddp", "ddp5", "dd5", "atmos", "ma",
    "5", "1", "5.1", "7.1", "2.0", "6ch", "8ch", "2ch",
    "esub", "esubs", "sub", "subs", "subbed", "hc", "hardsub", "softsub",
    "multi", "dual", "audio", "line", "org", "original", "proper", "repack",
    "extended", "uncut", "unrated", "cut", "remastered", "restored", " Directors",
    "amzn", "amazon", "nf", "netflix", "dsnp", "hotstar", "zee5", "zee", "mx",
    "prime", "appletv", "atvp", "hulu", "sonyliv", "sony", "jio", "aha",
    "hq", "hd", "uhd", "fhd", "sd", "4k", "8k",
    "mkv", "mp4", "avi", "mov", "wmv", "flv", "m4v", "3gp",
    "www", "http", "https", "com", "net", "in", "to", "cc", "me", "link",
    "download", "watch", "online", "free", "full", "movie", "movies", "film",
    "sample", "trailer", "teaser", "promo", "uncensored", "censored",
    "700mb", "1gb", "2gb", "400mb", "900mb", "gb", "mb",
    "vol", "part", "pt", "chapter", "version",
    "tamilrockers", "tamilyogi", "isaimini", "movierulz", "kuttymovies",
    "filmyzilla", "filmywap", "worldfree4u", "bolly4u", "ssr", "yts", "rarbg",
    "ettv", "ethd", "fgt", "psa", "yify", "galaxyrg", "tgx",
}

_SPLIT_RE = re.compile(r"[^A-Za-z0-9]+")


def _tokens(raw: str) -> list[str]:
    return [t for t in _SPLIT_RE.split(raw) if t]


def parse_filename(file_name: str, caption: str = "") -> dict:
    """Return {'title', 'year', 'language', 'quality', 'title_key', 'name'}.

    `name` is the fully normalized haystack used for search.
    `title_key` is the lowercase title used for grouping.
    """
    raw = (file_name or caption or "Unknown").strip()
    tokens = _tokens(raw)
    lower = [t.lower() for t in tokens]

    # ── year / quality ────────────────────────────────────────────────────
    year_m = YEAR_RE.search(raw)
    year = int(year_m.group(1)) if year_m else None
    qual_m = QUALITY_RE.search(raw)
    quality = qual_m.group(1).upper().replace("P", "p") if qual_m else "Unknown"
    if quality.lower() in ("4k", "8k", "2k"):
        quality = quality.upper()

    # ── language ──────────────────────────────────────────────────────────
    found: list[str] = []
    for t in lower:
        if t in LANGUAGES and LANGUAGES[t] not in found:
            found.append(LANGUAGES[t])
    if ("dual" in lower or "multi" in lower) and len(found) < 2:
        language = "Dual Audio" if "dual" in lower else "Multi Audio"
    elif len(found) > 1:
        language = " + ".join(found[:2])
    elif found:
        language = found[0]
    else:
        language = "Unknown"

    # ── title: tokens until first year/quality/lang/junk token ────────────
    title_tokens: list[str] = []
    for tok, low in zip(tokens, lower):
        if low in JUNK_TOKENS or low in LANGUAGES:
            break
        if YEAR_RE.fullmatch(tok) or QUALITY_RE.fullmatch(tok):
            break
        title_tokens.append(tok)
    title = " ".join(title_tokens).strip() or " ".join(tokens[:4]).strip()
    title = title[:60]

    # normalized haystack: every token that is not pure junk, lowercased
    hay = " ".join(lower)
    hay = re.sub(r"\s+", " ", hay).strip()

    return {
        "title": title or "Unknown",
        "title_key": (title or "unknown").lower(),
        "year": year,
        "language": language,
        "quality": quality,
        "name": hay,
    }
