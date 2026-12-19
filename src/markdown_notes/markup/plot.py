"""Graphs and drawings from a ```plot block, drawn with matplotlib.

Each line of the block is one thing to draw: "what: where, how". For example:

    ```plot
    axes: x "t", y "v"
    curve: y = 3 (1 - exp(-x / 2)) for x from 0 to 10, orange, label "speed"
    line: (0, 3) (10, 3), grey, dashed
    text: (5, 1.5) "drag ↑ so a ↓ to 0"
    ```

Points are (x, y), and numbers can be little formulas: (pi/2, 1), (5 pi/2, 0), 40°.
A point can have a name, then be used by it: "A = (0, 0)", then "line: A B".
A name can also be worked out: "M = midpoint A B", "T = 5 from O at 40°" ...
After the points come options, split by commas: a colour (orange, pale blue ...),
dashed, dotted, thick, label "text" (and where: left, right, above, below) ...
The README lists every kind of line.

A line we can't understand is skipped, and said in problems, so the rest still
gets drawn. Like formulas, drawings are kept in the cache folder (formula.CACHE).
"""
import ast
import io
import logging
import math
import re
import warnings
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from PIL import Image, PngImagePlugin

from markdown_notes.markup import formula
from markdown_notes.markup.khmer import FONT_FAMILY as KHMER_FONT
from markdown_notes.markup.khmer import has_khmer

# ---------------------------------------------------------------- formulas for curves

FUNCTIONS = {
    "sin": math.sin, "cos": math.cos, "tan": math.tan, "asin": math.asin, "acos": math.acos,
    "atan": math.atan, "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh,
    "sqrt": math.sqrt, "cbrt": lambda v: math.copysign(abs(v) ** (1 / 3), v),
    "exp": math.exp, "ln": math.log, "log": math.log10, "log10": math.log10,
    "abs": abs, "max": max, "min": min, "floor": math.floor, "sign": lambda v: (v > 0) - (v < 0),
}
NAMES = {"pi": math.pi, "e": math.e, "deg": math.pi / 180}     # 40° is 40 deg: in radians
KEYWORDS = {"if", "else", "and", "or", "not"}
TOKEN = re.compile(r"\s*(\d+\.?\d*(?:e[-+]?\d+)?|\.\d+|[A-Za-z_]\w*|\*\*|[-+*/%^(),<>=!]=?|.)")
# The parts of Python a formula may use: numbers, x, + - * / ^, functions, and "a if b else c".
ALLOWED = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Load, ast.Constant,
           ast.IfExp, ast.Compare, ast.BoolOp, ast.operator, ast.unaryop, ast.cmpop, ast.boolop)


class PlotError(ValueError):
    """A line of the block we can't understand."""


def python_formula(text: str) -> str:
    """Write a formula the way Python wants it: 3 pi -> 3*pi, x^2 -> x**2,
    2 (x - 1) -> 2*(x - 1). Functions keep their brackets: sin(x)."""
    text = text.replace("−", "-").replace("×", "*").replace("·", "*").replace("π", "pi").replace("°", "*deg")
    tokens = [token for token in TOKEN.findall(text) if token.strip()]
    out: list[str] = []
    for token in tokens:
        if out:
            before = out[-1]
            value_before = (before[0].isdigit() or before[0] == "." or before == ")"
                            or (before[0].isalpha() and before not in FUNCTIONS and before not in KEYWORDS))
            value_next = (token[0].isdigit() or token[0] == "." or token == "("
                          or (token[0].isalpha() and token not in KEYWORDS))
            if value_before and value_next:
                out.append("*")                            # side by side means times
        out.append("**" if token == "^" else token)
    return " ".join(out)


@lru_cache(maxsize=1024)
def compiled(text: str):  # type: ignore[no-untyped-def]
    """The formula, checked and ready to work out. Only the safe parts of Python
    (ALLOWED) and our own functions and names can be in it."""
    source = python_formula(text)
    try:
        tree = ast.parse(source, mode="eval")
    except SyntaxError:
        raise PlotError(f"can't read the formula {text!r}") from None
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED):
            raise PlotError(f"can't use {type(node).__name__} in {text!r}")
        if isinstance(node, ast.Name) and node.id not in {*FUNCTIONS, *NAMES, "x"}:
            raise PlotError(f"don't know {node.id!r} in {text!r}")
        if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS):
            raise PlotError(f"can't call that in {text!r}")
    return compile(tree, "<plot>", "eval")


def value(text: str, x: float = 0.0) -> float:
    """Work out a formula, for one x: value("3 pi / 2"), value("x^2", 3)."""
    try:
        result = eval(compiled(text), {"__builtins__": {}}, {**FUNCTIONS, **NAMES, "x": x})
    except (ArithmeticError, ValueError, TypeError) as problem:
        if isinstance(problem, PlotError):
            raise
        return math.nan                                   # sqrt(-1), 1/0: no point here
    return float(result)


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
         "hatched"}
MARKERS = {"squares": ("s", True), "dots": ("o", False), "crosses": ("x", False),   # (matplotlib's
           "×": ("x", False), "x": ("x", False), "dot": ("o", False)}               # marker, hollow)
PHRASES = {"both ends", "around", "error bars", "through", "inside"}
NUMBERED = {"radius", "every", "from", "down", "up", "left", "right"}   # a word, then number(s)
TEXT_KINDS = {"text", "caption", "panel", "marks", "grid", "ring"}     # their "..." is the thing itself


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


def read_line(line: str, names: Names | None = None) -> Item:
    names = names or {}
    kind, colon, rest = line.partition(":")
    kind = " ".join(kind.lower().split())                  # "right  angle" -> "right angle"
    if not colon or kind not in KINDS:
        if colon and kind.replace(" ", "").isalpha():
            raise PlotError(f"don't know how to draw {kind!r}")
        raise PlotError(f'a line is "what: ...", like "line: (0, 0) (1, 1)", not {line.strip()!r}')
    item = Item(kind)
    if kind == "label":
        read_labels(item, rest, names)
        return item
    for part in split_top(with_points(rest, names)):
        read_part(item, part)
    return item


def with_points(text: str, names: Names) -> str:
    """The text with each named point written as its (x, y), but not inside "quotes"."""
    if not names:
        return text
    def swap(found: re.Match[str]) -> str:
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


def read_labels(item: Item, rest: str, names: Names) -> None:
    """label: A, B below, C "C(x, 0)" above right, red  ->  a name (or words) at each point."""
    for part in split_top(rest):
        if part in COLORS:
            item.color = part
            continue
        found = LABEL.match(part)
        if found is None:
            raise PlotError(f'a label is a point, then maybe "words" and a side, not {part!r}')
        where, words, side = found[1], found[2], found[3]
        if where.startswith("("):
            item.points.append(point(where[1:-1])[0])
            text = words or ""
        elif where in names:
            item.points.append(names[where])
            text = where if words is None else words
        else:
            raise unknown(where)
        item.errors.append(0.0)
        item.labels.append((text, side_name(side)))


def read_part(item: Item, part: str) -> None:
    """One comma-separated part: points, a formula, "text", or words like orange."""
    if item.kind == "axes" and (numbered := re.fullmatch(r"numbers(?:\s+(.+))?", part)):
        item.words.append("numbers")                       # axes: ..., numbers (or numbers 2: every 2)
        if numbered[1]:
            item.numbers.append(value(numbered[1]))
        return
    if item.kind == "place":                               # place: right (or right 50%)
        if not (placed := PLACE.fullmatch(part)):
            raise PlotError(f"a drawing can be placed right or left of the words, not {part!r}")
        item.words.append(placed[1])
        return
    if item.kind == "axes 3d":                             # axes 3d: x "x", y "y", z "z", 4
        if axis := AXIS_3D.fullmatch(part):
            item.words.append(f"{axis[1]}={axis[2] if axis[2] is not None else axis[1]}")
        else:
            item.numbers.append(value(part))               # how long they are
        return
    if item.kind == "align":                               # align: left (on its own line)
        if part not in ("left", "center", "centre", "right"):
            raise PlotError(f"a drawing is aligned left, center or right, not {part!r}")
        item.words.append(part.replace("centre", "center"))
        return
    if item.kind == "font":                                # font: 11 (points)
        item.numbers.append(value(part.removesuffix("pt")))
        return
    if item.kind == "axes" and (stretch := RANGE.fullmatch(part)):   # axes: ..., x from -3 to 3
        low, high = sorted((value(stretch[2]), value(stretch[3])))
        if low == high:
            raise PlotError(f"{stretch[1]} goes from one number to a bigger one, not {part!r}")
        item.ranges[stretch[1]] = (low, high)
        return
    if item.kind == "axes" and part == "equal":           # axes: ..., equal: x and y to the same scale
        item.words.append("equal")
        return
    if item.kind in ("width", "height"):                   # width: 12 (cm)
        item.numbers.append(value(part.removesuffix("cm")))
        return
    if item.kind == "axes":                                # axes: x "t", y "v"
        if not (axis := AXIS.fullmatch(part)):
            raise PlotError(f'axes are named like this: axes: x "t", y "v" (not {part!r})')
        item.words.append(f"{axis[1]}={axis[2] or ''}")
        return
    if item.kind == "legend":                              # legend: top right
        item.words.append(part)
        return
    if found_between := BETWEEN.match(part):               # between y = ... and y = ... for x from a to b
        item.formula, item.lower = found_between[1], found_between[2]
        item.numbers += [value(found_between[3]), value(found_between[4])]
        return
    if found_curve := CURVE.match(part):                   # y = ... for x from a to b
        item.formula = found_curve[2]
        item.numbers += [value(found_curve[3]), value(found_curve[4])]
        if found_curve[1]:
            item.words.append("under")
        return
    groups, words = bracketed(part)
    for group in groups:
        found, error = point(group)
        item.points.append(found)
        item.errors.append(error)
    texts = [with_new_lines(text) for text in QUOTED.findall(words)]
    rest = [word for word in QUOTED.sub(" ", words).split() if not (groups and word in ("to", "from"))]
    if texts and "sides" in rest:                          # polygon: ..., sides "3" "4" "5", red
        item.words.append("sides")
        item.labels += [(text, "") for text in texts]
        colour = " ".join(word for word in rest if word != "sides")
        item.label_color = color_name(colour) if colour else ""
        return
    if texts:
        side = side_name(" ".join(word for word in rest if word in SIDES))
        rest = [word for word in rest if word not in SIDES and word != "label"]
        if item.kind in TEXT_KINDS and not words.lstrip().startswith("label"):
            item.text, item.side = texts[0], side
        else:
            item.labels += [(text, side) for text in texts]
    read_words(item, rest)


