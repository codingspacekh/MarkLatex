"""Points worked out from others (M = midpoint A B, the foot of a height, where
two lines meet ...), and the circles and arcs a drawing has."""
import math
import re

from markdown_notes.markup.plot.expressions import PlotError, value
from markdown_notes.markup.plot.parts import Item, bracketed, degrees, point, split_top

# ---------------------------------------------------------------- named points

Point = tuple[float, float]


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


def radius(item: Item) -> float:
    return item.numbers[0] if item.numbers else 1.0
