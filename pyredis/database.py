"""Thread-safe in-memory key-value storage with lazy expiration."""

import threading
import time


class Database:
    def __init__(self):
        self.records = {}
        self.expiry = {}
        self._lock = threading.RLock()

    def set(self, key, value):
        with self._lock:
            self.records[key] = value
            self.expiry.pop(key, None)
            return True

    def get(self, key):
        with self._lock:
            self._remove_if_expired(key)
            return self.records.get(key)

    def delete(self, key):
        with self._lock:
            self._remove_if_expired(key)
            if key not in self.records:
                return False
            del self.records[key]
            self.expiry.pop(key, None)
            return True

    def exists(self, key):
        with self._lock:
            self._remove_if_expired(key)
            return key in self.records

    def keys(self):
        with self._lock:
            for key in list(self.records):
                self._remove_if_expired(key)
            return sorted(self.records)

    def expire(self, key, seconds):
        with self._lock:
            self._remove_if_expired(key)
            if key not in self.records:
                return False
            self.expiry[key] = time.time() + float(seconds)
            self._remove_if_expired(key)
            return True

    def expire_at(self, key, timestamp):
        with self._lock:
            self._remove_if_expired(key)
            if key not in self.records:
                return False
            self.expiry[key] = float(timestamp)
            self._remove_if_expired(key)
            return True

    def ttl(self, key):
        with self._lock:
            self._remove_if_expired(key)
            if key not in self.records:
                return -2
            if key not in self.expiry:
                return -1
            return max(0, int(self.expiry[key] - time.time()))

    def _remove_if_expired(self, key):
        deadline = self.expiry.get(key)
        if deadline is not None and time.time() >= deadline:
            self.expiry.pop(key, None)
            self.records.pop(key, None)
            return True
        return False

    def snapshot(self):
        """Return a consistent copy of live records and their deadlines."""
        with self._lock:
            for key in list(self.records):
                self._remove_if_expired(key)
            return {
                "records": dict(self.records),
                "expiry": dict(self.expiry),
            }
