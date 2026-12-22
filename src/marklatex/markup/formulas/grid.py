"""Formulas laid out in rows and columns: matrices, systems of equations, aligned lines.

    \\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}       a matrix in ( )
    \\begin{cases} x + y = 3 \\\\ x - y = 1 \\end{cases}   a system, with a { on the left

mathtext (formula.py) can't draw these: it has no rows and columns. So this module
cuts the formula up (& between cells, \\\\ between rows), lets mathtext draw each
cell, puts the cells in a grid, and draws the brackets around it itself.

Letters of another size, {\\Large x} or \\scriptstyle, are done here too: mathtext draws a
formula at one size, so those are a piece of their own (not deep inside a fraction or a
root, though: there they stay the formula's size).

A formula is a row of pieces, side by side on the same baseline:

    A =  ( 1 2 )   + B
         ( 3 4 )
    text  grid     text
"""
import io
import re
from collections.abc import Callable
from dataclasses import dataclass, replace

from PIL import Image, ImageDraw

from marklatex.markup.formulas.base import (
    ARGUMENTS,
    COLOUR,
    FAST,
    Formula,
    group_end,
    is_light,
    named_colour,
    png_size,
)

BEGIN = re.compile(r"\\begin\{([a-zA-Z*]+)\}")
TOKEN = re.compile(r"\\begin\{[a-zA-Z*]+\}|\\end\{[a-zA-Z*]+\}|\\\\(?:\[[^\]]*\])?|\\[a-zA-Z]+|\\.|[{}&]")
# A box round part of a formula: \boxed{x = 2} (maths), \fbox{words $x$} (words).
BOX = re.compile(r"\\(boxed|fbox)(?![a-zA-Z])")
# \left[ \begin{array} ... \end{array} \right. : the grid's own brackets, chosen by hand.
DELIMITER = r"(\\[{}|]|\\(?:vert|Vert|langle|rangle)(?![a-zA-Z])|[()\[\]|.])"
LEFT = re.compile(r"\\left\s*" + DELIMITER + r"\s*$")
RIGHT = re.compile(r"\s*\\right\s*" + DELIMITER)
SHAPES = {"(": "(", ")": ")", "[": "[", "]": "]", r"\{": "{", r"\}": "}", "|": "|", r"\vert": "|",
          r"\|": "||", r"\Vert": "||", r"\langle": "(", r"\rangle": ")", ".": ""}

# Letters of another size: how big, next to the formula's own (LaTeX's sizes, 10 points).
SIZES = {"tiny": 0.5, "scriptsize": 0.7, "footnotesize": 0.8, "small": 0.9, "normalsize": 1.0,
         "large": 1.2, "Large": 1.44, "LARGE": 1.728, "huge": 2.074, "Huge": 2.488}
STYLES = {"scriptstyle": 0.7, "scriptscriptstyle": 0.5}       # these are never full size, like $$
SIZE = re.compile(r"\\(" + "|".join(sorted([*SIZES, *STYLES], key=len, reverse=True)) + r")(?![a-zA-Z])\s*")
# Commands with {arguments} besides the ones in ARGUMENTS: what is in those isn't cut up.
MORE_ARGUMENTS = {"textcolor": 2, "color": 1, "mathop": 1, "substack": 1, "hspace": 1, "genfrac": 6,
                  "overleftrightarrow": 1, "underrightarrow": 1, "underleftarrow": 1,
                  "underleftrightarrow": 1, "arc": 1, "llap": 1, "rlap": 1, "mathdefault": 1,
                  "acute": 1, "grave": 1, "breve": 1,
                  "mathring": 1, "dddot": 1, "widecheck": 1, "texttt": 1, "textsf": 1, "textsc": 1,
                  "textup": 1, "textnormal": 1, "mbox": 1, "emph": 1, "xrightarrow": 1, "xleftarrow": 1}

# The left and right bracket of each kind of grid.
BRACKETS = {"matrix": ("", ""), "pmatrix": ("(", ")"), "bmatrix": ("[", "]"),
            "Bmatrix": ("{", "}"), "vmatrix": ("|", "|"), "Vmatrix": ("||", "||"),
            "cases": ("{", ""), "aligned": ("", ""), "array": ("", ""),
            "split": ("", ""), "gathered": ("", ""), "multlined": ("", ""),
            "smallmatrix": ("", ""), "dcases": ("{", ""), "rcases": ("", "}"), "drcases": ("", "}"),
            "alignedat": ("", "")}
