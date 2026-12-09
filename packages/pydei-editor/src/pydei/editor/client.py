"""Pinned Monaco version and lookup of the compiled Studio client. No Flet here."""

import base64
import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parents[3]
MONACO_DIR = PACKAGE_DIR / "src" / "pydei" / "editor" / "monaco"
WEB_DIR = PACKAGE_DIR / "src" / "pydei" / "editor" / "web"
CLIENT_DIR_NAME = "studio-client"


class IntegrityError(ValueError):
    """The downloaded Monaco tarball does not match the pinned integrity."""


@dataclass(frozen=True)
class MonacoPin:
    version: str
    integrity: str
    tarball: str


def read_pin(path: Path) -> MonacoPin:
    data = json.loads(path.read_text(encoding="utf-8"))
    pin = MonacoPin(data["version"], data["integrity"], data["tarball"])
    if not pin.tarball.endswith(f"-{pin.version}.tgz"):  # half-done update: old tarball
        raise ValueError(f"{path}: tarball {pin.tarball} is not Monaco {pin.version}")
    return pin


def verify_integrity(data: bytes, pin: MonacoPin) -> None:
    actual = "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode()
    if actual != pin.integrity:
        raise IntegrityError(
            f"Monaco {pin.version} download does not match the pinned integrity "
            f"(expected {pin.integrity}, got {actual})"
        )


def monaco_installed(monaco_dir: Path, pin: MonacoPin) -> bool:
    version = monaco_dir / "VERSION"
    return (
        version.is_file()
        and version.read_text(encoding="utf-8").strip() == pin.version
        and (monaco_dir / "vs" / "loader.js").is_file()
    )


def fingerprint(paths: list[Path]) -> str:
    """SHA-256 over each file's path (relative to the common folder) and bytes."""
    if not paths:
        return hashlib.sha256().hexdigest()
    base = Path(os.path.commonpath([p.parent for p in paths]))
    digest = hashlib.sha256()
    for path in sorted(paths, key=lambda p: p.relative_to(base).as_posix()):
        digest.update(path.relative_to(base).as_posix().encode() + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


def workspace_root() -> Path:
    return PACKAGE_DIR.parents[1]


def find_client(root: Path) -> Path | None:
    client = root / "build" / CLIENT_DIR_NAME
    return client if (client / "flet.exe").is_file() else None
