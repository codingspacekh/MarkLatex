"""Draws the app icon: a page with a Markdown # heading and a big LaTeX ∑ on it, on an
indigo square (the app's colour, views/theme.py).

Run it from the project folder after changing the drawing:
    python tools/make_icon.py [preview.png]
It writes src/marklatex/assets/icon.png (macOS and Linux) and icon.ico (Windows), and
packaging/icon.icns, the installed Mac app's icon. With a file name it only draws the
icon there, to look at it first. The ∑ is drawn by matplotlib in Computer Modern, the
font of LaTeX itself.
"""
import io
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ASSETS = Path(__file__).resolve().parent.parent / "src" / "marklatex" / "assets"
PACKAGING = Path(__file__).resolve().parent.parent / "packaging"
SIZE = 1024                      # drawn big, then made smaller, so the edges are smooth
TOP, BOTTOM = (124, 108, 246), (60, 46, 190)         # indigo-violet, light to dark
PAGE, FOLD = (255, 255, 255), (221, 217, 250)
INK = (55, 42, 178)                                   # the ∑: the app's indigo, darker
HASH = (255, 122, 89)                                 # the # and its heading: a warm coral
LINE = (205, 201, 235)


def background():
    """A rounded square, light indigo at the top to dark at the bottom."""
    gradient = Image.new("RGB", (1, SIZE))
    for y in range(SIZE):
        t = y / (SIZE - 1)
        gradient.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOTTOM, strict=True)))
    gradient = gradient.resize((SIZE, SIZE))
    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle((40, 40, SIZE - 40, SIZE - 40), radius=220, fill=255)
    icon = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    icon.paste(gradient, mask=mask)
    return icon


PAGE_BOX = (250, 170, 774, 854)
FOLD_SIZE = 150


def page_shape(draw, offset=(0, 0), fill=PAGE):
    left, top, right, bottom = (value + offset[index % 2] for index, value in enumerate(PAGE_BOX))
    draw.polygon([(left, top), (right - FOLD_SIZE, top), (right, top + FOLD_SIZE), (right, bottom),
                  (left, bottom)], fill=fill)
    return left, top, right, bottom


def draw_page(icon):
    """A sheet of paper with a soft shadow and its top-right corner folded down."""
    shadow = Image.new("L", (SIZE, SIZE), 0)
    page_shape(ImageDraw.Draw(shadow), offset=(0, 18), fill=110)
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    icon.paste((20, 10, 80), mask=shadow)
    draw = ImageDraw.Draw(icon)
    left, top, right, _ = page_shape(draw)
    draw.polygon([(right - FOLD_SIZE, top), (right - FOLD_SIZE, top + FOLD_SIZE), (right, top + FOLD_SIZE)],
                 fill=FOLD)
    return draw


def draw_hash(draw, x, y, size, width):
    """A # made of four bars, so no font is needed."""
    slant = size * 0.12
    for offset in (size * 0.30, size * 0.68):           # the two leaning bars
        draw.line([(x + offset + slant, y), (x + offset - slant, y + size)], fill=HASH, width=width)
    for offset in (size * 0.34, size * 0.66):           # the two flat bars
        draw.line([(x + size * 0.08, y + offset), (x + size * 0.94, y + offset)], fill=HASH, width=width)


def sigma(height):
    """A ∑ in Computer Modern, as a mask this tall."""
    from matplotlib import mathtext
    from matplotlib.font_manager import FontProperties
    png = io.BytesIO()
    mathtext.math_to_image(r"$\sum$", png, prop=FontProperties(size=200, math_fontfamily="cm"), dpi=300,
                           format="png")
    from PIL import ImageOps
    ink = ImageOps.invert(Image.open(io.BytesIO(png.getvalue())).convert("L"))   # black on white
    alpha = ink.crop(ink.getbbox())
    return alpha.resize((round(alpha.width * height / alpha.height), height), Image.LANCZOS)


def draw_icon():
    icon = background()
    draw = draw_page(icon)
    draw_hash(draw, 312, 250, 104, 24)
    draw.rounded_rectangle((440, 282, 590, 320), radius=19, fill=HASH)          # the heading's words
    mask = sigma(290)
    left = (PAGE_BOX[0] + PAGE_BOX[2]) // 2 - mask.width // 2
    icon.paste(INK, (left, 380), mask)
    for y, right in ((712, 712), (772, 600)):                                  # words under it
        draw.rounded_rectangle((312, y, right, y + 30), radius=15, fill=LINE)
    return icon


def main():
    icon = draw_icon()
    if len(sys.argv) > 1:                               # only to look at it
        icon.save(sys.argv[1])
        return
    ASSETS.mkdir(parents=True, exist_ok=True)
    icon.resize((512, 512), Image.LANCZOS).save(ASSETS / "icon.png")
    icon.save(ASSETS / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
                                          (128, 128), (256, 256)])
    icon.save(PACKAGING / "icon.icns")                  # every size a Mac uses, up to 1024
    print("Wrote", ASSETS / "icon.png", ASSETS / "icon.ico", "and", PACKAGING / "icon.icns")


if __name__ == "__main__":
    main()
