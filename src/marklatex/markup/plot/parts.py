"""The words a ```plot line is made of: its kinds, colours, sides and options,
points like (1, 2) or A, and Item, what one line asks to draw."""
import math
import re
from dataclasses import dataclass, field

from marklatex.markup.plot.expressions import PlotError, value

# ---------------------------------------------------------------- reading the lines

COLORS = {   # name: (light theme, dark theme). INK and PAPER: the words' and the page's colours.
    "orange": ("#d9480f", "#ff8a4c"), "blue": ("#1f6feb", "#58a6ff"), "green": ("#0f7b6c", "#3fb9a3"),
    "red": ("#cf222e", "#ff7b72"), "purple": ("#8250df", "#d2a8ff"), "grey": ("#8c959f", "#8b949e"),
    "black": ("INK", "INK"), "white": ("PAPER", "PAPER"),
    "pale orange": ("#fde3d3", "#4a2c1d"), "pale blue": ("#dbe9fe", "#1c2f4a"),
    "pale green": ("#d8f3ea", "#173b33"), "pale red": ("#ffe0e0", "#4a1f22"),
    "pale purple": ("#ece2ff", "#33284a"), "pale grey": ("#e6e8eb", "#33363a"),
}


COLORS["gray"], COLORS["pale gray"] = COLORS["grey"], COLORS["pale grey"]


SIDES = {"left", "right", "above", "below"}


FLAGS = {"dashed", "dotted", "thick", "bold", "big", "hollow", "smooth", "arrow", "italic", "double",
         "hatched", "closed", "values", "density", "products", "mesh"}


MARKERS = {"squares": ("s", True), "dots": ("o", False), "crosses": ("x", False),   # (matplotlib's
           "×": ("x", False), "x": ("x", False), "dot": ("o", False)}               # marker, hollow)


PHRASES = {"both ends", "around", "error bars", "through", "inside"}


NUMBERED = {"radius", "every", "from", "down", "up", "left", "right",   # a word, then number(s)
            "side", "height"}


TEXT_KINDS = {"text", "caption", "panel", "marks", "grid", "ring", "meter"}   # their "..." is the thing


@dataclass
class Item:
    """One line of the block, read."""
    kind: str
    points: list[tuple[float, float]] = field(default_factory=list)
    errors: list[float] = field(default_factory=list)      # ± on each point's y
    text: str = ""                                         # what text:, caption: ... show
    side: str = ""                                         # where the text goes: left of its point ...
    labels: list[tuple[str, str]] = field(default_factory=list)   # (text, side)
    color: str = ""
    fill: str = ""
    marker: str = ""
    flags: set[str] = field(default_factory=set)
    numbers: list[float] = field(default_factory=list)     # counts, a radius, lengths ...
    words: list[str] = field(default_factory=list)         # "both ends", "down", "x=t" ...
    formula: str = ""                                      # a curve's y = ...
    lower: str = ""                                        # fill: between y = ... and y = (this)
    label_color: str = ""                                  # a polygon's side lengths (sides "3" "4" "5")
    ranges: dict[str, tuple[float, float]] = field(default_factory=dict)   # axes: ..., x from -3 to 3
    along: str = ""            # what a curve goes along: "x" (y = ...), "t" (x = ..., y = ...),
                               # "theta" (r = ... for θ ...), "xy" (x^2 + y^2 = 4: where it is true)
    space: list[tuple[float, float, float]] = field(default_factory=list)   # its points in space
    conditions: list[str] = field(default_factory=list)    # fill: y >= x^2, x + y <= 4
    bars: list[tuple[str, float, float, float]] = field(default_factory=list)   # (name, from, to, height)
    tree: list["Branch"] = field(default_factory=list)     # tree: A 0.3 (B 0.6, B' 0.4), ...


@dataclass
class Branch:
    """One branch of a probability tree: where it goes (A), its chance (0.3) and the
    branches after it."""
    name: str
    chance: str = ""
    after: list["Branch"] = field(default_factory=list)


def split_top(text: str) -> list[str]:
    """Split at commas that aren't inside brackets or "quotes"."""
    parts, depth, quoted, start = [], 0, False, 0
    for at, letter in enumerate(text):
        if letter == '"':
            quoted = not quoted
        elif not quoted and letter in "()":
            depth += 1 if letter == "(" else -1
        elif not quoted and depth == 0 and letter == ",":
            parts.append(text[start:at])
            start = at + 1
    parts.append(text[start:])
    return [part.strip() for part in parts if part.strip()]


def bracketed(text: str) -> tuple[list[str], str]:
    """The (...) groups in the text, and the text without them. Brackets inside
    "quotes" are words, not points: "(bigger)"."""
    groups, rest, depth, start, quoted = [], [], 0, 0, False
    for at, letter in enumerate(text):
        if letter == '"' and depth == 0:
            quoted = not quoted
        elif quoted:
            continue
        elif letter == "(":
            if depth == 0:
                rest.append(text[start:at])
                start = at + 1
            depth += 1
        elif letter == ")" and depth:
            depth -= 1
            if depth == 0:
                groups.append(text[start:at])
                start = at + 1
    rest.append(text[start:])
    return groups, " ".join(rest)


