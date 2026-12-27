"""The icon of the app, `src/assets/icon.ico`: the window and `flet build` use it.

Pillow is imported only when needed: it would delay the Studio's start."""

import io
from pathlib import Path

ICON_TYPES = ("png", "jpg", "jpeg", "bmp", "webp", "ico")
_SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)  # the ones Windows uses


class IconError(Exception):
    """The file is not an image that can be the icon."""


def icon_path(root: Path) -> Path:
    return root / "src" / "assets" / "icon.ico"


def to_ico(source: Path) -> bytes:
    """The image as an .ico, in the middle of a transparent square; an .ico stays as it is."""
    from PIL import Image, ImageOps

    data = source.read_bytes()
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format == "ICO":
                image.load()
                return data
            image = ImageOps.exif_transpose(image).convert("RGBA")
            image = ImageOps.pad(image, (256, 256), color=(0, 0, 0, 0))
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise IconError(f"{source.name} is not an image that can be the icon") from exc
    result = io.BytesIO()
    image.save(result, "ICO", sizes=[(size, size) for size in _SIZES])
    return result.getvalue()


def preview(ico: bytes) -> bytes | None:
    """The icon as a PNG, to show; None if it can't be read."""
    from PIL import Image

    result = io.BytesIO()
    try:
        with Image.open(io.BytesIO(ico)) as image:
            image.save(result, "PNG")
    except (OSError, ValueError, SyntaxError):
        return None
    return result.getvalue()
