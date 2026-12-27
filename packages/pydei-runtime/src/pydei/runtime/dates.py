"""Dates as the person who uses the app writes them: the format and the language of Windows."""

import re
from dataclasses import dataclass
from datetime import date, datetime
from functools import cache

import flet as ft

# How each language writes the format, and the name of the button that opens the calendar.
_LANGUAGES = {
    "pt": ("dma", "Calend\u00e1rio"),
    "es": ("dma", "Calendario"),
    "it": ("gma", "Calendario"),
    "fr": ("jma", "Calendrier"),
    "de": ("tmj", "Kalender"),
}
_ENGLISH = ("dmy", "Calendar")


@dataclass(frozen=True)
class Region:
    order: str  # such as "dmy"
    separator: str
    language: str  # such as "pt-BR"

    @property
    def hint(self) -> str:
        """The format, for people: dd/mm/yyyy."""
        letters = dict(zip("dmy", self._words[0], strict=True))
        return self.separator.join(letters[c] * (4 if c == "y" else 2) for c in self.order)

    @property
    def calendar(self) -> str:
        return self._words[1]

    @property
    def _words(self) -> tuple[str, str]:
        return _LANGUAGES.get(self.language.split("-")[0], _ENGLISH)

    @property
    def locale(self) -> ft.Locale:
        language, *others = self.language.split("-")
        script = next((o for o in others if len(o) == 4), None)
        country = next((o for o in others if len(o) in (2, 3)), None)
        return ft.Locale(language, country, script)


def read_region(pattern: str, language: str) -> Region:
    """From the short date of Windows, such as "dd/MM/yyyy". Only its order and its separator
    matter: the parts always have two digits, and the year four."""
    pattern = re.sub("'[^']*'", "", pattern)
    order = "".join(dict.fromkeys(re.findall("[dMy]", pattern))).lower()
    if sorted(order) != ["d", "m", "y"]:
        return Region("ymd", "-", language)
    separator = re.search("[/.-]", pattern)
    return Region(order, separator[0] if separator else "/", language)


@cache
def region() -> Region:
    """The one of this computer. ponytail: only Windows; elsewhere the date is 2026-12-31."""
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\International") as key:
            names = ("sShortDate", "LocaleName")
            return read_region(*(winreg.QueryValueEx(key, name)[0] for name in names))
    except (ImportError, OSError):
        return Region("ymd", "-", "en-US")


def date_text(value: date) -> str:
    parts = {"d": f"{value.day:02}", "m": f"{value.month:02}", "y": f"{value.year:04}"}
    return region().separator.join(parts[c] for c in region().order)


def parse_date(text: str) -> date | None:
    """The date in a text, with or without separators, or None."""
    text = text.strip()
    if not re.fullmatch(r"\d+(?:[\s/.-]+\d+)*[\s/.-]*", text, re.ASCII):
        return None
    order, parts = region().order, re.findall(r"\d+", text)
    if len(parts) == 1 and len(text) in (6, 8):
        sizes = [2 if c != "y" else len(text) - 4 for c in order]
        ends = [sum(sizes[: i + 1]) for i in range(3)]
        parts = [text[end - size : end] for size, end in zip(sizes, ends, strict=True)]
    if len(parts) != 3:
        return None
    if len(parts[0]) == 4:
        order = "ymd"  # 2026-12-31 is the same everywhere
    found = dict(zip(order, parts, strict=True))
    if len(found["y"]) not in (2, 4):
        return None
    year = int(found["y"])
    if len(found["y"]) == 2:
        year += 2000 if year < 50 else 1900  # as Windows does
    try:
        return date(year, int(found["m"]), int(found["d"]))
    except ValueError:  # such as February 30
        return None


def calendar(value: date | None, low: date | None, high: date | None) -> ft.DatePicker | None:
    """A calendar in the person's language, on `value` or on the day nearest to today. None if
    no date is between the limits."""
    shown = value or date.today()
    low, high = low or min(date(1900, 1, 1), shown), high or max(date(2100, 12, 31), shown)
    if low > high:
        return None
    shown = min(max(shown, low), high)
    return ft.DatePicker(value=shown, first_date=low, last_date=high, locale=region().locale)


def chosen_date(picker: ft.DatePicker) -> date:
    """Flet gives the midnight of the day in UTC, which can be the day before."""
    value = picker.value
    return value.astimezone().date() if isinstance(value, datetime) else value
