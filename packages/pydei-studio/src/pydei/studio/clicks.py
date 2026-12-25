"""Double clicks without delaying the single one. No Flet here."""

import time

INTERVAL = 0.4  # seconds between the two clicks


class DoubleClick:
    """Flutter holds `on_tap` back while it waits for an `on_double_tap`, so the Studio uses only
    `on_tap` and asks here whether the click is the second one."""

    def __init__(self) -> None:
        self._key: object = None
        self._at = 0.0

    def again(self, key: object) -> bool:
        """Register a click on `key`; True for the second quick one."""
        now = time.monotonic()
        second = self._key == key and now - self._at <= INTERVAL
        self._key, self._at = None if second else key, now
        return second
