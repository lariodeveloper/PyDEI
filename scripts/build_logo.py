"""Draw the PyDEI app icon (logo.png and logo.ico) from the dark logo.

Run once after changing the logo; the outputs are committed.
Usage: uv run python scripts/build_logo.py
"""

from PIL import Image, ImageDraw

from pydei.studio.assets import LOGO_ICO, LOGO_PNG
from pydei.studio.theme import DARK

LOGO_BLUE = "#3f86cf"  # the logo's own blue; DARK.blue was lightened for text contrast
SCALE = 4  # draw big, then downsample for antialiasing


def draw(size: int) -> Image.Image:
    big = size * SCALE
    u = big / 48  # one unit of the logo's 48x48 viewBox

    def box(x0, y0, x1, y1):
        return (x0 * u, y0 * u, x1 * u - 1, y1 * u - 1)

    image = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle((0, 0, big - 1, big - 1), radius=0.22 * big, fill=DARK.canvas)
    top_left, bottom_right = (True, False, False, False), (False, False, True, False)
    for rect in ((6, 6, 26, 14), (6, 6, 14, 26)):  # blue corner, an L with a round elbow
        pen.rounded_rectangle(box(*rect), radius=6 * u, fill=LOGO_BLUE, corners=top_left)
    for rect in ((34, 22, 42, 42), (22, 34, 42, 42)):  # gold corner
        pen.rounded_rectangle(box(*rect), radius=6 * u, fill=DARK.accent, corners=bottom_right)
    pen.rounded_rectangle(box(19, 19, 29, 29), radius=2 * u, fill=DARK.text)
    return image.resize((size, size), Image.Resampling.LANCZOS)


def main() -> None:
    draw(256).save(LOGO_PNG)
    draw(256).save(LOGO_ICO, sizes=[(16, 16), (32, 32), (48, 48), (256, 256)])
    print(f"wrote {LOGO_PNG} and {LOGO_ICO}")


if __name__ == "__main__":
    main()
