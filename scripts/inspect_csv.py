"""Show what the backend sees in your pesticide CSV/XLSX and test a lookup.

Run from the project root:
    python scripts/inspect_csv.py
    python scripts/inspect_csv.py --plant Tomato --disease "Early Blight"
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.pesticide_db import PesticideDB  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--plant", default="")
ap.add_argument("--disease", default="")
a = ap.parse_args()

db = PesticideDB()
print("status:", json.dumps(db.info, indent=2, ensure_ascii=False))
for t in db.describe():
    print(f"\n== {t['file']}  ({t['rows']} rows)")
    print("columns   :", t["columns"])
    print("key cols  :", t["key"], "| crop:", t["crop"])
    print("medicine  :", t["medicine"], "| dose:", t["dose"])
    print("cultural  :", t["cultural"], "| prevention:", t["prevention"])
for tb in db.tables[:3]:
    print(f"\nfirst rows of {tb.name}:")
    print(tb.df.head(3).to_string()[:1500])
if a.disease:
    print("\nlookup:", json.dumps(db.lookup(a.plant, a.disease), indent=2, ensure_ascii=False))
print("\nIf key/medicine columns look wrong, set CSV_KEY_COLS / CSV_MED_COLS / CSV_DOSE_COLS in .env")
