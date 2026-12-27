"""Where each window was, kept between sessions (spec 2026-12-26-session-explorer)."""

import ctypes
import json
import math
import sys
from ctypes import wintypes

import flet as ft

from .preferences import Preferences

# Maximizing alone, as the window opens, is undone by the client some 40 ms later. Together with
# a position and a size it stays, so the main window always gets them.
_FIRST = {"main": (40, 40, 1280, 720, True)}
_KEPT = {
    ft.WindowEventType.MOVED,
    ft.WindowEventType.RESIZED,
    ft.WindowEventType.MAXIMIZE,
    ft.WindowEventType.UNMAXIMIZE,
}
_TITLE = 30  # height of the title bar


def _on_a_monitor(left: float, top: float, width: float) -> bool:
    """Whether the title bar can be reached: the window's monitor may be gone."""
    if sys.platform != "win32":
        return True
    inset = min(50, width / 3)
    edges = (left + inset, top, left + width - inset, top + _TITLE)
    rect = wintypes.RECT(*(int(edge) for edge in edges))
    monitor_from_rect = ctypes.windll.user32.MonitorFromRect
    monitor_from_rect.restype = wintypes.HANDLE
    return bool(monitor_from_rect(ctypes.byref(rect), 0))  # 0: none, not the nearest


def _saved(prefs: Preferences, name: str) -> tuple | None:
    try:
        *place, maximized = json.loads(prefs.get(f"window:{name}") or "")
        left, top, width, height = (float(n) for n in place)
    except (ValueError, TypeError):
        return None
    if not all(map(math.isfinite, (left, top, width, height))) or min(width, height) < 100:
        return None
    return left, top, width, height, bool(maximized)


def restore(window: ft.Window, prefs: Preferences, name: str) -> None:
    """Before the window shows. `name`: "main" or "designer"."""
    place = _saved(prefs, name)
    if place is None or not _on_a_monitor(*place[:3]):
        place = _FIRST.get(name)
    if place is not None:
        window.left, window.top, window.width, window.height, window.maximized = place


def remember(window: ft.Window, prefs: Preferences, name: str, event: ft.WindowEventType) -> None:
    """Keep the place after `event`. Maximized, the window tells the size of the screen: the
    size to go back to is the one already kept."""
    if event not in _KEPT or window.minimized:
        return
    place = (window.left, window.top, window.width, window.height, False)
    if window.maximized:
        before = _saved(prefs, name) or _FIRST["main"]
        place = (*before[:4], True)
    if None not in place:
        prefs.set(f"window:{name}", json.dumps(place))