# Each of these is drawn as the kind it is like (dcases: cases with full-size cells).
LIKE = {"split": "aligned", "dcases": "cases", "rcases": "cases", "drcases": "cases",
        "alignedat": "aligned", "smallmatrix": "matrix"}
FULL_SIZE = ("dcases", "drcases")       # cases whose cells are full size, like $$
SMALL = 0.7                              # smallmatrix: as big as a script
# Lines of equations, each row of which can have its own number (parser.py: align, gather,
# multline): full size, like $$, with more room between the rows. split is aligned's twin.
LINES = ("aligned", "gathered", "multlined")

# Sizes in em: 1 em is the font size.
AXIS = 0.25          # the middle of a grid sits this far above the baseline, like a fraction bar
STRUT = (0.85, 0.35)  # every row is at least this tall above and below its baseline
ROW_GAP = {"aligned": 0.25, "gathered": 0.25, "multlined": 0.25, "cases": 0.15}   # others: 0.1
COLUMN_GAP = 1.0
MULTLINE_GAP = 2.0   # multline: how much further right its last row ends than its first starts
BRACKET_GAP = 0.2    # between a bracket and the cells
RULE = 0.04          # how thick an array's lines are (| in its columns, \hline)
RULED_ROW_GAP = 0.45  # room between rows, with lines between them


@dataclass
class Piece:
    """A picture and where its baseline is: ascent pixels above it, descent below."""
    image: Image.Image
    ascent: int
    descent: int
    rows: tuple[tuple[int, int, int], ...] = ()     # lines of equations: Formula.rows


DrawPlain = Callable[[str, float, str, int, bool], Formula | None]


def has_grid(latex: str) -> bool:
    """True if the formula has rows and columns, or a box: something this module lays out."""
    return bool(BEGIN.search(latex) or BOX.search(latex))


def has_sizes(latex: str) -> bool:
    """True if some of the letters have a size of their own: {\\Large x}, \\scriptstyle ..."""
    return SIZE.search(latex) is not None


def must_be_laid_out(latex: str) -> bool:
    """True if mathtext can't draw it at all (without their sizes, letters it can)."""
    return has_grid(latex)


def laid_out_here(parts: list[tuple[str, str, tuple[str, str] | None]]) -> bool:
    """True if a part is a grid or a box. (A \\boxed inside { } is left in the words,
    and mathtext can't draw it: then there is nothing for this module to do.)"""
    return any(kind != "text" for kind, _, _ in parts)


def draw(latex: str, size: float, color: str, dpi: int, display: bool,
         draw_plain: DrawPlain) -> Formula | None:
    """Like formula.draw, for a formula with a grid in it. draw_plain draws the
    pieces that have none. None if any part can't be drawn."""
    em = size * dpi / 72                                     # 1 em in pixels
    if not laid_out_here(split_top(latex)):
        return None
    piece = row_of_pieces(latex, Style(size, color, dpi, display, em, draw_plain, size))
    if piece is None:
        return None
    picture = io.BytesIO()
    piece.image.save(picture, format="PNG", dpi=(dpi, dpi), compress_level=FAST)
    png = picture.getvalue()
    width, height = png_size(png)
    return Formula(png, width, height, piece.descent, piece.rows)


@dataclass
class Style:
    size: float
    color: str
    dpi: int
    display: bool
    em: float
    draw_plain: DrawPlain
    full: float                  # the formula's own size, which \\Large ... are measured from

    def px(self, ems: float) -> int:
        return max(1, round(ems * self.em))


