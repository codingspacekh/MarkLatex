"""Reads a ```plot block, line by line, into Items (what to draw), in panels."""
import re

from marklatex.markup.plot.expressions import PlotError, compiled, letters, value
from marklatex.markup.plot.geometry import circle_of, construct
from marklatex.markup.plot.parts import (
    AXIS,
    AXIS_3D,
    BETWEEN,
    COLORS,
    CONDITION,
    CURVE,
    DEFINITION,
    FLAGS,
    IMPLICIT,
    KINDS,
    LABEL,
    MARKERS,
    NAME_WORD,
    NEW_LINE,
    NUMBERED,
    PAIR_OF_T,
    PHRASES,
    PLACE,
    POLAR,
    QUOTED,
    RANGE,
    ROUND,
    SIDES,
    SOLIDS,
    TEXT_KINDS,
    X_OF_T,
    Y_OF_T,
    Branch,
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
    if kind == "tree":
        read_tree(item, rest)
        return item
    if kind in ("bars", "histogram"):
        read_bars(item, rest)
        return item
    for part in split_top(with_points(rest, names, space)):
        read_part(item, part)
    return item


def options(item: Item, part: str) -> bool:
    """A colour, fill ..., values, label "..." and such: read into the item. False if
    the part is something else (a bar, a branch)."""
    words = QUOTED.sub(" ", part).split()
    if part.startswith("label") and QUOTED.search(part):
        item.labels += [(with_new_lines(text), side_name(" ".join(w for w in words if w in SIDES)))
                        for text in QUOTED.findall(part)]
        return True
    if part in COLORS or part.startswith("fill ") or (words and all(word in FLAGS for word in words)):
        read_words(item, part.split())
        return True
    return False


HISTOGRAM_CLASS = re.compile(r"^(.+?)\s+to\s+(.+?)\s*:\s*(.+)$")    # 10 to 20: 7


def read_bars(item: Item, rest: str) -> None:
    """bars: Mon 3, Tue 5, "Week 3" 2, blue, values  ->  a bar for each, at 1, 2, 3 ...
    histogram: 0 to 10: 4, 10 to 20: 7  ->  bars side by side, each as wide as its class
    (with density: as tall as its frequency density, frequency / width)."""
    for part in split_top(rest):
        if options(item, part):
            continue
        if item.kind == "histogram":
            if not (found := HISTOGRAM_CLASS.match(part)):
                raise PlotError(f'a histogram\'s classes are like "10 to 20: 7", not {part!r}')
            low, high, count = value(found[1]), value(found[2]), value(found[3])
            if high <= low:
                raise PlotError(f"a class goes from a number to a bigger one, not {part!r}")
            item.bars.append((f"{found[1]} to {found[2]}", low, high, count))
            continue
        name, _, number = part.rpartition(" ")
        if not name.strip():
            raise PlotError(f'a bar is its name, then how tall it is, like "Mon 3", not {part!r}')
        name = name.strip()
        if name.startswith('"') and name.endswith('"'):
            name = name[1:-1]
        place = len(item.bars) + 1
        item.bars.append((with_new_lines(name), place - 0.35, place + 0.35, value(number)))
    if "density" in item.flags:
        item.bars = [(name, low, high, count / (high - low)) for name, low, high, count in item.bars]


TREE_TOKEN = re.compile(r'\s*("[^"]*"|[(),]|[^\s(),"]+)')


def read_tree(item: Item, rest: str) -> None:
    """tree: A 0.3 (B 0.6, B' 0.4), A' 0.7 (B 0.2, B' 0.8), products
    Each branch is where it goes, its chance, then (the branches after it)."""
    tokens = [token for token in TREE_TOKEN.findall(rest) if token]
    at = 0

    def word() -> str:
        nonlocal at
        token = tokens[at]
        at += 1
        return with_new_lines(token[1:-1]) if token.startswith('"') else token

    def branches() -> list[Branch]:
        nonlocal at
        found = []
        while at < len(tokens) and tokens[at] not in "),":
            start = at
            branch = Branch(word())
            if at < len(tokens) and tokens[at] not in "(),":
                branch.chance = word()
            if at < len(tokens) and tokens[at] == "(":
                at += 1
                branch.after = branches()
                if at >= len(tokens) or tokens[at] != ")":
                    raise PlotError("a tree's ( has no )")
                at += 1
            if not branch.chance and not branch.after and options(item, " ".join(tokens[start:at])):
                pass                                       # a colour, products ...
            else:
                found.append(branch)
            if at < len(tokens) and tokens[at] == ",":
                at += 1
        return found

    item.tree = branches()
    if at < len(tokens):
        raise PlotError(f"don't understand {' '.join(tokens[at:])!r} in the tree")
    if not item.tree:
        raise PlotError('a tree is its branches, like: tree: A 0.3 (B 0.6, B\' 0.4), A\' 0.7')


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
    if item.kind == "axes" and part == "exact":           # axes: ..., exact: not past their range
        item.words.append("exact")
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
    if read_curve(item, part):
        return
    groups, words = bracketed(part)
    for group in groups:
        found, error = point(group)
        item.points.append(found)
        item.errors.append(error)
        if (place := space_point(group)) is not None:     # (x, y, z): a box needs it in space
            item.space.append(place)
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


SURFACE = re.compile(r"^z\s*=\s*(.+?)\s+for\s+x\s+from\s+(.+?)\s+to\s+(.+)$")


def read_curve(item: Item, part: str) -> bool:
    """The curves that aren't y = ... for x: (cos t, sin t) for t from 0 to 2pi;
    x = 2 cos t, y = sin t for t ...; r = 1 + cos θ for θ ...; x^2 + y^2 = 4;
    a region, fill: y >= x^2; a surface, z = ... for x from a to b, y from c to d.
    False if the part is none of them."""
    if item.kind in ("curve", "fill") and (found := POLAR.match(part)):
        item.along, item.formula = "theta", found[1]
        item.numbers += [value(found[2]), value(found[3])]
        return True
    if item.kind in ("curve", "fill") and (found := PAIR_OF_T.match(part)):
        pair = split_top(found[1])
        if len(pair) != 2:
            raise PlotError(f"a curve of t is (x, y) for t from a to b, not {part!r}")
        item.along, item.formula, item.lower = "t", pair[0], pair[1]
        item.numbers += [value(found[2]), value(found[3])]
        return True
    if item.kind in ("curve", "fill") and (found := X_OF_T.match(part)) and " for " not in part:
        item.along, item.formula = "t", found[1]            # its y = ... for t ... comes next
        return True
    if item.along == "t" and not item.lower and (found := Y_OF_T.match(part)):
        item.lower = found[1]
        item.numbers += [value(found[2]), value(found[3])]
        return True
    if item.kind == "surface":
        if found := SURFACE.match(part):
            item.formula = found[1]
            item.ranges["x"] = (value(found[2]), value(found[3]))
            return True
        if found := RANGE.fullmatch(part):
            item.ranges[found[1]] = (value(found[2]), value(found[3]))
            return True
        return False
    if '"' in part:
        return False
    if item.kind == "fill" and CONDITION.search(part):    # fill: y >= x^2 - 2, x + y <= 4
        compiled(part, ("x", "y"))
        item.along = "xy"
        item.conditions.append(part)
        return True
    if item.kind == "curve" and (found := IMPLICIT.match(part)) and "for" not in part.split():
        left, right = found[1].strip(), found[2].strip()
        if left == "y" and "y" not in letters(right):      # y = x^2: across the whole graph
            item.along, item.formula = "x", right
        else:
            item.along, item.formula = "xy", f"({left}) - ({right})"
        return True
    return False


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
        if line.strip().lower() == "frame":                # a thin box round the drawing
            line = "frame:"
        try:
            if (found := DEFINITION.match(line)) and ":" not in found[1]:
                define(found[1], found[2], names, space)   # A = (0, 0)
                continue
            item = read_line(line, names, space)
            check(item)
        except PlotError as problem:
            words = str(problem).replace("\\\\", "\\")     # as typed: !r doubles each back-slash
            problems.append(f"line {number}: {words}")
            continue
        if item.kind == "panel":                           # a new panel starts here
            if panels[-1].items or panels[-1].title:
                panels.append(Panel())
            panels[-1].title = item.text
        elif item.kind != "panels":
            panels[-1].items.append(item)
    for panel in panels:
        fitted(panel)
    return [panel for panel in panels if panel.items], problems


WINDOW = (-10.0, 10.0)                                     # a curve with no x from ...: this much


def fitted(panel: Panel) -> None:
    """What some lines need from the rest of their panel. y = x^2 and x^2 + y^2 = 4 go
    across the graph (axes: ..., x from -3 to 3, or -10 to 10); two bars: lines share
    each place, side by side."""
    ranges = {axis: span for item in panel.items if item.kind == "axes" for axis, span in item.ranges.items()}
    for item in panel.items:
        if item.along == "x" and not item.numbers:
            item.numbers += list(ranges.get("x", WINDOW))
        elif item.along == "xy" and item.kind == "curve":
            item.ranges = {"x": ranges.get("x", WINDOW), "y": ranges.get("y", WINDOW)}
    charts = [item for item in panel.items if item.kind == "bars"]
    for number, item in enumerate(charts):
        if len(charts) > 1:
            wide = 0.7 / len(charts)
            item.bars = [(name, low + number * wide, low + (number + 1) * wide, height)
                         for name, low, _, height in item.bars]


def check(item: Item) -> None:
    least, most = KINDS[item.kind]
    if not least <= len(item.points) <= most:
        wanted = least if least == most else f"{least} or more"
        raise PlotError(f"{item.kind} needs {wanted} points, not {len(item.points)}")
    if item.kind == "curve" and not item.formula:
        raise PlotError('a curve is "y = ... for x from a to b"')
    if item.along == "t" and not item.lower:
        raise PlotError('a curve of t is "x = ..., y = ... for t from a to b"')
    if item.kind == "surface" and not item.formula:
        raise PlotError('a surface is "z = ... for x from a to b, y from c to d"')
    if item.kind in SOLIDS and len(item.space) != len(item.points):
        raise PlotError(f"a {item.kind}'s corners are points in space, like (0, 0, 0)")
    if item.kind == "cube" and len(item.numbers) != 1:
        raise PlotError("a cube is a corner and its side: cube: (0, 0, 0), side 2")
    if item.kind == "prism" and len(item.numbers) != 1:
        raise PlotError("a prism is the corners of its base and its height: "
                        "prism: (0, 0, 0) (3, 0, 0) (0, 2, 0), height 4")
    if item.kind in ROUND and len(item.numbers) != (1 if item.kind == "sphere" else 2):
        raise PlotError(f"a {item.kind} is its centre, radius and height: "
                        f"{item.kind}: (0, 0, 0), radius 2" + ("" if item.kind == "sphere" else ", height 3"))
    if item.kind == "fill" and not item.formula and not item.conditions and len(item.points) < 3:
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
    allowed = {"t": ("t", "theta"), "theta": ("t", "theta"), "xy": ("x", "y")}.get(item.along, ("x",))
    if item.kind == "surface":
        allowed = ("x", "y")
    for curve in (item.formula, item.lower):
        if curve:
            compiled(curve, allowed)                       # a bad formula is found now
    if item.kind in ("bars", "histogram") and not item.bars:
        raise PlotError(f"{item.kind}: give its bars, like: bars: Mon 3, Tue 5")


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
