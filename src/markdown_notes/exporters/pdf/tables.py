"""Tables, drawn cell by cell: wrapped words, formulas, and a header row that
comes again after a page break."""

from fpdf import FPDF

from markdown_notes.exporters.pdf.fonts import fonts
from markdown_notes.exporters.pdf.page import at_page_top, next_area
from markdown_notes.exporters.pdf.style import CODE_BACKGROUND, LINE, RULE_COLOR, SIZE, TEXT_COLOR
from markdown_notes.exporters.pdf.words import Lines, Piece, Words
from markdown_notes.markup.parser import Block
from markdown_notes.markup.table_layout import column_widths, grid_rows, grid_widths


class TableWriter:
    """A table, cell by cell. fpdf2 draws HTML tables, but only plain words in their
    cells: no formulas, no bold. Here each cell is cut into words and formulas
    (Words), wrapped to its column like the preview does (table_layout), and each row
    is as tall as its tallest cell."""
    SIZE = 10.5                                           # points: a little smaller than the text
    GAP = 4.0                                             # mm between two columns
    EDGE = 1.5                                            # mm before the first and after the last
    PAD = 1.3                                             # mm above and below the words in a row

    def __init__(self, pdf: FPDF, indent: float = 0):
        self.pdf, self.indent = pdf, indent
        self.words = Words(pdf, self.SIZE, gap=0.2 * self.SIZE / pdf.k)
        self.plain = False                                # a ::: grid: no header, no lines
        self.header = True                                # its first row is a header (not in a form)

    def pieces(self, cell: str, header: bool) -> list[Piece]:
        return self.words.pieces(cell, "B" if header else "")

    def measure(self, block: Block) -> tuple[list[list[Lines]], list[float], list[float], list[str]]:
        """The table laid out: each cell's lines, each row's height, each column's width
        (mm) and its alignment."""
        pdf = self.pdf
        self.plain = block.plain                          # a ::: grid: no header, no lines
        self.header = not block.plain and block.style != "headless"    # | | | on top: a form
        if block.plain:                                    # answers A to E: as big as the text,
            self.words = Words(pdf, SIZE, gap=0.2 * SIZE / pdf.k)   # close together
            self.PAD = 0.6
        words = self.words
        def hundredths(mm: float) -> int:                  # column_widths works in whole numbers
            return round(mm * 100)
        rows = [[self.pieces(cell, header=number == 0 and self.header) for cell in row]
                for number, row in enumerate(block.rows)]
        align = block.align
        if block.plain:                                    # fewer columns, if they don't all fit
            answers = [cell for row in rows for cell in row]
            rows = grid_rows(answers, [hundredths(words.width(cell)) for cell in answers],
                             hundredths(pdf.epw - self.indent - 2 * self.EDGE), hundredths(self.GAP),
                             len(align), [])
            align = [""] * len(rows[0])
        columns = range(len(align))
        natural = [max(hundredths(words.width(row[c])) for row in rows) for c in columns]
        least = [max(hundredths(max((p.width for p in row[c]), default=0)) for row in rows) for c in columns]
        room = pdf.epw - self.indent - 2 * self.EDGE - self.GAP * (len(natural) - 1)
        widths = [width / 100 for width in column_widths(natural, least, hundredths(room))]
        if block.plain and (shares := grid_widths(natural, hundredths(room))):   # spread across the page
            widths = [width / 100 for width in shares]
        if block.style == "headless" and sum(widths) < room:   # a form: as wide as the page, its
            more = (room - sum(widths)) / len(widths)        # columns each a little wider
            widths = [width + more for width in widths]
        laid_out = [[words.wrap(cell, width) for cell, width in zip(row, widths, strict=True)]
                    for row in rows]
        return laid_out, [self.height(cells) for cells in laid_out], widths, align

    def whole_height(self, block: Block) -> float | None:
        """How tall a small table is (mm), all of it, with the space above and below it;
        None for a big one, which may go on over a page break."""
        pdf = self.pdf
        _, heights, _, _ = self.measure(block)
        whole = sum(heights) + (0 if block.plain else LINE * 0.9)
        return whole if whole < SMALL_TABLE * (pdf.page_break_trigger - pdf.t_margin) else None

    def write(self, block: Block) -> None:
        pdf = self.pdf
        laid_out, heights, widths, align = self.measure(block)
        span = sum(widths) + self.GAP * (len(widths) - 1) + 2 * self.EDGE
        if not block.plain:
            pdf.ln(LINE * 0.3)
        first = heights[0] + (heights[1] if len(heights) > 1 else 0)
        if not self.header:
            first = heights[0]                             # no header: its first row
        if sum(heights) < SMALL_TABLE * (pdf.page_break_trigger - pdf.t_margin):
            first = sum(heights)                           # a small table isn't split
        if pdf.get_y() + first > pdf.page_break_trigger and not at_page_top(pdf):
            next_area(pdf)                                 # not its header alone at a page's bottom
        for number, (cells, height) in enumerate(zip(laid_out, heights, strict=True)):
            if pdf.get_y() + height > pdf.page_break_trigger:   # no room left on this page:
                next_area(pdf)                             # the rest goes on the next, under
                left = pdf.l_margin + self.indent          # its header again
                if self.header:
                    self.row(laid_out[0], heights[0], widths, align, left, left + span, header=True)
            left = pdf.l_margin + self.indent              # (this column's)
            if number == 0 and block.style == "headless":  # a form: a line above it too
                pdf.set_draw_color(*RULE_COLOR)
                pdf.line(left, pdf.get_y(), left + span, pdf.get_y())
            self.row(cells, height, widths, align, left, left + span, header=number == 0 and self.header)
        pdf.set_font(fonts(pdf).text, size=SIZE)
        pdf.set_text_color(*TEXT_COLOR)
        if not block.plain:
            pdf.ln(LINE * 0.6)

    def height(self, cells: list[list[list[Piece]]]) -> float:
        """A row is as tall as its tallest cell."""
        words = self.words
        above = max(words.above(lines[0]) for lines in cells)   # the first lines share a baseline
        return max(above - words.above(lines[0]) + sum(words.line_height(line) for line in lines)
                   for lines in cells) + 2 * self.PAD

    def row(self, cells: list[list[list[Piece]]], height: float, widths: list[float], align: list[str],
            left: float, right: float, header: bool) -> None:
        pdf, words = self.pdf, self.words
        top = pdf.get_y()
        if header:                                         # the header row is shaded
            pdf.set_fill_color(*CODE_BACKGROUND)
            pdf.rect(left, top, right - left, height, style="F")
        above = max(words.above(lines[0]) for lines in cells)
        x = left + self.EDGE
        for lines, width, side in zip(cells, widths, align, strict=True):
            self.draw_cell(lines, x, top + self.PAD + above - words.above(lines[0]), width, side)
            x += width + self.GAP
        if not self.plain:
            pdf.set_draw_color(*RULE_COLOR)                # a light line under every row
            pdf.line(left, top + height, right, top + height)
            pdf.set_draw_color(0)
        pdf.set_y(top + height)

    def draw_cell(self, lines: list[list[Piece]], left: float, top: float, width: float, align: str) -> None:
        for line in lines:
            used = self.words.width(line)
            x = left + {"right": width - used, "center": (width - used) / 2}.get(align, 0)
            self.words.draw_line(line, x, top)
            top += self.words.line_height(line)


SMALL_TABLE = 0.3       # a table less tall than this much of a page isn't split over two
