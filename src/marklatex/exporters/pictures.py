"""How big a note's pictures are."""
import re
from pathlib import Path

from PIL import Image

USUAL = 105.8           # mm: a picture with no {width=} is its own size, but no wider than this
PIXEL = 25.4 / 96       # mm


def picture_size(path: Path) -> tuple[float, float] | None:
    """A picture's own width and height (mm, at 96 pixels to the inch); None if there is no such
    file, or it isn't a picture."""
    try:
        if path.suffix.lower() == ".svg":
            return svg_size(path.read_text(encoding="utf-8", errors="replace"))
        with Image.open(path) as picture:
            width, height = picture.size
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
    return (width * PIXEL, height * PIXEL) if width and height else None


def svg_size(source: str) -> tuple[float, float] | None:
    """The same for a drawing in SVG: its width= and height=, or its viewBox."""
    top = re.search(r"<svg\b[^>]*>", source)
    if top is None:
        return None
    if box := re.search(r"""viewBox=["']\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)""", top[0]):
        width, height = float(box[1]), float(box[2])
    else:
        said = [re.search(rf"""\b{name}=["']([\d.]+)""", top[0]) for name in ("width", "height")]
        width, height = (float(each[1]) if each else 0.0 for each in said)
    return (width * PIXEL, height * PIXEL) if width > 0 and height > 0 else None
