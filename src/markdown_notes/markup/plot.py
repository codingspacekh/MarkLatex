"""Graphs and drawings from a ```plot block, drawn with matplotlib.

Each line of the block is one thing to draw: "what: where, how". For example:

    ```plot
    axes: x "t", y "v"
    curve: y = 3 (1 - exp(-x / 2)) for x from 0 to 10, orange, label "speed"
    line: (0, 3) (10, 3), grey, dashed
    text: (5, 1.5) "drag ↑ so a ↓ to 0"
    ```

Points are (x, y), and numbers can be little formulas: (pi/2, 1), (5 pi/2, 0).
After the points come options, split by commas: a colour (orange, pale blue ...),
dashed, dotted, thick, label "text" (and where: left, right, above, below) ...
The README lists every kind of line.

A line we can't understand is skipped, and said in problems, so the rest still
gets drawn. Like formulas, drawings are kept in the cache folder (formula.CACHE).
"""
import ast
import io
import math
import re
import warnings
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from PIL import Image, PngImagePlugin

from markdown_notes.markup import formula

# ---------------------------------------------------------------- formulas for curves

FUNCTIONS = {
    "sin": math.sin, "cos": math.cos, "tan": math.tan, "asin": math.asin, "acos": math.acos,
    "atan": math.atan, "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh,
    "sqrt": math.sqrt, "cbrt": lambda v: math.copysign(abs(v) ** (1 / 3), v),
    "exp": math.exp, "ln": math.log, "log": math.log10, "log10": math.log10,
    "abs": abs, "max": max, "min": min, "floor": math.floor, "sign": lambda v: (v > 0) - (v < 0),
}
NAMES = {"pi": math.pi, "e": math.e}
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
    text = text.replace("−", "-").replace("×", "*").replace("·", "*").replace("π", "pi")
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
FLAGS = {"dashed", "dotted", "thick", "bold", "big", "hollow", "smooth", "arrow", "italic"}
MARKERS = {"squares": ("s", True), "dots": ("o", False), "crosses": ("x", False),   # (matplotlib's
           "×": ("x", False), "x": ("x", False), "dot": ("o", False)}               # marker, hollow)
PHRASES = {"both ends", "around", "error bars"}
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


def point(group: str) -> tuple[tuple[float, float], float]:
    """ "x, y" or "x, y ± e" -> ((x, y), e)."""
    parts = split_top(group)
    if len(parts) != 2:
        raise PlotError(f"a point is (x, y), not ({group})")
    y, _, error = parts[1].partition("±")
    return (value(parts[0]), value(y)), (value(error) if error.strip() else 0.0)


CURVE = re.compile(r"^(under\s+)?y\s*=\s*(.+?)\s+for\s+x\s+from\s+(.+?)\s+to\s+(.+)$")
QUOTED = re.compile(r'"([^"]*)"')
AXIS = re.compile(r'(x|y)\s*(?:"([^"]*)")?')


def read_line(line: str) -> Item:
    kind, colon, rest = line.partition(":")
    kind = kind.strip().lower()
    if not colon or kind not in KINDS:
        if colon and kind.isalpha():
            raise PlotError(f"don't know how to draw {kind!r}")
        raise PlotError(f'a line is "what: ...", like "line: (0, 0) (1, 1)", not {line.strip()!r}')
    item = Item(kind)
    for part in split_top(rest):
        read_part(item, part)
    return item


def read_part(item: Item, part: str) -> None:
    """One comma-separated part: points, a formula, "text", or words like orange."""
    if item.kind == "axes":                                # axes: x "t", y "v"
        if not (axis := AXIS.fullmatch(part)):
            raise PlotError(f'axes are named like this: axes: x "t", y "v" (not {part!r})')
        item.words.append(f"{axis[1]}={axis[2] or ''}")
        return
    if item.kind == "legend":                              # legend: top right
        item.words.append(part)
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
    texts = QUOTED.findall(words)
    rest = [word for word in QUOTED.sub(" ", words).split() if not (groups and word in ("to", "from"))]
    if texts:
        side = next((word for word in rest if word in SIDES), "")
        rest = [word for word in rest if word not in SIDES and word != "label"]
        if item.kind in TEXT_KINDS and not words.lstrip().startswith("label"):
            item.text, item.side = texts[0], side
        else:
            item.labels += [(text, side) for text in texts]
    read_words(item, rest)


