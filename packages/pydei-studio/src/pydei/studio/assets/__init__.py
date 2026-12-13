"""Studio icons and logo (spec 2026-12-13-visual-identity). Data files only."""

from pathlib import Path

ASSETS = Path(__file__).parent
LOGO_ICO = ASSETS / "logo.ico"
LOGO_PNG = ASSETS / "logo.png"


def icon_path(name: str) -> Path:
    return ASSETS / "icons" / f"{name}.svg"


def logo_path(dark: bool) -> Path:
    return ASSETS / ("logo-dark.svg" if dark else "logo-light.svg")
