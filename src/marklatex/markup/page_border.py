"""A border around every page of a note, or only the first: for exams, covers and certificates.

    ---
    page-border: double blue         thin, thick, double, dashed, dotted, thick-thin or thin-thick;
                                     a colour; and how wide its line is, in points: 2 dashed red
    page-border-gap: 1cm             from the paper's edge (or from the words: around: text)
    page-border-pages: first         all, first, or not-first
    page-border-corners: rounded     square, rounded or fancy
    page-border-around: text         page: the header and footer are inside it; text: they are outside
    ---

A style says the same with page { border: double blue; border-corners: fancy } (styles.py). This
works out its lines, in mm on the paper; each exporter draws them in its own way. The words keep
clear of it: the page's margins grow if they have to. The preview has no pages, and doesn't show it.
"""
import math
import re
from dataclasses import dataclass

from marklatex.markup.alerts import BADGE_COLORS, word_color
from marklatex.markup.front_matter import length

KINDS = ("thin", "thick", "double", "dashed", "dotted", "thick-thin", "thin-thick", "solid")
CORNERS = ("square", "rounded", "fancy")
WIDTHS = {"thin": 0.5, "solid": 1.0, "thick": 2.5, "double": 0.75, "dashed": 1.0, "dotted": 1.5,
          "thick-thin": 2.5, "thin-thick": 2.5}           # points
POINT = 25.4 / 72                                          # mm
BETWEEN = 0.9                                              # mm between two lines
GAP, TEXT_GAP = 10.0, 4.0                                  # mm: from the paper's edge, from the words
ROUND, NOTCH = 5.0, 7.0                                    # mm: a round corner's radius, a fancy one's
HEADER_ROOM = 13.0                                         # mm a header or footer takes, with its gap
Command = tuple[str, tuple[float, ...]]                    # ("M", (x, y)), L, C (three points) or Z
Box = tuple[float, float, float, float]                    # left, top, right, bottom


@dataclass(frozen=True)
class Stroke:
    """One line of the border (mm, from the page's top left), or a small shape that is filled."""
    path: tuple[Command, ...]
    width: float = 0.0                                     # 0: filled
    dash: tuple[float, float] | None = None                # on, off; on 0: round dots


@dataclass(frozen=True)
class PageBorder:
    lines: tuple[tuple[float, float], ...]                 # each: how far in its middle is, its width
    dash: tuple[float, float] | None
    colour: str                                            # "#1d4e89"
    gap: float
    pages: str                                             # "all", "first" or "not-first"
    corners: str
    around_text: bool

    @property
    def thick(self) -> float:
        middle, width = self.lines[-1]
        return middle + width / 2

    @property
    def clear(self) -> float:
        """The room between it and what is inside it."""
        return 6.0 if self.corners == "fancy" else 4.0

    @property
    def header_top(self) -> float:
        """How far down the page a header can start (and a footer, from its bottom)."""
        return 5.0 if self.around_text else self.gap + self.thick + self.clear - 1.5

    def on(self, page: int) -> bool:
        return self.pages == "all" or (page == 1) == (self.pages == "first")

    def margins(self, sides: dict[str, float], header: bool, footer: bool) -> dict[str, float]:
        """The page's margins (top, right, bottom, left), wide enough for it and the words."""
        room = self.gap + self.thick + self.clear
        return {side: max(size, room + (HEADER_ROOM if {"top": header, "bottom": footer}.get(side) else 0))
                for side, size in sides.items()}

    def strokes(self, width: float, height: float, sides: dict[str, float]) -> list[Stroke]:
        """Its lines on a page so big, with these margins."""
        left, top, right, bottom = self.gap, self.gap, width - self.gap, height - self.gap
        if self.around_text:
            out = self.gap + self.thick
            left, top = sides["left"] - out, sides["top"] - out
            right, bottom = width - sides["right"] + out, height - sides["bottom"] + out
        box = (left, top, right, bottom)
        drawn = [Stroke(outline(box, inside, self.corners), line, self.dash) for inside, line in self.lines]
        if self.corners == "fancy":
            drawn += [Stroke(star(x, y)) for x in (left + 2.5, right - 2.5)
                      for y in (top + 2.5, bottom - 2.5)]
        return drawn


def page_border(settings: dict[str, str]) -> PageBorder | None:
    """The note's border, or None. A word that isn't understood is passed over."""
    said = settings.get("page-border", "").strip().lower()
    if said in ("", "none", "no"):
        return None
    kind, width, colour = read_words(said)
    wide = (width or WIDTHS[kind]) * POINT
    thin = min(wide, WIDTHS["thin"] * POINT)
    each = {"double": (wide, wide), "thick-thin": (wide, thin), "thin-thick": (thin, wide)}.get(kind, (wide,))
    lines = tuple((sum(each[:number]) + number * BETWEEN + line / 2, line)
                  for number, line in enumerate(each))
    around_text = settings.get("page-border-around", "").strip().lower() == "text"
    gap = length(settings.get("page-border-gap", "").strip())
    pages = settings.get("page-border-pages", "").strip().lower().replace(" ", "-")
    corners = settings.get("page-border-corners", "").strip().lower()
    return PageBorder(lines, {"dashed": (3.0, 1.8), "dotted": (0.0, 2.2 * wide)}.get(kind),
                      word_color(colour or "black") or "#000000",
                      (TEXT_GAP if around_text else GAP) if gap is None else gap,
                      pages if pages in ("first", "not-first") else "all",
                      corners if corners in CORNERS else "square", around_text)


