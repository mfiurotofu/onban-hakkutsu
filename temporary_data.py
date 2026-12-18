"""Volatile, non-exportable staging for explicitly permitted, expiring observations."""
from dataclasses import dataclass
from datetime import datetime, timezone
from threading import RLock, Timer


@dataclass(frozen=True)
class Grant:
    source: str
    terms: str
    eligible: bool
    storage: bool
    max_seconds: int


# No provider has verified eligibility and retention rights yet.
GRANTS = {}


class Session:
    """One process only. No serialization, no stale fallback, no public reader."""

    def __init__(self):
        self._lock = RLock()
        self._entries = {}

    def update(self, source, key, value, acquired, expires):
        grant = GRANTS.get(source)
        if not grant or grant.source != source or not grant.terms or not (
                grant.eligible is True and grant.storage is True):
            raise PermissionError('No verified storage grant')
        now = datetime.now(timezone.utc)
        if not (acquired <= now < expires and
                (expires - acquired).total_seconds() <= grant.max_seconds):
            raise ValueError('Invalid retention window')
        with self._lock:
            self.remove(source, key)
            timer = Timer((expires-now).total_seconds(), self._expire, (source, key, expires))
            timer.daemon = True
            self._entries[source, key] = (expires, value, timer, grant)
            timer.start()

    def _expire(self, source, key, deadline):
        with self._lock:
            item = self._entries.get((source, key))
            if item and item[0] == deadline:
                self.remove(source, key)

    def read(self, source, key):
        with self._lock:
            item = self._entries.get((source, key))
            if item and item[0] > datetime.now(timezone.utc) and GRANTS.get(source) == item[3]:
                return item[1]
            self.remove(source, key)
            return None

    def remove(self, source, key):
        with self._lock:
            item = self._entries.pop((source, key), None)
            if item:
                item[2].cancel()

    def revoke(self, source):
        with self._lock:
            for provider, key in list(self._entries):
                if provider == source:
                    self.remove(provider, key)
