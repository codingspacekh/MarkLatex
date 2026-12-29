"""Tables, drawn cell by cell: wrapped words, formulas, and a header row that
comes again after a page break."""

from fpdf import FPDF

from marklatex.exporters.pdf.fonts import fonts
from marklatex.exporters.pdf.page import at_page_top, next_area
from marklatex.exporters.pdf.style import CODE_BACKGROUND, LINE, RULE_COLOR, SIZE, TEXT_COLOR, rgb
from marklatex.exporters.pdf.words import NO_OWN, Lines, Own, Piece, Words, narrower, own_font
from marklatex.markup.grid import in_order
from marklatex.markup.latex.table_spans import Cell, continuing, has_spans, merged, runs_of
from marklatex.markup.parser import Block
from marklatex.markup.styles import Look, paint
from marklatex.markup.table_layout import column_widths, grid_rows, grid_widths

Placed = tuple[Cell, Lines]    # a cell, and its words wrapped to its width


PICTURE_LEAST = 15.0           # mm: a picture is made smaller, down to this, if its table is too wide


def least_width(piece: Piece) -> float:
    return min(piece.width, PICTURE_LEAST) if piece.picture else piece.width


class TableWriter:
    """A table, cell by cell. fpdf2 draws HTML tables, but only plain words in their
    cells: no formulas, no bold. Here each cell is cut into words and formulas
    (Words), wrapped to its column like the preview does (table_layout), and each row
    is as tall as its tallest cell."""
    SIZE = 10.5                                           # points: a little smaller than the text
    GAP = 4.0                                             # mm between two columns
    EDGE = 1.5                                            # mm before the first and after the last
    PAD = 1.3                                             # mm above and below the words in a row

    def __init__(self, pdf: FPDF, indent: float = 0, color: tuple[int, int, int] = TEXT_COLOR,
                 own: Own = NO_OWN):
        self.pdf, self.indent = pdf, indent
        self.color, self.own = color, own                 # its words' colour, and font (a style's)
        self.words = Words(pdf, self.SIZE, gap=0.2 * self.SIZE / pdf.k, own=own)
        self.plain = False                                # a ::: grid: no header, no lines
        self.above = self.below = self.PAD                # mm: the room round a cell's words
        self.before = self.after = self.EDGE
        self.header = True                                # its first row is a header (not in a form)
        self.lines: set[str] = set()                      # ::: table no-lines, all-lines, box
        self.look = Look()                                # what its style says (table { ... })
        self.rule: tuple[int, int, int] = RULE_COLOR      # its lines' colour
        self.top = 0.0                                    # where its part of this page starts
        self.cells: list[list[Cell]] = []                 # the rows' cells (measure)

    def pieces(self, cell: str, header: bool) -> list[Piece]:
        ink = Look((("color", self.look.get("header-color")),
                    ("background", self.look.get("header-background")))).colour() if header else ""
        return self.words.pieces(cell, "B" if header else "", rgb(ink) if ink else self.color)

    def dress(self, look: Look) -> None:
        """Take on what the note's style says of tables: letters, colours, and room in the cells."""
        self.look = look
        size = SIZE * (look.times(SIZE * getattr(self.pdf, "scale", 1.0)) or self.SIZE / SIZE)
        self.own = own_font(self.pdf, look.get("font"), look.get("khmer-font"), self.own)
        self.words = Words(self.pdf, size, gap=0.2 * size / self.pdf.k, own=self.own)
        self.color = rgb(look.colour()) if look.colour() else self.color
        self.rule = rgb(paint(look.get("line-color"))) if look.get("line-color") else self.rule

        def room(side: str, usual: float) -> float:
            said = look.length(f"padding-{side}")
            return usual if said is None else said.size(size / self.pdf.k, self.pdf.epw,
                                                        1 / getattr(self.pdf, "scale", 1.0))
        self.above, self.below = room("top", self.PAD), room("bottom", self.PAD)
        self.before, self.after = room("left", self.EDGE), room("right", self.EDGE)
        if look.get("padding-left") or look.get("padding-right"):
            self.GAP = self.before + self.after

    def span(self, widths: list[float]) -> float:
        """How wide all of it is (mm)."""
        return sum(widths) + self.GAP * (len(widths) - 1) + self.before + self.after

    def measure(self, block: Block) -> tuple[list[list[Placed]], list[float], list[float], list[str]]:
        """The table laid out: each row's cells (each with its lines), each row's height,
        each column's width (mm) and its alignment. A cell across columns (\\multicolumn)
        is as wide as them, with the gaps between; one down rows (\\multirow) makes the
        last of its rows taller if they aren't tall enough for it."""
        pdf = self.pdf
        self.plain = block.plain                          # a ::: grid: no header, no lines
        self.header = not block.plain and not block.style.startswith("headless")    # | | | on top: a form
        if block.plain:                                    # answers A to E: as big as the text,
            self.words = Words(pdf, SIZE, gap=0.2 * SIZE / pdf.k, own=self.own)   # close together
            self.above = self.below = 0.6
        if block.look:
            self.dress(block.look)
        self.lines = set(block.style.split())
        words = self.words
        words.room = pdf.epw - self.indent
        def hundredths(mm: float) -> int:                  # column_widths works in whole numbers
            return round(mm * 100)
        align = block.align
        if block.plain:                                    # fewer columns, if they don't all fit
            answers = [self.pieces(cell, header=False) for cell in in_order(block.rows, block.down)]
            across = pdf.epw - self.indent - self.before - self.after
            share = (across - self.GAP * (len(align) - 1)) / len(align) - 0.01     # (rounded, still fits)
            answers = [[narrower(piece, share) if piece.picture else piece for piece in cell]
                       for cell in answers]
            grid = grid_rows(answers, [hundredths(words.widest(cell)) for cell in answers],
                             hundredths(across), hundredths(self.GAP),
                             len(align), [], block.down)
            align = [align[0]] * len(grid[0])
            rows = [[(Cell("", column), cell) for column, cell in enumerate(row)] for row in grid]
        else:
            written = (merged(block.rows, len(align)) if has_spans(block.rows) else
                       [[Cell(text, column) for column, text in enumerate(row)] for row in block.rows])
            rows = [[(cell, self.pieces(cell.text, header=number == 0 and self.header)) for cell in row]
                    for number, row in enumerate(written)]
        self.cells = [[cell for cell, _ in row] for row in rows]
        gap = hundredths(self.GAP)
        natural, least = [0] * len(align), [0] * len(align)
        for row in rows:                                   # each column: its widest cell ...
            for cell, pieces in row:                       # (pieces: a cell's words, not wrapped yet)
                if cell.columns == 1:
                    natural[cell.column] = max(natural[cell.column], hundredths(words.widest(pieces)))
                    longest = hundredths(max(map(least_width, pieces), default=0))
                    least[cell.column] = max(least[cell.column], longest)
        for row in rows:                                   # ... and room for those across columns
            for cell, pieces in row:
                if cell.columns > 1:
                    taken = range(cell.column, cell.column + cell.columns)
                    for sizes, need in ((natural, hundredths(words.widest(pieces))),
                                        (least, hundredths(max(map(least_width, pieces), default=0)))):
                        short = need - sum(sizes[c] for c in taken) - gap * (cell.columns - 1)
                        for c in taken:
                            sizes[c] += -(-max(short, 0) // cell.columns)   # (rounded up)
        room = pdf.epw - self.indent - self.before - self.after - self.GAP * (len(natural) - 1)
        widths = [width / 100 for width in column_widths(natural, least, hundredths(room))]
        if block.plain and (shares := grid_widths(natural, hundredths(room))):   # spread across the page
            widths = [width / 100 for width in shares]
        if block.style.startswith("headless") and sum(widths) < room:   # a form: as wide as the page, its
            more = (room - sum(widths)) / len(widths)        # columns each a little wider
            widths = [width + more for width in widths]
        laid_out = [[(cell, words.wrap(written, self.span_width(cell, widths))) for cell, written in row]
                    for row in rows]
        heights = [self.height([lines for cell, lines in row if cell.rows == 1]) for row in laid_out]
        for number, placed in enumerate(laid_out):         # a cell down rows: room for it
            for cell, wrapped in placed:
                if cell.rows > 1:
                    last = number + cell.rows - 1
                    lacking = self.height([wrapped]) - sum(heights[number:last + 1])
                    if lacking > 0:
                        heights[last] += lacking
        return laid_out, heights, widths, align

    def span_width(self, cell: Cell, widths: list[float]) -> float:
        return sum(widths[cell.column:cell.column + cell.columns]) + self.GAP * (cell.columns - 1)

    def whole_height(self, block: Block) -> float | None:
        """How tall a small table is (mm), all of it, with the space above and below it;
        None for a big one, which may go on over a page break."""
        pdf = self.pdf
        _, heights, _, _ = self.measure(block)
        if sum(heights) >= SMALL_TABLE * (pdf.page_break_trigger - pdf.t_margin):   # (as write() asks)
            return None
        return sum(heights) + (0 if block.plain else LINE * 0.9)

    def write(self, block: Block) -> None:
        pdf = self.pdf
        laid_out, heights, widths, align = self.measure(block)
        span = self.span(widths)
        if not block.plain:
            pdf.ln(LINE * 0.3)
        first = heights[0] + (heights[1] if len(heights) > 1 else 0)
        if not self.header:
            first = heights[0]                             # no header: its first row
        if sum(heights) < SMALL_TABLE * (pdf.page_break_trigger - pdf.t_margin):
            first = sum(heights)                           # a small table isn't split
        if pdf.get_y() + first > pdf.page_break_trigger and not at_page_top(pdf):
            next_area(pdf)                                 # not its header alone at a page's bottom
        self.top = pdf.get_y()
        together_until = -1                                # rows a cell down them keeps together
        for number, cells in enumerate(laid_out):
            if number > together_until:
                together_until = self.group_end(number)
                if pdf.get_y() + sum(heights[number:together_until + 1]) > pdf.page_break_trigger:
                    self.sides(number, widths)
                    next_area(pdf)                         # no room left on this page: the rest
                    self.top = pdf.get_y()
                    left = pdf.l_margin + self.indent      # goes on the next, under its header again
                    if self.header:
                        self.row(0, laid_out[0], heights, widths, align, left, left + span, header=True)
            left = pdf.l_margin + self.indent              # (this column's)
            if number == 0 and block.style == "headless":   # a form: a line above it too
                pdf.set_draw_color(*self.rule)
                pdf.line(left, pdf.get_y(), left + span, pdf.get_y())
            self.row(number, cells, heights, widths, align, left, left + span,
                     header=number == 0 and self.header)
        self.sides(len(laid_out), widths)
        pdf.set_font(fonts(pdf).text, size=SIZE)
        pdf.set_text_color(*TEXT_COLOR)
        if not block.plain:
            pdf.ln(LINE * 0.6)

    def sides(self, row: int, widths: list[float]) -> None:
        """::: table box (or all-lines): the lines round the part of it on this page."""
        pdf = self.pdf
        if not self.lines & {"box", "all-lines"} or not row or self.plain:
            return
        left = pdf.l_margin + self.indent
        width = self.span(widths)
        pdf.set_draw_color(*self.rule)
        pdf.rect(left, self.top, width, pdf.get_y() - self.top)
        pdf.set_draw_color(0)

    def group_end(self, row: int) -> int:
        """The last row that must go on the same page as this one: cells down rows that
        start in it (or in those rows) reach that far."""
        end, at = row, row
        while at <= end:
            for cell in self.cells[at]:
                end = max(end, at + cell.rows - 1)
            at += 1
        return end

    def height(self, cells: list[Lines]) -> float:
        """A row is as tall as its tallest cell."""
        words = self.words
        cells = cells or [[[]]]
        above = max(words.above(lines[0]) for lines in cells)   # the first lines share a baseline
        return max(above - words.above(lines[0]) + sum(words.line_height(line) for line in lines)
                   for lines in cells) + self.above + self.below

    def row(self, number: int, cells: list[Placed], heights: list[float], widths: list[float],
            align: list[str], left: float, right: float, header: bool) -> None:
        pdf, words = self.pdf, self.words
        top, height = pdf.get_y(), heights[number]
        if (shade := self.shade(number, header)) is not None:
            pdf.set_fill_color(*shade)
            under = 0.1 if number and not header else 0    # (not over the line above it)
            pdf.rect(left, top + under, right - left, height - under, style="F")
        self.fill_cells(number, cells, heights, widths, left, right)
        single = [lines for cell, lines in cells if cell.rows == 1]
        above = max([words.above(lines[0]) for lines in single] or [0.0])
        pictured = not self.plain and any(piece.picture for lines in single for line in lines
                                          for piece in line)
        starts = [left + self.before + sum(widths[:column]) + self.GAP * column
                  for column in range(len(widths))]
        for cell, lines in cells:
            x, width = starts[cell.column], self.span_width(cell, widths)
            side = cell.align or align[cell.column]
            if cell.rows == 1 and not pictured:
                self.draw_cell(lines, x, top + self.above + above - words.above(lines[0]), width, side)
            else:                                          # down rows, or beside a picture: in the
                # middle of them
                tall = sum(heights[number:number + cell.rows])
                inside = sum(words.line_height(line) for line in lines)
                self.draw_cell(lines, x, top + (tall - inside) / 2, width, side)
        if "all-lines" in self.lines and not self.plain:   # and one before each cell but the first
            pdf.set_draw_color(*self.rule)
            for cell, _ in cells:
                if cell.column:
                    x = starts[cell.column] - (self.before if self.GAP == self.before + self.after
                                               else self.GAP / 2)
                    pdf.line(x, top, x, top + sum(heights[number:number + cell.rows]))
            pdf.set_draw_color(0)
        if not self.plain and "no-lines" not in self.lines:
            pdf.set_draw_color(*self.rule)                 # a light line under every row, but
            going_on = continuing(self.cells, number)      # not under a cell that goes on down
            ruled = [column for column in range(len(widths)) if column not in going_on]
            for first, last in runs_of(ruled):
                start = left if first == 0 else starts[first] - self.GAP / 2
                end = right if last == len(widths) - 1 else starts[last] + widths[last] + self.GAP / 2
                pdf.line(start, top + height, end, top + height)
            pdf.set_draw_color(0)
        pdf.set_y(top + height)

    def fill_cells(self, number: int, cells: list[Placed], heights: list[float], widths: list[float],
                   left: float, right: float) -> None:
        """\\rowcolor and \\cellcolor: the colours behind the row, and behind its cells."""
        pdf, top = self.pdf, self.pdf.get_y()
        def colour(said: str, start: float, end: float, height: float) -> None:
            if back := paint(said, behind=True):
                pdf.set_fill_color(*rgb(back))
                under = 0.1 if number else 0               # (not over the line above it)
                pdf.rect(start, top + under, end - start, height - under, style="F")
        for cell, _ in cells:
            if cell.row_fill:
                colour(cell.row_fill, left, right, heights[number])
        for cell, _ in cells:
            if cell.fill:
                last = cell.column + cell.columns - 1
                start = left + self.before + sum(widths[:cell.column]) + self.GAP * cell.column - self.GAP / 2
                end = left + self.before + sum(widths[:last + 1]) + self.GAP * last + self.GAP / 2
                colour(cell.fill, left if cell.column == 0 else start,
                       right if last == len(widths) - 1 else end,
                       sum(heights[number:number + cell.rows]))

    def shade(self, number: int, header: bool) -> tuple[int, int, int] | None:
        """The colour behind a row. The header is shaded, if its style says nothing (but not
        under white words, in a dark box)."""
        look = self.look
        if header and look.get("header-background"):
            back = look.back(name="header-background")
        elif header:
            return CODE_BACKGROUND if min(self.color) < 200 else None
        else:
            back = look.back(name="stripe") if number % 2 == (0 if self.header else 1) else ""
            back = back or look.back()
        return rgb(back) if back else None

    def draw_cell(self, lines: list[list[Piece]], left: float, top: float, width: float, align: str) -> None:
        for line in lines:
            used = self.words.width(line)
            x = left + {"right": width - used, "center": (width - used) / 2}.get(align, 0)
            self.words.draw_line(line, x, top)
            top += self.words.line_height(line)


SMALL_TABLE = 0.3       # a table less tall than this much of a page isn't split over two
