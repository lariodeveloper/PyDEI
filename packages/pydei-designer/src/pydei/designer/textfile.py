"""Text files edited in the Studio: UTF-8, keeping the BOM and the line ending on save."""

import codecs
from dataclasses import dataclass
from pathlib import Path

MAX_BYTES = 1_048_576

Signature = tuple[int, int]  # (mtime_ns, size): tells whether the file changed on disk


class TextFileError(Exception):
    pass


@dataclass(frozen=True)
class TextFile:
    text: str  # lines end with "\n"
    bom: bool
    eol: str  # "\r\n" or "\n"
    signature: Signature


def _signature(path: Path) -> Signature:
    st = path.stat()
    return (st.st_mtime_ns, st.st_size)


def disk_signature(path: Path) -> Signature | None:
    try:
        return _signature(path)
    except OSError:
        return None


def read_text_file(path: Path) -> TextFile:
    """Read a UTF-8 text file up to MAX_BYTES; OSError passes through."""
    if path.stat().st_size > MAX_BYTES:
        raise TextFileError(f"{path.name} is larger than 1 MB")
    raw = path.read_bytes()
    signature = _signature(path)
    bom = raw.startswith(codecs.BOM_UTF8)
    try:
        text = raw[len(codecs.BOM_UTF8) if bom else 0 :].decode("utf-8")
    except UnicodeDecodeError:
        raise TextFileError(f"{path.name} is not UTF-8 text") from None
    eol = "\r\n" if "\r\n" in text else "\n"
    return TextFile(text.replace("\r\n", "\n"), bom, eol, signature)


def write_text_file(path: Path, text: str, bom: bool, eol: str) -> Signature:
    """Write `text` (lines ending with "\\n") with `eol` and the BOM if it had one."""
    data = text.replace("\n", eol).encode("utf-8")
    path.write_bytes(codecs.BOM_UTF8 + data if bom else data)
    return _signature(path)
