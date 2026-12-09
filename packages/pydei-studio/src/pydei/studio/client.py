"""Point Flet at the compiled PyDEI client (it carries the editor extension)."""

from collections.abc import MutableMapping
from pathlib import Path

from pydei.editor.client import (
    MONACO_DIR,
    PACKAGE_DIR,
    MonacoPin,
    find_client,
    monaco_installed,
    read_pin,
)

from . import strings


def configure_client(
    env: MutableMapping[str, str],
    root: Path,
    cwd: Path,
    monaco_dir: Path = MONACO_DIR,
    pin: MonacoPin | None = None,
) -> str | None:
    """Set FLET_VIEW_PATH when the client exists; return a startup warning or None."""
    client = find_client(root)
    if client is None:
        return strings.CLIENT_MISSING
    env["FLET_VIEW_PATH"] = str(client)
    try:
        installed = monaco_installed(monaco_dir, pin or read_pin(PACKAGE_DIR / "monaco.json"))
    except ValueError:  # broken monaco.json: the build script reports the details
        installed = False
    if not installed:
        return strings.MONACO_MISSING
    # flet_desktop prefers ./build/windows/*.exe over FLET_VIEW_PATH
    if any((cwd / "build" / "windows").glob("*.exe")):
        return strings.CLIENT_SHADOWED
    return None
