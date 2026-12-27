"""The window of Windows to save a file. The one of Flet empties the file the user agrees to
replace, before the app has the new content."""

import ctypes
import sys
from ctypes import wintypes
from pathlib import PurePath

_FLAGS = 0x2 | 0x4 | 0x8 | 0x800  # ask before replacing, no read-only box, keep the folder, path
_RUNNER = "FLUTTER_RUNNER_WIN32_WINDOW"
_LONGEST = 32768
_CRISP = -4  # each monitor has its own scale


class _Request(ctypes.Structure):
    """OPENFILENAMEW"""

    _fields_ = (
        ("size", wintypes.DWORD),
        ("owner", wintypes.HWND),
        ("instance", wintypes.HINSTANCE),
        ("filters", wintypes.LPCWSTR),
        ("custom_filter", wintypes.LPWSTR),
        ("custom_filter_size", wintypes.DWORD),
        ("filter_index", wintypes.DWORD),
        ("file", wintypes.LPWSTR),
        ("file_size", wintypes.DWORD),
        ("file_title", wintypes.LPWSTR),
        ("file_title_size", wintypes.DWORD),
        ("folder", wintypes.LPCWSTR),
        ("title", wintypes.LPCWSTR),
        ("flags", wintypes.DWORD),
        ("name_at", wintypes.WORD),
        ("extension_at", wintypes.WORD),
        ("extension", wintypes.LPCWSTR),
        ("data", wintypes.LPARAM),
        ("hook", ctypes.c_void_p),
        ("template", wintypes.LPCWSTR),
        ("reserved", ctypes.c_void_p),
        ("reserved_size", wintypes.DWORD),
        ("more_flags", wintypes.DWORD),
    )


if sys.platform == "win32":
    # Its own copies: the argument types of `ctypes.windll` are shared with the code of the user.
    _user32, _comdlg32, _ole32 = map(ctypes.WinDLL, ("user32", "comdlg32", "ole32"))
    _show, _error = _comdlg32.GetSaveFileNameW, _comdlg32.CommDlgExtendedError
    _user32.FindWindowW.restype = wintypes.HWND
    _user32.SetThreadDpiAwarenessContext.argtypes = (ctypes.c_void_p,)
    _user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p


def ask(title: str, name: str, folder: str | None, window: str) -> str | None:
    """The path the user chose, or None. It blocks the thread: call it in a worker one.
    `window`: the title of the one that waits."""
    extension = PurePath(name).suffix[1:]
    filters = "*.*\0*.*\0"
    if extension:
        filters = f"{extension.upper()} (*.{extension})\0*.{extension}\0{filters}"
    path = ctypes.create_unicode_buffer(name, _LONGEST)
    request = _Request(
        size=ctypes.sizeof(_Request),
        owner=_user32.FindWindowW(_RUNNER, window),
        filters=filters,
        file=ctypes.cast(path, wintypes.LPWSTR),
        file_size=_LONGEST,
        folder=folder,
        title=title or None,
        flags=_FLAGS,
        extension=extension or None,
    )
    scale = _user32.SetThreadDpiAwarenessContext(_CRISP)
    _ole32.CoInitialize(None)
    try:
        chosen = _show(ctypes.byref(request))
        error = 0 if chosen else _error()
    finally:
        _ole32.CoUninitialize()
        _user32.SetThreadDpiAwarenessContext(scale)
    if error:
        raise OSError(f"Windows did not open the window to save a file (error {error:#x})")
    return path.value if chosen else None
