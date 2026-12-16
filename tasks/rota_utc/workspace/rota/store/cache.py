"""In process cache with a time to live, for API lookups."""
from __future__ import annotations

import time


class TTLCache:
    def __init__(self, ttl_seconds: float = 30.0, clock=time.monotonic):
        self.ttl = ttl_seconds
        self.clock = clock
        self._items: dict = {}

    def get(self, key, default=None):
        item = self._items.get(key)
        if item is None:
            return default
        value, expires = item
        if self.clock() >= expires:
            del self._items[key]
            return default
        return value

    def put(self, key, value) -> None:
        self._items[key] = (value, self.clock() + self.ttl)

    def clear(self) -> None:
        self._items.clear()