def with_new_lines(text: str) -> str:
    """Words on two lines: "Area \\\\ of the circle" is "Area", then "of the circle" under
    it, like LaTeX. Not inside a $formula$, where \\\\ is LaTeX's own."""
    pieces = re.split(r"(\$[^$]*\$)", text)
    return "".join(piece if piece.startswith("$") else NEW_LINE.sub("\n", piece) for piece in pieces)


def read_words(item: Item, words: list[str]) -> None:
    phrase = " ".join(words)
    if not phrase:
        return
    if words[0] == "radius" and "by" in words:            # ellipse: O radius 2 by 3 (across, up)
        at = words.index("by")
        item.words.append("radius")
        item.numbers += [value(" ".join(words[1:at])), value(" ".join(words[at + 1:]))]
        return
    if words[0] in NUMBERED:                               # "radius 5 from 0° to 60°": two settings
        for at in range(2, len(words) - 1):
            if words[at] in NUMBERED:
                read_words(item, words[:at])
                read_words(item, words[at:])
                return
    if phrase.startswith("fill "):
        item.fill = color_name(phrase[5:])
    elif phrase in COLORS:
        item.color = phrase
    elif phrase in PHRASES:
        item.words.append(phrase)
    elif phrase in MARKERS:
        item.marker = phrase
    elif phrase.startswith("marker "):
        item.marker = phrase[7:]
        if item.marker not in MARKERS:
            raise PlotError(f"don't know the marker {item.marker!r}")
    elif phrase in SIDES:
        item.side = phrase
    elif words[0] == "from" and item.kind in ("arc", "sector"):    # from 0° to 60°: angles
        item.words.append("from")
        item.numbers += [degrees(number) for number in " ".join(words[1:]).split(" to ")]
    elif words[0] in NUMBERED and len(words) > 1:          # radius 2, down 0.7, from 0.6 to 2
        item.words.append(words[0])
        item.numbers += [value(number) for number in " ".join(words[1:]).split(" to ")]
    elif all(word in FLAGS for word in words):
        item.flags.update(words)
    else:
        try:                                               # a number, like a count: 20
            item.numbers.append(value(phrase))
        except PlotError:
            name = next((word for word in words if NAME_WORD.fullmatch(word)), None)
            if name is not None:
                raise unknown(name) from None
            raise PlotError(f"don't understand {phrase!r}") from None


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
    "align": (0, 0),
}


@dataclass
class Panel:
    """One graph or drawing. A block has one, or several side by side (panel:)."""
    title: str = ""
    items: list[Item] = field(default_factory=list)


