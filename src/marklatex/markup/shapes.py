"""Shapes round a number or a short word, and a box round some words:

    [1]{.circle .blue}   [ក]{.diamond .yellow}   [I]{.square .pink}   [A]{.rounded .solid .red}
    [so $x = 2$]{.box}   [3]{.circle color=#8ed6fb}

The preview, the PDF and the web page all draw them from here: their colours (Shape.colors),
how big they are next to their words (size) and their corners (corners). A list's numbers can
be in shapes too: see list_looks.py.
"""
import re
from dataclasses import dataclass

from marklatex.markup.alerts import BADGE_COLORS, INK, badge_colors, word_color

SHAPES = ("circle", "square", "diamond", "rounded")     # they hold a number, or a word or two
BOX = "box"                                             # ... and this one any words
LOOK = r"(?:\.[\w-]+|colou?r\s*=\s*\"?#?\w+\"?)"        # one of the things in its { }
NAMES = "|".join((*SHAPES, BOX))
CLASSES = rf"\{{\s*(?P<shape_look>(?:{LOOK}\s+)*\.(?:{NAMES})(?![\w-])(?:\s+{LOOK})*)\s*\}}"

EDGE = ("#8c959f", "#6e7681")                           # the line round a pale shape: (light, dark)
HEIGHT = 1.5                                            # ems: how tall a shape is
PADDING = {"circle": 0.7, "square": 0.6, "diamond": 0.85, "rounded": 0.7}   # ems beside its words
MIDDLE = 0.3                                            # ems: its middle, above the words' line
CORNER = 0.36                                           # of its height: a diamond's cut corners


@dataclass(frozen=True)
class Shape:
    name: str                       # circle, square, diamond, rounded or box
    colour: str = ""                # a badge's colour (blue, pink ...), "#8ed6fb", or "" for none
    solid: bool = False             # filled with the strong colour, its words white
    outline: bool = False           # only its line, in the colour

    def colors(self, dark: bool = False) -> tuple[str, str, str]:
        """(inside, its line, its words); inside is "" for nothing there."""
        ink, edge = INK[dark], EDGE[dark]
        if not self.colour:
            return ("", ink, ink) if self.name == BOX else ("", edge, ink)
        own = self.colour.startswith("#")
        strong, pale = (word_color(self.colour),) * 2 if own else badge_colors(self.colour, dark)
        if self.outline:
            return "", strong, strong
        if self.solid:
            return strong, strong, "#0d1117" if dark and not own else "#ffffff"
        return pale, edge, INK[0] if own else ink


def shape_of(look: str) -> Shape | None:
    """ ".circle .blue" -> Shape("circle", "blue"); None if it names no shape."""
    words = re.findall(r"\.([\w-]+)", look.lower())
    name = next((word for word in words if word in (*SHAPES, BOX)), None)
    if name is None:
        return None
    said = re.search(r"colou?r\s*=\s*\"?(#?\w+)", look.lower())
    colour = next((word for word in words if word in BADGE_COLORS), said[1] if said else "")
    if colour and not (colour in BADGE_COLORS or word_color(colour).startswith("#")):
        colour = ""                                     # (a colour nobody knows)
    if colour and colour not in BADGE_COLORS:
        colour = word_color(colour)
    return Shape(name, colour, "solid" in words, "outline" in words)


def size(name: str, words: float, em: float) -> tuple[float, float]:
    """How wide and how tall a shape is round words this wide (em: the letters' size)."""
    height = HEIGHT * em
    return max(height, words + PADDING.get(name, 0.6) * em), height


def corners(width: float, height: float) -> list[tuple[float, float]]:
    """A diamond's corners, from its top left: a square on its tip, with its tips cut off, so a
    wide word fits in it too."""
    cut = CORNER * height
    return [(cut, 0), (width - cut, 0), (width, cut), (width, height - cut), (width - cut, height),
            (cut, height), (0, height - cut), (0, cut)]