def read_words(item: Item, words: list[str]) -> None:
    phrase = " ".join(words)
    if not phrase:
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
    elif words[0] in NUMBERED and len(words) > 1:          # radius 2, down 0.7, from 0.6 to 2
        item.words.append(words[0])
        item.numbers += [value(number) for number in " ".join(words[1:]).split(" to ")]
    elif all(word in FLAGS for word in words):
        item.flags.update(words)
    else:
        try:                                               # a number, like a count: 20
            item.numbers.append(value(phrase))
        except PlotError:
            raise PlotError(f"don't understand {phrase!r}") from None


def color_name(words: str) -> str:
    if words not in COLORS:
        raise PlotError(f"don't know the colour {words!r}")
    return words


# Each kind of line, and how many points it needs (at least, at most).
KINDS = {
    "axes": (0, 0), "curve": (0, 0), "line": (2, 2), "arrow": (2, 2), "path": (2, 999), "wire": (2, 999),
    "polygon": (3, 999), "fill": (0, 999), "rect": (2, 2), "circle": (1, 1), "point": (1, 1),
    "points": (1, 999), "text": (1, 1), "caption": (0, 0), "angle": (3, 3), "arrows": (1, 2),
    "marks": (2, 2), "grid": (2, 2), "ring": (1, 1), "resistor": (2, 2), "cell": (2, 2),
    "legend": (0, 0), "panels": (0, 0), "panel": (0, 0),
}


@dataclass
class Panel:
    """One graph or drawing. A block has one, or several side by side (panel:)."""
    title: str = ""
    items: list[Item] = field(default_factory=list)