# A point in space, (x, y, z), is drawn the way a textbook draws it: y across, z up,
# and x coming toward us, slanting down to the left at half its length ("cavalier").
SLANT = (-0.5 * math.cos(math.radians(45)), -0.5 * math.sin(math.radians(45)))


def flat(x: float, y: float, z: float) -> tuple[float, float]:
    """Where the point (x, y, z) in space goes on the page."""
    return y + x * SLANT[0], z + x * SLANT[1]


def space_point(group: str) -> tuple[float, float, float] | None:
    """ "x, y, z" -> (x, y, z); None if it isn't three numbers."""
    parts = split_top(group)
    if len(parts) != 3:
        return None
    x, y, z = (value(part) for part in parts)
    return x, y, z


def projections(place: tuple[float, float] | tuple[float, float, float]) -> list[tuple[float, float]]:
    """The dashed lines that show where a point is, as pairs of ends on the page.
    (x, y): down to the x axis and across to the y axis. (x, y, z): down to (x, y, 0)
    in the floor, from there to both axes, and across to the z axis through (0, y, z),
    the way a textbook draws a point in space. Lines of no length are left out."""
    if len(place) == 2:
        x, y = place
        corners = [((x, 0.0), (x, y)), ((x, y), (0.0, y))]
    else:
        x, y, z = place
        foot = (x, y, 0.0)
        lines = [((x, 0.0, 0.0), foot), (foot, (0.0, y, 0.0)), (foot, (x, y, z)),
                 ((x, y, z), (0.0, y, z)), ((0.0, y, z), (0.0, 0.0, z))]
        corners = [flat_pair(a, b) for a, b in lines if not along_an_axis(a, b)]
    ends: list[tuple[float, float]] = []
    for a, b in corners:
        if math.dist(a, b) > 1e-9:
            ends += [a, b]
    return ends


def along_an_axis(a: tuple[float, float, float], b: tuple[float, float, float]) -> bool:
    """True if both ends are on the same axis: the axis is drawn there already."""
    return any(all(abs(end[other]) < 1e-9 for end in (a, b) for other in range(3) if other != axis)
               for axis in range(3))


def flat_pair(a: tuple[float, float, float],
              b: tuple[float, float, float]) -> tuple[tuple[float, float], tuple[float, float]]:
    return flat(*a), flat(*b)


def point(group: str) -> tuple[tuple[float, float], float]:
    """ "x, y" or "x, y ± e" -> ((x, y), e). A point in space, "x, y, z", goes where
    it is drawn on the page (flat)."""
    parts = split_top(group)
    if len(parts) == 3:
        return flat(value(parts[0]), value(parts[1]), value(parts[2])), 0.0
    if len(parts) != 2:
        raise PlotError(f"a point is (x, y), or (x, y, z) in space, not ({group})")
    y, _, error = parts[1].partition("±")
    return (value(parts[0]), value(y)), (value(error) if error.strip() else 0.0)


CURVE = re.compile(r"^(under\s+)?y\s*=\s*(.+?)\s+for\s+x\s+from\s+(.+?)\s+to\s+(.+)$")


ANGLE_WORD = r"(?:θ|theta|t)"


POLAR = re.compile(rf"^r\s*=\s*(.+?)\s+for\s+{ANGLE_WORD}\s+from\s+(.+?)\s+to\s+(.+)$")


X_OF_T = re.compile(r"^x\s*=\s*(.+)$")                   # x = 2 cos t, then


# y = sin t for t from a to b (after x = cos t)
Y_OF_T = re.compile(rf"^y\s*=\s*(.+?)\s+for\s+{ANGLE_WORD}\s+from\s+(.+?)\s+to\s+(.+)$")


# (cos t, sin t) for t from a to b
PAIR_OF_T = re.compile(rf"^\((.+)\)\s+for\s+{ANGLE_WORD}\s+from\s+(.+?)\s+to\s+(.+)$")


CONDITION = re.compile(r"<|>|≤|≥")                         # fill: y >= x^2 (a region)


IMPLICIT = re.compile(r"^([^=<>!]+)=([^=<>]+)$")           # curve: x^2 + y^2 = 4


BETWEEN = re.compile(r"^between\s+y\s*=\s*(.+?)\s+and\s+y\s*=\s*(.+?)\s+for\s+x\s+from\s+(.+?)\s+to\s+(.+)$")


NEW_LINE = re.compile(r"\s*\\\\\s*")                       # "two \\ lines": a new line, like LaTeX's


QUOTED = re.compile(r'"([^"]*)"')


AXIS = re.compile(r'(x|y)\s*(?:"([^"]*)")?')