# ---------- cutting the LaTeX up ----------
def split_top(latex: str) -> list[tuple[str, str, tuple[str, str] | None]]:
    """The formula as ("text", latex), ("grid", "\\begin{..}..\\end{..}") and ("box", what
    is inside \\boxed{..}) parts, each with the brackets chosen for a grid by \\left and
    \\right (or None). A grid inside a grid stays inside: its cell draws it. ("group", what is
    in { }) is a group with a grid or a size in it, and ("sized", the rest) what follows a \\Large."""
    parts: list[tuple[str, str, tuple[str, str] | None]] = []
    depth, braces, start, opened, at = 0, 0, 0, 0, 0
    lefts = arguments = 0                                       # open \\left s; {arguments} still to come
    while (match := TOKEN.search(latex, at)) is not None:
        token, at = match[0], match.end()
        top = depth == 0 and braces == 0
        if top and not lefts and SIZE.fullmatch(token):         # \\Large: all that follows it
            parts += [("text", latex[start:match.start()], None), ("sized", latex[match.start():], None)]
            return [part for part in parts if part[1].strip() or part[0] == "box"]
        if top and token[1:].isalpha() and token[0] == "\\":
            lefts += {r"\left": 1, r"\right": -1}.get(token, 0)
            arguments = ARGUMENTS.get(token[1:], MORE_ARGUMENTS.get(token[1:], 0))
        if top and not lefts and token == r"\textcolor" and (found := COLOUR.match(latex, match.start())):
            end = group_end(latex, found.end())                 # around a grid: a group in that colour
            inside = latex[found.end():end].strip()
            if inside.startswith("{") and (has_grid(inside) or SIZE.search(inside)):
                switch = found[0].replace(r"\textcolor", r"\color", 1)
                parts += [("text", latex[start:match.start()], None), ("group", switch + inside[1:-1], None)]
                start = at = end
                arguments = 0
                continue
        if top and token == "{":
            end = group_end(latex, match.start())
            inside = latex[at:end - 1]
            script = latex[:match.start()].rstrip()[-1:] in ("^", "_")
            if arguments or script:
                arguments = max(arguments - 1, 0)
            elif not lefts and (BEGIN.search(inside) or SIZE.search(inside)):
                parts += [("text", latex[start:match.start()], None), ("group", inside, None)]
                start = at = end
                continue
        if depth == 0 and braces == 0 and BOX.fullmatch(token):
            end = group_end(latex, at)                         # \boxed{ ... }
            if end > at and latex[at:end].strip().startswith("{"):
                parts.append(("text", latex[start:match.start()], None))
                inside = latex[at:end].strip()[1:-1]
                parts.append(("box", inside if token == r"\boxed" else text_mode(inside), None))
                start = at = end
        elif token == "{" and depth == 0:
            braces += 1
        elif token == "}" and depth == 0:
            braces -= 1
        elif token.startswith(r"\begin"):
            if depth == 0:
                before = latex[start:match.start()]
                left = LEFT.search(before)
                parts.append(("text", before[:left.start()] if left else before, None))
                opened = match.start()
                chosen = SHAPES.get(left[1], "") if left else None
            depth += 1
        elif token.startswith(r"\end") and depth:
            depth -= 1
            if depth == 0:
                right = RIGHT.match(latex, match.end()) if chosen is not None else None
                brackets = (chosen, SHAPES.get(right[1], "") if right else "") if chosen is not None else None
                parts.append(("grid", latex[opened:match.end()], brackets))
                start = at = right.end() if right else match.end()
    if depth:
        return []                                           # never closed: can't be drawn
    parts.append(("text", latex[start:], None))
    return [part for part in parts if part[1].strip() or part[0] == "box"]


def text_mode(words: str) -> str:
    """\\fbox{The answer: $x = 2$} holds words, with maths between $ signs: as LaTeX
    that draws the words as words."""
    pieces = words.split("$")
    out = []
    for number, piece in enumerate(pieces):
        if number % 2:
            out.append(piece)
        elif piece:
            out.append(r"\text{" + piece + "}")
    return " ".join(out)


def trimmed(latex: str) -> str:
    """The LaTeX without spaces around it, but keeping a "\\ " (a space that counts)
    at its end: "x\\ " stays "x\\ ", not the broken "x\\"."""
    latex = latex.strip()
    ending = len(latex) - len(latex.rstrip("\\"))
    return latex + " " if ending % 2 else latex


def split_cells(body: str) -> list[list[str]]:
    """The rows of a grid's inside, cut at \\\\, and each row's cells, cut at &.
    Only at the top: not inside { } or a grid within this one."""
    rows: list[list[str]] = [[]]
    depth, start = 0, 0
    for match in TOKEN.finditer(body):
        token = match[0]
        if token in ("{",) or token.startswith(r"\begin"):
            depth += 1
        elif token in ("}",) or token.startswith(r"\end"):
            depth -= 1
        elif depth == 0 and token == "&":
            rows[-1].append(trimmed(body[start:match.start()]))
            start = match.end()
        elif depth == 0 and token.startswith("\\\\"):
            rows[-1].append(trimmed(body[start:match.start()]))
            rows.append([])
            start = match.end()
    rows[-1].append(trimmed(body[start:]))
    if rows[-1] == [""] and len(rows) > 1:                  # a \\ after the last row
        rows.pop()
    return rows


