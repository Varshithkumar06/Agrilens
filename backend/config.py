import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env", override=True)


def _key(name: str) -> str:
    v = os.getenv(name, "").strip()
    return "" if (not v or v.upper().startswith("PASTE_")) else v


def _num(name: str, default, cast=float):
    try:
        return cast(os.getenv(name, default))
    except ValueError:
        return cast(default)


@dataclass(frozen=True)
class Settings:
    gemini_key: str = _key("GEMINI_API_KEY")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
    gemini_fallbacks: tuple = tuple(
        m.strip()
        for m in os.getenv(
            "GEMINI_FALLBACK_MODELS",
            "gemini-3.5-flash-lite,gemini-3-flash-preview,gemini-4-hydrogen",
        ).split(",")
        if m.strip()
    )
    weather_key: str = _key("WEATHERAPI_KEY")
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = _num("PORT", 5000, int)
    cors: tuple = tuple(o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip())
    csv_path: str = os.getenv("PEST_CSV_PATH", "")
    csv_min_score: float = _num("CSV_MIN_SCORE", 0.82)
    min_conf: float = _num("MIN_CONFIDENCE", 0.55)
    max_upload_mb: int = _num("MAX_UPLOAD_MB", 8, int)
    cache_dir: Path = Path(os.getenv("CACHE_DIR", str(ROOT / "data" / "cache")))
    mongo_uri: str = os.getenv("MONGO_URI", "")
    mail_username: str = os.getenv("MAIL_USERNAME", "")
    mail_password: str = os.getenv("MAIL_PASSWORD", "")
    mail_host: str = os.getenv("MAIL_HOST", "smtp.gmail.com")
    mail_port: int = _num("MAIL_PORT", 587, int)


settings = Settings()
