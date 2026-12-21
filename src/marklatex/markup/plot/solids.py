"""Shapes in space, drawn the way a textbook draws them.

Boxes, prisms and pyramids go on the page as flat() puts their corners, with the
edges at the back dashed: an edge is hidden if both faces it joins face away from
us. Cones, cylinders and spheres are drawn upright, with their round ends as flat
ellipses (as textbooks draw them, not slanted), the back halves dashed. A surface,
z = f(x, y), is little four-sided faces, drawn from the back to the front, so the
ones in front hide the ones behind them."""
import math
from dataclasses import dataclass, field

from marklatex.markup.plot.expressions import value
from marklatex.markup.plot.parts import SLANT, Item, flat

Point = tuple[float, float]
Space = tuple[float, float, float]

TOWARD_US = (1.0, -SLANT[0], -SLANT[1])  # the way we look, reversed: flat() of it is (0, 0)

LIGHT = (0.6, 0.3, 0.75)                 # where the light comes from: in front, a little right, above

SQUASH = 0.35                            # a round end: an ellipse this much as tall as it is wide

STEPS = 72                               # points on a round end

MESH = 24                                # a surface: squares along x, and along y


@dataclass
class Solid:
    """What to draw: lines (seen, or hidden: dashed), and faces to fill, with how
    much light falls on each (0 dark to 1 bright)."""
    lines: list[tuple[list[Point], bool]] = field(default_factory=list)
    faces: list[tuple[list[Point], float]] = field(default_factory=list)


def minus(a: Space, b: Space) -> Space:
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def dot(a: Space, b: Space) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def normal(corners: list[Space]) -> Space:
    """A face's normal (Newell's way: right for any flat face, however many corners)."""
    x = y = z = 0.0
    for a, b in zip(corners, corners[1:] + corners[:1], strict=True):
        x += (a[1] - b[1]) * (a[2] + b[2])
        y += (a[2] - b[2]) * (a[0] + b[0])
        z += (a[0] - b[0]) * (a[1] + b[1])
    return x, y, z


def middle(points: list[Space]) -> Space:
    return (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points),
            sum(p[2] for p in points) / len(points))


def brightness(towards: Space) -> float:
    """How much light falls on a face that faces this way: 0.35 to 1."""
    size = math.sqrt(dot(towards, towards)) * math.sqrt(dot(LIGHT, LIGHT)) or 1.0
    return 0.35 + 0.65 * max(0.0, dot(towards, LIGHT) / size)


def polyhedron(corners: list[Space], faces: list[list[int]]) -> Solid:
    """A solid with flat faces: each face that faces us is filled; an edge is drawn
    solid if a face that faces us has it, else dashed."""
    centre = middle(corners)
    seen: dict[tuple[int, int], bool] = {}
    solid = Solid()
    for face in faces:
        points = [corners[at] for at in face]
        out = normal(points)
        if dot(out, minus(middle(points), centre)) < 0:   # pointing in: turn it round
            out = (-out[0], -out[1], -out[2])
        facing = dot(out, TOWARD_US) > 1e-9
        if facing:
            solid.faces.append(([flat(*p) for p in points], brightness(out)))
        for a, b in zip(face, face[1:] + face[:1], strict=True):
            edge = (min(a, b), max(a, b))
            seen[edge] = seen.get(edge, False) or facing
    for (a, b), facing in seen.items():
        solid.lines.append(([flat(*corners[a]), flat(*corners[b])], facing))
    return solid


