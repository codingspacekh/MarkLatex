"""Lays a table out for the preview, as lines of text with tabs between the cells.

    | Name   | Notes                         |        \tName\tNotes\t
    |--------|-------------------------------|  ->    \tDara\tCame early, asked\t
    | Dara   | Came early, asked good things |        \t\tgood things\t

The preview puts a tab stop where each column starts, so the cells line up. When the
table is wider than the preview, the columns get narrower and long cells take more than
one line, like on a web page. A word too long for its column is cut into pieces.

It only needs measure(text) -> pixels, so it is plain Python and can be tested
without a window (the tests say every letter is 10 pixels wide). A formula is a
picture, not letters: measure_math(latex) -> pixels says how wide it is drawn, and
a formula is never cut or wrapped. measure_picture(run) says the same of a picture, which is
made smaller if its column is too narrow.
"""
import re
from collections.abc import Callable
from typing import TypeVar

from marklatex.markup.grid import arrange, in_order
from marklatex.markup.latex.table_spans import Cell
from marklatex.markup.rich_text import BLOCK_LOOK, PICTURE, SHAPE, Run, Table
from marklatex.markup.styles import Look

Measure = Callable[[str], int]
C = TypeVar("C")                # a cell: its words, or its runs
GAP = 24                        # pixels between two columns
PAD = 10                        # pixels before the first column and after the last
WORD = re.compile(r"\S+\s*|\s+")  # a word with the spaces after it


