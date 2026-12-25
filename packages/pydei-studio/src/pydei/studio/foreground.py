"""Windows only lets the program in use change the window in front (Windows-specific code)."""

import sys


def allow_foreground() -> None:
    """Let the Studio's window come to the front although the user is in another program's.

    Windows gives that right to whoever sent the last input, so this sends a mouse event that
    does nothing, and passes the right on: the window belongs to the Flet client's process.
    """
    if sys.platform != "win32":
        return
    import ctypes

    user32 = ctypes.windll.user32
    size = 40 if sys.maxsize > 2**32 else 28  # of the INPUT structure; all zeros: no movement
    user32.SendInput(1, (ctypes.c_byte * size)(), size)
    user32.AllowSetForegroundWindow(-1)  # any process
