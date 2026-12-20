import time
from typing import Optional

from fastapi import HTTPException
from pymongo import DESCENDING

from .db import get_db


def _clean_post(doc: dict) -> dict:
    return {
        "id": int(doc["post_id"]),
        "u": doc["u"],
        "x": doc["x"],
        "n": int(doc.get("n", 0)),
    }


def get_user_state(email: str) -> dict:
    db = get_db()
    doc = db["agrilens_user_data"].find_one({"email": email}) or {}
    posts = [_clean_post(p) for p in db["agrilens_posts"].find({}, sort=[("created_at", DESCENDING)]).limit(50)]
    return {
        "scans": doc.get("scans", [])[:30],
        "saved": doc.get("saved", [])[:25],
        "likes": [int(x) for x in doc.get("likes", [])],
        "wxCity": doc.get("wxCity", ""),
        "loc": doc.get("loc"),
        "posts": posts,
    }


def save_user_state(email: str, scans: Optional[list] = None, saved: Optional[list] = None,
                    likes: Optional[list] = None, wxCity: Optional[str] = None,
                    loc: Optional[dict] = None) -> dict:
    db = get_db()
    upd: dict = {"updated_at": int(time.time())}
    if scans is not None:
        upd["scans"] = scans[:30]
    if saved is not None:
        upd["saved"] = [str(x)[:40] for x in saved[:25]]
    if likes is not None:
        upd["likes"] = [int(x) for x in likes[:200]]
    if wxCity is not None:
        upd["wxCity"] = wxCity[:80]
    if loc is not None:
        upd["loc"] = loc
    db["agrilens_user_data"].update_one({"email": email}, {"$set": upd, "$setOnInsert": {"email": email}}, upsert=True)
    return {"ok": True}


def create_post(user: dict, text: str) -> dict:
    clean = text.strip()
    if not clean:
        raise HTTPException(400, "Write something to share first")
    db = get_db()
    post_id = int(time.time() * 1000)
    doc = {
        "post_id": post_id,
        "u": user["name"],
        "email": user["email"],
        "x": clean[:600],
        "n": 0,
        "created_at": post_id,
    }
    db["agrilens_posts"].insert_one(doc)
    return _clean_post(doc)


def toggle_like(email: str, post_id: int) -> dict:
    db = get_db()
    ud = db["agrilens_user_data"].find_one({"email": email}) or {}
    likes = [int(x) for x in ud.get("likes", [])]
    liked = post_id in likes
    if liked:
        likes = [x for x in likes if x != post_id]
    else:
        likes.append(post_id)
    db["agrilens_user_data"].update_one(
        {"email": email},
        {"$set": {"likes": likes, "updated_at": int(time.time())}, "$setOnInsert": {"email": email}},
        upsert=True,
    )
    return {"likes": likes, "liked": not liked}
