"""How a Table shows and orders its values."""

from collections.abc import Mapping, Sequence
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from . import dates, numbers
from .search_window import plain


def _number(value: object) -> Decimal | None:
    if isinstance(value, bool) or not isinstance(value, int | float | Decimal | str):
        return None
    try:
        found = Decimal(str(value))
    except InvalidOperation:
        return None
    return found if found.is_finite() else None


def _moment(value: object) -> datetime | None:
    if isinstance(value, str):  # as SQLite gives it
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return datetime(value.year, value.month, value.day)
    return value if isinstance(value, datetime) else None


def cell_text(value: object, column: Mapping[str, object]) -> str:
    """What does not fit the format of the column is shown as it came."""
    if value is None:
        return ""
    kind, decimals = column.get("format"), column.get("decimals")
    if kind == "number" and (number := _number(value)) is not None:
        return numbers.number_text(number, 2 if decimals is None else decimals)
    if kind == "date" and (moment := _moment(value)) is not None:
        return dates.date_text(moment)
    return str(value)


def _key(value: object, kind: object) -> tuple[int, object]:
    """Numbers, then dates, then texts: what can be compared stays together."""
    if (kind == "number" or not isinstance(value, str)) and (number := _number(value)) is not None:
        return 0, number
    if (kind == "date" or not isinstance(value, str)) and (moment := _moment(value)) is not None:
        return 1, moment.isoformat()  # as texts, one with a time zone can be compared too
    return 2, plain(str(value))


def in_order(values: Sequence[object], column: Mapping[str, object], down: bool) -> list[int]:
    """The places of the values, from the lowest or from the highest. Empty ones are the last."""
    empty = [i for i, value in enumerate(values) if value is None or value == ""]
    keys = {
        i: _key(value, column.get("format"))
        for i, value in enumerate(values)
        if not (value is None or value == "")
    }
    return sorted(keys, key=keys.__getitem__, reverse=down) + empty