AXIS_3D = re.compile(r'(x|y|z)\s*(?:"([^"]*)")?')


RANGE = re.compile(r"(x|y)\s+from\s+(.+?)\s+to\s+(.+)")      # axes: ..., x from -3 to 3


PLACE = re.compile(r"(right|left)(?:\s+\d+(?:\.\d+)?\s*%)?")     # place: right 50%


NAME = r"[A-Z][\w']*"                                     # A, B, T1, T₂, A' ...


DEFINITION = re.compile(rf"^\s*({NAME}(?:\s*,\s*{NAME})*)\s*=\s*(.+)$")


NAME_WORD = re.compile(rf"(?<![\w']){NAME}(?![\w'])")


LABEL = re.compile(rf'^({NAME}|\(.*\))\s*(?:"([^"]*)")?\s*(.*)$')


Names = dict[str, tuple[float, float]]
Space = dict[str, tuple[float, float, float]]       # the points named with (x, y, z): where in space


def with_points(text: str, names: Names, space: "Space | None" = None) -> str:
    """The text with each named point written as its (x, y), but not inside "quotes".
    A point named in space is written (x, y, z): a box or prism needs to know where it is."""
    if not names:
        return text
    space = space or {}
    def swap(found: re.Match[str]) -> str:
        if found[0] in space:
            return "({!r}, {!r}, {!r})".format(*space[found[0]])
        if found[0] not in names:
            return found[0]
        x, y = names[found[0]]
        return f"({x!r}, {y!r})"
    return "".join(piece if piece.startswith('"') else NAME_WORD.sub(swap, piece)
                   for piece in re.split(r'("[^"]*")', text))


def unknown(name: str) -> PlotError:
    return PlotError(f"don't know the point {name!r}: name it first, like {name} = (1, 2)")


def side_name(words: str) -> str:
    """ "left above" -> "above left"; "" -> "" (find the best side when drawing)."""
    parts = words.split()
    if len(parts) > 2 or any(part not in SIDES for part in parts):
        raise PlotError(f"don't know the side {words!r}: above, below, left, right, or two, like above left")
    return " ".join([part for part in parts if part in ("above", "below")]
                    + [part for part in parts if part in ("left", "right")])


def degrees(text: str) -> float:
    """An angle in radians, from degrees: "60" and "60°" are both 60 degrees."""
    return value(text) if "°" in text else value(text) * math.pi / 180


def color_name(words: str) -> str:
    if words not in COLORS:
        raise PlotError(f"don't know the colour {words!r}")
    return words


# Each kind of line, and how many points it needs (at least, at most).
KINDS = {
    "axes": (0, 0), "curve": (0, 0), "line": (2, 2), "arrow": (2, 2), "path": (2, 999), "wire": (2, 999),
    "polygon": (3, 999), "fill": (0, 999), "rect": (2, 2), "circle": (1, 3), "point": (1, 1),
    "points": (1, 999), "text": (1, 1), "caption": (0, 0), "angle": (3, 3), "arrows": (1, 2),
    "marks": (2, 2), "grid": (2, 2), "ring": (1, 1), "resistor": (2, 2), "cell": (2, 2),
    "legend": (0, 0), "panels": (0, 0), "panel": (0, 0),
    "label": (1, 999), "length": (2, 2), "right angle": (3, 3), "ticks": (2, 999),
    "arc": (1, 3), "sector": (1, 3), "squares": (2, 2), "place": (0, 0),
    "ellipse": (1, 1), "width": (0, 0), "height": (0, 0), "font": (0, 0), "axes 3d": (0, 0),
    "align": (0, 0), "frame": (0, 0), "projections": (0, 999),
    # charts
    "bars": (0, 0), "histogram": (0, 0), "tree": (0, 0),
    # circuits: on the wire from one point to the other
    "lamp": (2, 2), "diode": (2, 2), "led": (2, 2), "capacitor": (2, 2), "switch": (2, 2),
    "ammeter": (2, 2), "voltmeter": (2, 2), "meter": (2, 2), "inductor": (2, 2), "battery": (2, 2),
    "variable resistor": (2, 2), "fuse": (2, 2), "motor": (2, 2), "ground": (1, 1),
    # in space
    "box": (2, 2), "cube": (1, 1), "prism": (3, 999), "pyramid": (4, 999), "cone": (1, 1),
    "cylinder": (1, 1), "sphere": (1, 1), "surface": (0, 0),
}


ON_A_WIRE = {"resistor", "cell", "lamp", "diode", "led", "capacitor", "switch", "ammeter", "voltmeter",
             "meter", "inductor", "battery", "variable resistor", "fuse", "motor"}


SOLIDS = {"box", "cube", "prism", "pyramid"}             # flat faces: their hidden edges are dashed


ROUND = {"cone", "cylinder", "sphere"}


@dataclass
class Panel:
    """One graph or drawing. A block has one, or several side by side (panel:)."""
    title: str = ""
    items: list[Item] = field(default_factory=list)
