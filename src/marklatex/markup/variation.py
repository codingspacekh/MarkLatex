"""A table of variations, from a ```variation block: the x row, sign rows, and rows
where the function goes up and down, with slanting arrows between its values.

    ```variation
    x: -\\infty, 0, 2, +\\infty
    f'(x): +, 0, -, 0, +
    f(x): -\\infty, 4, 0, +\\infty
    ```

The first row holds the values of x. A sign row has a sign between each two of
them (+ or -), and, if it says so, something at each value too: 0, || (two bars:
f has no value there), | (a dotted line down the row) or 0| (both). So with 4 values of x it holds
3 signs; or 7 things, like "||, -, 0, +, 0, -, "; or 5, leaving out the first and
last. A row of the function holds a value at each x, written high or low: where f
goes up, the arrow rises, so the value after it is high. The signs come from the
sign row above it, or the row says them itself: "f(x): 3, ↘, 1, ↗, +\\infty".
"a || b" is a value on each side of two bars: f has no value there, like
"-\\infty || +\\infty" at an asymptote. "through 2" is a value on the way: one arrow
goes through it. The line "ends: close" puts the first and last values at the table's sides.

The table is not drawn here: it is turned into a ```plot drawing (to_plot), of
lines, words and arrows, which markup/plot/ draws in the preview, web page and PDF.
"""
import re
from dataclasses import dataclass

from marklatex.markup.khmer import has_khmer

ROW = re.compile(r"^\s*([^:]+?)\s*:\s*(.*)$")
SIGNS = {"+", "-", "0", "||", "|", "0|", ""}
UP, DOWN = {"↗", "/", "up", r"\nearrow"}, {"↘", "\\", "down", r"\searrow"}
ZERO_LINE = re.compile(r"^0\s*\|$")                       # "0 |", "0|": 0 on a dotted line
THROUGH = re.compile(r"^through\s+(?=\S)", re.IGNORECASE)   # "through 2": the arrow goes on
ENDS = re.compile(r"^\s*ends\s*:\s*close\s*$", re.IGNORECASE)
PASS_ON = re.compile(r"^\s*(width|height|font|place|align)\s*:", re.IGNORECASE)   # the drawing's own lines

LABEL_WIDTH = 2.2          # the units of the drawing: the column of names is this wide,
SPACE = 2.6                # each x this far from the next,
EDGE = 1.0                 # the first and last this far in from the table's sides,
ROW_HEIGHT = 0.9           # a row of x or of signs this tall,
VARY_HEIGHT = 2.0          # and a row of a function this tall
CM = 0.77                  # cm for each unit, when the block says no width:
FONT = 11                  # points, when the block says no font:
FRACTION_CM = {"small": 0.95, "big": 1.35}   # how tall a \\frac is in 11 points, and a \\dfrac, with
                           # a little room over and under it


@dataclass
class Row:
    name: str
    cells: list[str]


def split_cells(text: str) -> list[str]:
    """The cells of a row, split at its commas, but not at a comma inside { } or ( ),
    like \\frac{1}{2} or (1, 2)."""
    cells, depth, start = [], 0, 0
    for at, letter in enumerate(text):
        if letter in "{([":
            depth += 1
        elif letter in "})]" and depth:
            depth -= 1
        elif letter == "," and depth == 0:
            cells.append(text[start:at].strip())
            start = at + 1
    cells.append(text[start:].strip())
    return cells


def maths(text: str) -> str:
    """A value as the drawing writes it: as a formula, unless it has words or $ already."""
    text = text.strip()
    if not text or "$" in text or has_khmer(text):
        return text.replace('"', "'")
    return f"${text}$".replace('"', "'")


def tall(texts: list[str]) -> float:
    """How tall the tallest of these is in 11 points (cm), if it has a fraction; else 0."""
    words = " ".join(texts)
    if re.search(r"\\(?:dfrac|cfrac|displaystyle|begin)(?![a-zA-Z])", words):
        return FRACTION_CM["big"]
    return FRACTION_CM["small"] if re.search(r"\\(?:frac|tfrac|binom)(?![a-zA-Z])", words) else 0.0


def scale_of(extra: list[str], right: float) -> tuple[float, float]:
    """(cm for each unit, how big the letters are next to 11 points), from the block's own
    width: and font:."""
    said = {}
    for line in extra:
        name, _, number = line.partition(":")
        try:
            said[name.strip().lower()] = float(number)
        except ValueError:                                 # place: right
            continue
    return max(said.get("width", right * CM), 1.0) / right, said.get("font", FONT) / FONT


def is_signs(cells: list[str], count: int) -> bool:
    return len(cells) in (count - 1, 2 * count - 3, 2 * count - 1) and all(cell in SIGNS for cell in cells)


