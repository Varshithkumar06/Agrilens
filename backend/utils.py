import hashlib
import json
import re
import threading
import time
import unicodedata
from collections import defaultdict, deque
from pathlib import Path


def norm(s) -> str:
    """lowercase ascii words only: 'Early_Blight (Tomato)' -> 'early blight tomato'"""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


class JsonCache:
    """Tiny persistent key-value cache (one JSON file)."""

    def __init__(self, path: Path):
        self.path, self.lock, self.data, self._mtime = Path(path), threading.Lock(), {}, 0.0
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._sync()

    def _sync(self):
        if not self.path.exists():
            self.data, self._mtime = {}, 0.0
            return
        try:
            mt = self.path.stat().st_mtime
            if mt != self._mtime:
                self.data = json.loads(self.path.read_text(encoding="utf-8"))
                self._mtime = mt
        except Exception:
            pass

    def get(self, key):
        with self.lock:
            self._sync()
            return self.data.get(key)

    def set(self, key, value):
        with self.lock:
            self._sync()
            self.data[key] = value
            self._write()

    def delete(self, key):
        with self.lock:
            self._sync()
            if key in self.data:
                del self.data[key]
                self._write()

    def _write(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)
        try:
            self._mtime = self.path.stat().st_mtime
        except Exception:
            pass


class RateLimiter:
    """Sliding-window limiter per key (protects your Gemini quota)."""

    def __init__(self):
        self.hits = defaultdict(deque)
        self.lock = threading.Lock()

    def allow(self, key: str, per_min: int) -> bool:
        now = time.time()
        with self.lock:
            q = self.hits[key]
            while q and now - q[0] > 60:
                q.popleft()
            if len(q) >= per_min:
                return False
            q.append(now)
            return True
