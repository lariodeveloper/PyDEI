"""The TextField on screen. With a mask, it writes the punctuation while the user types."""

import flet as ft

from . import typed_field
from .masks import accepted, mask_for, masked, raw_text
from .typed_field import TypedField


@ft.control
class MaskEdit(TypedField):
    """Without a mask, it is a plain ft.TextField."""

    def init(self) -> None:
        super().init()
        self._masks: list[str] = []
        self._seen = ""  # the text before the last key
        self._formats = False  # whether on_change is ours

    @property
    def raw(self) -> str:
        """What the app reads: with a mask, the text without the punctuation."""
        return raw_text(self.value or "") if self._masks else self.value or ""

    def _read(self, text: str) -> str | None:
        if not self._masks:
            return text
        return raw_text(text) if mask_for(self._masks, raw_text(text), complete=True) else None

    def _write(self, value: str) -> str:
        return masked(mask_for(self._masks, value), value) if self._masks else value

    def _example(self) -> str:
        return mask_for(self._masks, self.raw) or self._masks[0]

    def set_mask(self, mask: str) -> None:
        masks = mask.split("|") if mask else []
        if masks == self._masks:
            return
        self._masks, self.error = masks, None
        only_digits = masks and not set(mask) & {"L", "A"}
        # Flet compares the whole text, and keeps the old one if the new does not match.
        self.input_filter = ft.InputFilter(r"^[^a-zA-Z]*$") if only_digits else None
        if masks and not self._formats:
            self._formats, first = True, self.on_change

            async def on_change(e: object) -> bool:
                self._format()
                if first is not None:
                    await first(e)
                return True

            self.on_change = on_change
        if masks:
            self.set_text(self.value or "")

    def set_text(self, text: str) -> None:
        """From the code or the file. A text that does not fit is shown, as an error."""
        self.value = text
        self.settle()
        self._seen = self.value

    def settle(self) -> bool:
        if not self._masks:
            return False
        if mask_for(self._masks, self.raw):
            self.value = self._write(self.raw)
        return super().settle()

    async def _settle(self) -> None:
        if self._masks:
            await super()._settle()
            self._seen = self.value

    def _format(self) -> None:
        """After a key. Writing the text again moves the cursor to the end, so a change in the
        middle waits for the user to leave the field."""
        text, seen = self.value or "", self._seen
        if self._masks and len(text) > len(seen) and text.startswith(seen):
            self.value = self._write(accepted(self._masks, raw_text(text)))
            if self.value != text:
                typed_field.request_update(self)
        self._seen = self.value or ""
