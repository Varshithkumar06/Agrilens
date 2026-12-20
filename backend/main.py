import json
import logging
import sys
from pathlib import Path
from typing import Literal, Optional

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = "backend"

from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import auth
from . import gemini_service as gs
from . import mail_service
from . import store
from . import weather_service as ws
from .config import ROOT, settings
from .pesticide_db import PesticideDB
from .utils import JsonCache, RateLimiter, norm, sha

log = logging.getLogger("agrilens")
app = FastAPI(title="AgriLens API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors), allow_methods=["GET", "POST", "PUT"], allow_headers=["*"])

# Serve frontend static files
app.mount("/", StaticFiles(directory=ROOT, html=True), name="frontend")

DB = PesticideDB()
GUIDES = JsonCache(settings.cache_dir / "guides.json")
TREATS = JsonCache(settings.cache_dir / "treatments.json")
RATE = RateLimiter()


@app.exception_handler(gs.GeminiError)
async def _gemini_err(_, e):
    return JSONResponse({"error": str(e)}, status_code=e.status)


@app.exception_handler(ws.WeatherError)
async def _weather_err(_, e):
    return JSONResponse({"error": str(e)}, status_code=e.status)


def limit(name: str, per_min: int):
    async def dep(request: Request):
        ip = request.client.host if request.client else "?"
        if not RATE.allow(f"{name}:{ip}", per_min):
            raise HTTPException(429, "Too many requests. Please wait a minute.")
    return dep


# ------------------------------------------------------------------ health
@app.get("/api/health")
async def health():
    return {"ok": True, "gemini_key": bool(settings.gemini_key), "weather_key": bool(settings.weather_key),
            "model": settings.gemini_model, "models": gs.configured_models(), "csv": DB.info}


# -------------------------------------------------------------------- auth
class SignupIn(BaseModel):
    name: str
    email: str
    password: str


class VerifyOtpIn(BaseModel):
    email: str
    otp: str


class ResendOtpIn(BaseModel):
    email: str
    purpose: Literal["verify", "reset"] = "verify"


class LoginIn(BaseModel):
    email: str
    password: str


class ForgotPasswordIn(BaseModel):
    email: str


class ResetPasswordIn(BaseModel):
    email: str
    otp: str
    password: str


class UserStateIn(BaseModel):
    scans: Optional[list[dict]] = None
    saved: Optional[list[str]] = None
    likes: Optional[list[int]] = None
    wxCity: Optional[str] = None
    loc: Optional[dict] = None


class PostIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=1500)


class LikeIn(BaseModel):
    post_id: int


def _auth_response(token: str, user: dict) -> JSONResponse:
    res = JSONResponse({"token": token, "user": user})
    res.set_cookie("al_token", token, httponly=True, samesite="lax", max_age=auth.SESSION_TTL)
    return res


@app.post("/api/auth/signup")
async def auth_signup(body: SignupIn, _=Depends(limit("auth", 20))):
    clean_name, clean_email, otp = auth.signup_pending(body.name, body.email, body.password)
    try:
        await mail_service.send_otp_email(clean_name, clean_email, otp, purpose="verify")
    except Exception as e:
        log.exception("Failed sending signup OTP")
        raise HTTPException(502, f"Could not send verification email: {e}")
    return {"requires_otp": True, "email": clean_email, "message": "Verification OTP sent to your email."}


@app.post("/api/auth/verify-otp")
async def auth_verify_otp(body: VerifyOtpIn, bg: BackgroundTasks, _=Depends(limit("auth", 20))):
    token, user = auth.verify_signup_otp(body.email, body.otp)
    bg.add_task(mail_service.send_welcome_email, user["name"], user["email"], True)
    return _auth_response(token, user)


@app.post("/api/auth/resend-otp")
async def auth_resend_otp(body: ResendOtpIn, _=Depends(limit("auth", 20))):
    name, clean_email, otp = auth.request_otp(body.email, body.purpose)
    try:
        await mail_service.send_otp_email(name, clean_email, otp, purpose=body.purpose)
    except Exception as e:
        log.exception("Failed resending OTP")
        raise HTTPException(502, f"Could not send OTP email: {e}")
    return {"ok": True, "email": clean_email, "purpose": body.purpose, "message": "OTP sent to your email."}


