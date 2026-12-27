"""A text field whose text means something: a date, a number or a text with a mask."""

from collections.abc import Awaitable, Callable

import flet as ft

from .updates import request_update


@ft.control
class TypedField(ft.TextField):
    """`value` is the text, and `typed` what it means."""

    def init(self) -> None:
        self.low: object = None
        self.high: object = None
        self.on_typed: Callable[[object], Awaitable[object]] | None = None
        self.on_enter: Callable[[object], Awaitable[object]] | None = None
        self._last: object = None  # what the app knows of
        self.on_blur, self.on_submit = self._on_blur, self._on_submit

    def _read(self, text: str) -> object:
        """What the text means, or None."""
        raise NotImplementedError

    def _write(self, value: object) -> str:
        raise NotImplementedError

    def _example(self) -> str:
        """What to show under a text that means nothing."""
        raise NotImplementedError

    @property
    def typed(self) -> object:
        """None too for a text that means nothing, or for a value out of the limits."""
        found = self._read(self.value or "")
        return None if found is None or self._limit(found) else found

    @property
    def valid(self) -> bool:
        return not (self.value or "").strip() or self.typed is not None

    def _limit(self, value: object) -> str | None:
        """The limit that the value passes."""
        if self.low is not None and value < self.low:
            return f"\u2265 {self._write(self.low)}"
        if self.high is not None and value > self.high:
            return f"\u2264 {self._write(self.high)}"
        return None

    def set_typed(self, value: object) -> None:
        self.value = "" if value is None else self._write(value)
        self.settle()

    def settle(self) -> bool:
        """Write the text in its format, or show what is wrong. Whether the value changed."""
        found = self._read(self.value or "")
        limit = None if found is None else self._limit(found)
        self.error = None if self.valid else limit or self._example()
        if found is not None:
            self.value = self._write(found)
        changed, self._last = self.typed != self._last, self.typed
        return changed

    async def _settle(self) -> None:
        changed = self.settle()
        request_update(self)
        if changed and self.on_typed is not None:
            await self.on_typed(None)

    async def _on_blur(self, e: object) -> bool:
        await self._settle()
        return True

    async def _on_submit(self, e: object) -> bool:
        await self._settle()
        if self.valid and self.on_enter is not None:
            await self.on_enter(e)
        return True
