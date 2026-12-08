"""Lines shown in the console tab (spec 2026-12-08-run-console). No Flet."""

from collections import deque


class ConsoleBuffer:
    """Keeps the last `max_lines` lines as (kind, text); kind is "out", "err" or "info"."""

    def __init__(self, max_lines: int = 5000) -> None:
        self._lines: deque[tuple[str, str]] = deque(maxlen=max_lines)

    @property
    def max_lines(self) -> int:
        return self._lines.maxlen or 0

    def append(self, kind: str, text: str) -> None:
        self._lines.append((kind, text))

    def clear(self) -> None:
        self._lines.clear()

    @property
    def lines(self) -> list[tuple[str, str]]:
        return list(self._lines)
