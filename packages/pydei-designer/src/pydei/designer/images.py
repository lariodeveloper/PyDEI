"""The images of a project, in src/assets: the `src` of an Image is a path inside it."""

import os
import shutil
from pathlib import Path, PureWindowsPath

from .files import FileOpError

IMAGE_TYPES = ("png", "jpg", "jpeg", "gif", "webp", "bmp", "svg")


def _is_image(path: Path) -> bool:
    return path.suffix.lower().removeprefix(".") in IMAGE_TYPES


def assets_dir(root: Path) -> Path:
    return root / "src" / "assets"


def list_images(root: Path) -> list[str]:
    folder = assets_dir(root)
    found = [
        (Path(parent) / name).relative_to(folder).as_posix()
        for parent, _, names in os.walk(folder)  # does not follow links
        for name in names
        if _is_image(Path(name))
    ]
    return sorted(found, key=str.casefold)


def image_path(root: Path, src: str) -> Path | None:
    """The file of `src`, or None if there is none in src/assets. An address outside it is not
    looked at: just opening a form of another person must not reach the network."""
    parts = PureWindowsPath(src)
    if parts.anchor or ".." in parts.parts or ":" in src:
        return None
    path = assets_dir(root) / src
    return path if path.is_file() else None


def add_image(root: Path, source: Path) -> str:
    """Copy an image to src/assets, with a number if the name is used. Returns its `src`."""
    folder = assets_dir(root)
    if not _is_image(source):
        raise FileOpError(f"{source.name} is not an image")
    if source.is_relative_to(folder):
        return source.relative_to(folder).as_posix()
    target, number = folder / source.name, 1
    while target.exists():
        number += 1
        target = folder / f"{source.stem}-{number}{source.suffix}"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    except OSError as exc:
        raise FileOpError(f"{source.name} could not be copied: {exc.strerror}") from exc
    return target.name
