import subprocess
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest

from pydei.studio.assets import LOGO_ICO, icon_path, logo_path

STUDIO = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("name", ["explorer", "search", "designer"])
def test_icon_is_tintable_svg(name):
    root = ET.parse(icon_path(name)).getroot()
    assert root.tag.endswith("svg") and root.get("viewBox") == "0 0 24 24"
    assert root.get("stroke") == "#ffffff"


@pytest.mark.parametrize("dark", [True, False])
def test_logo_svg(dark):
    assert ET.parse(logo_path(dark)).getroot().get("viewBox") == "0 0 48 48"


def test_ico_has_sizes():
    data = LOGO_ICO.read_bytes()
    count = int.from_bytes(data[4:6], "little")
    sizes = {data[6 + 16 * i] or 256 for i in range(count)}
    assert sizes >= {16, 32, 48, 256}


def test_assets_are_packaged(tmp_path):  # Review Focus 4: a wheel without the assets
    subprocess.run(["uv", "build", "--wheel", str(STUDIO), "-o", str(tmp_path), "-q"], check=True)
    (wheel,) = tmp_path.glob("*.whl")
    names = set(zipfile.ZipFile(wheel).namelist())
    for asset in ("icons/explorer.svg", "logo-dark.svg", "logo.ico", "logo.png"):
        assert f"pydei/studio/assets/{asset}" in names
