"""Reads a ```plot block, line by line, into Items (what to draw), in panels."""
import re

from markdown_notes.markup.plot.expressions import PlotError, compiled, value
from markdown_notes.markup.plot.geometry import circle_of, construct
from markdown_notes.markup.plot.parts import (
    AXIS,
    AXIS_3D,
    BETWEEN,
    COLORS,
    CURVE,
    DEFINITION,
    FLAGS,
    KINDS,
    LABEL,
    MARKERS,
    NAME_WORD,
    NEW_LINE,
    NUMBERED,
    PHRASES,
    PLACE,
    QUOTED,
    RANGE,
    SIDES,
    TEXT_KINDS,
    Item,
    Names,
    Panel,
    Space,
    bracketed,
    color_name,
    degrees,
    point,
    projections,
    side_name,
    space_point,
    split_top,
    unknown,
    with_points,
)


def read_line(line: str, names: Names | None = None, space: Space | None = None) -> Item:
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
    if kind == "projections":
        read_projections(item, rest, names, space or {})
        return item
    for part in split_top(with_points(rest, names)):
        read_part(item, part)
    return item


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


def read_projections(item: Item, rest: str, names: Names, space: Space) -> None:
    """projections: A B, (1, 2, 3), red  ->  dashed lines from each point to the axes.
    A point named with (x, y, z) is in space, so its lines go the way of the 3-D axes."""
    for part in split_top(rest):
        if part.startswith("(") and part.endswith(")"):
            place = space_point(part[1:-1])
            item.points += projections(place if place is not None else point(part[1:-1])[0])
        elif all(word in names for word in part.split()):
            for name in part.split():
                item.points += projections(space.get(name) or names[name])
        elif NAME_WORD.fullmatch(part) and part not in COLORS and part not in FLAGS:
            raise unknown(part)                            # one word, and not a point's name
        else:
            read_part(item, part)                          # a colour, dotted ...
    if not item.flags & {"dashed", "dotted"}:
        item.flags.add("dashed")
    item.color = item.color or "grey"
    item.errors = [0.0] * len(item.points)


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
        if part == "numbers":                              # a number at each step on each axis
            item.flags.add("numbers")
        elif axis := AXIS_3D.fullmatch(part):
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
        item.words.append(words[0])                        # (every 0.1 by 0.5: squared paper's
        apart = " to " if words[0] != "every" else " by "  # step along x, then up y)
        item.numbers += [value(number) for number in " ".join(words[1:]).split(apart)]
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


def read(source: str) -> tuple[list[Panel], list[str]]:
    """The block's panels, and its problems: the lines that can't be drawn, and why."""
    panels, problems = [Panel()], []
    names: Names = {}
    space: Space = {}                                      # and where those in space are
    for number, line in enumerate(source.split("\n"), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        try:
            if (found := DEFINITION.match(line)) and ":" not in found[1]:
                define(found[1], found[2], names, space)   # A = (0, 0)
                continue
            item = read_line(line, names, space)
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


def define(left: str, right: str, names: Names, space: Space | None = None) -> None:
    """A = (1, 2), M = midpoint A B, S, T = tangents from P to circle O radius 5 ...
    A = (1, 2, 3) is in space: it is drawn where flat() puts it, and kept in space too."""
    targets = [name.strip() for name in left.split(",")]
    bare = right.strip()
    if space is not None and len(targets) == 1 and bare.startswith("(") and bare.endswith(")"):
        try:
            place = space_point(bare[1:-1])
        except PlotError:
            place = None
        if place is not None:
            space[targets[0]] = place
        else:
            space.pop(targets[0], None)
    found = construct(with_points(right, names), right.strip())
    if len(found) < len(targets):                          # fewer names: the first point(s)
        raise PlotError(f"{right.strip()!r} gives {len(found)} point(s), not {len(targets)}")
    names.update(zip(targets, found[:len(targets)], strict=True))
