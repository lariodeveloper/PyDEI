"""Masks of a TextField: 000.000.000-00 is 11 digits, and the field writes the punctuation."""

from collections.abc import Sequence

from pydei.core.registry import MASK_SLOTS

_TAKES = dict(zip(MASK_SLOTS, (str.isdigit, str.isalpha, str.isalnum), strict=True))


def raw_text(text: str) -> str:
    """Only what the user types: the letters, as capitals, and the digits."""
    return "".join(c for c in text if c.isascii() and c.isalnum()).upper()


def _slots(mask: str) -> str:
    return "".join(c for c in mask if c in _TAKES)


def mask_for(masks: Sequence[str], raw: str, complete: bool = False) -> str | None:
    """The first mask that `raw` fills or, if not `complete`, the first where it fits."""
    fits = [
        mask
        for mask in masks
        if len(raw) <= len(_slots(mask))
        and all(_TAKES[slot](c) for slot, c in zip(_slots(mask), raw, strict=False))
    ]
    full = [mask for mask in fits if len(raw) == len(_slots(mask))]
    return next(iter(full or (() if complete else fits)), None)


def accepted(masks: Sequence[str], raw: str) -> str:
    """`raw` without what does not fit in any of the masks."""
    found = ""
    for c in raw:
        if mask_for(masks, found + c):
            found += c
    return found


def masked(mask: str, raw: str) -> str:
    """`raw`, which fits, with the punctuation up to its last character, or to the end."""
    left, text = list(raw), ""
    for c in mask if raw else "":
        if c not in _TAKES:
            text += c
        elif left:
            text += left.pop(0)
        else:
            return text.rstrip("".join(set(mask) - set(_TAKES)))
    return text
