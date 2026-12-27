"""Numbers as the person who uses the app writes them: with the separators of Windows."""

import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Context, Decimal
from functools import cache

_CONTEXT = Context(prec=1000, rounding=ROUND_HALF_UP)  # the usual one stops at 28 digits


@dataclass(frozen=True)
class Separators:
    decimal: str
    thousands: str  # "" if there is none


def read_separators(decimal: str, thousands: str) -> Separators:
    decimal = decimal or "."
    return Separators(decimal, "" if thousands == decimal else thousands)


@cache
def separators() -> Separators:
    """The ones of this computer. ponytail: only Windows; elsewhere the number is 1,234.50, and
    the groups always have three digits, which is not so in India."""
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\International") as key:
            found = (winreg.QueryValueEx(key, name)[0] for name in ("sDecimal", "sThousand"))
            return read_separators(*found)
    except (ImportError, OSError):
        return Separators(".", ",")


def rounded(value: Decimal, decimals: int) -> Decimal:
    """With this many decimals, and a half up: 1.005 is 1.01."""
    found = value.quantize(Decimal(1).scaleb(-decimals), context=_CONTEXT)
    return found or abs(found)  # no -0


def number_text(value: Decimal, decimals: int, thousands: bool = True) -> str:
    text = f"{rounded(value, decimals):{',' if thousands else ''}f}"
    marks = {",": separators().thousands, ".": separators().decimal}
    return "".join(marks.get(c, c) for c in text)


def parse_number(text: str, decimals: int) -> Decimal | None:
    """The number in a text, or None. A text that could be two numbers is none: with a decimal
    comma, 12.50 is not 1250."""
    mark, group = re.escape(separators().decimal), re.escape(separators().thousands)
    if separators().thousands.isspace():
        group = r"[\s\u00a0\u202f]"  # there are many spaces, and the keyboard has only one
    whole = rf"\d+|\d{{1,3}}(?:{group}\d{{3}})+" if group else r"\d+"
    places = rf"(?:{mark}(\d{{0,{decimals}}}))?" if decimals else "()"
    match = re.fullmatch(rf"(-?)({whole}|){places}", text.strip(), re.ASCII)
    if match is None or not (match[2] or match[3]):
        return None
    digits = re.sub(r"\D", "", match[2]) or "0"
    return rounded(Decimal(f"{match[1]}{digits}.{match[3] or 0}"), decimals)
