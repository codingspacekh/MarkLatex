"""How big a drawing is (bounds), which way things point, and where labels go
so they don't sit on the lines."""
import math
import re
from functools import lru_cache

from marklatex.markup.plot.charts import placed
from marklatex.markup.plot.expressions import grid_values, value
from marklatex.markup.plot.geometry import Point, arc_points, circle_of, radius
from marklatex.markup.plot.parts import ON_A_WIRE, ROUND, SOLIDS, Item, Panel, flat
from marklatex.markup.plot.solids import outline

TALLEST = 2.6                                              # inches: a drawing narrows to stay below it
PAGE_TALL = 11.0                # inches: ... or with a width: of its own, below about 21 cm (once
                                # matplotlib's room round it is cut off)


def is_graph(panel: Panel) -> bool:
    return any(item.kind in ("axes", "bars", "histogram") for item in panel.items)


def keeps_shape(panel: Panel) -> bool:
    """A drawing, a graph on squared paper (its squares stay square), or a graph with
    axes: ..., equal (an ellipse keeps its shape)."""
    equal = any(item.kind == "squares" or (item.kind == "axes" and "equal" in item.words)
                for item in panel.items)
    return not is_graph(panel) or equal


def y_scale(panel: Panel) -> float:
    """How long 1 up is, next to 1 across. 1 keeps a shape; graph paper with a step of
    its own up y (squares: ..., every 0.1 by 0.5) is shrunk up, so its squares stay square."""
    for item in panel.items:
        if item.kind == "squares" and len(item.numbers) > 1 and item.numbers[1] > 0:
            return item.numbers[0] / item.numbers[1]
    return 1.0


def nice_step(span: float) -> float:
    """A step of 1, 2 or 5 (times 10, 100 ... or 0.1 ...) giving about 8 numbers on an axis."""
    rough = max(span, 1e-9) / 8
    size = 10 ** math.floor(math.log10(rough))
    return next(size * step for step in (1, 2, 5, 10) if size * step >= rough)


def number_text(x: float) -> str:
    return f"{round(x, 9):g}".replace("-", "−")


def panel_height(panel: Panel, width: float, panels: int, said: bool = False) -> float:
    """A graph is half as tall as it is wide; a drawing keeps its own shape, up to TALLEST
    (or, with a width: it says itself, up to a page: PAGE_TALL)."""
    if not keeps_shape(panel):
        return width * (0.5 if panels == 1 else 0.8)
    left, right, bottom, top = bounds(panel.items)
    # a tall drawing on its own keeps its shape
    tallest = (PAGE_TALL if said else TALLEST) if panels == 1 else width * 0.9
    tall = (top - bottom) * y_scale(panel)
    return min(max(width * tall / max(right - left, 1e-9), width * 0.2), tallest)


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
        elif item.kind in ON_A_WIRE and len(item.points) == 2:
            # They stick out across their wire (painter: a box 0.3 of its length wide, a
            # plate 0.9 long ...), so one on the edge of the drawing isn't cut in half.
            (ax, ay), (bx, by) = item.points
            length = math.dist((ax, ay), (bx, by)) or 1.0
            half = length * ACROSS.get(item.kind, 0.3)
            dx, dy = -(by - ay) / length * half, (bx - ax) / length * half
            for x, y in item.points:
                xs += [x - dx, x + dx]
                ys += [y - dy, y + dy]
        elif item.kind == "ground":
            (x, y) = item.points[0]
            xs += [x - 0.3, x + 0.3]
            ys += [y - 0.5]
        elif item.kind in SOLIDS or item.kind in ROUND or item.kind == "surface":
            for x, y in outline(item):
                xs.append(x)
                ys.append(y)
        elif item.kind in ("bars", "histogram"):
            for _, low, high, height in item.bars:
                xs += [low, high]
                ys += [0.0, height]
        elif item.kind == "tree":
            for branch in placed(item.tree):
                xs += [branch.start[0], branch.at[0]]
                ys += [branch.start[1], branch.at[1]]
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
        if item.along in ("t", "theta", "xy") or item.kind == "surface":
            drawn = item.along in ("t", "theta") or (item.kind == "curve" and item.along == "xy")
            for x, y in curve_points(item) if drawn else []:
                if math.isfinite(x) and math.isfinite(y):   # (a region, fill: y >= x^2, fills
                    xs.append(x)                            # the graph: it doesn't make it bigger)
                    ys.append(y)
            continue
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


