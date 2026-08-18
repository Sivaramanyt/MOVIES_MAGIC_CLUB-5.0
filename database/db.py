"""MongoDB layer (motor, async). Three collections:

files     — every indexed movie file
sessions  — short-lived group search sessions (button navigation state)
users     — everyone who started the bot in PM (stats / broadcast)
"""
import re
from datetime import datetime, timezone

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING, DESCENDING
from pymongo.errors import DuplicateKeyError

import config

_client = AsyncIOMotorClient(config.MONGO_URI)
db = _client[config.DB_NAME]

files = db.files
sessions = db.sessions
users = db.users


async def init_indexes() -> None:
    await files.create_index([("file_unique_id", ASCENDING)], unique=True)
    await files.create_index([("title_key", ASCENDING), ("year", DESCENDING)])
    await files.create_index([("name", ASCENDING)])
    await sessions.create_index([("created_at", ASCENDING)],
                                expireAfterSeconds=config.SESSION_TTL)


# ── files ──────────────────────────────────────────────────────────────────

async def save_file(doc: dict) -> bool:
    """Insert one file doc. Returns False if it was already indexed."""
    try:
        await files.insert_one(doc)
        return True
    except DuplicateKeyError:
        return False


def _query_filter(query: str) -> dict:
    """Every word must appear in the normalized name haystack (any order)."""
    words = [re.escape(w) for w in re.split(r"\s+", query.strip()) if w]
    if not words:
        return {"_id": None}
    return {"$and": [{"name": {"$regex": w, "$options": "i"}} for w in words]}


async def search_movies(query: str) -> list[dict]:
    """Group matches into distinct movies: [{title, title_key, year, count}]."""
    pipeline = [
        {"$match": _query_filter(query)},
        {"$group": {
            "_id": {"t": "$title_key", "y": "$year"},
            "title": {"$first": "$title"},
            "year": {"$first": "$year"},
            "count": {"$sum": 1},
        }},
        {"$sort": {"year": DESCENDING, "title": ASCENDING}},
        {"$limit": config.MAX_RESULTS},
    ]
    out = []
    async for row in files.aggregate(pipeline):
        out.append({
            "title": row["title"],
            "title_key": row["_id"]["t"],
            "year": row.get("year"),
            "count": row["count"],
        })
    return out


async def get_languages(title_key: str, year: int | None) -> list[str]:
    return sorted(await files.distinct("language",
                                       {"title_key": title_key, "year": year}))


async def get_qualities(title_key: str, year: int | None, language: str) -> list[str]:
    return await files.distinct("quality", {
        "title_key": title_key, "year": year, "language": language,
    })


async def get_file(title_key: str, year: int | None, language: str,
                   quality: str) -> dict | None:
    return await files.find_one(
        {"title_key": title_key, "year": year,
         "language": language, "quality": quality},
        sort=[("_id", DESCENDING)],
    )


async def get_file_by_id(oid) -> dict | None:
    return await files.find_one({"_id": oid})


async def count_files() -> int:
    return await files.count_documents({})


async def count_movies() -> int:
    rows = await files.aggregate([
        {"$group": {"_id": {"t": "$title_key", "y": "$year"}}},
        {"$count": "n"},
    ]).to_list(1)
    return rows[0]["n"] if rows else 0


# ── sessions ───────────────────────────────────────────────────────────────

async def create_session(user_id: int, chat_id: int, query: str,
                         results: list[dict]) -> str:
    res = await sessions.insert_one({
        "user_id": user_id,
        "chat_id": chat_id,
        "query": query,
        "results": results,
        "created_at": datetime.now(timezone.utc),
    })
    return str(res.inserted_id)


async def get_session(sid: str) -> dict | None:
    from bson import ObjectId
    try:
        return await sessions.find_one({"_id": ObjectId(sid)})
    except Exception:
        return None


async def update_session(sid: str, data: dict) -> None:
    from bson import ObjectId
    try:
        await sessions.update_one({"_id": ObjectId(sid)}, {"$set": data})
    except Exception:
        pass


# ── users ──────────────────────────────────────────────────────────────────

async def add_user(user_id: int, name: str) -> None:
    await users.update_one(
        {"_id": user_id},
        {"$set": {"name": name, "last_seen": datetime.now(timezone.utc)},
         "$setOnInsert": {"joined": datetime.now(timezone.utc)}},
        upsert=True,
    )


async def all_user_ids() -> list[int]:
    return [u["_id"] async for u in users.find({}, {"_id": 1})]


async def count_users() -> int:
    return await users.count_documents({})
