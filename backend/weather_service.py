import logging
import time

import httpx

from .config import settings

# httpx logs full request URLs at INFO level, and the WeatherAPI key is in the URL
logging.getLogger("httpx").setLevel(logging.WARNING)

BASE = "https://api.weatherapi.com/v1"
_cache: dict = {}


class WeatherError(Exception):
    def __init__(self, msg, status=502):
        super().__init__(msg)
        self.status = status


SNOW = {1066, 1114, 1117, 1210, 1213, 1216, 1219, 1222, 1225, 1237, 1255, 1258, 1261, 1264}
THUNDER = {1087, 1273, 1276, 1279, 1282}
DRIZZLE = {1063, 1150, 1153, 1168, 1171, 1180, 1183, 1240}
FOG = {1030, 1135, 1147}


def emoji(code: int) -> str:
    if code == 1000: return "\u2600\ufe0f"
    if code == 1003: return "\u26c5"
    if code in (1006, 1009): return "\u2601\ufe0f"
    if code in THUNDER: return "\u26c8\ufe0f"
    if code in FOG: return "\U0001F32B\ufe0f"
    if code in SNOW: return "\u2744\ufe0f"
    if code in DRIZZLE: return "\U0001F326\ufe0f"
    if 1186 <= code <= 1201 or 1243 <= code <= 1246: return "\U0001F327\ufe0f"
    return "\u26c5"


def wmo_emoji(c: int) -> str:
    if c == 0: return "\u2600\ufe0f"
    if c in (1, 2): return "\u26c5"
    if c == 3: return "\u2601\ufe0f"
    if c in (45, 48): return "\U0001F32B\ufe0f"
    if 51 <= c <= 57: return "\U0001F326\ufe0f"
    if 61 <= c <= 67 or 80 <= c <= 82: return "\U0001F327\ufe0f"
    if 71 <= c <= 77 or c in (85, 86): return "\u2744\ufe0f"
    if c >= 95: return "\u26c8\ufe0f"
    return "\u26c5"


async def _fill_openmeteo(c: httpx.AsyncClient, lat: float, lon: float, have: set) -> list:
    """WeatherAPI's free plan only gives 3 forecast days; fill the rest from Open-Meteo (no key needed)."""
    try:
        r = await c.get("https://api.open-meteo.com/v1/forecast", params={
            "latitude": lat, "longitude": lon, "forecast_days": 7, "timezone": "auto",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code"})
        d = r.json()["daily"]
    except Exception:
        return []
    out = []
    for i, date in enumerate(d["time"]):
        if date in have:
            continue
        out.append({"date": date, "max_c": round(d["temperature_2m_max"][i]), "min_c": round(d["temperature_2m_min"][i]),
                    "rain_chance": int(d["precipitation_probability_max"][i] or 0),
                    "emoji": wmo_emoji(int(d["weather_code"][i] or 0)), "source": "open-meteo"})
    return out


async def get_weather(q: str) -> dict:
    if not settings.weather_key:
        raise WeatherError("WEATHERAPI_KEY is not set in .env", 503)
    k = q.strip().lower()
    hit = _cache.get(k)
    if hit and time.time() - hit[0] < 600:
        return hit[1]
    async with httpx.AsyncClient(timeout=10) as c:
        try:
            r = await c.get(f"{BASE}/forecast.json", params={
                "key": settings.weather_key, "q": q, "days": 7, "aqi": "no", "alerts": "no"})
        except httpx.HTTPError:
            raise WeatherError("Weather service unreachable")
        if r.status_code != 200:
            try:
                msg = r.json()["error"]["message"]
            except Exception:
                msg = f"HTTP {r.status_code}"
            if r.status_code in (401, 403):
                raise WeatherError("Weather key rejected or quota exceeded - check WEATHERAPI_KEY in .env", 503)
            raise WeatherError(f"Weather lookup failed: {msg}", 400 if r.status_code == 400 else 502)
        d = r.json()
        loc, cur = d["location"], d["current"]
        days = [{"date": f["date"], "max_c": round(f["day"]["maxtemp_c"]), "min_c": round(f["day"]["mintemp_c"]),
                 "rain_chance": int(f["day"].get("daily_chance_of_rain", 0)),
                 "emoji": emoji(int(f["day"]["condition"]["code"])), "source": "weatherapi"}
                for f in d["forecast"]["forecastday"]]
        if len(days) < 7:
            days += await _fill_openmeteo(c, loc["lat"], loc["lon"], {x["date"] for x in days})
    out = {
        "location": ", ".join(x for x in (loc.get("name"), loc.get("region")) if x),
        "current": {"temp_c": round(cur["temp_c"]), "feels_c": round(cur["feelslike_c"]), "humidity": cur["humidity"],
                    "wind_kph": round(cur["wind_kph"]), "condition": cur["condition"]["text"],
                    "emoji": emoji(int(cur["condition"]["code"]))},
        "days": days[:7],
    }
    _cache[k] = (time.time(), out)
    return out
