"""Draws the app icon: a page of notes with a # heading, on a blue square.

Run it from the project folder after changing the drawing:
    python tools/make_icon.py
It writes src/marklatex/assets/icon.png (macOS and Linux) and icon.ico (Windows), and
packaging/icon.icns, the installed Mac app's icon.
"""
from pathlib import Path

from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parent.parent / "src" / "marklatex" / "assets"
PACKAGING = Path(__file__).resolve().parent.parent / "packaging"
SIZE = 1024                      # drawn big, then made smaller, so the edges are smooth
TOP, BOTTOM = (76, 154, 222), (31, 94, 168)          # the blue, light to dark
PAGE, FOLD = (255, 255, 255), (214, 226, 240)
ACCENT, LINE = (36, 112, 196), (190, 202, 216)


def background():
    """A rounded square that goes from light blue at the top to dark blue at the bottom."""
    gradient = Image.new("RGB", (1, SIZE))
    for y in range(SIZE):
        t = y / (SIZE - 1)
        color = tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOTTOM, strict=True))
        gradient.putpixel((0, y), color)
    gradient = gradient.resize((SIZE, SIZE))
    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle((40, 40, SIZE - 40, SIZE - 40), radius=210, fill=255)
    icon = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    icon.paste(gradient, mask=mask)
    return icon


def draw_page(draw):
    """A sheet of paper with its top-right corner folded down."""
    left, top, right, bottom, fold = 270, 190, 754, 834, 150
    draw.polygon([(left, top), (right - fold, top), (right, top + fold), (right, bottom),
                  (left, bottom)], fill=PAGE)
    draw.polygon([(right - fold, top), (right - fold, top + fold), (right, top + fold)], fill=FOLD)


def draw_hash(draw, x, y, size, width):
    """A # made of four bars, so no font is needed."""
    slant = size * 0.12
    for offset in (size * 0.30, size * 0.68):           # the two leaning bars
        draw.line([(x + offset + slant, y), (x + offset - slant, y + size)], fill=ACCENT, width=width)
    for offset in (size * 0.34, size * 0.66):           # the two flat bars
        draw.line([(x + size * 0.08, y + offset), (x + size * 0.94, y + offset)], fill=ACCENT, width=width)


def draw_text_lines(draw):
    """Grey lines that stand for the words of the note."""
    draw.rounded_rectangle((462, 318, 610, 358), radius=20, fill=ACCENT)      # the heading's words
    for y, right in ((470, 680), (550, 650), (630, 690), (710, 560)):
        draw.rounded_rectangle((330, y, right, y + 34), radius=17, fill=LINE)


def main():
    icon = background()
    draw = ImageDraw.Draw(icon)
    draw_page(draw)
    draw_hash(draw, 326, 290, 112, 26)
    draw_text_lines(draw)
    ASSETS.mkdir(parents=True, exist_ok=True)
    icon.resize((512, 512), Image.LANCZOS).save(ASSETS / "icon.png")
    icon.save(ASSETS / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
                                          (128, 128), (256, 256)])
    icon.save(PACKAGING / "icon.icns")                  # every size a Mac uses, up to 1024
    print("Wrote", ASSETS / "icon.png", ASSETS / "icon.ico", "and", PACKAGING / "icon.icns")


if __name__ == "__main__":
    main()
