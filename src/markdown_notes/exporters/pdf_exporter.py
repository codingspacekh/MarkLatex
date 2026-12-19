import io
import re
from dataclasses import dataclass
from pathlib import Path

from fpdf import FPDF

from markdown_notes.exporters.base import Exporter
from markdown_notes.markup import formula
from markdown_notes.markup.alerts import alert_colors
from markdown_notes.markup.html_renderer import block_html
from markdown_notes.markup.parser import Block, Span, parse, parse_inline
from markdown_notes.markup.table_layout import column_widths

FONT = "Helvetica"
SIZE = 12                       # points
LINE = 6.5                      # mm from one line of text to the next
DPI = 300                       # formulas are drawn this sharp
MM = 25.4                       # mm in an inch
BULLET = "\x95"                 # a bullet in the PDF's built-in fonts, like fpdf2's own lists


class PdfExporter(Exporter):
    label = "PDF document"
    extension = ".pdf"

    def export(self, title: str, text: str, notes_folder: str | Path, path: str | Path) -> None:
        """fpdf2 can draw simple HTML, so most of the note goes in as HTML. But it can't
        put a picture inside a line of text, or a box behind words, so some blocks are
        written here instead (drawn_here): word by word (FormulaWriter), or cell by cell
        (TableWriter)."""
        pdf = FPDF()
        pdf.set_title(safe(title))
        pdf.add_page()
        pdf.set_font(FONT, size=SIZE)
        html = HtmlWriter(pdf, notes_folder, self)
        for block in parse(text):
            if drawn_here(block):
                html.flush()
                FormulaWriter(pdf, html).write(block)
            else:
                html.waiting.append(block)
        html.flush()
        pdf.output(str(path))

    @staticmethod
    def check_image(image_path: Path) -> str | None:
        """fpdf2 needs the full path. A missing picture would stop the export,
        so we leave it out instead (None)."""
        return str(image_path) if image_path.is_file() else None


class HtmlWriter:
    """Blocks that fpdf2 draws from HTML wait here, so that it gets them all at once."""

    def __init__(self, pdf: FPDF, notes_folder: str | Path, exporter: Exporter):
        self.pdf, self.notes_folder, self.exporter = pdf, notes_folder, exporter
        self.waiting: list[Block] = []

    def flush(self) -> None:
        if not self.waiting:
            return
        html = "\n".join(block_html(block) for block in self.waiting)
        self.waiting = []
        html = self.exporter.fix_image_paths(html, self.notes_folder, PdfExporter.check_image)
        html = html.replace("<img ", '<img width="300" ')   # keep pictures a sensible size
        self.pdf.set_font(FONT, size=SIZE)
        self.pdf.write_html(safe(html))

    def write(self, block: Block) -> None:
        self.waiting.append(block)
        self.flush()


def drawn_here(block: Block) -> bool:
    """Formulas, tables and quotes are written by this file; the rest goes in as HTML."""
    return block.kind in ("math", "table", "quote") or bool(block.nested) or has_formulas(block)


def has_formulas(block: Block) -> bool:
    """A heading, paragraph, list or quote with a $formula$ in a sentence."""
    if block.kind not in ("heading", "paragraph", "list", "numbered", "quote"):
        return False
    lines = block.items if block.kind in ("list", "numbered") else [block.text]
    return any(span.kind == "math" for line in lines for span in parse_inline(line))


# fpdf2's own heading sizes (points) and the space above them (mm), so these match.
HEADINGS = {1: (24, 5.9), 2: (18, 5.5), 3: (14, 5.2), 4: (12, 5.1), 5: (10, 4.9), 6: (8, 4.8)}
DARK_RED = (150, 0, 0)          # fpdf2's heading colour