def read(source: str) -> tuple[list[Panel], list[str]]:
    """The block's panels, and its problems: the lines that can't be drawn, and why."""
    panels, problems = [Panel()], []
    names: Names = {}
    for number, line in enumerate(source.split("\n"), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        try:
            if (found := DEFINITION.match(line)) and ":" not in found[1]:
                define(found[1], found[2], names)          # A = (0, 0)
                continue
            item = read_line(line, names)
            check(item)
        except PlotError as problem:
            problems.append(f"line {number}: {problem}")
            continue
        if item.kind == "panel":                           # a new panel starts here
            if panels[-1].items or panels[-1].title:
                panels.append(Panel())
            panels[-1].title = item.text
        elif item.kind != "panels":
            panels[-1].items.append(item)
    return [panel for panel in panels if panel.items], problems


def check(item: Item) -> None:
    least, most = KINDS[item.kind]
    if not least <= len(item.points) <= most:
        wanted = least if least == most else f"{least} or more"
        raise PlotError(f"{item.kind} needs {wanted} points, not {len(item.points)}")
    if item.kind == "curve" and not item.formula:
        raise PlotError('a curve is "y = ... for x from a to b"')
    if item.kind == "fill" and not item.formula and len(item.points) < 3:
        raise PlotError("fill needs 3 or more points, under y = ... for x from a to b, "
                        "or between y = ... and y = ... for x from a to b")
    if item.kind == "ellipse" and len(item.numbers) != 2:
        raise PlotError("an ellipse is its centre and two radii, across and up: "
                        "ellipse: (0, 0) radius 2 by 3")
    if item.kind == "font" and (len(item.numbers) != 1 or not 4 <= item.numbers[0] <= 30):
        raise PlotError("font is the size of the drawing's words in points, like font: 11")
    if item.kind in ("width", "height") and len(item.numbers) != 1:
        raise PlotError(f"{item.kind} is a size in cm, like {item.kind}: 8")
    if item.kind in ("arc", "sector") and len(item.points) == 2:
        raise PlotError(f"{item.kind} needs its centre and two points (O from A to B), or a centre, "
                        "radius and angles (O radius 5, from 0° to 60°)")
    if item.kind in ("arc", "sector") and len(item.points) == 1 and len(item.numbers) < 3:
        raise PlotError(f"{item.kind}: give its radius and angles, like: O radius 5, from 0° to 60°")
    if item.kind == "ticks" and len(item.points) % 2:
        raise PlotError("ticks go on sides: two points for each, like: ticks: A B, A C")
    if item.kind == "circle":
        circle_of(item)                                    # three points in a line have no circle
    for curve in (item.formula, item.lower):
        if curve:
            compiled(curve)                                # a bad formula is found now


# ---------------------------------------------------------------- named points

Point = tuple[float, float]


def define(left: str, right: str, names: Names) -> None:
    """A = (1, 2), M = midpoint A B, S, T = tangents from P to circle O radius 5 ..."""
    targets = [name.strip() for name in left.split(",")]
    found = construct(with_points(right, names), right.strip())
    if len(found) < len(targets):                          # fewer names: the first point(s)
        raise PlotError(f"{right.strip()!r} gives {len(found)} point(s), not {len(targets)}")
    names.update(zip(targets, found[:len(targets)], strict=True))


def construct(text: str, original: str) -> list[Point]:
    """The point(s) a definition's right side gives. text has its names as (x, y)."""
    if (meeting := re.match(r"\s*meet\b", text)) is not None:
        return meet_of(text[meeting.end():], original)
    groups, rest = bracketed(text)
    ps = [point(group)[0] for group in groups]
    words = " ".join(rest.replace(",", " ").replace(" circle ", " ").split())
    count = len(ps)
    if not words and count == 1:                           # (1, 2)
        return ps
    if words in ("midpoint", "midpoint of", "middle of") and count == 2:
        return [middle(*ps)]
    if words in ("foot of on", "foot on") and count == 3:  # foot of C on A B: the perpendicular from C
        return [foot(*ps)]
    if words == "+" and count == 2:                        # A + (2, 3)
        return [(ps[0][0] + ps[1][0], ps[0][1] + ps[1][1])]
    if (centre := re.fullmatch(r"(circumcentre|circumcenter|centre|center|incentre|incenter|centroid) of",
                               words)) and count == 3:
        kind = centre[1]
        if kind.startswith("in"):
            return [incircle(*ps)[0]]
        if kind == "centroid":
            return [(sum(p[0] for p in ps) / 3, sum(p[1] for p in ps) / 3)]
        return [circumcircle(*ps)[0]]
    if (along := re.fullmatch(r"on at (.+)", words)) and count == 2:          # on A B at 1/3
        t = value(along[1])
        return [(ps[0][0] + (ps[1][0] - ps[0][0]) * t, ps[0][1] + (ps[1][1] - ps[0][1]) * t)]
    if (polar := re.fullmatch(r"(.+) from at (.+)", words)) and count == 1:   # 5 from O at 40°
        distance, turn = value(polar[1]), degrees(polar[2])
        return [(ps[0][0] + distance * math.cos(turn), ps[0][1] + distance * math.sin(turn))]
    if (towards := re.fullmatch(r"(.+) from towards", words)) and count == 2:  # 6 from A towards B
        (x0, y0), (x1, y1) = ps
        length = math.dist(ps[0], ps[1]) or 1
        distance = value(towards[1])
        return [(x0 + (x1 - x0) * distance / length, y0 + (y1 - y0) * distance / length)]
    if (tangents := re.fullmatch(r"(tangents?) from to (?:radius (.+)|through)", words)) \
            and count == (2 if tangents[2] else 3):        # through: the circle's size from a point on it
        size = value(tangents[2]) if tangents[2] else math.dist(ps[1], ps[2])
        both = tangent_points(ps[1], size, ps[0])
        return both if tangents[1] == "tangents" else both[:1]   # one tangent: the anticlockwise one
    raise PlotError(f"can't work out a point from {original!r}: try (x, y), midpoint A B, foot of C on A B, "
                    "meet A B, C D, on A B at 1/3, 5 from O at 40°, centre of A B C ...")


PLACED = re.compile(r"^\s*place\s*:\s*(right|left)(?:\s+(\d+(?:\.\d+)?)\s*%)?\s*$",
                    re.MULTILINE | re.IGNORECASE)
SHARE = 0.4                                                # a drawing beside the words: 40% wide
WIDEST_SHARE = 0.7


def placement(source: str) -> str:
    """ "right" or "left" if the block says place: right (beside the words), else ""."""
    found = PLACED.search(source)
    return found[1].lower() if found else ""


ALIGNED = re.compile(r"^\s*align\s*:\s*(left|center|centre|right)\s*$", re.MULTILINE | re.IGNORECASE)


def alignment(source: str) -> str:
    """ "left", "right" or "center" (if it doesn't say): where a drawing on its own
    line goes. Left starts it where the words start (in a list item, under its words)."""
    found = ALIGNED.search(source)
    return found[1].lower().replace("centre", "center") if found else "center"


def share(source: str) -> float:
    """How much of the width a drawing beside the words takes: place: right 50% -> 0.5.
    40% if it doesn't say; never more than 70%, so there is room for words."""
    found = PLACED.search(source)
    if not found or not found[2]:
        return SHARE
    return min(max(float(found[2]) / 100, 0.1), WIDEST_SHARE)


BESIDE = 7.0                                               # cm: a drawing beside the words
ROOMIER = 1.35                                             # ... drawn this much wider, then shrunk


def beside_source(source: str, cm: float = BESIDE) -> str:
    """A drawing with place: right goes beside the words, about 7 cm wide. Drawn at its
    own size (5 inches) and then shrunk, its words would come out half size; drawn 7 cm
    wide, they would crowd it. So it is drawn 9.5 cm wide (width: 9.5): its words come
    out three quarters size. Not if it says its own width, or is already narrower
    (unless it says how wide it is shown, place: right 50%: then it is that wide)."""
    if re.search(r"^\s*width\s*:", source, re.MULTILINE | re.IGNORECASE):
        return source
    wide = round(cm * ROOMIER, 1)
    chosen = (found := PLACED.search(source)) is not None and bool(found[2])
    drawn = None if chosen else draw(source, dpi=50)
    if not chosen and (drawn is None or drawn.width / 50 * 2.54 <= wide):
        return source
    return f"{source}\nwidth: {wide:g}"


def meet_of(text: str, original: str) -> list[Point]:
    """Where two lines, a line and a circle, or two circles meet: meet A B, C D /
    meet B at 60°, A C / meet P B, circle O radius 5 / meet circle A radius 3, circle B through C.
    A line and a circle: the point nearest the line's first point first.
    Two circles: the one on the left of the way from the first centre to the second first."""
    parts = split_top(text)
    if len(parts) != 2:
        raise PlotError(f"meet needs two things, split by a comma: {original!r}")
    first, second = (shape_of(part, original) for part in parts)
    if first[0] == "circle" and second[0] == "line":
        first, second = second, first
    if first[0] == "line" and second[0] == "line":
        return [meet(first[1], first[2], second[1], second[2])]
    if first[0] == "line":
        found = line_and_circle(first[1], first[2], second[1], second[2])
        if not found:
            raise PlotError(f"the line misses the circle: {original!r}")
        return sorted(found, key=lambda p: math.dist(p, first[1]))
    found = two_circles(first[1], first[2], second[1], second[2])
    if not found:
        raise PlotError(f"the circles don't meet: {original!r}")
    return found


def shape_of(part: str, original: str) -> tuple:  # type: ignore[type-arg]
    """("line", a point, another point on it) or ("circle", centre, radius)."""
    groups, rest = bracketed(part)
    ps = [point(group)[0] for group in groups]
    words = " ".join(rest.split())
    if not words and len(ps) == 2:                         # A B
        return ("line", ps[0], ps[1])
    if (at := re.fullmatch(r"at (.+)", words)) and len(ps) == 1:    # B at 60°: a line through B
        turn = degrees(at[1])
        return ("line", ps[0], (ps[0][0] + math.cos(turn), ps[0][1] + math.sin(turn)))
    if (size := re.fullmatch(r"circle radius (.+)", words)) and len(ps) == 1:
        return ("circle", ps[0], value(size[1]))
    if words == "circle through" and len(ps) == 2:
        return ("circle", ps[0], math.dist(ps[0], ps[1]))
    raise PlotError(f"in {original!r}, {part.strip()!r} is not a line (A B, or B at 60°) "
                    "or a circle (circle O radius 5, circle O through A)")


def line_and_circle(a: Point, b: Point, centre: Point, size: float) -> list[Point]:
    dx, dy = b[0] - a[0], b[1] - a[1]
    fx, fy = a[0] - centre[0], a[1] - centre[1]
    qa, qb, qc = dx * dx + dy * dy, 2 * (fx * dx + fy * dy), fx * fx + fy * fy - size * size
    if qa == 0:
        raise PlotError("a line needs two different points")
    inside = qb * qb - 4 * qa * qc
    if inside < -1e-12:
        return []
    root = math.sqrt(max(inside, 0))
    return [(a[0] + dx * t, a[1] + dy * t) for t in {(-qb - root) / (2 * qa), (-qb + root) / (2 * qa)}]


def two_circles(c1: Point, r1: float, c2: Point, r2: float) -> list[Point]:
    distance = math.dist(c1, c2)
    if distance == 0 or distance > r1 + r2 + 1e-12 or distance < abs(r1 - r2) - 1e-12:
        return []
    along = (r1 * r1 - r2 * r2 + distance * distance) / (2 * distance)
    across = math.sqrt(max(r1 * r1 - along * along, 0))
    ux, uy = (c2[0] - c1[0]) / distance, (c2[1] - c1[1]) / distance
    base = (c1[0] + ux * along, c1[1] + uy * along)
    left = (base[0] - uy * across, base[1] + ux * across)
    right = (base[0] + uy * across, base[1] - ux * across)
    return [left] if across < 1e-12 else [left, right]


def middle(a: Point, b: Point) -> Point:
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def foot(p: Point, a: Point, b: Point) -> Point:
    """Where the perpendicular from p meets the line ab."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = dx * dx + dy * dy
    if length == 0:
        raise PlotError("a line needs two different points")
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length
    return (a[0] + dx * t, a[1] + dy * t)


def meet(a: Point, b: Point, c: Point, d: Point) -> Point:
    """Where line ab crosses line cd (the lines go on past the points)."""
    across = (a[0] - b[0]) * (c[1] - d[1]) - (a[1] - b[1]) * (c[0] - d[0])
    if abs(across) < 1e-12:
        raise PlotError("those lines are parallel: they don't meet")
    first, second = a[0] * b[1] - a[1] * b[0], c[0] * d[1] - c[1] * d[0]
    return ((first * (c[0] - d[0]) - (a[0] - b[0]) * second) / across,
            (first * (c[1] - d[1]) - (a[1] - b[1]) * second) / across)


def circumcircle(a: Point, b: Point, c: Point) -> tuple[Point, float]:
    """The circle through three points: its centre and radius."""
    twice = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    if abs(twice) < 1e-12:
        raise PlotError("three points in a line have no circle through them")
    sa, sb, sc = (p[0] ** 2 + p[1] ** 2 for p in (a, b, c))
    centre = ((sa * (b[1] - c[1]) + sb * (c[1] - a[1]) + sc * (a[1] - b[1])) / twice,
              (sa * (c[0] - b[0]) + sb * (a[0] - c[0]) + sc * (b[0] - a[0])) / twice)
    return centre, math.dist(centre, a)


def incircle(a: Point, b: Point, c: Point) -> tuple[Point, float]:
    """The circle inside a triangle, touching its three sides."""
    la, lb, lc = math.dist(b, c), math.dist(c, a), math.dist(a, b)
    perimeter = la + lb + lc
    area = abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2
    if area < 1e-12:
        raise PlotError("three points in a line make no triangle")
    centre = ((la * a[0] + lb * b[0] + lc * c[0]) / perimeter,     # each corner weighed by the side it faces
              (la * a[1] + lb * b[1] + lc * c[1]) / perimeter)
    return centre, 2 * area / perimeter


def tangent_points(centre: Point, size: float, p: Point) -> list[Point]:
    """Where the two tangents from p touch the circle: the one anticlockwise first."""
    distance = math.dist(centre, p)
    if distance <= size:
        raise PlotError("the point is inside the circle: no tangents")
    base = math.atan2(p[1] - centre[1], p[0] - centre[0])
    turn = math.acos(size / distance)
    return [(centre[0] + size * math.cos(base + way * turn), centre[1] + size * math.sin(base + way * turn))
            for way in (1, -1)]


def circle_of(item: Item) -> tuple[Point, float]:
    """circle: O radius 2 / O through A / through A B C / inside A B C."""
    ps = item.points
    if len(ps) == 3:
        return incircle(*ps) if "inside" in item.words else circumcircle(*ps)
    if len(ps) == 2:
        return ps[0], math.dist(ps[0], ps[1])
    return ps[0], radius(item)


def arc_of(item: Item) -> tuple[Point, float, float, float]:
    """An arc's centre, radius, and its two angles in degrees, anticlockwise from the
    first to the second: arc: O from A to B, or arc: O radius 5, from 0° to 60°."""
    centre = item.points[0]
    if len(item.points) == 3:
        a, b = item.points[1:]
        size = math.dist(centre, a)
        first = math.degrees(math.atan2(a[1] - centre[1], a[0] - centre[0]))
        second = math.degrees(math.atan2(b[1] - centre[1], b[0] - centre[0]))
    else:
        size, first, second = item.numbers[0], math.degrees(item.numbers[1]), math.degrees(item.numbers[2])
    while second <= first:
        second += 360
    return centre, size, first, second


def arc_points(item: Item, steps: int = 48) -> list[Point]:
    centre, size, first, second = arc_of(item)
    turns = [math.radians(first + (second - first) * n / steps) for n in range(steps + 1)]
    return [(centre[0] + size * math.cos(t), centre[1] + size * math.sin(t)) for t in turns]


# ---------------------------------------------------------------- drawing

@dataclass
class Drawing:
    data: bytes                                            # PNG or SVG
    width: int                                             # pixels (PNG)
    height: int
    problems: list[str]


FONT_FOLDER = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FONT_FILES = ["SourceSans3-Regular.ttf", "SourceSans3-It.ttf", "SourceSans3-Bold.ttf",
              "KantumruyPro-Regular.ttf", "KantumruyPro-Bold.ttf"]       # (for Khmer words)
TEXT_SIZE = 9.0                                            # points
WIDTH = 5.0                                                # inches: a graph's width
DRAWING_VERSION = 7       # change it when drawings change: old ones in the cache are then not used
TALLEST = 2.6                                              # inches: a drawing narrows to stay below it


@lru_cache(maxsize=1)
def text_font() -> str:
    """Our text font (Source Sans 3) for the words in drawings, if it is there."""
    from matplotlib import font_manager
    try:
        for file in FONT_FILES:
            font_manager.fontManager.addfont(str(FONT_FOLDER / file))
    except (OSError, RuntimeError):
        return "DejaVu Sans"
    return "Source Sans 3"


@lru_cache(maxsize=256)
def draw(source: str, dpi: int = 100, dark: bool = False, paper: str = "#ffffff",
         kind: str = "png") -> Drawing | None:
    """The block drawn as a picture ("png"), or as SVG for a web page ("svg").
    None if nothing in it could be drawn. PNGs are kept in the cache folder."""
    try:
        import matplotlib
    except ImportError:
        return None
    versions = f"{DRAWING_VERSION}|{matplotlib.__version__}"
    file = formula.cache_file(f"plot|{versions}|{source}|{dpi}|{dark}|{paper}|{kind}")
    if file is not None and kind == "png" and file.exists():
        try:
            with Image.open(file) as saved:
                problems = [p for p in saved.info.get("problems", "").split("\n") if p]
                found = Drawing(file.read_bytes(), saved.width, saved.height, problems)
            file.touch()
            return found
        except OSError:                                    # a broken file: draw it again
            pass
    panels, problems = read(source)
    if not panels:
        return None
    try:
        data = render(panels, dpi, Colours(dark, paper), kind)
    except (ValueError, RuntimeError, OverflowError):      # matplotlib refused
        return None
    if kind == "svg":
        return Drawing(data, 0, 0, problems)
    with Image.open(io.BytesIO(data)) as image:
        found = Drawing(data, image.width, image.height, problems)
        if file is not None:
            info = PngImagePlugin.PngInfo()
            info.add_text("problems", "\n".join(problems))
            try:
                file.parent.mkdir(parents=True, exist_ok=True)
                image.save(file, pnginfo=info)
            except OSError:                                # no room, no permission: don't keep it
                pass
    return found


def svg_data(source: str) -> str | None:
    """The drawing for a web page: SVG, so it stays sharp when zoomed."""
    drawn = draw(source, kind="svg")
    return None if drawn is None else drawn.data.decode("utf-8")


class Colours:
    """Colour names to colours, for the light or the dark theme."""

    def __init__(self, dark: bool, paper: str):
        self.dark, self.paper = dark, paper
        self.ink = "#dce4ee" if dark else "#1f2328"

    def of(self, name: str, default: str = "black") -> str:
        chosen = COLORS[name or default][1 if self.dark else 0]
        return {"INK": self.ink, "PAPER": self.paper}.get(chosen, chosen)


DOLLAR = re.compile(r"(?<!\\)\$")
SHARP = 300                     # dpi of a formula put into a drawing (an SVG drawing can grow)


def as_latex(text: str) -> str:
    """Words with $formulas$ in them as one formula: "ចម្ងាយ $d$" -> "\\text{ចម្ងាយ }d"."""
    pieces = DOLLAR.split(text)
    out = []
    for number, piece in enumerate(pieces):
        if number % 2:
            out.append("{" + piece + "}")
        elif piece:
            out.append(r"\text{" + piece.replace("{", r"\{").replace("}", r"\}") + "}")
    return "".join(out)


def khmer_with_maths(figure) -> None:  # type: ignore[no-untyped-def]
    """matplotlib draws words with a $formula$ in them all as a formula, and its formulas
    have no Khmer letters. So each such label is drawn as one of our formulas (which
    write Khmer words themselves, see formula.khmer_ink) and put where the label was."""
    from matplotlib.colors import to_hex
    from matplotlib.offsetbox import AnnotationBbox, OffsetImage
    from matplotlib.text import Text
    labels = [text for text in figure.findobj(Text) if text.get_visible() and text.get_rotation() == 0
              and DOLLAR.search(text.get_text()) and has_khmer(text.get_text())]
    if not labels:
        return
    texts = [(label, label.get_text()) for label in labels]
    for label, _ in texts:
        label.set_text("")                                # (mathtext would draw Khmer as boxes)
    figure.canvas.draw()                                  # so each label knows its place
    for label, text in texts:
        colour = to_hex(label.get_color())
        drawn = formula.draw(as_latex(text), label.get_fontsize(), colour, dpi=SHARP)
        if drawn is None:
            label.set_text(text)
            continue
        across = {"left": 0.0, "center": 0.5, "right": 1.0}[label.get_horizontalalignment()]
        up = {"bottom": 0.0, "baseline": drawn.depth / drawn.height, "center": 0.5,
              "center_baseline": 0.5, "top": 1.0}[label.get_verticalalignment()]
        # Its anchor point, in the drawing's own numbers: they stay right when the picture
        # is cut to size as it is saved (a place in the figure would move).
        axes = label.axes or figure.axes[0]
        where = axes.transData.inverted().transform(label._get_xy_display())
        picture = OffsetImage(numpy_picture(drawn.png), zoom=72 / SHARP)
        axes.add_artist(AnnotationBbox(picture, tuple(where), xycoords="data", frameon=False, pad=0,
                                       box_alignment=(across, up), annotation_clip=False,
                                       zorder=label.get_zorder()))


def numpy_picture(png: bytes):  # type: ignore[no-untyped-def]
    import numpy
    with Image.open(io.BytesIO(png)) as picture:
        return numpy.asarray(picture.convert("RGBA"))


def render(panels: list[Panel], dpi: int, colours: Colours, kind: str) -> bytes:

    # Letters the first font hasn't got come from the next: Khmer from Kantumruy Pro
    # (matplotlib shapes it, with its libraqm), ∝, ≈ ... from DejaVu.
    chosen = [item.numbers[0] for panel in panels for item in panel.items if item.kind == "font"]
    settings = {"font.family": [text_font(), KHMER_FONT, "DejaVu Sans"],
                "font.size": chosen[0] if chosen else TEXT_SIZE,      # font: 11
                "mathtext.fontset": "cm", "text.color": colours.ink,
                "svg.fonttype": "path", "svg.hashsalt": "plot"}
    # A label with Khmer and a $formula$ is measured before khmer_with_maths draws it
    # again: matplotlib would log that its formula fonts have no Khmer letters.
    quiet = logging.getLogger("matplotlib.mathtext")
    level = quiet.level
    quiet.setLevel(logging.ERROR)
    try:
        return figure_bytes(panels, dpi, colours, kind, settings)
    finally:
        quiet.setLevel(level)


def figure_bytes(panels: list[Panel], dpi: int, colours: Colours, kind: str, settings: dict) -> bytes:
    from matplotlib import rc_context
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    with rc_context(settings), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        width = WIDTH if len(panels) == 1 else min(6.5, 2.4 * len(panels))
        if len(panels) == 1 and keeps_shape(panels[0]):    # a tall drawing gets narrower instead
            left, right, bottom, top = bounds(panels[0].items)
            width = min(WIDTH, max(0.8, TALLEST * (right - left) / max(top - bottom, 1e-9)))
        chosen = {item.kind: item.numbers[0] / 2.54 for panel in panels for item in panel.items
                  if item.kind in ("width", "height")}     # width: 12, height: 6 (cm)
        width = chosen.get("width", width)
        each = width / len(panels)
        height = chosen.get("height", max(panel_height(panel, each, len(panels)) for panel in panels))
        figure = Figure(figsize=(width, height))
        FigureCanvasAgg(figure)
        for axes, panel in zip(figure.subplots(1, len(panels), squeeze=False)[0], panels, strict=True):
            Painter(axes, panel, colours).paint()
        khmer_with_maths(figure)
        output = io.BytesIO()
        figure.savefig(output, format=kind, dpi=dpi, bbox_inches="tight", pad_inches=0.05, transparent=True)
    return output.getvalue()


def is_graph(panel: Panel) -> bool:
    return any(item.kind == "axes" for item in panel.items)


def keeps_shape(panel: Panel) -> bool:
    """A drawing, a graph on squared paper (its squares stay square), or a graph with
    axes: ..., equal (an ellipse keeps its shape)."""
    equal = any(item.kind == "squares" or (item.kind == "axes" and "equal" in item.words)
                for item in panel.items)
    return not is_graph(panel) or equal


def nice_step(span: float) -> float:
    """A step of 1, 2 or 5 (times 10, 100 ... or 0.1 ...) giving about 8 numbers on an axis."""
    rough = max(span, 1e-9) / 8
    size = 10 ** math.floor(math.log10(rough))
    return next(size * step for step in (1, 2, 5, 10) if size * step >= rough)


def number_text(x: float) -> str:
    return f"{round(x, 9):g}".replace("-", "−")


def panel_height(panel: Panel, width: float, panels: int) -> float:
    """A graph is half as tall as it is wide; a drawing keeps its own shape."""
    if not keeps_shape(panel):
        return width * (0.5 if panels == 1 else 0.8)
    left, right, bottom, top = bounds(panel.items)
    tallest = TALLEST if panels == 1 else width * 0.9          # a tall drawing on its own keeps its shape
    return min(max(width * (top - bottom) / max(right - left, 1e-9), width * 0.2), tallest)


def axes_3d_ends(item: Item, items: list[Item]) -> list[Point]:
    """Where the x, y and z axes of axes 3d: end on the page: as long as it says,
    or a little past everything else in the drawing."""
    if item.numbers:
        length = item.numbers[0]
    else:
        left, right, bottom, top = bounds([other for other in items if other.kind != "axes 3d"])
        length = max(1.0, 1.25 * max(abs(left), abs(right), abs(bottom), abs(top)))
    return [flat(length * 1.6, 0, 0), flat(0, length, 0), flat(0, 0, length)]   # (x looks short)


def bounds(items: list[Item]) -> tuple[float, float, float, float]:
    """The smallest box around everything (left, right, bottom, top)."""
    xs: list[float] = []
    ys: list[float] = []
    for item in items:
        if item.kind == "axes 3d":                          # O and the axes' ends
            ends = axes_3d_ends(item, items)
            xs += [0.0] + [x for x, _ in ends]
            ys += [0.0] + [y for _, y in ends]
    if any(item.kind == "axes" for item in items):
        xs, ys = [0.0], [0.0]                              # a graph's axes start at 0
    for item in items:
        for (x, y), error in zip(item.points, item.errors, strict=True):
            xs.append(x)
            ys += [y - error, y + error]
        reach = 0.0
        if item.kind == "circle":
            (x, y), size = circle_of(item)
            xs += [x - size, x + size]
            ys += [y - size, y + size]
        elif item.kind in ("arc", "sector"):
            for x, y in arc_points(item):
                xs.append(x)
                ys.append(y)
        elif item.kind == "ellipse":
            (x, y), (across, up) = item.points[0], item.numbers
            xs += [x - across, x + across]
            ys += [y - up, y + up]
        elif item.kind == "ring":
            reach = radius(item)
        elif item.kind == "arrows" and "around" in item.words:
            reach = item.numbers[2] if len(item.numbers) > 2 else 1.0
        elif item.kind == "arrows":
            dx, dy = direction(item)
            for x, y in item.points:
                xs.append(x + dx * arrows_length(item))
                ys.append(y + dy * arrows_length(item))
        if reach:
            (x, y) = item.points[0]
            xs += [x - reach, x + reach]
            ys += [y - reach, y + reach]
        for curve in (item.formula, item.lower):
            for x, y in curve_points(item, curve=curve) if curve else []:
                if math.isfinite(y):
                    xs.append(x)
                    ys.append(y)
    if not xs or not ys:
        return 0, 1, 0, 1
    ranges = {axis: span for item in items if item.kind == "axes" for axis, span in item.ranges.items()}
    left, right = ranges.get("x", (min(xs), max(xs)))       # axes: ..., x from -3 to 3: just that
    bottom, top = ranges.get("y", (min(ys), max(ys)))
    return left, right, bottom, top


def curve_points(item: Item, steps: int = 400, curve: str = "") -> list[tuple[float, float]]:
    """Points along the item's y = ... (or along curve, its other one)."""
    start, end = item.numbers[0], item.numbers[1]
    xs = [start + (end - start) * n / steps for n in range(steps + 1)]
    return [(x, value(curve or item.formula, x)) for x in xs]


def radius(item: Item) -> float:
    return item.numbers[0] if item.numbers else 1.0


DIRECTIONS = {"down": (0, -1), "up": (0, 1), "left": (-1, 0), "right": (1, 0)}


def direction(item: Item) -> tuple[int, int]:
    return DIRECTIONS[next((word for word in item.words if word in DIRECTIONS), "down")]


def arrows_length(item: Item) -> float:
    """arrows: (a) to (b), 3, down 1.2  -> numbers [3, 1.2]."""
    return item.numbers[1] if len(item.numbers) > 1 else 1.0


def spread(points: list[tuple[float, float]], count: int) -> list[tuple[float, float]]:
    """count points evenly from the first point to the second."""
    if len(points) == 1 or count <= 1:
        return points[:1]
    (x0, y0), (x1, y1) = points
    return [(x0 + (x1 - x0) * n / (count - 1), y0 + (y1 - y0) * n / (count - 1)) for n in range(count)]


def smooth(points: list[tuple[float, float]], steps: int = 16) -> list[tuple[float, float]]:
    """A smooth curve through the points (a Catmull-Rom spline)."""
    if len(points) < 3:
        return points
    padded = [points[0], *points, points[-1]]
    out = []
    for n in range(1, len(padded) - 2):
        p0, p1, p2, p3 = padded[n - 1:n + 3]
        for step in range(steps):
            t = step / steps
            out.append(tuple(0.5 * (2 * p1[k] + (p2[k] - p0[k]) * t
                                    + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t ** 2
                                    + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * t ** 3) for k in (0, 1)))
    return [*out, points[-1]]  # type: ignore[list-item]


# Where a label goes from its point: (dx, dy) in points, and how it lines up.
DIRECTIONS_OF_SIDES = {"above": (0, 1), "below": (0, -1), "left": (-1, 0), "right": (1, 0)}
OFFSETS = {"left": (-5, 0, "right", "center"), "right": (5, 0, "left", "center"),
           "above": (0, 4, "center", "bottom"), "below": (0, -4, "center", "top"),
           "": (0, 0, "center", "center")}


def offset(side: str) -> tuple[float, float, str, str]:
    """(dx, dy, ha, va) for a side: "left", "above right" ..."""
    if side in OFFSETS:
        return OFFSETS[side]
    dx = sum(DIRECTIONS_OF_SIDES[word][0] for word in side.split())
    dy = sum(DIRECTIONS_OF_SIDES[word][1] for word in side.split())
    return toward((dx, dy))


def toward(direction: tuple[float, float], distance: float = 5) -> tuple[float, float, str, str]:
    """(dx, dy, ha, va) to put words a little way off in a direction, lined up so
    they don't cover the point."""
    length = math.hypot(*direction) or 1
    dx, dy = direction[0] / length, direction[1] / length
    ha = "left" if dx > 0.35 else "right" if dx < -0.35 else "center"
    va = "bottom" if dy > 0.35 else "top" if dy < -0.35 else "center"
    return dx * distance, dy * distance, ha, va


LAYERS = {"under": 0.5, "shape": 1.5, "mark": 2.5}      # fills, then lines and shapes, then marks


class Painter:
    """Draws one panel's items on a matplotlib Axes: one method for each kind.
    Lines and shapes are layered in the order they are written: grid lines first
    stay under a shaded triangle written after them."""

    def __init__(self, axes, panel: Panel, colours: Colours):  # type: ignore[no-untyped-def]
        self.axes, self.panel, self.colours = axes, panel, colours
        self.legend = next((item for item in panel.items if item.kind == "legend"), None)
        from matplotlib import rcParams
        self.text_size = float(rcParams["font.size"])          # 9 points, or the block's font: 11
        left, right, bottom, top = bounds(panel.items)
        self.middle = ((left + right) / 2, (bottom + top) / 2)    # labels go away from it
        self.span = max(right - left, top - bottom) or 1.0     # marks are sized from it
        self.index = 0                                          # the item being drawn
        self.captions: list[Item] = []                          # drawn last: under everything
        graph = is_graph(panel)
        pad_x = (right - left or 1) * (0.08 if graph else 0.04)
        pad_y = (top - bottom or 1) * (0.12 if graph else 0.06)
        self.view = (left - pad_x, right + pad_x, bottom - pad_y, top + pad_y)
        axes.set_xlim(self.view[0], self.view[1])
        axes.set_ylim(self.view[2], self.view[3])
        axes.axis("off")
        if keeps_shape(panel):
            axes.set_aspect("equal", adjustable="box")    # a circle stays round

    def paint(self) -> None:
        for index, item in enumerate(self.panel.items):
            self.index = index
            getattr(self, "draw_" + item.kind.replace(" ", "_"), lambda item: None)(item)
        if self.legend is not None:
            place = " ".join(self.legend.words).strip()
            if place == "right":                           # beside the graph, not on it
                self.axes.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False)
            else:
                self.axes.legend(loc=place.replace("top", "upper").replace("bottom", "lower") or "best",
                                 frameon=False)
        below = self.lowest()
        for item in self.captions:
            words = self.axes.text(0.5, below, item.text, transform=self.axes.transAxes, ha="center",
                                   va="top", color=self.colours.of(item.color or "black"),
                                   fontsize=self.text_size)
            below = self.lowest([words])
        if self.panel.title:
            self.axes.text(0.5, below, self.panel.title, transform=self.axes.transAxes, ha="center",
                           va="top", fontweight="bold")

    def lowest(self, texts: list | None = None) -> float:  # type: ignore[type-arg]
        """Just under the lowest words (in axes units: 0 is the bottom of the drawing), so a
        caption or title written there covers none of them."""
        figure = self.axes.figure
        if not hasattr(figure.canvas, "get_renderer"):    # a bare Figure: give it a canvas to measure on
            from matplotlib.backends.backend_agg import FigureCanvasAgg
            FigureCanvasAgg(figure)
        renderer = figure.canvas.get_renderer()
        self.axes.apply_aspect()
        to_axes = self.axes.transAxes.inverted()
        bottoms = [to_axes.transform((0, words.get_window_extent(renderer).y0))[1]
                   for words in (self.axes.texts if texts is None else texts) if words.get_text()]
        return min([0.0, *bottoms]) - 0.04

    # ---------- helpers
    def colour(self, item: Item) -> str:
        return self.colours.of(item.color)

    def z(self, layer: str) -> float:
        """The layer, and inside it the order the lines were written in."""
        return LAYERS[layer] + self.index * 1e-4

    def away(self, at: Point, centre: Point | None = None) -> tuple[float, float]:
        """The direction from the middle of the drawing (or centre) out to a point."""
        centre = centre or self.middle
        direction = (at[0] - centre[0], at[1] - centre[1])
        return direction if math.hypot(*direction) > 1e-9 else (0, 1)

    def line_style(self, item: Item) -> dict:  # type: ignore[type-arg]
        style = {"color": self.colour(item), "linewidth": 2.2 if "thick" in item.flags else 1.4}
        if "dashed" in item.flags:
            style["linestyle"] = (0, (4, 3))
        elif "dotted" in item.flags:
            style["linestyle"] = (0, (1, 2))
        return style

    def label(self, text: str, at: Point, side: str, color: str, **more) -> None:  # type: ignore[no-untyped-def]
        dx, dy, ha, va = offset(side)
        self.axes.annotate(text, at, xytext=(dx, dy), textcoords="offset points", ha=ha, va=va, color=color,
                           **more)

    def arrow(self, a: Point, b: Point, style: dict, both: bool = False) -> None:  # type: ignore[type-arg]
        self.axes.annotate("", xy=b, xytext=a, arrowprops=dict(
            arrowstyle="<|-|>" if both else "-|>", color=style["color"], lw=style["linewidth"],
            linestyle=style.get("linestyle", "-"), shrinkA=0, shrinkB=0, mutation_scale=9))

    def segment_labels(self, item: Item, a: Point, b: Point) -> None:
        """A line's labels: beside its middle, or at an end ("left", "right" on a
        line across, or two labels)."""
        across = abs(b[0] - a[0]) >= abs(b[1] - a[1])     # more across than up and down
        for text, side in item.labels:
            words = side.split()
            if across and ("left" in words or "right" in words):     # at the end it names: a
                end = min(a, b) if "left" in words else max(a, b)    # name beside a line's end
            elif not across and ("above" in words or "below" in words):
                end = min(a, b, key=lambda p: p[1]) if "below" in words else max(a, b, key=lambda p: p[1])
            else:                                                     # beside its middle
                end = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            self.label(text, end, side or ("above" if across else "right"), self.colour(item))

    # ---------- the kinds
    def draw_axes(self, item: Item) -> None:
        left, right, bottom, top = self.view
        ink = self.colours.ink
        style = {"color": ink, "linewidth": 1.0}
        self.arrow((left, 0), (right, 0), style)             # across the whole drawing, even
        self.arrow((0, bottom), (0, top), style)             # where x or y is below 0
        names = dict(word.split("=", 1) for word in item.words if "=" in word)
        if "numbers" in item.words:
            self.axis_numbers(item)
        self.axes.annotate(names.get("x", ""), (right, 0), xytext=(0, -5), textcoords="offset points",
                           ha="right", va="top", style="italic")
        self.axes.annotate(names.get("y", ""), (0, top), xytext=(4, 0), textcoords="offset points",
                           ha="left", va="top", style="italic")

    def draw_axes_3d(self, item: Item) -> None:
        """Axes in space: x toward us (slanting down to the left), y across, z up."""
        style = {"color": self.colours.ink, "linewidth": 1.0}
        names = {"x": "x", "y": "y", "z": "z"} | dict(word.split("=", 1) for word in item.words)
        for (end, side), axis in zip(zip(axes_3d_ends(item, self.panel.items),
                                         ("below left", "right", "above"), strict=True), "xyz", strict=True):
            self.arrow((0, 0), end, style)
            self.label(names[axis], end, side, self.colours.ink, style="italic")
        self.label("O", (0, 0), "below right", self.colours.ink)

    def axis_numbers(self, item: Item) -> None:
        """A number at each step along both axes, with a little mark, and 0 once."""
        left, right, bottom, top = bounds(self.panel.items)
        small = {"fontsize": self.text_size * 0.85, "color": self.colours.ink, "textcoords": "offset points"}
        mark = {"color": self.colours.ink, "lw": 0.8, "zorder": self.z("mark")}
        size = 0.012 * self.span
        x_step = item.numbers[0] if item.numbers else nice_step(right - left)
        y_step = item.numbers[0] if item.numbers else nice_step(top - bottom)
        for k in range(math.ceil(left / x_step - 1e-9), math.floor(right / x_step + 1e-9) + 1):
            if k:
                self.axes.plot([k * x_step] * 2, [-size, size], **mark)
                self.axes.annotate(number_text(k * x_step), (k * x_step, 0), xytext=(0, -3), ha="center",
                                   va="top", **small)
        for k in range(math.ceil(bottom / y_step - 1e-9), math.floor(top / y_step + 1e-9) + 1):
            if k:
                self.axes.plot([-size, size], [k * y_step] * 2, **mark)
                self.axes.annotate(number_text(k * y_step), (0, k * y_step), xytext=(-3, 0), ha="right",
                                   va="center", **small)
        self.axes.annotate("0", (0, 0), xytext=(-3, -3), ha="right", va="top", **small)

    def draw_squares(self, item: Item) -> None:
        """Squared paper: thin lines every step (every 2 ...), under what is written after it."""
        step = item.numbers[0] if item.numbers else 1.0
        (x0, y0), (x1, y1) = item.points
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        style = {"color": self.colours.of(item.color or "pale grey"), "lw": 0.6, "zorder": self.z("shape")}
        for k in range(round((x1 - x0) / step) + 1):
            self.axes.plot([x0 + k * step] * 2, [y0, y1], **style)
        for k in range(round((y1 - y0) / step) + 1):
            self.axes.plot([x0, x1], [y0 + k * step] * 2, **style)

    def draw_curve(self, item: Item) -> None:
        low, high = self.view[2], self.view[3]
        runs: list[list[Point]] = [[]]
        for x, y in curve_points(item):                    # a gap where it has no value
            if math.isfinite(y) and low - (high - low) * 5 < y < high + (high - low) * 5:
                runs[-1].append((x, y))
            elif runs[-1]:
                runs.append([])
        runs = [run for run in runs if run]
        name = item.labels[0][0] if item.labels else None
        for number, run in enumerate(runs):
            self.axes.plot([p[0] for p in run], [p[1] for p in run], label=name if number == 0 else None,
                           zorder=self.z("shape"), **self.line_style(item))
        if name and self.legend is None and runs:          # no legend: the name goes at its end
            self.label(name, runs[-1][-1], item.labels[0][1] or "right", self.colour(item))

    def draw_line(self, item: Item) -> None:
        a, b = item.points
        self.axes.plot([a[0], b[0]], [a[1], b[1]], solid_capstyle="round", zorder=self.z("shape"),
                       **self.line_style(item))
        self.segment_labels(item, a, b)

    def draw_path(self, item: Item) -> None:
        drawn = smooth(item.points) if "smooth" in item.flags else item.points
        style = self.line_style(item)
        self.axes.plot([p[0] for p in drawn], [p[1] for p in drawn], solid_capstyle="round",
                       zorder=self.z("shape"), **style)
        if "arrow" in item.flags:
            self.arrow(drawn[-2], drawn[-1], style)
        for text, side in item.labels:                     # a path's label goes at its end
            self.label(text, item.points[-1], side or "right", self.colour(item))

    draw_wire = draw_path

    def draw_arrow(self, item: Item) -> None:
        self.arrow(item.points[0], item.points[1], self.line_style(item), both="both ends" in item.words)
        self.segment_labels(item, item.points[0], item.points[1])

    def draw_shape(self, item: Item, shape) -> None:  # type: ignore[no-untyped-def]
        """A rect, polygon or fill: filled with fill, edged with its colour."""
        hatched = "hatched" in item.flags                  # (a hatched fill's colour is its lines')
        fill = item.fill or (item.color if item.kind == "fill" and not hatched else "")
        shape.set_facecolor(self.colours.of(fill) if fill else "none")
        if item.kind == "fill":
            shape.set_edgecolor("none")
        elif item.color or not item.fill:                  # an edge in its colour
            shape.set_edgecolor(self.colour(item))
            shape.set_linewidth(self.line_style(item)["linewidth"])
        else:                                              # only filled: a thin edge of the same
            shape.set_edgecolor(self.colours.of(item.fill))
        self.hatch(item, shape)
        shape.set_zorder(self.z("under" if item.kind == "fill" else "shape"))
        self.axes.add_patch(shape)

    def hatch(self, item: Item, shape) -> None:  # type: ignore[no-untyped-def]
        """..., hatched: thin slanting lines across the shape, like a shaded area."""
        if "hatched" not in item.flags:
            return
        shape.set_hatch("////")
        colour = self.colours.of(item.color) if item.color else self.colours.ink
        if hasattr(shape, "set_hatchcolor"):               # (matplotlib 3.10 and later)
            shape.set_hatchcolor(colour)
            shape.set_hatch_linewidth(0.8)
        elif item.kind == "fill":                          # before: its lines are its edge's colour
            shape.set_edgecolor(colour)

    def draw_rect(self, item: Item) -> None:
        from matplotlib.patches import Rectangle
        (x0, y0), (x1, y1) = item.points
        self.draw_shape(item, Rectangle((min(x0, x1), min(y0, y1)), abs(x1 - x0), abs(y1 - y0)))
        for text, _ in item.labels:                        # its name, inside its top right corner
            self.axes.annotate(text, (max(x0, x1), max(y0, y1)), xytext=(-4, -3), textcoords="offset points",
                               ha="right", va="top", style="italic")

    def draw_polygon(self, item: Item) -> None:
        from matplotlib.patches import Polygon
        self.draw_shape(item, Polygon(item.points))
        if "sides" in item.words:                          # sides "3" "4" "5": beside each side, outside
            ps = item.points
            centre = (sum(p[0] for p in ps) / len(ps), sum(p[1] for p in ps) / len(ps))
            color = self.colours.of(item.label_color) if item.label_color else self.colours.ink
            for number, (text, _) in enumerate(item.labels):
                if text and number < len(ps):
                    self.beside(text, ps[number], ps[(number + 1) % len(ps)], color, centre)

    def beside(self, text: str, a: Point, b: Point, color: str, centre: Point | None = None,
               side: str = "") -> None:
        """Words beside the middle of the side ab: on the side away from the centre."""
        middle = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if side:
            dx, dy, ha, va = offset(side)
        else:
            normal = (-(b[1] - a[1]), b[0] - a[0])
            out = self.away(middle, centre)
            if normal[0] * out[0] + normal[1] * out[1] < 0:
                normal = (-normal[0], -normal[1])
            dx, dy, ha, va = toward(normal, 4)
        self.axes.annotate(text, middle, xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                           color=color, zorder=3)

    def draw_fill(self, item: Item) -> None:
        from matplotlib.patches import Polygon
        if item.lower:                                     # between y = ... and y = ...
            upper = [(x, y) for x, y in curve_points(item) if math.isfinite(y)]
            lower = [(x, y) for x, y in curve_points(item, curve=item.lower) if math.isfinite(y)]
            corners = [*upper, *lower[::-1]]
        elif item.formula:                                 # under y = ...: down to the x axis
            drawn = [(x, y) for x, y in curve_points(item) if math.isfinite(y)]
            corners = [(drawn[0][0], 0.0), *drawn, (drawn[-1][0], 0.0)]
        else:
            corners = item.points
        if not item.fill and not item.color and "hatched" not in item.flags:
            item.fill = "pale grey"
        self.draw_shape(item, Polygon(corners))

    def draw_ellipse(self, item: Item) -> None:
        """ellipse: (0, 0) radius 2 by 3: 2 across, 3 up."""
        from matplotlib.patches import Ellipse
        (across, up), style = item.numbers, self.line_style(item)
        shape = Ellipse(item.points[0], 2 * across, 2 * up, linestyle=style.get("linestyle", "-"))
        self.draw_shape(item, shape)
        for text, side in item.labels:                     # its name: up and right, outside it
            at = (item.points[0][0] + across * 0.71, item.points[0][1] + up * 0.71)
            self.label(text, at, side or "above right", self.colour(item))

    def draw_circle(self, item: Item) -> None:
        from matplotlib.patches import Circle
        style = self.line_style(item)
        centre, size = circle_of(item)
        fill = self.colours.of(item.fill) if item.fill else "none"
        shape = Circle(centre, size, facecolor=fill, edgecolor=style["color"], linewidth=style["linewidth"],
                       linestyle=style.get("linestyle", "-"), zorder=self.z("shape"))
        self.hatch(item, shape)
        self.axes.add_patch(shape)

    def draw_arc(self, item: Item) -> None:
        from matplotlib.patches import Arc
        style = self.line_style(item)
        centre, size, first, second = arc_of(item)
        self.axes.add_patch(Arc(centre, 2 * size, 2 * size, theta1=first, theta2=second, color=style["color"],
                                lw=style["linewidth"], linestyle=style.get("linestyle", "-"),
                                zorder=self.z("shape")))
        if "arrow" in item.flags:                          # an arrowhead at its end: a turn
            end = math.radians(second)
            tip = (centre[0] + size * math.cos(end), centre[1] + size * math.sin(end))
            step = 0.05 * self.span                        # back along the arc a little
            back = end - step / max(size, 1e-9)
            self.arrow((centre[0] + size * math.cos(back), centre[1] + size * math.sin(back)), tip, style)
        middle = math.radians((first + second) / 2)
        at = (centre[0] + size * math.cos(middle), centre[1] + size * math.sin(middle))
        for text, side in item.labels:                     # its label: outside its middle
            dx, dy, ha, va = offset(side) if side else toward((math.cos(middle), math.sin(middle)))
            self.axes.annotate(text, at, xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                               color=self.colour(item), zorder=3)

    def draw_sector(self, item: Item) -> None:
        from matplotlib.patches import Wedge
        centre, size, first, second = arc_of(item)
        self.draw_shape(item, Wedge(centre, size, first, second))

    def draw_label(self, item: Item) -> None:
        """Names at points: on the side asked, or out from the middle of the drawing."""
        color = self.colours.of(item.color) if item.color else self.colours.ink
        for at, (text, side) in zip(item.points, item.labels, strict=True):
            dx, dy, ha, va = offset(side) if side else toward(self.away(at), 6)
            self.axes.annotate(text, at, xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                               color=color, fontweight="bold", zorder=3)

    def draw_length(self, item: Item) -> None:
        """length: A B "6": the words beside the side AB, away from the middle."""
        for text, side in item.labels:
            self.beside(text, item.points[0], item.points[1], self.colour(item), side=side)

    def draw_right_angle(self, item: Item) -> None:
        """The little square that marks a right angle at the first point."""
        corner, a, b = item.points
        size = min(0.045 * self.span, 0.3 * min(math.dist(corner, a), math.dist(corner, b)))
        ua = ((a[0] - corner[0]) / math.dist(corner, a), (a[1] - corner[1]) / math.dist(corner, a))
        ub = ((b[0] - corner[0]) / math.dist(corner, b), (b[1] - corner[1]) / math.dist(corner, b))
        square = [(corner[0] + ua[0] * size, corner[1] + ua[1] * size),
                  (corner[0] + (ua[0] + ub[0]) * size, corner[1] + (ua[1] + ub[1]) * size),
                  (corner[0] + ub[0] * size, corner[1] + ub[1] * size)]
        self.axes.plot([p[0] for p in square], [p[1] for p in square], color=self.colour(item), lw=1,
                       zorder=self.z("mark"))

    def draw_ticks(self, item: Item) -> None:
        """Little marks across the middle of sides, for sides of equal length: | or || ..."""
        count = int(item.numbers[0]) if item.numbers else 1
        half, gap = 0.022 * self.span, 0.014 * self.span
        for a, b in zip(item.points[::2], item.points[1::2], strict=True):
            length = math.dist(a, b) or 1
            along = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
            across = (-along[1], along[0])
            middle = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            for number in range(count):
                shift = (number - (count - 1) / 2) * gap
                x, y = middle[0] + along[0] * shift, middle[1] + along[1] * shift
                self.axes.plot([x - across[0] * half, x + across[0] * half],
                               [y - across[1] * half, y + across[1] * half], color=self.colour(item), lw=1.2,
                               zorder=self.z("mark"))

    def draw_points(self, item: Item) -> None:
        marker, hollow = MARKERS[item.marker or "dot"]
        hollow = hollow or "hollow" in item.flags
        size = 8 if "big" in item.flags else 5 if marker != "o" else 4
        xs, ys, color = [p[0] for p in item.points], [p[1] for p in item.points], self.colour(item)
        if any(item.errors):
            self.axes.errorbar(xs, ys, yerr=item.errors, fmt=marker, color=color, ms=size, capsize=3, lw=1,
                               zorder=3)
        else:
            self.axes.plot(xs, ys, marker, color=color, ms=size, mew=1.2, zorder=3,
                           mfc=self.colours.paper if hollow else color, linestyle="none")
        for text, side in item.labels:
            self.label(text, item.points[0], side or "above", color if item.color else self.colours.ink)

    draw_point = draw_points

    def draw_text(self, item: Item) -> None:
        self.label(item.text, item.points[0], item.side, self.colours.of(item.color),
                   fontweight="bold" if "bold" in item.flags else "normal",
                   style="italic" if "italic" in item.flags else "normal")

    def draw_caption(self, item: Item) -> None:
        self.captions.append(item)                         # drawn at the end, under the lowest words

    def draw_angle(self, item: Item) -> None:
        from matplotlib.patches import Arc
        corner, a, b = item.points
        turns = sorted(math.degrees(math.atan2(p[1] - corner[1], p[0] - corner[0])) for p in (a, b))
        if turns[1] - turns[0] > 180:                      # the small way round, not the reflex angle
            turns = [turns[1], turns[0] + 360]
        size = 0.18 * min(math.dist(corner, a), math.dist(corner, b))
        color = self.colour(item)
        sizes = [size, size * 1.25] if "double" in item.flags else [size]   # equal angles: two arcs
        for each in sizes:
            self.axes.add_patch(Arc(corner, 2 * each, 2 * each, theta1=turns[0], theta2=turns[1], color=color,
                                    lw=1, zorder=self.z("mark")))
        middle = math.radians(sum(turns) / 2)
        reach = sizes[-1] + 0.6 * size
        for text, _ in item.labels:
            at = (corner[0] + reach * math.cos(middle), corner[1] + reach * math.sin(middle))
            self.axes.annotate(text, at, ha="center", va="center", color=color, zorder=3)

    def draw_arrows(self, item: Item) -> None:
        """A row of arrows, all one way (down 1.2), or arrows all round a point."""
        style = self.line_style(item)
        if "around" in item.words:
            count = int(item.numbers[0]) if item.numbers else 8
            inner, outer = item.numbers[1:3] if len(item.numbers) > 2 else (0.3, 1.0)
            (x, y) = item.points[0]
            for n in range(count):
                turn = 2 * math.pi * n / count
                self.arrow((x + inner * math.cos(turn), y + inner * math.sin(turn)),
                           (x + outer * math.cos(turn), y + outer * math.sin(turn)), style)
            return
        (dx, dy), length = direction(item), arrows_length(item)
        for x, y in spread(item.points, int(item.numbers[0]) if item.numbers else 3):
            self.arrow((x, y), (x + dx * length, y + dy * length), style)

    def draw_marks(self, item: Item) -> None:
        self.put_marks(item, spread(item.points, int(item.numbers[0]) if item.numbers else 5))

    def draw_grid(self, item: Item) -> None:
        step = item.numbers[0] if item.numbers else 1.0
        (x0, y0), (x1, y1) = item.points
        columns, rows = round(abs(x1 - x0) / step) + 1, round(abs(y1 - y0) / step) + 1
        self.put_marks(item, [(min(x0, x1) + c * step, min(y0, y1) + r * step)
                              for c in range(columns) for r in range(rows)])

    def draw_ring(self, item: Item) -> None:
        count = int(item.numbers[1]) if len(item.numbers) > 1 else 12
        (x, y), size = item.points[0], radius(item)
        self.put_marks(item, [(x + size * math.cos(2 * math.pi * n / count),
                               y + size * math.sin(2 * math.pi * n / count)) for n in range(count)])

    def put_marks(self, item: Item, spots: list[Point]) -> None:
        """A marker (squares, dots ...) or a "symbol" at each spot."""
        color = self.colour(item)
        if item.text:
            for x, y in spots:
                self.axes.text(x, y, item.text, ha="center", va="center", color=color,
                               fontsize=self.text_size * 0.9)
            return
        marker, hollow = MARKERS[item.marker or "dots"]
        self.axes.plot([s[0] for s in spots], [s[1] for s in spots], marker, color=color, ms=6, mew=1,
                       zorder=3, mfc=self.colours.of("pale grey") if hollow else color, linestyle="none")

    def draw_resistor(self, item: Item) -> None:
        """A circuit's resistor: a box on the wire from a to b."""
        from matplotlib.patches import Rectangle
        a, b = item.points
        length, middle = math.dist(a, b), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        long, wide = length * 0.8, length * 0.3
        self.axes.add_patch(Rectangle((middle[0] - long / 2, middle[1] - wide / 2), long, wide, zorder=2,
                                      angle=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])),
                                      rotation_point="center", facecolor=self.colours.paper,
                                      edgecolor=self.colours.ink, lw=1.3))
        for text, side in item.labels:
            dx, dy, ha, va = offset(side or "right")
            self.axes.annotate(text, middle, xytext=(dx * 2.5, dy), textcoords="offset points", ha=ha, va=va)

    def draw_cell(self, item: Item) -> None:
        """A circuit's cell (battery) on the wire from a to b: a long thin line and
        a short thick one, across the wire."""
        a, b = item.points
        length, middle = math.dist(a, b), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        along = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        across, gap = (-along[1], along[0]), length * 0.12
        self.axes.plot([middle[0] - along[0] * gap * 1.5, middle[0] + along[0] * gap * 1.5],
                       [middle[1] - along[1] * gap * 1.5, middle[1] + along[1] * gap * 1.5],
                       color=self.colours.paper, lw=4, zorder=2)            # a gap in the wire
        for shift, half, width in ((-gap, length * 0.45, 1.3), (gap, length * 0.22, 3.0)):
            x, y = middle[0] + along[0] * shift, middle[1] + along[1] * shift
            dx, dy = across[0] * half, across[1] * half
            self.axes.plot([x - dx, x + dx], [y - dy, y + dy], color=self.colours.ink, lw=width, zorder=3,
                           solid_capstyle="butt")
        for text, side in item.labels:
            dx, dy, ha, va = offset(side or "left")
            self.axes.annotate(text, middle, xytext=(dx * 3, dy), textcoords="offset points", ha=ha, va=va)
