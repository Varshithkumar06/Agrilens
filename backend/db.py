import threading
from typing import Optional

from fastapi import HTTPException
from pymongo import ASCENDING, DESCENDING, MongoClient

from .config import settings

_lock = threading.Lock()
_client: Optional[MongoClient] = None
_db = None
_indexes_ready = False

DEFAULT_POSTS = [
    {
        "post_id": 1,
        "u": "Meera, Mandya",
        "email": "",
        "x": "Switched to drip on my tomatoes this season. Water use is down by a third and leaves look cleaner.",
        "n": 24,
        "created_at": 1,
    },
    {
        "post_id": 2,
        "u": "Ravi, Dharwad",
        "email": "",
        "x": "Early blight showed up after the humid week. Removing lower leaves right away stopped it spreading.",
        "n": 17,
        "created_at": 2,
    },
    {
        "post_id": 3,
        "u": "Anita, Belagavi",
        "email": "",
        "x": "Neem cake in the soil before sowing has kept my chilli beds free of nematodes two years running.",
        "n": 31,
        "created_at": 3,
    },
]


def get_db():
    global _client, _db, _indexes_ready
    if not settings.mongo_uri:
        raise HTTPException(503, "MONGO_URI is not configured in .env")
    with _lock:
        if _db is None:
            _client = MongoClient(settings.mongo_uri, serverSelectionTimeoutMS=10000)
            _db = _client.get_default_database()
        if not _indexes_ready:
            _db["agrilens_users"].create_index([("email", ASCENDING)], unique=True)
            _db["agrilens_sessions"].create_index([("token_hash", ASCENDING)], unique=True)
            _db["agrilens_sessions"].create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)
            _db["agrilens_otps"].create_index([("email", ASCENDING), ("purpose", ASCENDING)])
            _db["agrilens_otps"].create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)
            _db["agrilens_user_data"].create_index([("email", ASCENDING)], unique=True)
            _db["agrilens_posts"].create_index([("post_id", ASCENDING)], unique=True)
            _db["agrilens_posts"].create_index([("created_at", DESCENDING)])
            if _db["agrilens_posts"].count_documents({}) == 0:
                _db["agrilens_posts"].insert_many([dict(p) for p in DEFAULT_POSTS])
            _indexes_ready = True
        return _db