def read_words(said: str) -> tuple[str, float, str]:
    """ "2 double blue", in any order -> ("double", 2.0, "blue"); 0.0 and "" if they aren't said."""
    kind, width, colour = "", 0.0, ""
    for word in said.lower().split():
        if found := re.fullmatch(r"(\d+(?:\.\d+)?|\.\d+)(pt|px|mm)?", word):
            width = float(found[1]) * {"px": 0.75, "mm": 1 / POINT}.get(found[2] or "", 1)
        elif word in KINDS:
            kind = word if kind in ("", "solid") else kind
            width = width or (WIDTHS[word] if word in ("thin", "thick") else 0)    # (thick double)
        elif is_colour(word):
            colour = word
    return kind or "solid", min(width, 20.0), colour


def is_colour(word: str) -> bool:
    return word.replace("grey", "gray") in (*BADGE_COLORS, "gray", "black", "white") or \
        re.fullmatch(r"#(?:[0-9a-f]{3}|[0-9a-f]{6})", word) is not None


def read_page_border(said: str) -> str | None:
    """A style's border: as it was said, or None if a word of it isn't understood."""
    words = said.strip().lower().split()
    known = all(word in KINDS or is_colour(word) or re.fullmatch(r"(\d+(\.\d+)?|\.\d+)(pt|px|mm)?", word)
                for word in words)
    return " ".join(words) if words and (known or words == ["none"]) else None


# ---------------------------------------------------------------- its shapes

def arc(x: float, y: float, radius: float, start: float, end: float) -> Command:
    """Part of a circle, from one angle to another (degrees, clockwise from the right), as a curve."""
    a, b = math.radians(start), math.radians(end)
    pull = 4 / 3 * math.tan((b - a) / 4) * radius
    ax, ay = x + radius * math.cos(a), y + radius * math.sin(a)
    bx, by = x + radius * math.cos(b), y + radius * math.sin(b)
    return ("C", (ax - pull * math.sin(a), ay + pull * math.cos(a), bx + pull * math.sin(b),
                  by - pull * math.cos(b), bx, by))


def outline(box: Box, inside: float, corners: str) -> tuple[Command, ...]:
    """The box, so far inside it, clockwise from its top left corner."""
    far_left, far_top, far_right, far_bottom = box
    left, top, right, bottom = far_left + inside, far_top + inside, far_right - inside, far_bottom - inside
    if corners == "square":
        return (("M", (left, top)), ("L", (right, top)), ("L", (right, bottom)), ("L", (left, bottom)),
                ("Z", ()))
    if corners == "rounded":
        radius = max(ROUND - inside, 1.0)
        turns = [arc(left + radius, top + radius, radius, 180, 270),
                 arc(right - radius, top + radius, radius, 270, 360),
                 arc(right - radius, bottom - radius, radius, 0, 90),
                 arc(left + radius, bottom - radius, radius, 90, 180)]
        start = (left, top + radius)
        firsts = [start, (right - radius, top), (right, bottom - radius), (left + radius, bottom)]
    else:                                                  # fancy: each corner cut out by a circle
        radius = NOTCH + inside
        lean = math.degrees(math.asin(inside / radius))
        along = math.sqrt(radius ** 2 - inside ** 2)
        turns = [arc(far_left, far_top, radius, 90 - lean, lean),
                 arc(far_right, far_top, radius, 180 - lean, 90 + lean),
                 arc(far_right, far_bottom, radius, 270 - lean, 180 + lean),
                 arc(far_left, far_bottom, radius, 360 - lean, 270 + lean)]
        firsts = [(left, far_top + along), (far_right - along, top), (right, far_bottom - along),
                  (far_left + along, bottom)]
    path: list[Command] = [("M", firsts[0])]
    for number, turn in enumerate(turns):
        path += [("L", firsts[number])] * (number > 0) + [turn]
    return (*path, ("Z", ()))


def star(x: float, y: float, arm: float = 2.0) -> tuple[Command, ...]:
    """A small star with four points, in a fancy corner."""
    near = 0.15 * arm
    points = [(x, y - arm), (x + arm, y), (x, y + arm), (x - arm, y), (x, y - arm)]
    path: list[Command] = [("M", points[0])]
    for (ax, ay), (bx, by) in zip(points, points[1:], strict=False):
        path.append(("C", (x + near * (ax - x) / arm, y + near * (ay - y) / arm,
                           x + near * (bx - x) / arm, y + near * (by - y) / arm, bx, by)))
    return (*path, ("Z", ()))
