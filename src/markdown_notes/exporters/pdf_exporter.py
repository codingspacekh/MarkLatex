import io
import re
from pathlib import Path

from fpdf import FPDF

from markdown_notes.exporters.base import Exporter
from markdown_notes.markup import formula
from markdown_notes.markup.html_renderer import block_html
from markdown_notes.markup.parser import Block, Span, parse, parse_inline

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
        put a picture inside a line of text, so blocks with a formula in a sentence are
        written here, word by word (FormulaWriter)."""
        pdf = FPDF()
        pdf.set_title(safe(title))
        pdf.add_page()
        pdf.set_font(FONT, size=SIZE)
        waiting: list[Block] = []                         # blocks still to go in as HTML
        for block in parse(text):
            if block.kind == "math" or has_formulas(block):
                self.write_html(pdf, waiting, notes_folder)
                waiting = []
                FormulaWriter(pdf).write(block)
            else:
                waiting.append(block)
        self.write_html(pdf, waiting, notes_folder)
        pdf.output(str(path))

    def write_html(self, pdf: FPDF, blocks: list[Block], notes_folder: str | Path) -> None:
        if not blocks:
            return
        html = "\n".join(block_html(block) for block in blocks)
        html = self.fix_image_paths(html, notes_folder, self.check_image)
        html = html.replace("<img ", '<img width="300" ')   # keep pictures a sensible size
        html = plain_table_cells(html)
        html = MATH_SPAN.sub(r"<code>$\1$</code>", html)  # a formula in a heading or table: its LaTeX
        pdf.set_font(FONT, size=SIZE)
        pdf.write_html(safe(html))

    @staticmethod
    def check_image(image_path: Path) -> str | None:
        """fpdf2 needs the full path. A missing picture would stop the export,
        so we leave it out instead (None)."""
        return str(image_path) if image_path.is_file() else None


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

    def __init__(self, pdf: FPDF):
        self.pdf = pdf
        self.size: float = SIZE                           # points
        self.line: float = LINE                           # mm

    def write(self, block: Block) -> None:
        pdf = self.pdf
        if block.kind == "math":
            self.display(block.text, block.number)
        elif block.kind == "heading":
            self.size, space = HEADINGS[block.level]
            self.line = self.size / pdf.k * 1.25           # the font's height and a little more
            pdf.ln(space)
            pdf.set_text_color(*DARK_RED)
            self.lines([block.text])
            pdf.set_text_color(0)
            self.size, self.line = SIZE, LINE
            return                                         # the next block brings its own space
        elif block.kind == "quote":
            pdf.set_text_color(87, 96, 106)                # grey, like the preview
            self.lines([block.text], indent=8, italic=True)
            pdf.set_text_color(0)
        elif block.kind == "paragraph":
            self.lines([block.text])
        else:
            numbered = block.kind == "numbered"
            self.lines(block.items, indent=6, marker=lambda n: f"{n}. " if numbered else f"{BULLET} ")
        pdf.ln(LINE * 0.5)                                 # a gap after the block

    def lines(self, lines: list[str], indent: float = 0, italic: bool = False, marker=None) -> None:
        pdf = self.pdf
        margin = pdf.l_margin
        for number, line in enumerate(lines, start=1):
            pdf.set_x(margin + indent)
            if marker:
                pdf.set_font(FONT, size=self.size)
                if not marker(number)[0].isdigit():
                    pdf.set_text_color(190, 0, 0)          # fpdf2's own bullets are red
                pdf.write(self.line, marker(number))
                pdf.set_text_color(0)
            pdf.set_left_margin(pdf.get_x())               # wrapped lines start under the words
            for span in parse_inline(line.replace("\n", " ")):
                self.span(span, italic)
            pdf.set_left_margin(margin)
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


MATH_SPAN = re.compile(r'<span class="math">(.*?)</span>')

# <th> or <td>, with or without a style, but not <thead>.
TABLE_CELL = re.compile(r"(<t[hd](?:\s[^>]*)?>)(.*?)(</t[hd]>)", re.DOTALL)
TAG = re.compile(r"<[^>]+>")


def plain_table_cells(html: str) -> str:
    """fpdf2 can draw tables, but not bold or links inside a cell: keep just the words.
    It also reads align="right", not style="text-align: right;".
        <td style="text-align: right;"><strong>big</strong> cat</td>  ->  <td align="right">big cat</td>"""
    def plain(cell):
        start = cell[1].replace(' style="text-align: ', ' align="').replace(';"', '"')
        return start + TAG.sub("", cell[2]) + cell[3]
    return TABLE_CELL.sub(plain, html)


def safe(text: str) -> str:
    """The built-in PDF fonts only have Latin letters. Other letters become "?"
    instead of crashing. (fpdf2's add_font() can load a font with more letters.)"""
    return text.encode("latin-1", "replace").decode("latin-1")