PLACED = re.compile(r"\s*\[([tbc])\]")     # \begin{aligned}[t]: its first row (b: its last) on the line


def grid_parts(grid: str) -> tuple[str, str, str] | None:
    """(the kind of grid, array's column letters, the inside) or None if unknown."""
    match = BEGIN.match(grid)
    if not match or match[1] not in BRACKETS:
        return None
    kind, body = match[1], grid[match.end():-len(rf"\end{{{match[1]}}}")]
    columns = ""
    if placed := PLACED.match(body):                        # \begin{aligned}[t]: see grid_piece
        body = body[placed.end():]
    if kind == "alignedat":                                 # \begin{alignedat}{2}: how many pairs
        found = re.match(r"\s*\{\s*\d+\s*\}", body)
        body = body[found.end():] if found else body
    if kind == "array":                                     # \begin{array}{rcl}: one letter a column
        found = re.match(r"\s*\{([lcr|\s]*)\}", body)
        if not found:
            return None
        columns, body = found[1].replace(" ", ""), body[found.end():]
    return kind, columns, body


def column_rules(columns: str) -> set[int]:
    """Where an array's | lines go: 0 before the first column, 1 after it ... ("c|cc": {1})."""
    rules, column = set(), 0
    for letter in columns:
        if letter == "|":
            rules.add(column)
        else:
            column += 1
    return rules


HLINE = re.compile(r"^\s*(?:\\hline\s*)+")


def row_rules(rows: list[list[str]]) -> tuple[list[list[str]], set[int]]:
    """The rows without their \\hline, and where lines go across: 0 above the first
    row, 1 under it ..."""
    rules: set[int] = set()
    kept: list[list[str]] = []
    for row in rows:
        found = HLINE.match(row[0]) if row else None
        if found:
            rules.add(len(kept))
            row = [trimmed(row[0][found.end():]), *row[1:]]
        kept.append(row)
    if len(kept) > 1 and kept[-1] == [""]:                  # \\ \hline after the last row
        kept.pop()
    return kept, rules


# ---------- drawing ----------
def row_of_pieces(latex: str, style: Style) -> Piece | None:
    parts = split_top(latex)
    if not parts:
        return None
    pieces: list[Piece] = []
    for number, (kind, text, brackets) in enumerate(parts):
        if kind == "grid":
            piece = grid_piece(text, style, brackets)
        elif kind == "box":
            piece = box_piece(text, style)
        elif kind == "group":
            piece = row_of_pieces(text, style)
        elif kind == "sized":
            piece = sized_piece(text, style)
        else:
            # {} keeps the space around an = or + that ends or starts a piece:
            # "A =" alone would lose the space after the =.
            before = "{}" if number > 0 else ""
            after = "{}" if number < len(parts) - 1 else ""
            piece = plain_piece(before + trimmed(text) + after, style, style.display)
            style = replace(style, color=colour_after(text, style.color))
        if piece is None:
            return None
        pieces.append(piece)
    return side_by_side(pieces)


def colour_after(latex: str, color: str) -> str:
    """The colour after this text: a \\color{red} in it (not in a group of its own) goes on."""
    for found in COLOUR.finditer(latex):
        before = re.sub(r"\\[{}\\]", "", latex[:found.start()])
        inside = before.count("{") - before.count("}") + before.count(r"\left") - before.count(r"\right")
        if found[1] == "color" and inside == 0:
            rgb = named_colour(found[3], found[2] or "", is_light(color))
            color = "#%02x%02x%02x" % rgb if rgb else color
    return color


def sized_piece(latex: str, style: Style) -> Piece | None:
    """\\Large and what it makes bigger, or \\scriptstyle and what it makes smaller."""
    found = SIZE.match(latex)
    if found is None:
        return None
    name, rest = found[1], latex[found.end():]
    size = style.full * SIZES[name] if name in SIZES else style.full * STYLES[name]
    style = replace(style, size=size, em=size * style.dpi / 72, display=style.display and name in SIZES)
    return row_of_pieces(rest, style) if rest.strip() else Piece(Image.new("RGBA", (0, 0)), 0, 0)