ACROSS = {"resistor": 0.15, "cell": 0.45, "battery": 0.45, "capacitor": 0.45, "lamp": 0.3, "ammeter": 0.3,
          "voltmeter": 0.3, "meter": 0.3, "motor": 0.3, "diode": 0.25, "led": 0.45, "switch": 0.35,
          "inductor": 0.2, "variable resistor": 0.35, "fuse": 0.15}    # half how far each sticks out


def curve_points(item: Item, steps: int = 400, curve: str = "") -> list[tuple[float, float]]:
    """Points along the item's y = ... (or along curve, its other one); along its
    (x(t), y(t)), its r(θ), or all its x^2 + y^2 = 4, one piece after the other."""
    if item.along in ("t", "theta", "xy") and not curve:
        return [point for run in curve_runs(item) for point in run]
    start, end = item.numbers[0], item.numbers[1]
    xs = [start + (end - start) * n / steps for n in range(steps + 1)]
    return [(x, value(curve or item.formula, x)) for x in xs]


def curve_runs(item: Item, steps: int = 600) -> list[list[Point]]:
    """The curve's pieces. y = ... is one piece (the painter cuts it where it has no
    value); x^2 + y^2 = 4 can be several, wherever it is true on the graph."""
    if item.along == "xy":
        return implicit(item.formula, item.ranges["x"], item.ranges["y"])
    if item.along not in ("t", "theta"):
        return [curve_points(item)]
    start, end = item.numbers[0], item.numbers[1]
    run = []
    for n in range(steps + 1):
        t = start + (end - start) * n / steps
        if item.along == "t":
            run.append((value(item.formula, t=t, theta=t), value(item.lower, t=t, theta=t)))
        else:                                              # r = ... for θ
            r = value(item.formula, t=t, theta=t)
            run.append((r * math.cos(t), r * math.sin(t)))
    return [run]


COMPARISON = re.compile(r"<=|>=|≤|≥|<|>")


def region(conditions: list[str], xs, ys):  # type: ignore[no-untyped-def]
    """How far inside all the conditions each point of the grid is: 0 or more where
    all are true. y >= x^2 gives y - x^2, so the edge comes out smooth, not in steps;
    0 < x < 2 (two comparisons) is just true (1) or false (-1)."""
    import numpy
    margins = None
    for condition in conditions:
        pieces = COMPARISON.split(condition)
        if len(pieces) == 2:
            bigger, smaller = pieces[::-1] if COMPARISON.search(condition)[0] in ("<=", "≤", "<") else pieces  # type: ignore[index]
            margin = grid_values(f"({bigger}) - ({smaller})", xs, ys)
        else:
            margin = numpy.where(grid_values(condition, xs, ys) > 0, 1.0, -1.0)
        margins = margin if margins is None else numpy.minimum(margins, margin)
    return margins


GRID = 300                                                 # x^2 + y^2 = 4: worked out at 300 × 300 points


@lru_cache(maxsize=64)
def implicit(formula: str, across: tuple[float, float], up: tuple[float, float]) -> list[list[Point]]:
    """Where formula = 0 on the graph, as pieces of line (contour lines, as a map's)."""
    import contourpy
    import numpy
    xs, ys = numpy.meshgrid(numpy.linspace(*across, GRID), numpy.linspace(*up, GRID))
    heights = grid_values(formula, xs, ys)
    heights = numpy.where(numpy.isfinite(heights), heights, numpy.nan)
    lines: list = contourpy.contour_generator(xs, ys, heights).lines(0.0)  # type: ignore[type-arg,assignment]
    return [[(float(x), float(y)) for x, y in line] for line in lines if len(line) > 1]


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