@app.post("/api/auth/login")
async def auth_login(body: LoginIn, bg: BackgroundTasks, _=Depends(limit("auth", 20))):
    token, user, verified, otp = auth.login(body.email, body.password)
    if not verified or not token:
        try:
            await mail_service.send_otp_email(user["name"], user["email"], otp or "", purpose="verify")
        except Exception as e:
            log.exception("Failed sending login verification OTP")
            raise HTTPException(502, f"Could not send verification email: {e}")
        return JSONResponse(
            {"requires_otp": True, "email": user["email"], "detail": "Verify your email with the OTP we just sent."},
            status_code=403,
        )
    bg.add_task(mail_service.send_welcome_email, user["name"], user["email"], False)
    return _auth_response(token, user)


@app.post("/api/auth/forgot-password")
async def auth_forgot_password(body: ForgotPasswordIn, _=Depends(limit("auth", 20))):
    name, clean_email, otp = auth.request_otp(body.email, "reset")
    try:
        await mail_service.send_otp_email(name, clean_email, otp, purpose="reset")
    except Exception as e:
        log.exception("Failed sending password reset OTP")
        raise HTTPException(502, f"Could not send password reset email: {e}")
    return {"ok": True, "email": clean_email, "message": "Password reset OTP sent to your email."}


@app.post("/api/auth/reset-password")
async def auth_reset_password(body: ResetPasswordIn, _=Depends(limit("auth", 20))):
    user = auth.reset_password(body.email, body.otp, body.password)
    return {"ok": True, "email": user["email"], "message": "Password updated. Sign in with your new password."}


@app.post("/api/auth/logout")
async def auth_logout(request: Request):
    auth.logout(auth.extract_token(request))
    res = JSONResponse({"ok": True})
    res.delete_cookie("al_token")
    return res


@app.get("/api/auth/me")
async def auth_me(user: dict = Depends(auth.require_user)):
    return {"user": user}


# --------------------------------------------------------------- user data
@app.get("/api/user/state")
async def user_state_get(user: dict = Depends(auth.require_user), _rl=Depends(limit("state", 120))):
    return store.get_user_state(user["email"])


@app.put("/api/user/state")
@app.post("/api/user/state")
async def user_state_save(body: UserStateIn, user: dict = Depends(auth.require_user), _rl=Depends(limit("state", 120))):
    return store.save_user_state(
        user["email"],
        scans=body.scans,
        saved=body.saved,
        likes=body.likes,
        wxCity=body.wxCity,
        loc=body.loc,
    )


@app.post("/api/community/posts")
async def community_post(body: PostIn, user: dict = Depends(auth.require_user), _rl=Depends(limit("post", 30))):
    return {"post": store.create_post(user, body.text)}


@app.post("/api/community/like")
async def community_like(body: LikeIn, user: dict = Depends(auth.require_user), _rl=Depends(limit("like", 60))):
    return store.toggle_like(user["email"], body.post_id)


# ----------------------------------------------------------------- weather
@app.get("/api/weather")
async def weather(lat: Optional[float] = Query(None, ge=-90, le=90), lon: Optional[float] = Query(None, ge=-180, le=180),
                  q: Optional[str] = Query(None, max_length=80), _=Depends(auth.require_user), _rl=Depends(limit("weather", 60))):
    if lat is not None and lon is not None:
        place = f"{lat:.2f},{lon:.2f}"
    elif q and q.strip():
        place = q.strip()
    else:
        raise HTTPException(400, "Provide lat and lon, or q")
    return await ws.get_weather(place)


# ------------------------------------------------------------- crop guides
STR_KEYS = ["ov", "reg", "soil", "vr", "sow", "wat", "fert", "har"]
LIST_KEYS = ["tips", "ipm", "gl"]


class GuideIn(BaseModel):
    lang: str
    crop: str
    guide: dict


