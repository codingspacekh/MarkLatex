"""A watermark: pale words, or a picture, across every page of a note.

    ---
    watermark: DRAFT                 or images/logo.png, or {title}
    watermark-color: red             gray, if it isn't said
    watermark-opacity: 10%           how strong it is
    watermark-angle: 0               turned by so many degrees (45; a picture isn't turned)
    watermark-size: 60%              how much of the page's width it takes, or 90: points
    watermark-font: Moul
    watermark-layer: over            on the words, not behind them
    ---

A style says the same with watermark { words: "DRAFT"; opacity: 10% } (styles.py). This works out
where it goes; each exporter draws it in its own way. The preview has no pages, and doesn't show it.
"""
import math
import re
from dataclasses import dataclass

from marklatex.markup.front_matter import fill_in, strong_color

PICTURES = (".png", ".jpg", ".jpeg", ".gif", ".webp")
ANGLE, OPACITY, SHARE = 45.0, 0.12, 0.7                    # when they aren't said
PICTURE_OPACITY, PICTURE_SHARE = 0.15, 0.5
MOST = 0.86                                                # of the page's width or height, at most
LETTER = 0.22                                              # its letters: of the page's width, at most


@dataclass(frozen=True)
class Watermark:
    words: str                   # its words (Markdown), or "" for a picture
    picture: str                 # the picture's file, as the note says it, or ""
    colour: str                  # "#57606a"
    font: str                    # a font's name, or "" for the note's
    points: float                # how big its letters are, or 0: as share says
    share: float                 # of the page's width
    angle: float                 # degrees, anticlockwise
    opacity: float               # 0 to 1
    over: bool                   # on the words, not behind them

    def width(self, page_width: float, page_height: float) -> float:
        """How long it is, before it is turned, to take its share of the page and stay on it."""
        across, up = abs(math.cos(math.radians(self.angle))), abs(math.sin(math.radians(self.angle)))
        room = [self.share * page_width / across] if across > 0.01 else [self.share * page_height]
        room += [MOST * page_width / across] if across > 0.01 else []
        room += [MOST * page_height / up] if up > 0.01 else []
        return min(room)


def number(said: str) -> float | None:
    """ "12%" -> 0.12, "45" -> 45.0; None if it isn't a number."""
    found = re.fullmatch(r"(-?\d+(?:\.\d+)?|-?\.\d+)\s*(%|pt)?", said.strip())
    return None if found is None else float(found[1]) / (100 if found[2] == "%" else 1)


def watermark(settings: dict[str, str], values: dict[str, str]) -> Watermark | None:
    """The note's watermark, or None. values: what {title} and {date} become in it."""
    said = settings.get("watermark", "").strip()
    if not said or said.lower() == "none":
        return None
    picture = said if said.lower().endswith(PICTURES) else ""

    def value(name: str) -> str:
        return settings.get(f"watermark-{name}", "").strip().lower()
    size, angle, opacity = (number(value(name)) for name in ("size", "angle", "opacity"))
    share, points = PICTURE_SHARE if picture else SHARE, 0.0
    if size is not None and size > 0:
        if value("size").endswith("%"):
            share = min(size, 1.5)
        else:
            points = size
    if opacity is None or not 0 < opacity <= 100:
        opacity = PICTURE_OPACITY if picture else OPACITY
    if opacity > 1:                                        # 12: 12%
        opacity /= 100
    colour = value("color")
    return Watermark("" if picture else fill_in(said, values), picture,
                     strong_color("gray" if colour in ("", "none") else colour),
                     settings.get("watermark-font", "").strip(), points, share,
                     (0.0 if picture else ANGLE) if angle is None else angle, opacity,
                     value("layer") == "over")