def lay_out(table: Table, room: int | None, measure: Measure,
            measure_math: Measure | None = None,
            measure_picture: "Size | None" = None) -> tuple[list[Run], list[int | str]]:
    """The table's runs (lines, tabs between the cells) and its tab stops.
    room is how many pixels wide it may be; None means as wide as it likes."""
    size = run_size(measure, measure_math, measure_picture)
    if table.plain and room:                             # a ::: grid: fewer columns, if need be
        share = (room - 2 * PAD - GAP * (len(table.align) - 1)) // len(table.align)
        answers = [[smaller(run, share, size) for run in cell] for cell in in_order(table.rows, table.down)]
        rows = grid_rows(answers, [cell_width(cell, size) for cell in answers], room - 2 * PAD, GAP,
                         len(table.align), [], table.down)
        table = Table(rows, [table.align[0]] * len(rows[0]), plain=True)
    places = table.places or [[Cell("", column) for column in range(len(row))] for row in table.rows]
    natural, least = [0] * len(table.align), [0] * len(table.align)
    for row, placed in zip(table.rows, places, strict=True):    # each column: its widest cell
        for cell, place in zip(row, placed, strict=True):
            if place.columns == 1:
                natural[place.column] = max(natural[place.column], cell_width(cell, size))
                least[place.column] = max(least[place.column], longest_word(cell, size))
    for row, placed in zip(table.rows, places, strict=True):    # ... and room for one across columns
        for cell, place in zip(row, placed, strict=True):
            taken = range(place.column, place.column + place.columns)
            for sizes, need in ((natural, cell_width(cell, size)), (least, longest_word(cell, size))):
                short = need - sum(sizes[column] for column in taken) - GAP * (place.columns - 1)
                for column in taken if place.columns > 1 else ():
                    sizes[column] += -(-max(short, 0) // place.columns)
    space = None if room is None else room - 2 * PAD - GAP * (len(natural) - 1)
    widths = column_widths(natural, least, space)
    if table.plain and space and (shares := grid_widths(natural, space)):   # a ::: grid: spread out
        widths = shares
    runs = []
    for number, (row, placed) in enumerate(zip(table.rows, places, strict=True)):
        base = "th" if number == 0 and table.header and not table.plain else "td"   # the header, or the body
        shade: tuple[str, ...] = ("stripe",) if number and number % 2 == 0 and not table.plain else ()
        if table.look and (own_look := row_look(table.look, number, base == "th", table.header)):
            shade = (BLOCK_LOOK + own_look.written(),)
        if behind := next((place.row_fill for place in placed if place.row_fill), ""):    # \\rowcolor
            shade = (*shade, f"{BLOCK_LOOK}background: {behind}")
        if table.places and [place.columns for place in placed] != [1] * len(table.align):
            shade += (STOPS + ",".join(map(str, row_stops(placed, widths, table.align))),)   # its own stops
        cells = [wrap(cell, span_width(place, widths), size) for cell, place in zip(row, placed, strict=True)]
        height = max(1, *(len(lines) for lines in cells))
        for line in range(height):
            # Space above a row's first line and below its last, so the shading has some room.
            edge = (("row_top",) if line == 0 else ()) + (("row_bottom",) if line == height - 1 else ())
            tags = (base,) + shade + edge
            for lines in cells:
                runs.append(Run("\t", tags))
                if line < len(lines):
                    runs += [Run(run.text, run.tags + shade + edge, run.target) for run in lines[line]]
            runs.append(Run("\t", tags))               # up to the right side, so the shading is even
            own = tuple(tag for tag in shade if tag.startswith(STOPS))
            runs.append(Run("\n", ("td",) + edge + own))   # td, not th: th is shaded, and this mustn't be
    return runs, tab_stops(widths, table.align)


def row_look(look: Look, number: int, header: bool, headed: bool) -> Look:
    """The colours of one row, as the table's style says (table { stripe: pale blue })."""
    if header:
        said = {"color": look.get("header-color") or look.get("color"),
                "background": look.get("header-background")}
    else:
        stripe = look.get("stripe") if number % 2 == (0 if headed else 1) else ""
        said = {"color": look.get("color"), "background": stripe or look.get("background")}
    said |= {name: look.get(name) for name in ("font", "khmer-font", "size")}
    return Look(tuple((name, value) for name, value in said.items() if value))


def grid_rows(cells: list[C], sizes: list[int], room: int, gap: int, columns: int, blank: C,
              down: bool = False) -> list[list[C]]:
    """A grid's answers (cells, one after another, and how wide each is) in as many columns,
    up to columns, as fit in room: on a narrow page, 5 answers may go 3 and 2. down: they
    go down each column."""
    while cells and not cells[-1]:                     # the blanks that filled the last row
        cells, sizes = cells[:-1], sizes[:-1]
    count = max(1, min(columns, len(cells)))
    while count > 1 and sum(map(max, zip(*arrange(sizes, count, 0, down), strict=True))) \
            + gap * (count - 1) > room:
        count -= 1
    return arrange(cells, count, blank, down) or [[blank]]


def grid_widths(natural: list[int], space: int) -> list[int] | None:
    """A grid's columns share the space equally, like answers A to E on a test. A
    column wider than its share keeps its own width, and the others share the rest.
    None if they don't fit at all."""
    if sum(natural) > space:
        return None
    wide: set[int] = set()
    while True:
        rest = space - sum(natural[c] for c in wide)
        share = rest // (len(natural) - len(wide))
        more = {c for c, width in enumerate(natural) if width > share} - wide
        if not more:
            return [natural[c] if c in wide else share for c in range(len(natural))]
        wide |= more


def column_widths(natural: list[int], least: list[int], space: int | None) -> list[int]:
    """How wide each column is.

    natural: wide enough for every cell on one line.  least: for its longest word.
    If the natural widths don't fit, every column gets its least width, and the
    space left over is shared out by how much more each one wanted. If even the least
    widths don't fit, they all shrink (and long words are cut, see wrap)."""
    if space is None or sum(natural) <= space:
        return natural
    least = fair_least(least, space)
    if sum(least) >= space:
        return [max(1, width * space // sum(least)) for width in least]
    extra = space - sum(least)
    wanted = [n - m for n, m in zip(natural, least, strict=True)]
    return [m + extra * w // sum(wanted) for m, w in zip(least, wanted, strict=True)]


def fair_least(least: list[int], space: int) -> list[int]:
    """One very long word (like a web address) mustn't squeeze the other columns
    until their words break. Columns that need no more than an even share keep what
    they need; the rest of the space is shared by the columns with long words."""
    share = space // len(least)
    small = [width for width in least if width <= share]
    if len(small) == len(least):
        return least
    rest = (space - sum(small)) // (len(least) - len(small))
    return [width if width <= share else min(width, rest) for width in least]


# A row with cells across columns, or under one down rows, has tab stops of its own: one
# for each of its cells. Its runs have a tag that says where: "stops:10,left,124,center,..."
STOPS = "stops:"


def span_width(place: Cell, widths: list[int]) -> int:
    """How wide a cell is: its columns, with the gaps between them."""
    return sum(widths[place.column:place.column + place.columns]) + GAP * (place.columns - 1)


def row_stops(places: list[Cell], widths: list[int], align: list[str]) -> list[int | str]:
    """The tab stops of a row whose cells are at these places (each across its columns)."""
    stops: list[int | str] = []
    for place in places:
        x = PAD + sum(widths[:place.column]) + GAP * place.column
        width = span_width(place, widths)
        side = place.align or align[place.column]
        if side == "right":
            stops += [x + width, "right"]
        elif side == "center":
            stops += [x + width // 2, "center"]
        else:
            stops += [x, "left"]
    return stops + [PAD + sum(widths) + GAP * (len(widths) - 1) + PAD, "left"]


def tab_stops(widths: list[int], align: list[str]) -> list[int | str]:
    """Where each column's tab stop goes, for tkinter's "tabs" option.

    A column that lines up left has its stop at its left side, "right" at its right
    side and "center" in the middle. The last stop is the table's right side.

        tab_stops([40, 50], ["", "right"])  ->  [10, "left", 124, "right", 134, "left"]"""
    stops: list[int | str] = []
    x = PAD
    for width, side in zip(widths, align, strict=True):
        if side == "right":
            stops += [x + width, "right"]
        elif side == "center":
            stops += [x + width // 2, "center"]
        else:
            stops += [x, "left"]
        x += width + GAP
    return stops + [x - GAP + PAD, "left"]


Size = Callable[[Run], int]


def run_size(measure: Measure, measure_math: Measure | None = None,
             measure_picture: Size | None = None) -> Size:
    """How wide a run is drawn: a formula by its picture, words by their letters."""
    def size(run: Run) -> int:
        if "image" in run.tags and measure_picture is not None:
            fitted = next((tag for tag in run.tags if tag.startswith(FITTED)), None)
            return int(fitted[len(FITTED):]) if fitted else measure_picture(run)
        if "math" in run.tags and measure_math is not None:
            return measure_math(run.text)
        if any(tag.startswith(SHAPE) for tag in run.tags):     # (a circle round it: about so much more)
            return measure(run.text) + 2 * measure("0")
        return measure(run.text)
    return size


FITTED = PICTURE + "="          # a picture made smaller to fit its column: "picture:=120" (pixels)
PICTURE_LEAST = 60              # pixels: a table too wide makes its pictures smaller, down to this


def is_drawn(run: Run) -> bool:
    """True for a formula or a picture: not letters, and never cut."""
    return "math" in run.tags or "image" in run.tags


def is_break(run: Run) -> bool:
    """True where a line of the cell ended with \\: a new line."""
    return run.text == "\n" and "line_break" in run.tags


def smaller(run: Run, width: int, size: Size) -> Run:
    """A picture wider than its column, as wide as that."""
    if "image" not in run.tags or size(run) <= width:
        return run
    tags = tuple(tag for tag in run.tags if not tag.startswith(PICTURE))
    return Run(run.text, (*tags, f"{FITTED}{max(1, width)}"), run.target)


def stripped(run: Run, side: str = "both") -> Run:
    """The run without spaces at its end, its start, or both. A formula has none, and those in
    a [box]{.box} are part of it."""
    if is_drawn(run) or "boxed" in run.tags:
        return run
    text = {"end": run.text.rstrip, "start": run.text.lstrip}.get(side, run.text.strip)()
    return Run(text, run.tags, run.target)


def words(cell: list[Run]) -> list[Run]:
    """The cell's runs cut into words, each keeping its run's tags. A formula stays whole."""
    pieces = []
    for run in cell:
        if is_drawn(run) or is_break(run):
            pieces.append(run)
        else:
            pieces += [Run(word, run.tags, run.target) for word in WORD.findall(run.text)]
    return pieces


def is_blank(piece: Run) -> bool:
    """True for spaces, which don't show at a line's ends (in a [box]{.box} they do)."""
    return not piece.text.strip() and not is_drawn(piece) and "boxed" not in piece.tags


def cell_width(cell: list[Run], size: Size) -> int:
    """How wide the cell is on one line, without the spaces at its two ends. It adds
    up its words one by one, just as wrap() does, so that wrap() agrees it fits."""
    pieces = words(cell)
    for number, piece in enumerate(pieces):
        if is_break(piece):                              # its lines, one at a time
            return max(cell_width(pieces[:number], size), cell_width(pieces[number + 1:], size))
    while pieces and is_blank(pieces[0]):
        pieces = pieces[1:]                              # no spaces at the start
    while pieces and is_blank(pieces[-1]):
        pieces = pieces[:-1]                             # nor at the end
    if not pieces:
        return 0
    *most, last = pieces
    return sum(size(word) for word in most) + size(stripped(last, "end"))


def longest_word(cell: list[Run], size: Size) -> int:
    return max([min(size(word), PICTURE_LEAST) if "image" in word.tags else size(stripped(word))
                for word in words(cell)], default=0)


def wrap(cell: list[Run], width: int, size: Size) -> list[list[Run]]:
    """The cell's runs as lines no wider than width. The spaces at the end of a
    line don't count, because nobody sees them."""
    lines: list[list[Run]] = [[]]
    used = 0
    for word in words([smaller(run, width, size) for run in cell]):
        if is_break(word):
            lines.append([])
            used = 0
            continue
        if not lines[-1] and is_blank(word):
            continue                                     # no spaces at the start of a line
        if lines[-1] and used + size(stripped(word, "end")) > width:
            lines.append([])                             # it doesn't fit: a new line
            used = 0
            word = stripped(word, "start")
        for piece in cut(word, width, size):             # usually just the word itself
            if lines[-1] and used + size(stripped(piece, "end")) > width:
                lines.append([])
                used = 0
            lines[-1].append(piece)
            used += size(piece)
    return [join_up(line) for line in lines if line]


def cut(word: Run, width: int, size: Size) -> list[Run]:
    """A word wider than width, cut into pieces that fit. Most words come back whole,
    and a formula always does: half a formula can't be drawn."""
    if is_drawn(word) or size(stripped(word, "end")) <= width:
        return [word]
    pieces = [""]
    for letter in word.text:
        if pieces[-1] and size(Run(pieces[-1] + letter, word.tags)) > width:
            pieces.append("")
        pieces[-1] += letter
    return [Run(piece, word.tags, word.target) for piece in pieces]


def join_up(line: list[Run]) -> list[Run]:
    """Words next to each other with the same tags become one run again, so the
    preview has fewer pieces to insert."""
    runs: list[Run] = []
    for word in line:
        if runs and (runs[-1].tags, runs[-1].target) == (word.tags, word.target) and not is_drawn(word):
            runs[-1] = Run(runs[-1].text + word.text, word.tags, word.target)
        else:
            runs.append(word)
    if runs:                                             # no spaces at the end
        runs[-1] = stripped(runs[-1], "end")
    return runs