def slots(cells: list[str], count: int) -> tuple[list[str], list[str]]:
    """A sign row's cells: (what is at each x, the signs between them). It may leave out
    what is at the first and last x (+, 0, -), or say only the signs (+, -)."""
    if len(cells) == count - 1:
        return [""] * count, cells
    if len(cells) == 2 * count - 3:
        return ["", *cells[1::2], ""], cells[0::2]
    return cells[0::2], cells[1::2]


def directions(cells: list[str], count: int) -> list[str] | None:
    """The way a function goes between each two x: "up", "down" or "", from its own
    arrows (f(x): 3, ↘, 1, ↗, 4) or None if it has none."""
    if len(cells) != 2 * count - 1:
        return None
    between = cells[1::2]
    if not all(cell in UP or cell in DOWN for cell in between):
        return None
    return ["up" if cell in UP else "down" for cell in between]


def signs_between(cells: list[str], count: int) -> list[str]:
    """The sign row's signs between each two x."""
    between = slots(cells, count)[1]
    return ["up" if cell == "+" else "down" if cell == "-" else "" for cell in between]


def level(before: str, after: str) -> str:
    """Where a value goes in its row: "high", "low" or "middle", from the way the
    function comes to it (before) and leaves it (after)."""
    if before == "up" or after == "down":
        return "high" if not (before == "down" or after == "up") else "middle"
    if before == "down" or after == "up":
        return "low"
    return "middle"


def to_plot(source: str) -> str:
    """The ```plot drawing of a ```variation block."""
    rows, extra, problems = [], [], []
    framed = close = False
    for line in source.split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if PASS_ON.match(line):
            extra.append(line.strip())
        elif line.strip().lower() == "frame":              # a line all round the table
            framed = True
        elif ENDS.match(line):                             # the ends' values at the table's sides
            close = True
        elif found := ROW.match(line):
            cells = [ZERO_LINE.sub("0|", cell) for cell in split_cells(found[2])]
            rows.append(Row(found[1], cells))
        else:
            problems.append(f"can't read {line.strip()}: a row is name: values")
    if not rows:
        return 'caption: "variation: no rows"'
    xs = rows[0].cells
    count = len(xs)
    first, last = (end_room(rows, count, end) if close else EDGE for end in (0, -1))
    places = [LABEL_WIDTH + first + SPACE * n for n in range(count)]
    right = places[-1] + last
    lines: list[str] = []
    unit, letters = scale_of(extra, right)
    heights: list[float] = []
    rooms: list[float] = []                                # from a row's lines to its values' middles
    for n, row in enumerate(rows):
        one_line = n == 0 or is_signs(row.cells, count)
        inside = 0.0 if is_signs(row.cells, count) else tall(row.cells) * letters / unit
        name = tall([row.name]) * letters / unit
        signs_height = ROW_HEIGHT * 1.35 if n and "0|" in row.cells else ROW_HEIGHT   # (room for the dots)
        heights.append(max(signs_height, name, inside) if one_line
                       else max(VARY_HEIGHT + 2 * max(0.0, inside - 0.8), name))
        rooms.append(max(0.4, inside / 2))
    top = 0.0
    signs: list[str] = []
    for n, (row, height, room) in enumerate(zip(rows, heights, rooms, strict=True)):
        bottom = top - height
        middle = (top + bottom) / 2
        lines.append(f'text: ({LABEL_WIDTH / 2:g}, {middle:g}) "{maths(row.name)}"')
        if n == 0:
            for x, cell in zip(places, xs, strict=True):
                lines.append(f'text: ({x:g}, {middle:g}) "{maths(cell)}"')
        elif is_signs(row.cells, count):
            lines += sign_row(row.cells, places, top, bottom)
            signs = signs_between(row.cells, count)
        elif len(row.cells) in (count, 2 * count - 1):
            ways = directions(row.cells, count) or signs
            values = row.cells if len(row.cells) == count else row.cells[0::2]
            lines += function_row(values, ways, places, top, bottom, room)
        else:
            problems.append(f"the row {row.name} has {len(row.cells)} values, but x has {count}")
        if n < len(rows) - 1:                              # a line under each row but the last
            lines.append(f"line: (0, {bottom:g}) ({right:g}, {bottom:g})")
        top = bottom
    lines.append(f"line: ({LABEL_WIDTH:g}, 0) ({LABEL_WIDTH:g}, {top:g})")     # names | values
    if framed:
        lines.append(f"rect: (0, 0) ({right:g}, {top:g})")
    if not any(line.lower().startswith("width") for line in extra):
        extra.append(f"width: {right * CM:.1f}")
    if not any(line.lower().startswith("font") for line in extra):
        extra.append(f"font: {FONT}")
    lines += extra
    lines += ['caption: "variation: ' + problem.replace('"', "'") + '", red' for problem in problems]
    return "\n".join(lines)


