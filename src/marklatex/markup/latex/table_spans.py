"""Table cells that take more than one column or row, written as in LaTeX:

    | \\multicolumn{2}{c}{Results} |       |        one cell across 2 columns, in the middle
    | \\multirow{2}{*}{Mass}  | 1 kg | 2 kg |        one cell down 2 rows
    |                        | 3 kg | 4 kg |        (the cell under it is left empty, as in LaTeX)

    | \\rowcolor{gray} Mass    | 1 kg | 2 kg |        a colour behind the whole row
    | \\cellcolor{yellow} Mass | 1 kg | 2 kg |        ... or behind one cell

A colour by its name is the pale one the app has behind words; yellow!40 and [HTML]{FFF3A3} are
just what they say.

A table's rows (lists of the cells written) become rows of Cells, each knowing its first
column and how many columns and rows it takes; the places it covers are left out. The
preview, the PDF, the web page and the LaTeX file all lay tables out from these.
"""
import re
from dataclasses import dataclass

from marklatex.markup.alerts import BADGE_COLORS
from marklatex.markup.formulas.base import group_end, plain_colour

MULTICOLUMN = re.compile(r"\s*\\multicolumn\s*\{\s*(\d+)\s*\}\s*\{")
MULTIROW = re.compile(r"\s*\\multirow\s*(?:\[[^\]]*\]\s*)?\{\s*(\d+)\s*\}\s*(?:\[[^\]]*\]\s*)?\{[^{}]*\}"
                      r"\s*(?:\[[^\]]*\]\s*)?\{")
FILL = re.compile(r"\s*\\(row|cell)color\s*(?:\[(\w*)\])?\s*\{([^{}]*)\}\s*(?:\[[^\]]*\]\s*){0,2}")
SIDES = {"l": "left", "c": "center", "r": "right", "p": "left", "m": "left", "b": "left", "X": "left"}


@dataclass
class Cell:
    text: str
    column: int                 # the first column it is in (0 for the first)
    columns: int = 1            # how many columns it takes
    rows: int = 1               # how many rows
    align: str = ""             # its own: "left", "center", "right" (\\multicolumn{2}{c}); "" the column's
    lines: tuple[bool, bool] = (False, False)    # \\multicolumn{1}{|c|}: a line at its left, its right
    fill: str = ""              # \\cellcolor{yellow}: "pale yellow", or a #colour (styles.paint reads it)
    row_fill: str = ""          # \\rowcolor{gray}: the same, behind all of its row


def has_spans(rows: list[list[str]]) -> bool:
    """A \\multicolumn, a \\multirow or a colour in one of its cells."""
    return any(command in cell for row in rows for cell in row
               for command in ("\\multicolumn", "\\multirow", "\\cellcolor", "\\rowcolor"))


def fills(text: str) -> tuple[str, str, str]:
    """A cell's words without the colours at their start, its own colour and its row's."""
    own = row = ""
    while (found := FILL.match(text)) is not None:
        name = plain_colour(found[3], found[2] or "").lower().replace("grey", "gray")
        name = f"pale {name}" if name in BADGE_COLORS else name
        own, row = (own, name) if found[1] == "row" else (name, row)
        text = text[found.end():]
    return text, own, row


def read_cell(text: str) -> tuple[str, int, int, str, tuple[bool, bool]]:
    """(its words, columns, rows, its own alignment, lines at its sides)."""
    columns, rows, align, lines = 1, 1, "", (False, False)
    text = text.replace(r"\|", "|")                  # (a | inside a Markdown table's cell)
    found = MULTICOLUMN.match(text)
    if found:
        spec_end = group_end(text, found.end() - 1)
        spec = text[found.end():spec_end - 1].strip()
        letters = [letter for letter in re.sub(r"\{[^{}]*\}|[@!<>]", "", spec) if letter in SIDES]
        align = SIDES[letters[0]] if letters else ""
        lines = (spec.startswith("|"), spec.endswith("|"))
        start = spec_end
        while start < len(text) and text[start] in " \t":
            start += 1
        if text[start:start + 1] == "{":
            end = group_end(text, start)
            columns, text = max(1, int(found[1])), text[start + 1:end - 1] + text[end:]
    found = MULTIROW.match(text)
    if found:
        end = group_end(text, found.end() - 1)
        rows, text = max(1, int(found[1])), text[found.end():end - 1] + text[end:]
    return text.strip(), columns, rows, align, lines


def merged(rows: list[list[str]], count: int) -> list[list[Cell]]:
    """The rows' cells, each placed at its column. A written cell in a place a cell above
    covers (\\multirow) is passed over, like LaTeX's empty & under it; empty cells past
    the last column are left out."""
    covered: set[tuple[int, int]] = set()
    out: list[list[Cell]] = []
    for number, row in enumerate(rows):
        cells: list[Cell] = []
        column = 0
        for written in row:
            if (number, column) in covered:          # under a \multirow: its place
                column += 1
                continue
            if column >= count:
                break
            written, fill, row_fill = fills(written)
            text, columns, down, align, lines = read_cell(written)
            text, inner, _ = fills(text)             # (\\multicolumn{2}{c}{\\cellcolor{red} x})
            columns = min(columns, count - column)
            down = min(down, len(rows) - number)
            cells.append(Cell(text, column, columns, down, align, lines, fill or inner, row_fill))
            for below in range(number + 1, number + down):
                covered.update((below, place) for place in range(column, column + columns))
            column += columns
        while column < count:                        # a short row: empty cells to the end
            if (number, column) not in covered:
                cells.append(Cell("", column))
            column += 1
        out.append(cells)
    return out


def continuing(cells: list[list[Cell]], row: int) -> set[int]:
    """The columns where a cell goes on below this row (no line under it there)."""
    going_on: set[int] = set()
    for number in range(row + 1):
        for cell in cells[number]:
            if number + cell.rows - 1 > row:
                going_on.update(range(cell.column, cell.column + cell.columns))
    return going_on


def runs_of(places: list[int]) -> list[tuple[int, int]]:
    """[0, 1, 3] -> [(0, 1), (3, 3)]: where each run of following numbers starts and ends."""
    found: list[tuple[int, int]] = []
    for place in places:
        if found and found[-1][1] == place - 1:
            found[-1] = (found[-1][0], place)
        else:
            found.append((place, place))
    return found