def read(source: str) -> tuple[list[Panel], list[str]]:
    """The block's panels, and its problems: the lines that can't be drawn, and why."""
    panels, problems = [Panel()], []
    for number, line in enumerate(source.split("\n"), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        try:
            item = read_line(line)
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
        raise PlotError("fill needs 3 or more points, or under y = ... for x from a to b")
    if item.formula:
        compiled(item.formula)                             # a bad formula is found now


# ---------------------------------------------------------------- drawing

@dataclass
class Drawing:
    data: bytes                                            # PNG or SVG
    width: int                                             # pixels (PNG)
    height: int
    problems: list[str]


FONT_FOLDER = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FONT_FILES = ["SourceSans3-Regular.ttf", "SourceSans3-It.ttf", "SourceSans3-Bold.ttf"]
TEXT_SIZE = 9.0                                            # points
WIDTH = 5.0                                                # inches: a graph's width
DRAWING_VERSION = 2       # change it when drawings change: old ones in the cache are then not used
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


def render(panels: list[Panel], dpi: int, colours: Colours, kind: str) -> bytes:
    from matplotlib import rc_context
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    settings = {"font.family": [text_font(), "DejaVu Sans"],    # DejaVu has ∝, ≈ ... too
                "font.size": TEXT_SIZE, "mathtext.fontset": "cm", "text.color": colours.ink,
                "svg.fonttype": "path", "svg.hashsalt": "plot"}
    with rc_context(settings), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        width = WIDTH if len(panels) == 1 else min(6.5, 2.4 * len(panels))
        if len(panels) == 1 and not is_graph(panels[0]):   # a tall drawing gets narrower instead
            left, right, bottom, top = bounds(panels[0].items)
            width = min(WIDTH, max(0.8, TALLEST * (right - left) / max(top - bottom, 1e-9)))
        each = width / len(panels)
        figure = Figure(figsize=(width, max(panel_height(panel, each, len(panels)) for panel in panels)))
        FigureCanvasAgg(figure)
        for axes, panel in zip(figure.subplots(1, len(panels), squeeze=False)[0], panels, strict=True):
            Painter(axes, panel, colours).paint()
        output = io.BytesIO()
        figure.savefig(output, format=kind, dpi=dpi, bbox_inches="tight", pad_inches=0.05, transparent=True)
    return output.getvalue()


def is_graph(panel: Panel) -> bool:
    return any(item.kind == "axes" for item in panel.items)


def panel_height(panel: Panel, width: float, panels: int) -> float:
    """A graph is half as tall as it is wide; a drawing keeps its own shape."""
    if is_graph(panel):
        return width * (0.5 if panels == 1 else 0.8)
    left, right, bottom, top = bounds(panel.items)
    tallest = TALLEST if panels == 1 else width * 0.9          # a tall drawing on its own keeps its shape
    return min(max(width * (top - bottom) / max(right - left, 1e-9), width * 0.2), tallest)


def bounds(items: list[Item]) -> tuple[float, float, float, float]:
    """The smallest box around everything (left, right, bottom, top)."""
    xs: list[float] = []
    ys: list[float] = []
    if any(item.kind == "axes" for item in items):
        xs, ys = [0.0], [0.0]                              # a graph's axes start at 0
    for item in items:
        for (x, y), error in zip(item.points, item.errors, strict=True):
            xs.append(x)
            ys += [y - error, y + error]
        reach = 0.0
        if item.kind in ("circle", "ring"):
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
        if item.formula:
            for x, y in curve_points(item):
                if math.isfinite(y):
                    xs.append(x)
                    ys.append(y)
    if not xs or not ys:
        return 0, 1, 0, 1
    return min(xs), max(xs), min(ys), max(ys)


def curve_points(item: Item, steps: int = 400) -> list[tuple[float, float]]:
    start, end = item.numbers[0], item.numbers[1]
    xs = [start + (end - start) * n / steps for n in range(steps + 1)]
    return [(x, value(item.formula, x)) for x in xs]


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
OFFSETS = {"left": (-5, 0, "right", "center"), "right": (5, 0, "left", "center"),
           "above": (0, 4, "center", "bottom"), "below": (0, -4, "center", "top"),
           "": (0, 0, "center", "center")}
Point = tuple[float, float]


class Painter:
    """Draws one panel's items on a matplotlib Axes: one method for each kind."""

    def __init__(self, axes, panel: Panel, colours: Colours):  # type: ignore[no-untyped-def]
        self.axes, self.panel, self.colours = axes, panel, colours
        self.legend = next((item for item in panel.items if item.kind == "legend"), None)
        left, right, bottom, top = bounds(panel.items)
        graph = is_graph(panel)
        pad_x = (right - left or 1) * (0.08 if graph else 0.04)
        pad_y = (top - bottom or 1) * (0.12 if graph else 0.06)
        self.view = (left - pad_x, right + pad_x, bottom - pad_y, top + pad_y)
        axes.set_xlim(self.view[0], self.view[1])
        axes.set_ylim(self.view[2], self.view[3])
        axes.axis("off")
        if not graph:
            axes.set_aspect("equal", adjustable="box")    # a circle stays round

    def paint(self) -> None:
        for item in self.panel.items:
            getattr(self, "draw_" + item.kind, lambda item: None)(item)
        if self.legend is not None:
            place = " ".join(self.legend.words).strip()
            if place == "right":                           # beside the graph, not on it
                self.axes.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False)
            else:
                self.axes.legend(loc=place.replace("top", "upper").replace("bottom", "lower") or "best",
                                 frameon=False)
        if self.panel.title:
            self.axes.text(0.5, -0.04, self.panel.title, transform=self.axes.transAxes, ha="center",
                           va="top", fontweight="bold")

    # ---------- helpers
    def colour(self, item: Item) -> str:
        return self.colours.of(item.color)

    def line_style(self, item: Item) -> dict:  # type: ignore[type-arg]
        style = {"color": self.colour(item), "linewidth": 2.2 if "thick" in item.flags else 1.4}
        if "dashed" in item.flags:
            style["linestyle"] = (0, (4, 3))
        elif "dotted" in item.flags:
            style["linestyle"] = (0, (1, 2))
        return style

    def label(self, text: str, at: Point, side: str, color: str, **more) -> None:  # type: ignore[no-untyped-def]
        dx, dy, ha, va = OFFSETS[side]
        self.axes.annotate(text, at, xytext=(dx, dy), textcoords="offset points", ha=ha, va=va, color=color,
                           **more)

    def arrow(self, a: Point, b: Point, style: dict, both: bool = False) -> None:  # type: ignore[type-arg]
        self.axes.annotate("", xy=b, xytext=a, arrowprops=dict(
            arrowstyle="<|-|>" if both else "-|>", color=style["color"], lw=style["linewidth"],
            linestyle=style.get("linestyle", "-"), shrinkA=0, shrinkB=0, mutation_scale=9))

    def segment_labels(self, item: Item, a: Point, b: Point) -> None:
        """A line's labels: beside its middle, or at an end ("left", "right" on a
        line across, or two labels)."""
        for text, side in item.labels:
            if side in ("left", "right") and (len(item.labels) > 1 or a[1] == b[1]):
                self.label(text, a if side == "left" else b, side, self.colour(item))
                continue
            across = abs(b[0] - a[0]) >= abs(b[1] - a[1])
            middle = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            self.label(text, middle, side or ("above" if across else "right"), self.colour(item))

    # ---------- the kinds
    def draw_axes(self, item: Item) -> None:
        left, right, bottom, top = self.view
        ink = self.colours.ink
        style = {"color": ink, "linewidth": 1.0}
        self.arrow((max(left, min(0, right)), 0), (right, 0), style)
        self.arrow((0, max(bottom, min(0, top))), (0, top), style)
        names = dict(word.split("=", 1) for word in item.words)
        self.axes.annotate(names.get("x", ""), (right, 0), xytext=(0, -5), textcoords="offset points",
                           ha="right", va="top", style="italic")
        self.axes.annotate(names.get("y", ""), (0, top), xytext=(4, 0), textcoords="offset points",
                           ha="left", va="top", style="italic")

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
                           **self.line_style(item))
        if name and self.legend is None and runs:          # no legend: the name goes at its end
            self.label(name, runs[-1][-1], item.labels[0][1] or "right", self.colour(item))

    def draw_line(self, item: Item) -> None:
        a, b = item.points
        self.axes.plot([a[0], b[0]], [a[1], b[1]], solid_capstyle="round", **self.line_style(item))
        self.segment_labels(item, a, b)

    def draw_path(self, item: Item) -> None:
        drawn = smooth(item.points) if "smooth" in item.flags else item.points
        style = self.line_style(item)
        self.axes.plot([p[0] for p in drawn], [p[1] for p in drawn], solid_capstyle="round", **style)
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
        fill = item.fill or (item.color if item.kind == "fill" else "")
        shape.set_facecolor(self.colours.of(fill) if fill else "none")
        if item.kind == "fill":
            shape.set_edgecolor("none")
        elif item.color or not item.fill:                  # an edge in its colour
            shape.set_edgecolor(self.colour(item))
            shape.set_linewidth(self.line_style(item)["linewidth"])
        else:                                              # only filled: a thin edge of the same
            shape.set_edgecolor(self.colours.of(item.fill))
        shape.set_zorder(0.5 if item.kind == "fill" else 1.5)
        self.axes.add_patch(shape)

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

    def draw_fill(self, item: Item) -> None:
        from matplotlib.patches import Polygon
        if item.formula:                                   # under y = ...: down to the x axis
            drawn = [(x, y) for x, y in curve_points(item) if math.isfinite(y)]
            corners = [(drawn[0][0], 0.0), *drawn, (drawn[-1][0], 0.0)]
        else:
            corners = item.points
        if not item.fill and not item.color:
            item.fill = "pale grey"
        self.draw_shape(item, Polygon(corners))

    def draw_circle(self, item: Item) -> None:
        from matplotlib.patches import Circle
        style = self.line_style(item)
        self.axes.add_patch(Circle(item.points[0], radius(item), facecolor=self.colours.of(item.fill)
                                   if item.fill else "none", edgecolor=style["color"],
                                   linewidth=style["linewidth"], linestyle=style.get("linestyle", "-")))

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
        self.axes.text(0.5, -0.04, item.text, transform=self.axes.transAxes, ha="center", va="top",
                       color=self.colours.of(item.color or "grey"), fontsize=TEXT_SIZE * 0.9)

    def draw_angle(self, item: Item) -> None:
        from matplotlib.patches import Arc
        corner, a, b = item.points
        turns = sorted(math.degrees(math.atan2(p[1] - corner[1], p[0] - corner[0])) for p in (a, b))
        if turns[1] - turns[0] > 180:                      # the small way round, not the reflex angle
            turns = [turns[1], turns[0] + 360]
        size = 0.18 * min(math.dist(corner, a), math.dist(corner, b))
        color = self.colour(item)
        self.axes.add_patch(Arc(corner, 2 * size, 2 * size, theta1=turns[0], theta2=turns[1], color=color,
                                lw=1))
        middle = math.radians(sum(turns) / 2)
        for text, _ in item.labels:
            self.axes.annotate(text, (corner[0] + 1.6 * size * math.cos(middle),
                                      corner[1] + 1.6 * size * math.sin(middle)), ha="center", va="center",
                               color=color)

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
                               fontsize=TEXT_SIZE * 0.9)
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
            dx, dy, ha, va = OFFSETS[side or "right"]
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
            dx, dy, ha, va = OFFSETS[side or "left"]
            self.axes.annotate(text, middle, xytext=(dx * 3, dy), textcoords="offset points", ha=ha, va=va)
