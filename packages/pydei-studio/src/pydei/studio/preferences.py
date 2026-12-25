"""What the Studio remembers between sessions. No Flet here.

Flet's SharedPreferences keeps everything in one file that each Studio reads once and writes
whole, so two open Studios undid each other's changes. Here each preference is its own file.
"""

import contextlib
import hashlib
import os
from pathlib import Path

PREFS_DIR = Path(os.environ.get("APPDATA") or Path.home()) / "PyDEI" / "PyDEI Studio" / "prefs"


class Preferences:
    """Texts by key. Reading or writing never fails: what can't be saved still applies now."""

    def __init__(self, folder: Path = PREFS_DIR) -> None:
        self.folder = folder

    def _file(self, key: str) -> Path:
        name, _, rest = key.partition(":")  # the rest is free text, such as a project's folder
        digest = hashlib.sha256(rest.encode("utf-8", "surrogatepass")).hexdigest()[:16]
        return self.folder / (f"{name}-{digest}" if rest else name)

    def get(self, key: str) -> str | None:
        try:
            return self._file(key).read_text("utf-8")
        except (OSError, ValueError):
            return None

    def set(self, key: str, value: str) -> None:
        file = self._file(key)
        temporary = file.with_name(f"{file.name}.{os.getpid()}.tmp")
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            temporary.write_text(value, "utf-8")
            os.replace(temporary, file)  # never half written, even for the other Studio
        except OSError:
            with contextlib.suppress(OSError):
                temporary.unlink()