class FormulaWriter:
    """Writes one block straight onto the page: words with fpdf2's write(), which
    wraps them onto the next line by itself, and each formula as a picture placed
    so that it sits on the same baseline as the words."""

    def __init__(self, pdf: FPDF, html: HtmlWriter):
        self.pdf, self.html = pdf, html
        self.size: float = SIZE                           # points
        self.line: float = LINE                           # mm
        self.indent: float = 0                            # mm: more inside a quote
        self.italic = False                               # True inside a quote
        self.color: tuple[int, int, int] = (0, 0, 0)      # the words' colour

    def write(self, block: Block) -> None:
        pdf = self.pdf
        pdf.set_text_color(*self.color)
        if block.kind == "math":
            self.display(block.text, block.number)
        elif block.kind == "table":
            TableWriter(pdf, self.indent).write(block)
        elif block.kind == "quote":
            self.quote(block)
        elif not drawn_here(block):                        # a code block, a rule ... inside a quote
            pdf.set_left_margin(pdf.l_margin + self.indent)
            self.html.write(block)
            pdf.set_left_margin(pdf.l_margin - self.indent)
        elif block.kind == "heading":
            self.size, space = HEADINGS[block.level]
            self.line = self.size / pdf.k * 1.25           # the font's height and a little more
            pdf.ln(space)
            pdf.set_text_color(*DARK_RED)
            self.lines([block.text])
            pdf.set_text_color(*self.color)
            self.size, self.line = SIZE, LINE
            return                                         # the next block brings its own space
        elif block.kind == "paragraph":
            self.lines([block.text], indent=self.indent, italic=self.italic)
        else:
            numbered = block.kind == "numbered"
            for number, item in enumerate(block.items, start=1):
                self.lines([item], indent=self.indent + 6, italic=self.italic, start=number,
                           marker=lambda n: f"{n}. " if numbered else f"{BULLET} ")
                if number - 1 in block.nested:             # a list inside the list
                    self.indent += 6
                    for inner in block.nested[number - 1]:
                        self.write(inner)
                    self.indent -= 6
        pdf.ln(LINE * 0.5)                                 # a gap after the block

    def quote(self, block: Block) -> None:
        """The blocks inside a quote, moved in, with a line down the left side. A quote is
        grey and slanted; an alert (> [!TIP]) has a coloured title and a pale box behind
        it. The box goes in first, so it must be measured first: offset_rendering() lets
        fpdf2 write it all on a stand-in page and then take it back."""
        pdf = self.pdf
        strong, pale = alert_colors(block.alert) if block.alert else ("#d0d7de", "")
        pdf.ln(LINE * 0.2)
        top, page = pdf.get_y(), pdf.page_no()
        if pale:
            bottom = self.trial_bottom(block, strong)
            if bottom is None and pdf.get_y() > pdf.t_margin + 1:   # it runs onto the next page:
                pdf.add_page()                             # try it on a fresh page
                top, page = pdf.get_y(), pdf.page_no()
                bottom = self.trial_bottom(block, strong)
            if bottom is not None:                         # (taller than a page: no box)
                pdf.set_fill_color(*rgb(pale))
                pdf.rect(pdf.l_margin + self.indent, top, pdf.epw - self.indent, bottom - top, style="F")
        self.quote_inside(block, self, strong)
        if pdf.page_no() == page:
            pdf.set_draw_color(*rgb(strong))
            pdf.set_line_width(0.8)
            x = pdf.l_margin + self.indent + 0.4
            pdf.line(x, top, x, pdf.get_y())
            pdf.set_line_width(0.2)
            pdf.set_draw_color(0)
        pdf.ln(LINE * 0.5)

    def trial_bottom(self, block: Block, strong: str) -> float | None:
        """Where the quote would end on this page, or None if it doesn't fit on it."""
        pdf = self.pdf
        with pdf.offset_rendering() as trial:
            self.quote_inside(block, FormulaWriter(trial, self.html), strong)  # type: ignore[arg-type]
            bottom, same_page = trial.y, trial.page == pdf.page   # read now: all is taken back after
        return bottom if same_page and not trial.page_break_triggered else None

    def quote_inside(self, block: Block, writer: "FormulaWriter", strong: str) -> None:
        pdf = writer.pdf
        pdf.ln(LINE * 0.3)
        saved = writer.indent, writer.italic, writer.color
        writer.indent += 5
        if block.alert:
            pdf.set_x(pdf.l_margin + writer.indent)
            pdf.set_font(FONT, "B", SIZE)
            pdf.set_text_color(*rgb(strong))
            pdf.write(LINE, safe(block.title))
            pdf.ln(LINE)
        else:
            writer.italic, writer.color = True, (87, 96, 106)   # grey, like the preview
        for inner in block.blocks:
            writer.write(inner)
        writer.indent, writer.italic, writer.color = saved
        pdf.set_text_color(*writer.color)

    def lines(self, lines: list[str], indent: float = 0, italic: bool = False, marker=None,
              start: int = 1) -> None:
        pdf = self.pdf
        margin = pdf.l_margin
        for number, line in enumerate(lines, start=start):
            pdf.set_x(margin + indent)
            if marker:
                pdf.set_font(FONT, size=self.size)
                if not marker(number)[0].isdigit():
                    pdf.set_text_color(190, 0, 0)          # fpdf2's own bullets are red
                pdf.write(self.line, marker(number))
                pdf.set_text_color(*self.color)
            pdf.set_left_margin(pdf.get_x())               # wrapped lines start under the words
            for span in parse_inline(line.replace("\n", " ")):
                self.span(span, italic)
            pdf.set_left_margin(margin)
            pdf.set_text_color(*self.color)
            pdf.ln(self.line)

    def span(self, span: Span, italic: bool) -> None:
        pdf = self.pdf
        style = {"bold": "B", "italic": "I", "link": "U"}.get(span.kind, "")
        if italic and "I" not in style:
            style += "I"
        if span.kind == "math":
            self.inline(span.text)
        elif span.kind == "code":
            pdf.set_font("Courier", size=self.size)
            self.words(span.text)
        elif span.kind == "image":
            pdf.set_font(FONT, style, self.size)
            self.words(f"[{span.text}]")
        else:
            pdf.set_font(FONT, style, self.size)
            color = pdf.text_color
            if span.kind == "link":
                pdf.set_text_color(9, 105, 218)
            self.words(span.text, link=span.target if span.kind == "link" else "")
            pdf.text_color = color

    def words(self, text: str, link: str = "") -> None:
        """write() keeps a space at the end back, and puts it in front of the next words.
        A formula in between would then lose its space before and get one after. So the
        spaces at the end are skipped over here instead."""
        pdf = self.pdf
        words = text.rstrip(" ")
        if words:
            pdf.write(self.line, safe(words), link=link)
        spaces = len(text) - len(words)
        if spaces and pdf.get_x() > pdf.l_margin:          # never at the start of a line
            pdf.set_x(pdf.get_x() + spaces * pdf.get_string_width(" "))

    def inline(self, latex: str) -> None:
        """A formula in a sentence, on the words' baseline, in the words' colour."""
        pdf = self.pdf
        red, green, blue = (round(part) for part in pdf.text_color.colors255)
        drawn = formula.draw(latex, self.size, f"#{red:02x}{green:02x}{blue:02x}", dpi=DPI)
        if drawn is None:                                  # can't be drawn: show the LaTeX
            pdf.set_font("Courier", size=self.size)
            self.words(f"${latex}$")
            return
        width, height, depth = (pixels / DPI * MM for pixels in (drawn.width, drawn.height, drawn.depth))
        if pdf.get_x() + width > pdf.w - pdf.r_margin:     # no room left on this line
            pdf.ln(self.line)
        # write() puts the baseline half a line down, plus 0.3 of the font's size.
        baseline = pdf.get_y() + self.line / 2 + 0.3 * self.size / pdf.k
        x = pdf.get_x()
        # write() draws words a little right of where it says it is (its cell margin),
        # so the formula moves the same way to keep the spaces around it even.
        pdf.image(io.BytesIO(drawn.png), x=x + pdf.c_margin, y=baseline - (height - depth), w=width, h=height)
        pdf.set_x(x + width)

    def display(self, latex: str, number: str = "") -> None:
        """A formula on its own line, in the middle of the page, and its equation
        number, if it has one, at the right side: (1)."""
        pdf = self.pdf
        drawn = formula.draw(latex, SIZE * 1.2, "#000000", dpi=DPI, display=True)
        pdf.ln(LINE * 0.3)
        top = pdf.get_y()
        if drawn is None:                                  # can't be drawn: show the LaTeX
            pdf.set_font("Courier", size=SIZE)
            pdf.multi_cell(0, LINE, safe(f"$${latex}$$"), align="C")
            height = pdf.get_y() - top
        else:
            width, height = drawn.width / DPI * MM, drawn.height / DPI * MM
            if top + height > pdf.page_break_trigger:      # no room left on this page
                pdf.add_page()
                top = pdf.get_y()
            pdf.image(io.BytesIO(drawn.png), x="C", y=top, w=width, h=height)
            pdf.set_y(top + height)
        if number:
            below = pdf.get_y()
            pdf.set_font(FONT, size=SIZE)
            pdf.set_xy(pdf.l_margin, top + height / 2 - LINE / 2)          # level with its middle
            pdf.cell(pdf.epw, LINE, safe(f"({number})"), align="R")
            pdf.set_xy(pdf.l_margin, below)
        pdf.ln(LINE * 0.3)


