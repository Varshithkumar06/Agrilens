import os
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

from .config import ROOT, settings
from .utils import norm

H_MED = ("pesticide", "fungicide", "insecticide", "chemical", "medicine", "product", "active", "treatment", "recommend")
H_DOSE = ("dose", "dosage", "quantity", "rate", "concentration", "application")
H_CULT = ("cultural", "management", "practice", "organic", "biological")
H_PREV = ("prevention", "preventive", "precaution", "safety")
H_CROP = ("crop", "plant", "host")
H_KEY = ("disease", "pest", "pathogen", "problem", "insect", "issue", "alias")


def _split(text) -> list[str]:
    parts = re.split(r"[;|\n\u2022]+", str(text))
    return [p.strip(" -*\t") for p in parts if p.strip(" -*\t") and p.strip().lower() != "nan"]


def _score(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    best = SequenceMatcher(None, a, b).ratio()
    if min(len(a), len(b)) >= 4 and (a in b or b in a):
        best = max(best, 0.9)
    ta, tb = set(a.split()), set(b.split())
    if ta and tb and min(len(ta), len(tb)) >= 1:
        best = max(best, 0.9 * len(ta & tb) / min(len(ta), len(tb)) if len(ta & tb) >= 2 or len(ta) == 1 or len(tb) == 1 else 0)
    return best


@dataclass
class Table:
    name: str
    df: pd.DataFrame
    key: list
    crop: list
    med: list
    dose: list
    cult: list
    prev: list
    keys: list
    crops: list


def _pick(cols, hints, env):
    forced = {norm(x) for x in os.getenv(env, "").split(",") if x.strip()}
    if forced:
        return [c for c in cols if norm(c) in forced]
    return [c for c in cols if any(h in norm(c) for h in hints)]


def _build(name: str, df: pd.DataFrame) -> Table:
    cols = list(df.columns)
    med = _pick(cols, H_MED, "CSV_MED_COLS")
    if not os.getenv("CSV_MED_COLS", "").strip():
        non_type = [c for c in med if "type" not in norm(c).split()]
        if non_type:
            med = non_type
    dose = [c for c in _pick(cols, H_DOSE, "CSV_DOSE_COLS") if c not in med]
    cult = [c for c in _pick(cols, H_CULT, "CSV_CULT_COLS") if c not in med + dose]
    prev = [c for c in _pick(cols, H_PREV, "CSV_PREV_COLS") if c not in med + dose + cult]
    crop = [c for c in _pick(cols, H_CROP, "CSV_CROP_COLS") if c not in med + dose + cult + prev]
    used = med + dose + cult + prev + crop
    key = [c for c in _pick(cols, H_KEY, "CSV_KEY_COLS") if c not in used]
    if not key:
        key = [c for c in cols if c not in used and df[c].dtype == object][:1]
    keys = [[norm(x) for c in key if pd.notna(r[c]) for x in _split(r[c]) if norm(x)] for _, r in df.iterrows()]
    crops = [[norm(x) for c in crop if pd.notna(r[c]) for x in _split(r[c]) if norm(x)] for _, r in df.iterrows()]
    return Table(name, df, key, crop, med, dose, cult, prev, keys, crops)


class PesticideDB:
    def __init__(self):
        self.tables: list[Table] = []
        self.info = {"loaded": False, "reason": "PEST_CSV_PATH not set"}
        self.load()

    def load(self):
        default_csv = ROOT / "data" / "medicines.csv"
        p = Path(settings.csv_path) if settings.csv_path else None
        fallback_note = None
        if not p or not p.exists():
            if default_csv.is_file():
                fallback_note = f"configured path not found ({settings.csv_path or 'empty'}); using data/medicines.csv"
                p = default_csv
            else:
                self.info = {"loaded": False, "reason": f"path not found: {settings.csv_path or '(empty)'}"}
                return
        files = [p] if p.is_file() else sorted([*p.rglob("*.csv"), *p.rglob("*.xlsx")])
        errors = []
        for f in files:
            try:
                df = pd.read_excel(f) if f.suffix.lower() == ".xlsx" else pd.read_csv(f, encoding_errors="replace")
                if len(df):
                    self.tables.append(_build(f.name, df))
            except Exception as e:
                errors.append(f"{f.name}: {str(e)[:80]}")
        self.info = {"loaded": bool(self.tables), "files": [t.name for t in self.tables], "errors": errors,
                     "rows": sum(len(t.df) for t in self.tables)}
        if fallback_note:
            self.info["note"] = fallback_note

    def describe(self) -> list[dict]:
        return [{"file": t.name, "rows": len(t.df), "columns": [str(c) for c in t.df.columns],
                 "key": t.key, "crop": t.crop, "medicine": t.med, "dose": t.dose,
                 "cultural": t.cult, "prevention": t.prev} for t in self.tables]

    def lookup(self, plant: str, condition: str):
        q, qp = norm(condition), norm(plant)
        best = None
        for t in self.tables:
            hits = []
            for i, ks in enumerate(t.keys):
                s = max((_score(q, k) for k in ks), default=0.0)
                if s >= settings.csv_min_score:
                    crop_ok = bool(qp) and any(_score(qp, c) >= 0.8 for c in t.crops[i])
                    hits.append((s, crop_ok, i))
            if not hits:
                continue
            if any(h[1] for h in hits):
                hits = [h for h in hits if h[1]]
            top = max(h[0] for h in hits)
            hits = [h for h in hits if h[0] >= top - 0.05]
            if best is None or top > best[0]:
                best = (top, t, [h[2] for h in hits])
        if not best:
            return None
        score, t, idxs = best
        meds, cu, pr, seen = [], [], [], set()
        for i in idxs:
            row = t.df.iloc[i]
            doses = [str(row[c]).strip() for c in t.dose if pd.notna(row[c]) and str(row[c]).strip()]
            for c in t.med:
                if pd.isna(row[c]):
                    continue
                for item in _split(row[c]):
                    name, _, inline = item.partition("@")
                    name = name.strip()
                    dose = inline.strip() or (doses[0] if doses else "As per label")
                    if name and norm(name) not in seen:
                        seen.add(norm(name))
                        meds.append([name, dose])
            for c in t.cult:
                cu += [x for x in _split(row[c]) if pd.notna(row[c])]
            for c in t.prev:
                pr += [x for x in _split(row[c]) if pd.notna(row[c])]
        if not meds:
            return None
        uniq = lambda a: list(dict.fromkeys(a))[:4]
        return {"m": meds[:4], "cu": uniq(cu), "pr": uniq(pr), "score": round(score, 3),
                "matched": " / ".join(t.keys[idxs[0]]), "table": t.name, "rows": len(idxs)}
