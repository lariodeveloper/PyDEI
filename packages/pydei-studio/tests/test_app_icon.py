import io

import pytest
from PIL import Image

from pydei.studio.app_icon import IconError, preview, to_ico


def opened(data):
    return Image.open(io.BytesIO(data))


def test_a_wide_image_is_centred(tmp_path):
    source = tmp_path / "a.png"
    Image.new("RGB", (400, 100), "red").save(source)
    data = to_ico(source)
    icon = opened(data)
    assert icon.format == "ICO"
    assert {s[0] for s in icon.info["sizes"]} == {16, 20, 24, 32, 40, 48, 64, 128, 256}
    shown = opened(preview(data)).convert("RGBA")
    assert shown.getpixel((128, 128)) == (255, 0, 0, 255)
    assert shown.getpixel((128, 10))[3] == 0


def test_an_ico_stays_as_it_is(tmp_path):
    source = tmp_path / "a.ico"
    Image.new("RGBA", (32, 32), "blue").save(source)
    assert to_ico(source) == source.read_bytes()


def test_what_is_not_an_image(tmp_path):
    source = tmp_path / "a.png"
    source.write_bytes(b"nothing")
    with pytest.raises(IconError, match=r"a\.png"):
        to_ico(source)
    assert preview(b"nothing") is None