def end_room(rows: list[Row], count: int, end: int) -> float:
    """ends: close: how far the first (end 0) or last (-1) x is from the table's side, so
    the widest value there just fits beside it."""
    cells = [row.cells[end] for row in rows if len(row.cells) in (count, 2 * count - 1)]
    return max([half(cell.replace("||", "")) for cell in cells] or [0.0]) + 0.15


def bars(x: float, top: float, bottom: float) -> list[str]:
    """Two lines down a row, close together: the function has no value at x."""
    return [f"line: ({x + side:g}, {top:g}) ({x + side:g}, {bottom:g})" for side in (-0.08, 0.08)]


def sign_row(cells: list[str], places: list[float], top: float, bottom: float) -> list[str]:
    middle = (top + bottom) / 2
    lines = []
    at_x, between = slots(cells, len(places))
    for x, cell in zip(places, at_x, strict=True):
        if cell in ("0", "0|"):
            lines.append(f'text: ({x:g}, {middle:g}) "$0$"')
        if cell == "0|":                                   # over the 0, and under it
            lines += [f"line: ({x:g}, {start:g}) ({x:g}, {end:g}), dotted"
                      for start, end in ((top, middle + 0.24), (middle - 0.24, bottom))]
        elif cell == "||":
            lines += bars(x, top, bottom)
        elif cell == "|":
            lines.append(f"line: ({x:g}, {top:g}) ({x:g}, {bottom:g}), dotted")
    for x, sign in zip(places, between, strict=False):
        if sign in ("+", "-"):
            lines.append(f'text: ({x + SPACE / 2:g}, {middle:g}) "${sign}$"')
    return lines


def function_row(values: list[str], ways: list[str], places: list[float], top: float,
                 bottom: float, room: float = 0.4) -> list[str]:
    """The values, high or low (room in from the row's lines), and an arrow from each to the next."""
    ways = ways + [""] * (len(places) - 1 - len(ways))
    heights = {"high": top - room, "low": bottom + room, "middle": (top + bottom) / 2}
    lines = []
    ends = []                                              # (the left side's, the right side's) place
    passed = [bool(THROUGH.match(cell)) for cell in values]
    values = [THROUGH.sub("", cell) for cell in values]
    for n, (x, cell) in enumerate(zip(places, values, strict=True)):
        before = ways[n - 1] if n > 0 else ""
        after = ways[n] if n < len(ways) else ""
        if "||" in cell:                                   # a || b: a value each side of two bars
            left_value, _, right_value = (part.strip() for part in cell.partition("||"))
            lines += bars(x, top, bottom)
            left_y, right_y = heights[level(before, "")], heights[level("", after)]
            left_half, right_half = half(left_value), half(right_value)
            left_x, right_x = x - BESIDE_BARS - left_half, x + BESIDE_BARS + right_half
            if left_value:                                 # its words end at the bars,
                lines.append(f'text: ({left_x:g}, {left_y:g}) "{maths(left_value)}"')
            if right_value:                                # or start at them
                lines.append(f'text: ({right_x:g}, {right_y:g}) "{maths(right_value)}"')
            ends.append(((left_x, left_y, left_half), (right_x, right_y, right_half)))
        else:
            y = heights[level(before, after)]
            if cell:
                lines.append(f'text: ({x:g}, {y:g}) "{maths(cell)}"')
            ends.append(((x, y, half(cell)), (x, y, half(cell))))
    for n, way in enumerate(ways):
        if not way:
            continue
        (start_x, start_y, start_half), (end_x, end_y, end_half) = ends[n][1], ends[n + 1][0]
        kind = "line" if passed[n + 1] else "arrow"        # through 2: its head is after the 2
        lines.append(f"{kind}: ({start_x + start_half + 0.12:g}, {nudge(start_y, top, bottom):g}) "
                     f"({end_x - end_half - 0.12:g}, {nudge(end_y, top, bottom):g})")
    return lines


LETTER = 0.42              # about how wide a letter of an 11 point value is, in the drawing's units
BESIDE_BARS = 0.25         # from the bars to a value beside them


def seen(value: str) -> int:
    """About how many letters a value shows: \\infty is one (∞), { } none."""
    return len(re.sub(r"\\[a-zA-Z]+", "x", value).replace("{", "").replace("}", "").replace(" ", "")
               .replace("$", ""))


def half(value: str) -> float:
    """Half a value's width: an arrow starts or stops just past it."""
    return LETTER * seen(value) / 2


def nudge(y: float, top: float, bottom: float) -> float:
    """An arrow ends a little inside the row from a high or low value."""
    if y > (top + bottom) / 2:
        return y - 0.15
    if y < (top + bottom) / 2:
        return y + 0.15
    return y