BOX_PAD = 0.2        # em between a box's line and what is inside it
BOX_LINE = 0.05      # em: how thick its line is
BOX_STRUT = (0.75, 0.25)   # what is inside is at least this tall: boxes on one line match


def box_piece(latex: str, style: Style) -> Piece | None:
    """What \\boxed{..} holds, with a box drawn round it, on the same baseline."""
    empty = Piece(Image.new("RGBA", (0, 0)), 0, 0)
    inside = plain_piece(latex, style, style.display) if latex.strip() else empty
    if inside is None:
        return None
    pad, line = style.px(BOX_PAD), style.px(BOX_LINE)
    ascent = max(inside.ascent, style.px(BOX_STRUT[0])) + pad + line
    descent = max(inside.descent, style.px(BOX_STRUT[1])) + pad + line
    width = inside.image.width + 2 * (pad + line)
    canvas = Image.new("RGBA", (width, ascent + descent), (0, 0, 0, 0))
    canvas.alpha_composite(inside.image, (pad + line, ascent - inside.ascent))
    ImageDraw.Draw(canvas).rectangle((0, 0, width - 1, ascent + descent - 1), outline=style.color, width=line)
    gap = style.px(0.15)                                   # a little room each side of the box
    spaced = Image.new("RGBA", (width + 2 * gap, canvas.height), (0, 0, 0, 0))
    spaced.alpha_composite(canvas, (gap, 0))
    return Piece(spaced, ascent, descent)


def plain_piece(latex: str, style: Style, display: bool) -> Piece | None:
    if not COLOUR.sub("", latex).strip("{} "):              # an empty cell
        return Piece(Image.new("RGBA", (0, 0)), 0, 0)
    if (has_grid(latex) or has_sizes(latex)) and laid_out_here(split_top(latex)):   # a grid in a cell
        return row_of_pieces(latex, replace(style, display=display))
    drawn = style.draw_plain(latex, style.size, style.color, style.dpi, display)
    if drawn is None:                                       # only space (never words that can't be drawn:
        return blank_space(latex, style, display) if ONLY_SPACE.fullmatch(latex) else None   # say so)
    image = Image.open(io.BytesIO(drawn.png)).convert("RGBA")
    return Piece(image, drawn.height - drawn.depth, drawn.depth)


ONLY_SPACE = re.compile(r"(?:\\[ ,;:!>]|\\q?quad(?![a-zA-Z])|~|\\hspace\{[^{}]*\}"
                        r"|\\h?phantom\s*\{.*\}|\{\}|\s)+", re.DOTALL)


def blank_space(latex: str, style: Style, display: bool) -> Piece | None:
    """mathtext can't draw a piece that is only space, like the \\quad between two
    matrices. So: how much wider is "I" space "I" than "II"? None if it isn't space."""
    def width(text: str) -> int | None:
        drawn = style.draw_plain(text, style.size, style.color, style.dpi, display)
        return None if drawn is None else drawn.width
    spaced, close = width("I" + latex.strip() + "I"), width("II")
    if spaced is None or close is None:
        return None
    return Piece(Image.new("RGBA", (max(spaced - close, 0), 0)), 0, 0)


def side_by_side(pieces: list[Piece]) -> Piece:
    ascent = max(piece.ascent for piece in pieces)
    descent = max(piece.descent for piece in pieces)
    width = sum(piece.image.width for piece in pieces)
    canvas = Image.new("RGBA", (max(width, 1), max(ascent + descent, 1)), (0, 0, 0, 0))
    x = 0
    for piece in pieces:
        canvas.alpha_composite(piece.image, (x, ascent - piece.ascent))
        x += piece.image.width
    lined = [piece for piece in pieces if piece.rows]
    rows = moved(lined[0].rows, ascent - lined[0].ascent) if len(lined) == 1 else ()
    return Piece(canvas, ascent, descent, rows)


def moved(rows: tuple[tuple[int, int, int], ...], down: int) -> tuple[tuple[int, int, int], ...]:
    return tuple((top + down, baseline + down, bottom + down) for top, baseline, bottom in rows)


