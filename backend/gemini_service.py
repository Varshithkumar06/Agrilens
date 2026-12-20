import json
import logging
from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from .config import settings

log = logging.getLogger("agrilens")
LANG_NAME = {"en": "English", "kn": "Kannada", "te": "Telugu", "hi": "Hindi"}


class GeminiError(Exception):
    def __init__(self, msg, status=502):
        super().__init__(msg)
        self.status = status


_client = None


def _clean(msg: str) -> str:
    msg = str(msg)
    if settings.gemini_key:
        msg = msg.replace(settings.gemini_key, "***")
    return msg[:300]


def _is_transient(msg: str) -> bool:
    u = msg.upper()
    return any(tok in u for tok in (
        "503", "504", "429", "404", "UNAVAILABLE", "DEADLINE_EXCEEDED",
        "RESOURCE_EXHAUSTED", "NOT_FOUND", "TIMED OUT", "TIMEOUT"))


def client():
    global _client
    if not settings.gemini_key:
        raise GeminiError("GEMINI_API_KEY is not set in .env", 503)
    if _client is None:
        _client = genai.Client(api_key=settings.gemini_key, http_options=types.HttpOptions(timeout=20_000))
    return _client


def configured_models() -> list[str]:
    return list(dict.fromkeys([settings.gemini_model, *settings.gemini_fallbacks]))


async def _generate_with_fallback(contents, cfg, schema=None):
    candidates = configured_models()
    last_err = None
    for idx, model_name in enumerate(candidates):
        try:
            r = await client().aio.models.generate_content(model=model_name, contents=contents, config=cfg)
        except GeminiError:
            raise
        except Exception as e:
            last_err = "Gemini request failed: " + _clean(e)
            if idx + 1 < len(candidates) and _is_transient(last_err):
                log.warning("Gemini model %s unavailable (%s); trying fallback", model_name, _clean(e)[:120])
                continue
            raise GeminiError(last_err)
        if schema is None:
            text = (getattr(r, "text", None) or "").strip()
            if text:
                return text, model_name
            last_err = "Gemini returned an empty response"
        else:
            if getattr(r, "parsed", None) is not None:
                return r.parsed, model_name
            try:
                return schema.model_validate_json(r.text), model_name
            except Exception:
                last_err = "Gemini returned an unreadable response"
        if idx + 1 < len(candidates):
            log.warning("Gemini model %s returned empty/unreadable output; trying fallback", model_name)
            continue
        raise GeminiError(last_err)
    raise GeminiError(last_err or "Gemini request failed")


async def _json(contents, schema, system=None, temperature=0.2, max_tokens=4096, with_model=False):
    cfg = types.GenerateContentConfig(
        response_mime_type="application/json", response_schema=schema,
        temperature=temperature, max_output_tokens=max_tokens, system_instruction=system)
    val, model_name = await _generate_with_fallback(contents, cfg, schema=schema)
    return (val, model_name) if with_model else val


# ---------- schemas ----------
class Row(BaseModel):
    i: int
    t: str


class Translated(BaseModel):
    rows: list[Row]


class Identification(BaseModel):
    is_plant: bool = Field(description="false if the photo is not a plant, leaf, fruit or crop")
    plant: str = Field(description="common crop/plant name in English, or 'Unknown'")
    condition: str = Field(description="disease, pest or deficiency name in English; 'Healthy Leaf' if healthy; 'Unknown' if unsure")
    category: Literal["disease", "pest", "deficiency", "healthy", "unknown"]
    confidence: float = Field(description="0.0 to 1.0, how sure you are about the condition")
    severity: Literal["None", "Mild", "Moderate", "Severe"]
    symptoms: list[str] = Field(description="3-5 short symptoms visible in the photo")


class Medicine(BaseModel):
    name: str
    dose: str


class Treatment(BaseModel):
    medicines: list[Medicine]
    cultural: list[str]
    prevention: list[str]


