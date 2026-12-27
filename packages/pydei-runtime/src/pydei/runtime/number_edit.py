"""The NumberField on screen: a field that only takes numbers."""

import re
from decimal import Decimal

import flet as ft

from .numbers import number_text, parse_number, separators
from .typed_field import TypedField


@ft.control
class NumberEdit(TypedField):
    def init(self) -> None:
        super().init()
        self._decimals, self._thousands = 2, True
        marks = re.escape(separators().decimal + separators().thousands)
        # Flet compares the whole text, and keeps the old one if the new does not match.
        self.input_filter = ft.InputFilter(rf"^[0-9\s.,{marks}-]*$")

    def _read(self, text: str) -> Decimal | None:
        return parse_number(text, self._decimals)

    def _write(self, value: Decimal) -> str:
        return number_text(value, self._decimals, self._thousands)

    def _example(self) -> str:
        return self._write(Decimal("1234.56") if self._decimals else Decimal(1234))

    def set_format(self, decimals: int, thousands: bool) -> None:
        """Keep the number that is there, rounded."""
        found = self._read(self.value or "")
        self._decimals, self._thousands = decimals, thousands
        if found is not None:
            self.value = self._write(found)
        self.settle()