@dataclass
class Piece:
    """One word or formula in a table cell: how wide it is (mm), the space after it,
    and how far it reaches above and below the line the words sit on."""
    width: float
    space: float
    above: float
    below: float
    text: str = ""
    style: str = ""                                       # "B", "I", "BI" or "" ; "code" for Courier
    png: bytes = b""                                      # a formula's picture


WORD = re.compile(r"\S+\s*|\s+")                          # a word with the spaces after it


class TableWriter:
    """A table, cell by cell. fpdf2 draws HTML tables, but only plain words in their
    cells: no formulas, no bold. Here each cell is cut into words and formulas
    (Pieces), wrapped to its column like the preview does (table_layout), and each row
    is as tall as its tallest cell."""
    SIZE = 11                                             # points: a little smaller than the text
    GAP = 4.0                                             # mm between two columns
    EDGE = 1.5                                            # mm before the first and after the last
    PAD = 1.3                                             # mm above and below the words in a row

    def __init__(self, pdf: FPDF, indent: float = 0):
        self.pdf, self.indent = pdf, indent

    def write(self, block: Block) -> None:
        pdf = self.pdf
        rows = [[self.pieces(cell, header=number == 0) for cell in row]
                for number, row in enumerate(block.rows)]
        columns = range(len(block.align))
        def hundredths(mm: float) -> int:                  # column_widths works in whole numbers
            return round(mm * 100)
        natural = [max(hundredths(self.cell_width(row[c])) for row in rows) for c in columns]
        least = [max(hundredths(max((p.width for p in row[c]), default=0)) for row in rows) for c in columns]
        room = pdf.epw - self.indent - 2 * self.EDGE - self.GAP * (len(natural) - 1)
        widths = [width / 100 for width in column_widths(natural, least, hundredths(room))]
        left = pdf.l_margin + self.indent
        right = left + sum(widths) + self.GAP * (len(widths) - 1) + 2 * self.EDGE
        pdf.ln(LINE * 0.3)
        for number, row in enumerate(rows):
            cells = [self.wrap(cell, width) for cell, width in zip(row, widths, strict=True)]
            above = max(self.above(lines[0]) for lines in cells)
            height = max(above - self.above(lines[0]) + sum(self.line_height(line) for line in lines)
                         for lines in cells) + 2 * self.PAD
            top = pdf.get_y()
            if top + height > pdf.page_break_trigger:      # no room left on this page
                pdf.add_page()
                top = pdf.get_y()
            if number == 0:                                # the header row is shaded
                pdf.set_fill_color(234, 238, 242)
                pdf.rect(left, top, right - left, height, style="F")
            x = left + self.EDGE
            above = max(self.above(lines[0]) for lines in cells)   # the first lines share a baseline
            for lines, width, align in zip(cells, widths, block.align, strict=True):
                self.draw_cell(lines, x, top + self.PAD + above - self.above(lines[0]), width, align)
                x += width + self.GAP
            pdf.set_draw_color(208, 215, 222)              # a light line under every row
            pdf.line(left, top + height, right, top + height)
            pdf.set_draw_color(0)
            pdf.set_y(top + height)
        pdf.set_font(FONT, size=SIZE)
        pdf.ln(LINE * 0.6)

    def pieces(self, cell: str, header: bool) -> list[Piece]:
        pdf = self.pdf
        em = self.SIZE / pdf.k                             # the font size in mm
        found: list[Piece] = []
        for span in parse_inline(cell.replace("\t", " ")):
            if span.kind == "math":
                drawn = formula.draw(span.text, self.SIZE, "#000000", dpi=DPI)
                if drawn is not None:
                    width, height, depth = (pixels / DPI * MM
                                            for pixels in (drawn.width, drawn.height, drawn.depth))
                    found.append(Piece(width, 0, height - depth, depth, png=drawn.png))
                    continue
                span = Span("code", f"${span.text}$")      # can't be drawn: its LaTeX
            style = "code" if span.kind == "code" else ("B" if header or span.kind == "bold" else "")
            style += "I" if span.kind == "italic" else ""
            self.font(style)
            text = f"[{span.text}]" if span.kind == "image" else span.text
            for word in WORD.findall(text):
                bare = safe(word.rstrip())
                space = pdf.get_string_width(" ") * (len(word) - len(word.rstrip()))
                if not bare:                               # just spaces: they go after the last piece
                    if found:
                        found[-1].space += space
                    continue
                found.append(Piece(pdf.get_string_width(bare), space, 0.75 * em, 0.25 * em, bare, style))
        return found

    def font(self, style: str) -> None:
        if style.startswith("code"):
            self.pdf.set_font("Courier", style[4:], self.SIZE)
        else:
            self.pdf.set_font(FONT, style, self.SIZE)

    @staticmethod
    def cell_width(pieces: list[Piece]) -> float:
        return sum(p.width + p.space for p in pieces) - (pieces[-1].space if pieces else 0)

    @staticmethod
    def wrap(pieces: list[Piece], width: float) -> list[list[Piece]]:
        """The pieces as lines no wider than width (a piece wider than that gets a
        line of its own). A formula is never cut."""
        lines: list[list[Piece]] = [[]]
        used = 0.0
        for piece in pieces:
            if lines[-1] and used + piece.width > width + 0.01:
                lines.append([])
                used = 0
            lines[-1].append(piece)
            used += piece.width + piece.space
        return lines

    def above(self, line: list[Piece]) -> float:
        """How far the line reaches above its baseline: its tallest piece."""
        return max([0.75 * self.SIZE / self.pdf.k] + [p.above for p in line])

    def line_height(self, line: list[Piece]) -> float:
        em = self.SIZE / self.pdf.k
        below = max([0.25 * em] + [p.below for p in line])
        return self.above(line) + below + 0.2 * em

    def draw_cell(self, lines: list[list[Piece]], left: float, top: float, width: float, align: str) -> None:
        pdf = self.pdf
        em = self.SIZE / pdf.k
        for line in lines:
            used = self.cell_width(line)
            x = left + {"right": width - used, "center": (width - used) / 2}.get(align, 0)
            baseline = top + self.above(line) + 0.1 * em
            for piece in line:
                if piece.png:
                    pdf.image(io.BytesIO(piece.png), x=x, y=baseline - piece.above, w=piece.width,
                              h=piece.above + piece.below)
                else:
                    self.font(piece.style)
                    pdf.text(x, baseline, piece.text)
                x += piece.width + piece.space
            top += self.line_height(line)


def rgb(color: str) -> tuple[int, int, int]:
    """"#1a7f37" -> (26, 127, 55)"""
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


def safe(text: str) -> str:
    """The built-in PDF fonts only have Latin letters. Other letters become "?"
    instead of crashing. (fpdf2's add_font() can load a font with more letters.)"""
    return text.encode("latin-1", "replace").decode("latin-1")