# ---------- calls ----------
async def translate_strings(strings: list[str], lang: str, with_model: bool = False):
    """Translate a list of strings; output has exactly the same length and order."""
    if lang == "en" or not strings:
        return (strings, None) if with_model else strings
    payload = [{"i": i, "t": s} for i, s in enumerate(strings)]
    prompt = (
        f"Translate every 't' value 100% into {LANG_NAME[lang]} for Indian farmers, in simple clear language.\n"
        f"CRITICAL: Do NOT leave ANY English/Latin words in the output! Translate ALL words, units "
        f"(e.g. 'per quintal', 'per acre', 'q/acre', 't/acre', 'kg', 'g', 'cm', 'ml', 'ft', 'days', 'in', 'and', 'to'), "
        f"and transliterate ALL Indian city/district/state names, chemical/active-ingredient names, variety names/codes, "
        f"and acronyms (MSP, FRP, KVK, APMC, e-NAM, RMS, KMS, CACP, AGMARKNET, APEDA, ICAR, A2+FL, pH, N, P2O5, K2O, NPK, FYM, GA, Bt, HTBt) "
        f"into {LANG_NAME[lang]} script. Never add English words in parentheses.\n"
        "Keep only digits (0-9), currency symbol (₹), %, °C, and punctuation as written.\n"
        "Do not add, remove, merge or reorder items. Return every 'i' exactly once.\n\n"
        + json.dumps(payload, ensure_ascii=False))
    for _ in range(2):
        out, model_name = await _json(prompt, Translated, temperature=0.1, max_tokens=16384, with_model=True)
        m = {r.i: r.t for r in out.rows}
        if set(m) == set(range(len(strings))):
            res = [m[i] for i in range(len(strings))]
            return (res, model_name) if with_model else res
    raise GeminiError("Translation did not match the input")


async def identify_image(data: bytes, mime: str, hint: str = "", with_model: bool = False):
    system = ("You are an expert plant pathologist for Indian crops. Identify the plant and its health condition "
              "from the photo. Never guess: if the image is blurry, not a plant, or the condition is unclear, "
              "say 'Unknown' with low confidence. Answer in English.")
    text = "Identify the plant and the disease, pest or deficiency visible in this photo."
    if hint:
        text += f" The farmer says the crop is: {hint[:40]}."
    return await _json([types.Part.from_bytes(data=data, mime_type=mime), text], Identification, system=system, with_model=with_model)


async def fallback_treatment(plant: str, condition: str, category: str, with_model: bool = False):
    system = ("You are an agronomist advising Indian farmers. Be conservative and safe. Suggest only active ingredients "
              "that are commonly registered in India (no brand names). For 'dose' give the usual label rate only when "
              "it is well established (for example '2.5 g per litre'), otherwise write 'As per label'. "
              "Prefer cultural and organic steps first. Answer in English.")
    text = (f"Plant: {plant}\nProblem: {condition} ({category})\n"
            "Give 2-4 medicines (or fertiliser/foliar nutrients for a deficiency), 3-4 cultural practices, "
            "and 3-4 prevention tips. Keep each item short.")
    return await _json(text, Treatment, system=system, temperature=0.2, with_model=with_model)


async def chat_about_result(result: dict, history: list, message: str, lang: str = "en", with_model: bool = False):
    """Answer follow-up farmer questions grounded in a leaf scan result."""
    target_lang = LANG_NAME.get(lang, "English")
    meds = [f"{m[0]}: {m[1]}" for m in (result.get("m") or []) if isinstance(m, (list, tuple)) and len(m) >= 2]
    ctx = {
        "plant": result.get("p", "Unknown"),
        "condition": result.get("d", "Unknown"),
        "confidence_pct": result.get("c", 0),
        "severity": result.get("s", "Unknown"),
        "symptoms": (result.get("sy") or [])[:5],
        "treatments": meds[:4],
        "cultural_practices": (result.get("cu") or [])[:4],
        "prevention": (result.get("pr") or [])[:4],
        "source": result.get("source") or "scan",
    }
    system = (
        f"You are AgriLens's practical agronomy assistant helping Indian farmers after a leaf scan. "
        f"Reply in {target_lang} using simple, clear language. "
        "Base your advice on the scan result context below. Keep answers concise (short paragraphs or 3-5 brief bullets). "
        "Do not invent unverified product brand names or exact chemical dosages beyond the scan context; "
        "recommend checking the product label or local KVK / agriculture officer if symptoms spread or before mixing sprays.\n\n"
        f"Scan result context:\n{json.dumps(ctx, ensure_ascii=False)}"
    )
    contents = []
    for turn in history[-12:]:
        role = "model" if turn.role == "assistant" else "user"
        txt = turn.text.strip()
        if txt:
            contents.append(types.Content(role=role, parts=[types.Part.from_text(text=txt)]))
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message.strip())]))
    cfg = types.GenerateContentConfig(temperature=0.3, max_output_tokens=1024, system_instruction=system)
    val, model_name = await _generate_with_fallback(contents, cfg)
    return (val, model_name) if with_model else val