def _valid_guide(g: dict) -> bool:
    try:
        assert all(isinstance(g[k], str) for k in STR_KEYS)
        assert all(isinstance(g[k], list) and all(isinstance(x, str) for x in g[k]) for k in LIST_KEYS)
        assert isinstance(g["yl"], list) and len(g["yl"]) == 2 and all(isinstance(x, str) for x in g["yl"])
        assert isinstance(g["mk"], list) and all(
            isinstance(r, list) and len(r) == 2 and all(isinstance(x, str) for x in r) for r in g["mk"])
        return len(json.dumps(g, ensure_ascii=False)) <= 40000
    except (KeyError, AssertionError):
        return False


def _flatten(g: dict):
    paths, vals = [], []
    for k in STR_KEYS:
        paths.append((k, None)); vals.append(g[k])
    for k in LIST_KEYS:
        for i, v in enumerate(g[k]):
            paths.append((k, i)); vals.append(v)
    for i, v in enumerate(g["yl"]):
        paths.append(("yl", i)); vals.append(v)
    for i, r in enumerate(g["mk"]):
        paths.append(("mk", i)); vals.append(r[1])
    return paths, vals


def _rebuild(g: dict, paths, out):
    res = {k: (list(g[k]) if isinstance(g[k], list) else g[k]) for k in STR_KEYS + LIST_KEYS + ["yl"]}
    res["mk"] = [[r[0], r[1]] for r in g["mk"]]
    for (k, i), v in zip(paths, out):
        if k == "mk": res["mk"][i][1] = v
        elif i is None: res[k] = v
        else: res[k][i] = v
    return res


@app.post("/api/guide")
async def guide(body: GuideIn, _=Depends(auth.require_user), _rl=Depends(limit("guide", 20))):
    if body.lang not in gs.LANG_NAME:
        raise HTTPException(400, "Unsupported language")
    if not _valid_guide(body.guide):
        raise HTTPException(400, "Invalid guide format")
    models = gs.configured_models()
    if body.lang == "en":
        return {**body.guide, "model": "static-en", "models": models}
    key = f"{norm(body.crop)}|{body.lang}|{sha(body.guide)}"
    if (hit := GUIDES.get(key)):
        return {**hit, "model": hit.get("model") or f"{settings.gemini_model} (cached)", "models": models}
    paths, vals = _flatten(body.guide)
    tr_vals, used_model = await gs.translate_strings(vals, body.lang, with_model=True)
    out = _rebuild(body.guide, paths, tr_vals)
    GUIDES.set(key, out)
    return {**out, "model": used_model or settings.gemini_model, "models": models}


# ----------------------------------------------------------- scan / analyze
HEALTHY = {"m": [["No treatment needed", "Continue your regular care"]],
           "cu": ["Keep soil moisture even", "Remove weeds near the base"],
           "pr": ["Scout once a week", "Feed on schedule", "Clean tools between plots"]}


def _sniff(b: bytes) -> Optional[str]:
    if b[:3] == b"\xff\xd8\xff": return "image/jpeg"
    if b[:8] == b"\x89PNG\r\n\x1a\n": return "image/png"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP": return "image/webp"
    return None


async def _treatment(plant: str, condition: str, category: str):
    """CSV first; Gemini decides only when the CSV has no match."""
    hit = DB.lookup(plant, condition)
    if hit:
        t, source = {"m": hit["m"], "cu": hit["cu"], "pr": hit["pr"]}, "dataset"
        meta = {"matched": hit["matched"], "match_score": hit["score"]}
        if t["cu"] and t["pr"]:
            return t, source, meta
    else:
        t, source, meta = {"m": [], "cu": [], "pr": []}, "gemini", {}
    k = f"{norm(plant)}|{norm(condition)}"
    g = TREATS.get(k)
    if not g:
        r = await gs.fallback_treatment(plant, condition, category)
        g = {"m": [[m.name, m.dose] for m in r.medicines][:4], "cu": r.cultural[:4], "pr": r.prevention[:4]}
        TREATS.set(k, g)
    if source == "gemini":
        return g, "gemini", meta
    t["cu"], t["pr"] = t["cu"] or g["cu"], t["pr"] or g["pr"]
    return t, "dataset", {**meta, "extras": "gemini"}