def column_align(kind: str, columns: str, count: int) -> list[str]:
    """How each column lines up: "l", "c" or "r"."""
    if kind == "array":
        letters = columns.replace("|", "")
        return [letters[i] if i < len(letters) else "c" for i in range(count)]
    if kind == "aligned":                       # right of the &, then left: x &= 1 lines up the =
        return ["r" if i % 2 == 0 else "l" for i in range(count)]
    if kind == "multlined":                     # the first row at the left (row_align)
        return ["l"] * count
    if kind == "cases":
        return ["l"] * count
    return ["c"] * count


def grid_piece(grid: str, style: Style, brackets: tuple[str, str] | None = None) -> Piece | None:
    found = grid_parts(grid)
    if found is None:
        return None
    written, columns, body = found
    kind = LIKE.get(written, written)
    if written == "smallmatrix":
        style = replace(style, size=style.size * SMALL, em=style.em * SMALL, full=style.full * SMALL)
    rows, across = row_rules(split_cells(body))
    count = max(len(row) for row in rows)
    align = column_align(kind, columns, count)
    down = column_rules(columns)
    display = kind in LINES or written in FULL_SIZE   # lines of equations full size, like $$; others smaller
    cells = []
    for row in rows:
        drawn_row = []
        for i in range(count):
            text = row[i] if i < len(row) else ""
            if kind == "aligned" and i % 2 == 1:
                text = "{}" + text              # "{}= 5": keep the space before the =
            piece = plain_piece(text, style, display)
            if piece is None:
                return None
            drawn_row.append(piece)
        cells.append(drawn_row)

    # How wide each column is, how tall each row is.
    widths = [max(row[i].image.width for row in cells) for i in range(count)]
    if kind == "multlined" and len(cells) > 1:  # room for the first row to start left of the last
        widths[0] += style.px(MULTLINE_GAP)
    strut_up, strut_down = style.px(STRUT[0]), style.px(STRUT[1])
    ascents = [max([strut_up] + [cell.ascent for cell in row]) for row in cells]
    descents = [max([strut_down] + [cell.descent for cell in row]) for row in cells]
    row_gap = style.px(RULED_ROW_GAP if across else ROW_GAP.get(kind, 0.1))
    gaps = [0] + [0 if written == "alignedat" else column_gap(kind, i, style) for i in range(1, count)]
    # A line at an edge has as much room inside it as a line between two columns (rows).
    side, end = style.px(COLUMN_GAP) // 2, row_gap // 2
    left_pad = side if 0 in down else 0
    top_pad = end if 0 in across else 0
    width = left_pad + sum(widths) + sum(gaps) + (side if count in down else 0)
    bottom_pad = end if len(rows) in across else 0
    height = top_pad + sum(ascents) + sum(descents) + row_gap * (len(rows) - 1) + bottom_pad

    table = Image.new("RGBA", (max(width, 1), max(height, 1)), (0, 0, 0, 0))
    lines_x, lines_y = {0: 0, count: width - 1}, {0: 0, len(rows): height - 1}
    y = top_pad
    places = []                                 # each row's (top, baseline, bottom)
    for r, drawn_row in enumerate(cells):
        if r > 0:
            lines_y[r] = y - (row_gap + 1) // 2  # in the middle of the gap above the row
        baseline = y + ascents[r]
        places.append((y, baseline, baseline + descents[r]))
        x = left_pad
        for i, cell in enumerate(drawn_row):
            if i > 0:
                lines_x[i] = x + gaps[i] // 2
            x += gaps[i]
            room = widths[i] - cell.image.width
            left = {"l": 0, "c": room // 2, "r": room}[row_align(kind, r, len(rows), align[i])]
            if cell.image.width:
                table.alpha_composite(cell.image, (x + left, baseline - cell.ascent))
            x += widths[i]
        y = baseline + descents[r] + row_gap
    pen, thick = ImageDraw.Draw(table), max(1, style.px(RULE))
    for r in across:
        pen.line((0, lines_y[r], width, lines_y[r]), fill=style.color, width=thick)
    for i in down:
        pen.line((lines_x[i], 0, lines_x[i], height), fill=style.color, width=thick)

    piece = with_brackets(table, brackets or BRACKETS[written], style)
    if kind in LINES and not (brackets and any(brackets)):
        piece.rows = moved(tuple(places), (piece.image.height - table.height) // 2)
    begun = BEGIN.match(grid)
    placed = PLACED.match(grid, begun.end()) if begun else None
    if placed and placed[1] != "c":
        level = places[0 if placed[1] == "t" else -1][1]
        piece.ascent = (piece.image.height - table.height) // 2 + level
        piece.descent = piece.image.height - piece.ascent
    return piece


def row_align(kind: str, row: int, rows: int, column: str) -> str:
    """multline: its first row at the left, its last at the right, the others in the middle."""
    if kind != "multlined" or rows == 1:
        return column
    return "l" if row == 0 else "r" if row == rows - 1 else "c"


def column_gap(kind: str, i: int, style: Style) -> int:
    if kind == "aligned":                       # no gap at the &; 2 em between pairs
        return 0 if i % 2 == 1 else style.px(2.0)
    return style.px(COLUMN_GAP)


def with_brackets(table: Image.Image, brackets: tuple[str, str], style: Style) -> Piece:
    """The grid between its brackets, its middle on the formula's axis."""
    left, right = brackets
    tall = table.height + style.px(0.2)
    parts = []
    if left:
        parts.append(bracket(left, tall, style, mirror=False))
    parts.append(table)
    if right:
        parts.append(bracket(right, tall, style, mirror=True))
    gap = style.px(BRACKET_GAP)
    space = style.px(0.08)                      # a little room on the outside too
    width = sum(part.width for part in parts) + gap * (len(parts) - 1) + 2 * space
    height = max(part.height for part in parts)
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    x = space
    for part in parts:
        canvas.alpha_composite(part, (x, (height - part.height) // 2))
        x += part.width + gap
    middle = height / 2
    axis = AXIS * style.em
    ascent = round(middle + axis)               # the grid's middle sits on the axis
    return Piece(canvas, ascent, height - ascent)


def bracket(shape: str, height: int, style: Style, mirror: bool) -> Image.Image:
    """A bracket as tall as the grid. Drawn 4 times bigger, then shrunk: smooth edges."""
    shape = {")": "(", "]": "[", "}": "{"}.get(shape, shape)     # the right one: mirrored
    big = 4
    em, h = style.em * big, height * big
    stroke = max(big, round(0.065 * em))
    widths = {"(": 0.42, "[": 0.32, "{": 0.5, "|": 0.12, "||": 0.32}
    w = max(stroke * 2, round(widths[shape] * em))
    mask = Image.new("L", (w, h), 0)
    pen = ImageDraw.Draw(mask)
    if shape == "(":
        # Two curves, the outside one bulging further: thick in the middle, thin at the ends.
        outer = curve((0.95 * w, 0), (-0.75 * w, h / 2), (0.95 * w, h))
        inner = curve((0.95 * w, 0), (-0.75 * w + 2.2 * stroke, h / 2), (0.95 * w, h))
        pen.polygon(outer + inner[::-1], fill=255)
    elif shape == "[":
        x = stroke / 2 + 1
        pen.line([(w, stroke / 2), (x, stroke / 2), (x, h - stroke / 2), (w, h - stroke / 2)],
                 fill=255, width=stroke, joint="curve")
    elif shape == "|":
        pen.line([(w / 2, 0), (w / 2, h)], fill=255, width=stroke)
    elif shape == "||":
        for x in (stroke, w - stroke):
            pen.line([(x, 0), (x, h)], fill=255, width=stroke)
    elif shape == "{":
        middle, bend, x = h / 2, min(0.3 * em, h / 6), w / 2
        top = (curve((w, stroke / 2), (x, stroke / 2), (x, bend))
               + [(x, middle - bend)]
               + curve((x, middle - bend), (x, middle), (stroke, middle)))
        bottom = [(px, h - py) for px, py in top[::-1]]
        pen.line(top + bottom, fill=255, width=stroke, joint="curve")
    mask = mask.resize((max(1, round(w / big)), height), Image.Resampling.LANCZOS)
    if mirror:
        mask = mask.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    ink = Image.new("RGBA", mask.size, style.color)
    ink.putalpha(mask)
    return ink


def curve(start: tuple[float, float], pull: tuple[float, float], end: tuple[float, float],
          steps: int = 24) -> list[tuple[float, float]]:
    """Points along a curve from start to end, bent towards pull (a Bézier curve)."""
    points = []
    for step in range(steps + 1):
        t = step / steps
        a, b, c = (1 - t) ** 2, 2 * (1 - t) * t, t * t
        points.append((a * start[0] + b * pull[0] + c * end[0], a * start[1] + b * pull[1] + c * end[1]))
    return points
