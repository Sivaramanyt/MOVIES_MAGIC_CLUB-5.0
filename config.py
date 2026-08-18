"""Configuration — all values come from environment variables (see .env.example)."""
import os

# Load .env file if present (optional, for local runs)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def _int_list(raw: str) -> list[int]:
    out = []
    for part in raw.replace(",", " ").split():
        try:
            out.append(int(part))
        except ValueError:
            pass
    return out


# ── Telegram ──────────────────────────────────────────────────────────────
BOT_TOKEN: str = _required("BOT_TOKEN")

# Numeric id of your private movie-storage channel (starts with -100...).
# The bot MUST be an admin there.
CHANNEL_ID: int = int(_required("CHANNEL_ID"))

# Telegram user ids with admin access to the bot (space or comma separated).
ADMINS: list[int] = _int_list(os.environ.get("ADMINS", ""))

# ── MongoDB ───────────────────────────────────────────────────────────────
MONGO_URI: str = _required("MONGO_URI")
DB_NAME: str = os.environ.get("DB_NAME", "movie_magic_club").strip() or "movie_magic_club"

# ── Behaviour ─────────────────────────────────────────────────────────────
# Reply in the group when nothing is found? (true/false)
NO_RESULTS_REPLY: bool = os.environ.get("NO_RESULTS_REPLY", "true").lower() == "true"

# Max movie results shown per search
MAX_RESULTS: int = int(os.environ.get("MAX_RESULTS", "10"))

# Extra line appended to every file caption in PM (e.g. your group/channel link)
CUSTOM_CAPTION: str = os.environ.get("CUSTOM_CAPTION", "").strip()

# Search session lifetime in seconds (buttons stop working after this)
SESSION_TTL: int = int(os.environ.get("SESSION_TTL", "1800"))
