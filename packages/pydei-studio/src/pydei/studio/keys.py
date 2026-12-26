"""The keys held during a click: Flet's events do not tell them (Windows-specific code)."""

import sys


def held_keys() -> tuple[bool, bool]:
    """Whether Ctrl and Shift are down now."""
    if sys.platform != "win32":
        return False, False
    import ctypes

    state = ctypes.windll.user32.GetAsyncKeyState
    return bool(state(0x11) & 0x8000), bool(state(0x10) & 0x8000)