def box(a: Space, b: Space) -> Solid:
    """A box from one corner to the opposite one."""
    xs, ys, zs = (sorted((a[k], b[k])) for k in range(3))
    corners = [(xs[i], ys[j], zs[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    faces = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]]
    return polyhedron(corners, faces)


def prism(base: list[Space], height: float) -> Solid:
    """A prism: its base, and the same again height higher up."""
    count = len(base)
    top = [(x, y, z + height) for x, y, z in base]
    faces = [list(range(count)), list(range(count, 2 * count))]
    faces += [[k, (k + 1) % count, count + (k + 1) % count, count + k] for k in range(count)]
    return polyhedron(base + top, faces)


def pyramid(base: list[Space], apex: Space) -> Solid:
    count = len(base)
    faces = [list(range(count))] + [[k, (k + 1) % count, count] for k in range(count)]
    return polyhedron([*base, apex], faces)


def ellipse(centre: Point, across: float, up: float, start: float, end: float) -> list[Point]:
    """Points along an ellipse, from angle start to end (radians, anticlockwise)."""
    count = max(2, round(STEPS * abs(end - start) / (2 * math.pi)) + 1)
    return [(centre[0] + across * math.cos(start + (end - start) * n / (count - 1)),
             centre[1] + up * math.sin(start + (end - start) * n / (count - 1))) for n in range(count)]


def cylinder(centre: Point, radius: float, height: float) -> Solid:
    """Upright: its bottom's front half seen, the back half dashed; its top all seen."""
    low = (centre[0], centre[1] + min(0.0, height))
    high = (centre[0], low[1] + abs(height))
    up = SQUASH * radius
    solid = Solid()
    solid.lines += [(ellipse(low, radius, up, math.pi, 2 * math.pi), True),
                    (ellipse(low, radius, up, 0, math.pi), False),
                    (ellipse(high, radius, up, 0, 2 * math.pi), True),
                    ([(low[0] - radius, low[1]), (high[0] - radius, high[1])], True),
                    ([(low[0] + radius, low[1]), (high[0] + radius, high[1])], True)]
    outline = ellipse(low, radius, up, math.pi, 2 * math.pi) + ellipse(high, radius, up, 0, math.pi)
    solid.faces.append((outline, 0.9))
    return solid


def cone(centre: Point, radius: float, height: float) -> Solid:
    """Upright, its tip height above (or below) its base's centre. Its sides touch
    the base's ellipse where a line from the tip just grazes it; the base between
    those points is seen at the front, dashed at the back (unless the tip is below:
    then we look into the base from above, and see all of it)."""
    up = SQUASH * radius
    tip = (centre[0], centre[1] + height)
    solid = Solid()
    if abs(height) <= up:                                 # so flat its tip is inside its base
        solid.lines.append((ellipse(centre, radius, up, 0, 2 * math.pi), True))
        solid.faces.append((ellipse(centre, radius, up, 0, 2 * math.pi), 0.9))
        return solid
    touch = math.asin(up / height)                       # where its sides touch the base, as an angle
    right = (centre[0] + radius * math.cos(touch), centre[1] + up * math.sin(touch))
    left = (centre[0] - radius * math.cos(touch), centre[1] + up * math.sin(touch))
    front = ellipse(centre, radius, up, math.pi - touch, 2 * math.pi + touch)
    if height > 0:
        solid.lines += [(front, True), (ellipse(centre, radius, up, touch, math.pi - touch), False)]
        solid.faces.append(([tip, *front[::-1]], 0.9))
    else:
        solid.lines.append((ellipse(centre, radius, up, 0, 2 * math.pi), True))
        back = ellipse(centre, radius, up, touch, math.pi - touch)
        solid.faces.append(([tip, *back], 0.9))
    solid.lines += [([tip, right], True), ([tip, left], True)]
    return solid


def sphere(centre: Point, radius: float) -> Solid:
    """Its outline, and its equator: the front half seen, the back half dashed."""
    up = SQUASH * radius
    solid = Solid()
    solid.lines += [(ellipse(centre, radius, radius, 0, 2 * math.pi), True),
                    (ellipse(centre, radius, up, math.pi, 2 * math.pi), True),
                    (ellipse(centre, radius, up, 0, math.pi), False)]
    solid.faces.append((ellipse(centre, radius, radius, 0, 2 * math.pi), 0.9))
    return solid


def surface(item: Item) -> Solid:
    """z = f(x, y), as little faces from the back to the front; a hole where f has no value."""
    x0, x1 = item.ranges["x"]
    y0, y1 = item.ranges.get("y", item.ranges["x"])
    xs = [x0 + (x1 - x0) * n / MESH for n in range(MESH + 1)]
    ys = [y0 + (y1 - y0) * n / MESH for n in range(MESH + 1)]
    heights = [[value(item.formula, x, y=y) for y in ys] for x in xs]
    faces = []
    for i in range(MESH):
        for j in range(MESH):
            corners = [(xs[a], ys[b], heights[a][b])
                       for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            if not all(math.isfinite(corner[2]) for corner in corners):
                continue
            out = normal(corners)
            if dot(out, TOWARD_US) < 0:                  # its underside is toward us
                out = (-out[0], -out[1], -out[2])
            faces.append((dot(middle(corners), TOWARD_US), [flat(*c) for c in corners], brightness(out)))
    faces.sort(key=lambda face: face[0])                 # the furthest first
    return Solid(faces=[(points, light) for _, points, light in faces])


def solid_of(item: Item) -> Solid:
    """The item (box:, cone: ...) as lines and faces on the page."""
    kind, numbers = item.kind, item.numbers
    if kind == "box":
        return box(item.space[0], item.space[1])
    if kind == "cube":
        x, y, z = item.space[0]
        return box((x, y, z), (x + numbers[0], y + numbers[0], z + numbers[0]))
    if kind == "prism":
        return prism(item.space, numbers[0])
    if kind == "pyramid":
        return pyramid(item.space[:-1], item.space[-1])
    if kind == "cone":
        return cone(item.points[0], numbers[0], numbers[1])
    if kind == "cylinder":
        return cylinder(item.points[0], numbers[0], numbers[1])
    if kind == "sphere":
        return sphere(item.points[0], numbers[0])
    return surface(item)


def outline(item: Item) -> list[Point]:
    """Every point the item's drawing goes through: for the size of the drawing."""
    solid = solid_of(item)
    return [p for points, _ in solid.lines for p in points] + [p for points, _ in solid.faces for p in points]
