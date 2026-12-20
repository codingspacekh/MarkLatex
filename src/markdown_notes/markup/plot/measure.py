"""How big a drawing is (bounds), which way things point, and where labels go
so they don't sit on the lines."""
import math

from markdown_notes.markup.plot.expressions import value
from markdown_notes.markup.plot.geometry import Point, arc_points, circle_of, radius
from markdown_notes.markup.plot.parts import Item, Panel, flat

TALLEST = 2.6                                              # inches: a drawing narrows to stay below it


def is_graph(panel: Panel) -> bool:
    return any(item.kind == "axes" for item in panel.items)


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


def panel_height(panel: Panel, width: float, panels: int) -> float:
    """A graph is half as tall as it is wide; a drawing keeps its own shape."""
    if not keeps_shape(panel):
        return width * (0.5 if panels == 1 else 0.8)
    left, right, bottom, top = bounds(panel.items)
    tallest = TALLEST if panels == 1 else width * 0.9          # a tall drawing on its own keeps its shape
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
        elif item.kind in ("resistor", "cell") and len(item.points) == 2:
            # They stick out across their wire (painter: a box 0.3 of its length wide, a
            # plate 0.9 long), so one on the edge of the drawing isn't cut in half.
            (ax, ay), (bx, by) = item.points
            length = math.dist((ax, ay), (bx, by)) or 1.0
            half = length * (0.15 if item.kind == "resistor" else 0.45)
            dx, dy = -(by - ay) / length * half, (bx - ax) / length * half
            for x, y in item.points:
                xs += [x - dx, x + dx]
                ys += [y - dy, y + dy]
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
