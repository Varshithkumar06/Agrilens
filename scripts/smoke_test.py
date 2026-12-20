"""Quick check of a running backend.   python scripts/smoke_test.py [leaf.jpg]"""
import sys

import httpx

BASE = "http://localhost:5000"
c = httpx.Client(timeout=120)
print("health :", c.get(f"{BASE}/api/health").json())
r = c.get(f"{BASE}/api/weather", params={"q": "Hubballi"})
print("weather:", r.status_code, str(r.json())[:300])
if len(sys.argv) > 1:
    with open(sys.argv[1], "rb") as f:
        r = c.post(f"{BASE}/api/analyze", files={"file": (sys.argv[1], f, "image/jpeg")}, data={"lang": "en"})
    print("analyze:", r.status_code, r.text[:1500])
