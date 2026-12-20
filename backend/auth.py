import hashlib
import hmac
import os
import re
import secrets
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException, Request

from .db import get_db

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SESSION_TTL = 7 * 24 * 3600
OTP_TTL = 10 * 60
MAX_OTP_ATTEMPTS = 5


def _token_key(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _otp_hash(salt_hex: str, email: str, purpose: str, otp: str) -> str:
    raw = f"{salt_hex}:{email}:{purpose}:{otp}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _hash_pw(password: str, salt_hex: Optional[str] = None) -> tuple[str, str]:
    salt = bytes.fromhex(salt_hex) if salt_hex else os.urandom(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1)
    return salt.hex(), digest.hex()


def _create_session(email: str, name: str) -> str:
    db = get_db()
    token = secrets.token_urlsafe(32)
    now = time.time()
    db["agrilens_sessions"].insert_one({
        "token_hash": _token_key(token),
        "email": email,
        "name": name,
        "exp": now + SESSION_TTL,
        "expires_at": datetime.now(timezone.utc) + timedelta(seconds=SESSION_TTL),
        "created_at": int(now),
    })
    return token


def _issue_otp(email: str, purpose: str) -> str:
    db = get_db()
    otp = f"{secrets.randbelow(1_000_000):06d}"
    salt_hex = os.urandom(8).hex()
    now = time.time()
    db["agrilens_otps"].delete_many({"email": email, "purpose": purpose})
    db["agrilens_otps"].insert_one({
        "email": email,
        "purpose": purpose,
        "salt": salt_hex,
        "otp_hash": _otp_hash(salt_hex, email, purpose, otp),
        "attempts": 0,
        "exp": now + OTP_TTL,
        "expires_at": datetime.now(timezone.utc) + timedelta(seconds=OTP_TTL),
        "created_at": int(now),
    })
    return otp


def _consume_otp(email: str, purpose: str, otp: str):
    clean_otp = re.sub(r"\s+", "", otp or "")
    if not re.fullmatch(r"\d{6}", clean_otp):
        raise HTTPException(400, "Enter the 6-digit verification code")
    db = get_db()
    rec = db["agrilens_otps"].find_one({"email": email, "purpose": purpose})
    if not rec:
        raise HTTPException(400, "No active verification code found. Please request a new one.")
    if rec.get("exp", 0) < time.time():
        db["agrilens_otps"].delete_one({"_id": rec["_id"]})
        raise HTTPException(400, "Verification code expired. Please request a new one.")
    if rec.get("attempts", 0) >= MAX_OTP_ATTEMPTS:
        db["agrilens_otps"].delete_one({"_id": rec["_id"]})
        raise HTTPException(429, "Too many wrong attempts. Please request a new code.")
    expected = _otp_hash(rec["salt"], email, purpose, clean_otp)
    if not hmac.compare_digest(expected, rec["otp_hash"]):
        new_attempts = rec.get("attempts", 0) + 1
        if new_attempts >= MAX_OTP_ATTEMPTS:
            db["agrilens_otps"].delete_one({"_id": rec["_id"]})
            raise HTTPException(429, "Too many wrong attempts. Please request a new code.")
        db["agrilens_otps"].update_one({"_id": rec["_id"]}, {"$set": {"attempts": new_attempts}})
        raise HTTPException(400, "Incorrect verification code")
    db["agrilens_otps"].delete_one({"_id": rec["_id"]})


def signup_pending(name: str, email: str, password: str) -> tuple[str, str, str]:
    clean_name = name.strip()
    clean_email = email.strip().lower()
    if len(clean_name) < 2:
        raise HTTPException(400, "Enter your name (at least 2 characters)")
    if not EMAIL_RE.match(clean_email):
        raise HTTPException(400, "Enter a valid email address")
    if len(password) < 6:
        raise HTTPException(400, "Password needs at least 6 characters")
    db = get_db()
    existing = db["agrilens_users"].find_one({"email": clean_email})
    if existing and existing.get("verified"):
        raise HTTPException(409, "An account with this email already exists. Please sign in.")
    salt_hex, pw_hash = _hash_pw(password)
    now = int(time.time())
    db["agrilens_users"].update_one(
        {"email": clean_email},
        {"$set": {
            "name": clean_name,
            "email": clean_email,
            "salt": salt_hex,
            "hash": pw_hash,
            "verified": False,
            "updated_at": now,
        }, "$setOnInsert": {"created_at": now}},
        upsert=True,
    )
    otp = _issue_otp(clean_email, "verify")
    return clean_name, clean_email, otp


def verify_signup_otp(email: str, otp: str) -> tuple[str, dict]:
    clean_email = email.strip().lower()
    if not EMAIL_RE.match(clean_email):
        raise HTTPException(400, "Enter a valid email address")
    db = get_db()
    user = db["agrilens_users"].find_one({"email": clean_email})
    if not user:
        raise HTTPException(404, "Account not found. Please sign up first.")
    _consume_otp(clean_email, "verify", otp)
    db["agrilens_users"].update_one(
        {"email": clean_email},
        {"$set": {"verified": True, "updated_at": int(time.time())}},
    )
    token = _create_session(clean_email, user["name"])
    return token, {"name": user["name"], "email": clean_email}


def request_otp(email: str, purpose: str) -> tuple[str, str, str]:
    clean_email = email.strip().lower()
    if not EMAIL_RE.match(clean_email):
        raise HTTPException(400, "Enter a valid email address")
    if purpose not in ("verify", "reset"):
        raise HTTPException(400, "Invalid OTP purpose")
    db = get_db()
    user = db["agrilens_users"].find_one({"email": clean_email})
    if not user:
        raise HTTPException(404, "No account found with that email")
    if purpose == "verify" and user.get("verified"):
        raise HTTPException(400, "Account is already verified. Please sign in.")
    otp = _issue_otp(clean_email, purpose)
    return user["name"], clean_email, otp


def login(email: str, password: str) -> tuple[Optional[str], dict, bool, Optional[str]]:
    clean_email = email.strip().lower()
    if not EMAIL_RE.match(clean_email) or not password:
        raise HTTPException(400, "Enter a valid email and password")
    db = get_db()
    u = db["agrilens_users"].find_one({"email": clean_email})
    if not u:
        raise HTTPException(401, "Invalid email or password")
    _, computed = _hash_pw(password, u.get("salt"))
    if not hmac.compare_digest(computed, u.get("hash", "")):
        raise HTTPException(401, "Invalid email or password")
    if not u.get("verified"):
        otp = _issue_otp(clean_email, "verify")
        return None, {"name": u["name"], "email": clean_email}, False, otp
    token = _create_session(clean_email, u["name"])
    return token, {"name": u["name"], "email": clean_email}, True, None


def reset_password(email: str, otp: str, new_password: str) -> dict:
    clean_email = email.strip().lower()
    if not EMAIL_RE.match(clean_email):
        raise HTTPException(400, "Enter a valid email address")
    if len(new_password) < 6:
        raise HTTPException(400, "Password needs at least 6 characters")
    db = get_db()
    user = db["agrilens_users"].find_one({"email": clean_email})
    if not user:
        raise HTTPException(404, "No account found with that email")
    _consume_otp(clean_email, "reset", otp)
    salt_hex, pw_hash = _hash_pw(new_password)
    db["agrilens_users"].update_one(
        {"email": clean_email},
        {"$set": {"salt": salt_hex, "hash": pw_hash, "verified": True, "updated_at": int(time.time())}},
    )
    db["agrilens_sessions"].delete_many({"email": clean_email})
    return {"name": user["name"], "email": clean_email}


def extract_token(request: Request) -> str:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return (request.cookies.get("al_token") or "").strip()


def get_user(token: str) -> Optional[dict]:
    if not token:
        return None
    db = get_db()
    tk = _token_key(token)
    sess = db["agrilens_sessions"].find_one({"token_hash": tk})
    if not sess:
        return None
    if sess.get("exp", 0) < time.time():
        db["agrilens_sessions"].delete_one({"token_hash": tk})
        return None
    return {"name": sess["name"], "email": sess["email"]}


def logout(token: str):
    if token:
        get_db()["agrilens_sessions"].delete_one({"token_hash": _token_key(token)})


async def require_user(request: Request) -> dict:
    user = get_user(extract_token(request))
    if not user:
        raise HTTPException(401, "Authentication required")
    return user