async def _localize(res: dict, lang: str) -> dict:
    if lang == "en":
        return res
    strs = [res["d"], res["p"], *res["sy"], *[m[1] for m in res["m"]], *res["cu"], *res["pr"]]
    try:
        out = await gs.translate_strings(strs, lang)
    except gs.GeminiError:
        return {**res, "lang_fallback": True}
    it = iter(out)
    res = dict(res)
    res["d"], res["p"] = next(it), next(it)
    res["sy"] = [next(it) for _ in res["sy"]]
    res["m"] = [[m[0], next(it)] for m in res["m"]]
    res["cu"] = [next(it) for _ in res["cu"]]
    res["pr"] = [next(it) for _ in res["pr"]]
    return res


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...), lang: str = Form("en"), crop: str = Form(""),
                  _=Depends(auth.require_user), _rl=Depends(limit("analyze", 10))):
    lang = lang if lang in gs.LANG_NAME else "en"
    data = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"Image is over {settings.max_upload_mb} MB")
    mime = _sniff(data)
    if not mime:
        raise HTTPException(415, "Use a JPEG, PNG or WebP image")

    models = gs.configured_models()
    ident, used_model = await gs.identify_image(data, mime, crop, with_model=True)
    if not ident.is_plant:
        return {"status": "not_plant", "message": "This does not look like a plant or leaf. Please retake the photo.",
                "model": used_model, "models": models}

    base = {"d": ident.condition, "p": ident.plant, "c": round(max(0.0, min(1.0, ident.confidence)) * 100),
            "s": ident.severity, "sy": ident.symptoms[:5], "m": [], "cu": [], "pr": [], "source": None,
            "model": used_model, "models": models}
    if ident.category == "unknown" or ident.confidence < settings.min_conf:
        return await _localize({**base, "status": "low_confidence",
                                "message": "Not sure about this one. Please retake a clear, close photo in daylight."}, lang)
    if ident.category == "healthy":
        return await _localize({**base, "status": "ok", "s": "None", **HEALTHY, "source": "builtin"}, lang)

    t, source, meta = await _treatment(ident.plant, ident.condition, ident.category)
    res = {**base, "status": "ok", **t, "source": source, **meta}
    return await _localize(res, lang)


class ChatMsg(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(..., min_length=1, max_length=2000)


class ChatIn(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    lang: str = "en"
    result: dict
    history: list[ChatMsg] = Field(default_factory=list, max_length=20)


@app.post("/api/chat")
async def chat(body: ChatIn, _=Depends(auth.require_user), _rl=Depends(limit("chat", 20))):
    msg = body.message.strip()
    if not msg:
        raise HTTPException(400, "Enter a question first")
    lang = body.lang if body.lang in gs.LANG_NAME else "en"
    reply, used_model = await gs.chat_about_result(body.result, body.history, msg, lang, with_model=True)
    return {"reply": reply, "model": used_model, "models": gs.configured_models()}


@app.get("/")
async def root(request: Request):
    html = ROOT / "AgriLens.html"
    if "text/html" in request.headers.get("accept", "") and html.is_file():
        return FileResponse(html, media_type="text/html; charset=utf-8")
    return {"name": "AgriLens API", "docs": "/docs", "health": "/api/health"}


@app.get("/AgriLens.html", include_in_schema=False)
async def frontend_page():
    html = ROOT / "AgriLens.html"
    if not html.is_file():
        raise HTTPException(404, "AgriLens.html not found")
    return FileResponse(html, media_type="text/html; charset=utf-8")


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
        '<circle cx="16" cy="16" r="14" fill="none" stroke="#1c5b3a" stroke-width="3"/>'
        '<path d="M9 21C9 12 15 9 23 9 23 17 19 23 9 21Z" fill="#f2b233"/></svg>'
    )
    return Response(content=svg, media_type="image/svg+xml")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host=settings.host, port=settings.port, reload=True,
                app_dir=str(ROOT), reload_dirs=[str(ROOT)])
