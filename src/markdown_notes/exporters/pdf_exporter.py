import dataclasses
import io
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from fpdf import FPDF, FPDFException

from markdown_notes.exporters.base import Exporter
from markdown_notes.markup import formula, plot
from markdown_notes.markup.alerts import alert_colors, badge_colors, heading_look
from markdown_notes.markup.font_finder import find_font, key
from markdown_notes.markup.front_matter import (
    has_header,
    has_margins,
    is_khmer_digits,
    margin_text,
    split_front_matter,
    three_parts,
    today,
)
from markdown_notes.markup.html_renderer import block_html
from markdown_notes.markup.khmer import KHMER, ZERO_WIDTH_SPACE, has_khmer, word_breaks
from markdown_notes.markup.numbering import list_marker
from markdown_notes.markup.parser import Block, Span, parse, parse_inline
from markdown_notes.markup.table_layout import column_widths, grid_rows, grid_widths

SIZE = 11.5                     # points
LINE = 6.2                      # mm from one line of text to the next
DPI = 300                       # formulas are drawn this sharp
MM = 25.4                       # mm in an inch
BULLET = "•"

# Colours, the same as the preview's light theme.
TEXT_COLOR = (31, 35, 40)
MUTED = (87, 96, 106)           # a quote's words
ACCENT = (207, 34, 46)          # bullets
CODE_BACKGROUND = (234, 238, 242)
RULE_COLOR = (208, 215, 222)
LINK_BLUE = (9, 105, 218)


@dataclass(frozen=True)
class Fonts:
    """The fonts of one PDF: families for the text, the headings and code."""
    text: str
    heading: str
    code: str
    unicode: bool               # any letter? The PDF's built-in fonts only have cp1252's (safe())
    math_scale: float           # how much bigger than the text formulas are drawn, to match its
                                # letters: LaTeX's are smaller than most fonts' at the same size
    fallback: str = ""          # a font for the letters the others don't have, like ∈
    khmer: str = ""             # the Khmer letters' own font, if not the text's (font: Georgia
    khmer_heading: str = ""     # in a Khmer note: Georgia for Latin, Kantumruy Pro for Khmer)


# The fonts that come with the app (assets/fonts): free fonts, see the README there.
FONT_FOLDER = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FONT_FILES = {                  # (family, style) -> file
    ("SourceSans3", ""): "SourceSans3-Regular.ttf", ("SourceSans3", "I"): "SourceSans3-It.ttf",
    ("SourceSans3", "B"): "SourceSans3-Bold.ttf", ("SourceSans3", "BI"): "SourceSans3-BoldIt.ttf",
    ("SourceCodePro", ""): "SourceCodePro-Regular.ttf",
}
HEADING_FILE = "Sora-Bold.ttf"
# A note in Khmer is written in Kantumruy Pro: its text, and its headings (in bold).
KHMER_FILES = {"": "KantumruyPro-Regular.ttf", "I": "KantumruyPro-Italic.ttf",
               "B": "KantumruyPro-Bold.ttf", "BI": "KantumruyPro-BoldItalic.ttf"}
BUNDLED = Fonts("SourceSans3", "Sora", "SourceCodePro", unicode=True, math_scale=1.12)
KHMER_FONTS = Fonts("KantumruyPro", "KantumruyProHeading", "SourceCodePro", unicode=True, math_scale=1.12)
BUILT_IN = Fonts("Helvetica", "Helvetica", "Courier", unicode=False, math_scale=1.2)


def load_fonts(pdf: FPDF, khmer: bool = False, settings: dict[str, str] | None = None) -> Fonts:
    """Put the app's fonts into the PDF. If a file is missing or broken, the PDF uses
    its built-in fonts instead, which every PDF reader has. A note in Khmer (khmer)
    gets Kantumruy Pro, and "text shaping": in Khmer a letter's shape and place
    depend on the letters around it (្ puts the next consonant under, េ goes before
    its consonant), which fpdf2 works out with the HarfBuzz library (uharfbuzz).
    Then the note's own fonts (font:, khmer-font:), if it chooses some."""
    chosen = with_note_fonts(pdf, load_app_fonts(pdf, khmer), khmer, settings or {})
    if chosen.khmer:                                     # Khmer in a header, or a web picture's
        pdf.set_fallback_fonts([chosen.khmer], exact_match=False)   # paragraph: its font too
    return chosen


def with_note_fonts(pdf: FPDF, chosen: Fonts, khmer: bool, settings: dict[str, str]) -> Fonts:
    """font: Georgia is the text's and the headings' font. khmer-font: Moul is the Khmer
    letters' (in place of Kantumruy Pro). A font that can't be found changes nothing."""
    if chosen is BUILT_IN:
        return chosen
    text = note_font(pdf, settings.get("font", ""))
    khmer_font = note_font(pdf, settings.get("khmer-font", "")) if khmer else None
    if khmer:
        letters = khmer_font or (chosen.text, chosen.heading)   # Kantumruy Pro, if no khmer-font:
        if text:                                         # Latin in one font, Khmer in another
            return dataclasses.replace(chosen, text=text[0], heading=text[1], khmer=letters[0],
                                       khmer_heading=letters[1])
        return dataclasses.replace(chosen, text=letters[0], heading=letters[1])
    if text:
        return dataclasses.replace(chosen, text=text[0], heading=text[1])
    return chosen


def note_font(pdf: FPDF, name: str) -> tuple[str, str] | None:
    """Put the font called name into the PDF: (its family for words, for headings),
    or None if its files can't be found or used. A heading is always bold, so its
    family has the bold file for every style; a font without one stays as it is."""
    name = name.strip()
    if not name:
        return None
    folder = pdf.notes_folder if isinstance(pdf, NotesPDF) else None
    font = find_font(name, folder)
    if font is None:
        return None
    family = f"note-{key(name)}"
    try:
        for style in ("", "B", "I", "BI"):
            if f"{family}{style}".lower() not in pdf.fonts:
                pdf.add_font(family, style, font.file(style))
                pdf.add_font(f"{family}-heading", style, font.file("B"))
    except (OSError, ValueError, FPDFException, RuntimeError, KeyError):  # a font fpdf2 can't read
        return None
    return family, f"{family}-heading"


def load_app_fonts(pdf: FPDF, khmer: bool) -> Fonts:
    chosen = BUNDLED
    try:
        for (family, style), file in FONT_FILES.items():
            pdf.add_font(family, style, FONT_FOLDER / file)
        for style in ("", "B", "I", "BI"):              # a heading is always bold
            pdf.add_font("Sora", style, FONT_FOLDER / HEADING_FILE)
        if khmer:
            for style, file in KHMER_FILES.items():
                pdf.add_font("KantumruyPro", style, FONT_FOLDER / file)
                pdf.add_font("KantumruyProHeading", style, FONT_FOLDER / KHMER_FILES["B"])
            chosen = KHMER_FONTS
            pdf.set_text_shaping(True)
    except (OSError, ValueError):
        return BUILT_IN
    except FPDFException:                                # no uharfbuzz: the letters, unshaped
        pass
    try:                                                 # for letters our fonts don't have, like ∈
        import matplotlib
        dejavu = Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf"
        pdf.add_font("DejaVuSans", "", dejavu)
    except (ImportError, OSError, ValueError):
        return chosen
    return dataclasses.replace(chosen, fallback="DejaVuSans")


def fonts(pdf: FPDF) -> Fonts:
    return pdf.typefaces if isinstance(pdf, NotesPDF) else BUILT_IN


class PdfExporter(Exporter):
    label = "PDF document"
    extension = ".pdf"

    def export(self, title: str, text: str, notes_folder: str | Path, path: str | Path) -> None:
        """fpdf2 can draw simple HTML, so most of the note goes in as HTML. But it can't
        put a picture inside a line of text, or a box behind words, so some blocks are
        written here instead (drawn_here): word by word (FormulaWriter), or cell by cell
        (TableWriter)."""
        settings, body = split_front_matter(text)
        title = settings.get("title", title)
        pdf = NotesPDF(*layout(settings))
        pdf.notes_folder = notes_folder                    # (its fonts folder: note_font)
        khmer = has_khmer(body) or has_khmer(" ".join(settings.values())) or is_khmer_digits(settings)
        pdf.typefaces = load_fonts(pdf, khmer, settings)   # (a Khmer header, or page numbers, too)
        pdf.set_title(title)
        if has_header(settings):                            # room for it above the text
            pdf.set_top_margin(TOP_WITH_HEADER)
        pdf.add_page()
        pdf.set_font(pdf.typefaces.text, size=SIZE)
        pdf.set_text_color(*TEXT_COLOR)
        html = HtmlWriter(pdf, notes_folder, self)
        blocks = parse(text)                               # (parse reads formulas: left)
        for number, block in enumerate(blocks):
            if pdf.beside is not None and not flows_beside(block):
                html.flush()
                pdf.end_beside()                           # it goes under the drawing
            if beside_side(block, pdf):                    # place: right: words go beside it
                html.flush()
                FormulaWriter(pdf, html).beside(block, beside_side(block, pdf))
            elif drawn_here(block):
                html.flush()
                following = blocks[number + 1:number + 3]   # the next block, and the one after it
                FormulaWriter(pdf, html).write(block, *following)
            else:
                html.waiting.append(block)
            if pdf.beside is not None:                     # beside a drawing: one block at a time,
                html.flush()                               # to see when the words get past it
                pdf.past_beside()
        html.flush()
        values = {"title": title, "date": today(), **settings}
        headers_and_footers(pdf, settings, values, notes_folder)
        pdf.shrink()
        pdf.output(str(path))

    @staticmethod
    def check_image(image_path: Path) -> str | None:
        """fpdf2 needs the full path. A missing picture would stop the export,
        so we leave it out instead (None)."""
        return str(image_path) if image_path.is_file() else None


def layout(settings: dict[str, str]) -> tuple[int, float]:
    """columns: 2 and font-size: 9 (points) in a note's settings: (columns, scale).
    A smaller font shrinks everything with it: the page is laid out at our own size
    (SIZE), then shrunk (NotesPDF.shrink)."""
    try:
        columns = min(max(int(settings.get("columns", "1")), 1), 3)
        size = float(settings.get("font-size", SIZE))
    except ValueError:
        return 1, 1.0
    return columns, round(min(max(size / SIZE, 0.5), 1.5), 3)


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
        family = fonts(self.pdf)
        self.pdf.set_font(family.text, size=SIZE)
        self.pdf.write_html(safe(html, self.pdf), font_family=family.text, pre_code_font=family.code,
                            li_prefix_color=ACCENT)

    def write(self, block: Block) -> None:
        self.waiting.append(block)
        self.flush()


def beside_side(block: Block, pdf: FPDF) -> str:
    """ "right" or "left" for a ```plot block with place: right, when there is room
    for words beside it (one column); else ""."""
    if block.kind != "code" or block.language != "plot" or block.nested:
        return ""
    if not isinstance(pdf, NotesPDF) or pdf.columns > 1:
        return ""
    return plot.placement(block.text)


def flows_beside(block: Block) -> bool:
    """Words that can go beside a drawing: paragraphs, lists and formulas (a wide one
    is made smaller to fit). A heading, table, another drawing ... starts under it."""
    return block.kind in ("paragraph", "list", "numbered", "math") and not block.nested


def sized(source: str, pdf: FPDF) -> float:
    """A drawing that says its width: (cm) is that wide on paper, even when font-size: 9
    shrinks the page (NotesPDF.shrink): so it is drawn bigger by this much first."""
    scale = pdf.scale if isinstance(pdf, NotesPDF) else 1.0
    return scale if re.search(r"^\s*width\s*:", source, re.MULTILINE | re.IGNORECASE) else 1.0


HERE = ("math", "table", "quote", "frame", "rule", "code", "pagebreak")   # always drawn_here


def drawn_here(block: Block) -> bool:
    """Words, formulas, tables, quotes, code and rules are laid out by this file.
    A paragraph with a picture goes in as HTML, which fpdf2 draws well."""
    if block.kind in HERE or block.nested or block.small:
        return True
    if block.kind not in ("heading", "paragraph", "list", "numbered"):
        return False
    lines = block.items if block.kind in ("list", "numbered") else [block.text]
    return not any(span.kind == "image" for line in lines for span in parse_inline(line))


def bold_words(text: str) -> str:
    """The text in **bold**, but not its $formulas$ or [badges]{.red}: "**Result:** $a^2$"
    (bold around a formula would leave it as its LaTeX)."""
    parts = []
    for part in re.split(r"(\$[^$]+\$|\[[^\]\n]+\]\{\.[\w-]+\})", text):
        found = re.fullmatch(r"(\s*)(.*?)(\s*)", part, re.DOTALL)
        if part.startswith(("$", "[")) or found is None or not found[2]:
            parts.append(part)
        else:
            parts.append(f"{found[1]}**{found[2]}**{found[3]}")
    return "".join(parts)


def has_formulas(block: Block) -> bool:
    """A heading, paragraph, list or quote with a $formula$ in a sentence."""
    if block.kind not in ("heading", "paragraph", "list", "numbered", "quote"):
        return False
    lines = block.items if block.kind in ("list", "numbered") else [block.text]
    return any(span.kind == "math" for line in lines for span in parse_inline(line))


# Heading sizes (points) and the space above them (mm).
LEFT_FORMULA = 8.0                                         # mm in from the left: formulas: left
FORMULA_GAP = 0.2                                          # lines of space above and below a formula
FRAME_PAD = 4.0                                            # mm between a ::: frame and its words
SMALL = 0.85                                               # ::: small words: this much smaller
HEADINGS = {1: (22, 4.0), 2: (16, 6.5), 3: (13, 5.0), 4: (11.5, 4.5), 5: (11, 4.0), 6: (10, 4.0)}


class FormulaWriter:
    """Writes one block straight onto the page, line by line (Words), so a line with a
    tall formula is as tall as it needs to be. A quote's box goes behind its words."""

    def __init__(self, pdf: FPDF, html: HtmlWriter):
        self.pdf, self.html = pdf, html
        self.size: float = SIZE                           # points
        self.line: float = LINE                           # mm
        self.indent: float = 0                            # mm: more inside a quote
        self.in_item = 0                                  # > 0 under a list item
        self.lead: tuple[str, float] | None = None        # VI. ក.: the "VI. " (and its width) before ក.
        self.italic = False                               # True inside a quote
        self.color: tuple[int, int, int] = TEXT_COLOR     # the words' colour

    def write(self, block: Block, following: Block | None = None, then: Block | None = None) -> None:
        """Write the block. following is the block after it, and then the one after
        that: a heading stays on the same page as the start of what follows, like a
        word processor's "keep with next", and a question stays with its drawing."""
        pdf = self.pdf
        if block.small:                                   # ::: small: small grey words
            saved = self.size, self.line, self.color
            self.size, self.line, self.color = SIZE * SMALL, LINE * SMALL, MUTED
            self.write(dataclasses.replace(block, small=False), following, then)
            self.size, self.line, self.color = saved
            pdf.set_text_color(*self.color)
            return
        pdf.set_text_color(*self.color)
        if block.kind == "pagebreak":                     # a new page, even with columns
            if not at_page_top(pdf) or (isinstance(pdf, NotesPDF) and pdf.column > 0):
                pdf.add_page()
            return
        if block.kind == "math":
            self.display(block.text, block.number, left=block.style == "left")
        elif block.kind == "table":
            TableWriter(pdf, self.indent).write(block)
        elif block.kind == "quote":
            self.quote(block)
        elif block.kind == "frame":
            self.frame(block)
        elif block.kind == "code" and block.language == "plot" and self.drawing(
                block.text, self.least(following) if following is not None and following.plain else 0):
            pass                                           # drawn, by drawing()
        elif block.kind == "code":
            pdf.ln(LINE * 0.2)
            self.boxed(lambda: self.code_lines(block.text), fill=CODE_BACKGROUND)
            pdf.ln(LINE * 0.6)
        elif block.kind == "rule":                         # a light line across the page
            pdf.ln(LINE * 0.6)
            pdf.set_draw_color(*RULE_COLOR)
            pdf.set_line_width(0.4)
            pdf.line(pdf.l_margin + self.indent, pdf.get_y(), pdf.l_margin + pdf.epw, pdf.get_y())
            pdf.set_line_width(0.2)
            pdf.set_draw_color(0)
            pdf.ln(LINE * 0.6)
        elif not drawn_here(block):                        # a picture inside a quote
            pdf.set_left_margin(pdf.l_margin + self.indent)
            self.html.write(block)
            pdf.set_left_margin(pdf.l_margin - self.indent)
        elif block.kind == "heading":
            self.size, space = HEADINGS[block.level]
            self.line = self.size / pdf.k * 1.25           # the font's height and a little more
            heading = self.line * (1 + len(block.text) // 70) + space
            under = self.least(following)
            if following is not None and following.kind == "heading":   # ### then ####: the
                size, gap = HEADINGS[following.level]                    # second one keeps with
                under = gap + size / pdf.k * 1.25 + self.least(then)     # its block, so both do
            if following is not None and following.kind == "paragraph" and self.drawing_after(then):
                together = sum(self.line_heights(following.text)) + self.least(then)
                if together < pdf.page_break_trigger - pdf.t_margin - heading:   # a question, then
                    under = together                       # its drawing: all three stay together
            if pdf.get_y() + heading + under > pdf.page_break_trigger:
                next_area(pdf)                             # alone at the bottom of a page: no
            if not at_page_top(pdf):                       # no space above it at a page's top
                pdf.ln(space)
            look = heading_look(block.style)               # ## Answer {.center .blue} ...
            if look.band:                                  # ## Lesson {.band}: in a coloured band
                self.band(block)
            else:
                words = look.colors()[1]
                self.lines([block.text], indent=self.indent, family=fonts(pdf).heading,
                           color=rgb(words) if words else None, center=look.center, underline=look.underline)
            if block.level <= 2 and not (look.band or look.center or look.underline):   # a thin line
                pdf.set_draw_color(*RULE_COLOR)                                          # under the big ones
                pdf.line(pdf.l_margin + self.indent, pdf.get_y(), pdf.l_margin + pdf.epw, pdf.get_y())
                pdf.set_draw_color(0)
                pdf.ln(1.5)
            self.size, self.line = SIZE, LINE
            return                                         # the next block brings its own space
        elif block.kind == "paragraph":
            if self.keeps_with_next(block, following):      # a question stays with its figure,
                next_area(pdf)                              # "So:" with its answer
            self.lines([block.text], indent=self.indent, italic=self.italic)
        else:
            numbered = block.kind == "numbered"
            def marker(n: int) -> str:
                return f"{list_marker(block, n)} " if numbered else f"{BULLET} "
            for number, item in enumerate(block.items, start=1):
                measure = Words(pdf, self.size, gap=0)     # how wide its marker is: "III. "
                room = measure.width(measure.pieces(marker(number))) + pdf.get_string_width(" ")
                inner_blocks = block.nested.get(number - 1, [])
                if self.lead:                              # VI. ក. ...: this list is on the line
                    lead, back = self.lead                 # of the item it is in, after its number
                    self.lead = None
                    self.lines([item], indent=self.indent + 6 - back, italic=self.italic, start=number,
                               marker=lambda n, lead=lead: lead + marker(n))
                elif not item and inner_blocks and inner_blocks[0].kind in ("list", "numbered"):
                    self.lead = (marker(number), room)    # its first line is its list's first item
                else:
                    self.lines([item], indent=self.indent + 6, italic=self.italic, start=number,
                               marker=marker)
                for at, inner in enumerate(inner_blocks):  # under the item: a list's markers,
                    step = room if inner.kind in ("list", "numbered") else 6 + room   # and words,
                    self.indent += step                    # go under the item's words, not
                    self.in_item += 1                      # under its number
                    self.inner(inner, inner_blocks[at + 1:at + 3])
                    self.in_item -= 1
                    self.indent -= step
                if isinstance(pdf, NotesPDF):
                    pdf.past_beside()
        pdf.ln(LINE * 0.5)                                 # a gap after the block

    def band(self, block: Block) -> None:
        """A heading in a band across the page: its words in the band's colour, on it."""
        pdf = self.pdf
        look = heading_look(block.style)
        back, words = (rgb(c) for c in look.colors())
        page, top = pdf.page, pdf.get_y()
        at = len(pdf.pages[page].contents)
        pdf.ln(1.2)
        self.lines([block.text], indent=self.indent + 2.5, family=fonts(pdf).heading, color=words,
                   center=look.center, underline=look.underline)
        pdf.ln(0.6)
        bottom = pdf.get_y()
        def draw() -> None:
            pdf.set_fill_color(*back)
            pdf.rect(pdf.l_margin + self.indent, top, pdf.epw - self.indent, bottom - top, style="F",
                     round_corners=True, corner_radius=1.2)
        if pdf.page == page:                               # (a band never goes over a page break)
            behind(pdf, page, at, draw)
        pdf.ln(1.5)

    def drawing(self, source: str, keep: float = 0) -> bool:
        """A ```plot block's graph or drawing (markup/plot.py), in the middle, never
        wider than the column. keep: room (mm) to leave under it, for the answers that
        go with it (a ::: grid). False if nothing in it could be drawn."""
        pdf = self.pdf
        drawn = plot.draw(source, dpi=DPI)
        if drawn is None:
            return False
        width = min(drawn.width * MM / DPI / sized(source, pdf), pdf.epw - self.indent)
        height = width * drawn.height / drawn.width
        pdf.ln(LINE * 0.3)
        if pdf.get_y() + height + keep > pdf.page_break_trigger and not at_page_top(pdf):
            next_area(pdf)                                 # a drawing is never cut in two
        space = pdf.epw - self.indent - width               # align: left, right, or the middle
        left = pdf.l_margin + self.indent + {"left": 0, "right": space}.get(plot.alignment(source), space / 2)
        pdf.image(io.BytesIO(drawn.data), x=left, y=pdf.get_y(), w=width, h=height)
        pdf.set_y(pdf.get_y() + height)
        pdf.ln(LINE * 0.3)
        return True

    def inner(self, block: Block, following: list[Block]) -> None:
        """A block under a list item. A drawing with place: right goes beside the words
        after it there too, as at the top level (PdfExporter.export)."""
        pdf = self.pdf
        if isinstance(pdf, NotesPDF) and pdf.beside is not None and not flows_beside(block):
            pdf.end_beside()
        if side := beside_side(block, pdf):
            self.beside(block, side)
        else:
            self.write(block, *following)
        if isinstance(pdf, NotesPDF):
            pdf.past_beside()

    def beside(self, block: Block, side: str) -> None:
        """A ```plot block with place: right: the drawing at that side, at most 40% of
        the width (or place: right 50%), and the words after it go beside it (NotesPDF.make_room)."""
        pdf = self.pdf
        room = pdf.epw * plot.share(block.text)
        drawn = plot.draw(plot.beside_source(block.text, room / 10), dpi=DPI)   # (cm)
        if drawn is None or not isinstance(pdf, NotesPDF):
            self.write(block)
            return
        width = min(drawn.width * MM / DPI / sized(block.text, pdf), room)
        height = width * drawn.height / drawn.width
        if pdf.get_y() + height > pdf.page_break_trigger and not at_page_top(pdf):
            next_area(pdf)
        top = pdf.get_y() + LINE * 0.2
        left = pdf.l_margin + pdf.epw - width if side == "right" else pdf.l_margin + self.indent
        pdf.image(io.BytesIO(drawn.data), x=left, y=top, w=width, h=height)
        pdf.make_room(side, width, top + height + LINE * 0.5)

    def least(self, block: Block | None) -> float:
        """Roughly how much of the block must fit under a heading (mm): its first
        two lines, the top of a table, a whole formula ..."""
        if block is None or block.kind in ("pagebreak", "rule"):
            return 0
        if block.kind == "heading":
            size, space = HEADINGS[block.level]
            return space + size / self.pdf.k * 1.25 + 2 * LINE
        if block.kind == "math":
            drawn = formula.draw(block.text, SIZE * fonts(self.pdf).math_scale * 1.12, "#000000",
                                 dpi=DPI, display=True)
            return (drawn.height * MM / DPI if drawn else LINE) + 2 * LINE
        if block.kind == "table":                          # a small table: all of it (it isn't
            whole = TableWriter(self.pdf, self.indent).whole_height(block)   # split); else its
            if whole is not None:                                             # header and first row
                return whole
            return 1.5 * LINE if block.plain else 4 * LINE  # (a grid has no header)
        if block.kind == "code" and block.language == "plot":
            picture = plot.draw(block.text, dpi=DPI)
            if picture is not None:                        # the whole drawing, and room for
                width = min(picture.width * MM / DPI, self.pdf.epw - self.indent)   # a row of
                return width * picture.height / picture.width + 2 * LINE             # answers under it
        if block.kind == "frame":                          # its first block
            return LINE + (self.least(block.blocks[0]) if block.blocks else 0)
        if block.kind == "quote":                          # an alert's title, and what's under it
            title = 1.5 * LINE if block.alert else 0.5 * LINE
            return title + (self.least(block.blocks[0]) if block.blocks else LINE)
        if block.kind in ("paragraph", "list", "numbered") and (block.text or block.items):
            heights = self.line_heights(block.items[0] if block.items else block.text)
            # Its first two lines. With 3 or fewer it can't be split (no widows or
            # orphans, page_breaks), so all of them.
            return sum(heights if len(heights) < 4 else heights[:2]) + 0.5 * LINE
        return 2.5 * LINE

    def line_heights(self, text: str) -> list[float]:
        """How tall each line of these words will be (mm), wrapped to the column."""
        words = Words(self.pdf, SIZE, gap=LINE - SIZE / self.pdf.k)
        return [words.line_height(line)
                for line in words.wrap(words.pieces(text), self.pdf.epw - self.indent - 12)]

    def drawing_after(self, block: Block | None) -> bool:
        """True for a drawing that goes under the words before it (not beside them)."""
        return (block is not None and block.kind == "code" and block.language == "plot"
                and not beside_side(block, self.pdf))

    def keeps_with_next(self, block: Block, following: Block | None) -> bool:
        """True if a paragraph must go on to the next column or page, to stay with what
        is under it ("keep with next"): a question and its drawing, or a line or two
        that leads in to a formula, a box or a table ("So:" and the answer). Only if
        together they fit in a fresh column."""
        pdf = self.pdf
        if at_page_top(pdf) or following is None:
            return False
        lines = self.line_heights(block.text)
        if not self.drawing_after(following) and (following.kind not in ("math", "quote", "table")
                                                  or len(lines) > 2):
            return False
        need = sum(lines) + LINE * 0.8 + self.least(following)     # (and the gap between them)
        return pdf.get_y() + need > pdf.page_break_trigger and need < pdf.page_break_trigger - pdf.t_margin

    def quote(self, block: Block) -> None:
        """The blocks inside a quote, moved in, with a line down the left side. A quote is
        grey and slanted; an alert (> [!TIP]) has a coloured title and a pale box behind it."""
        pdf = self.pdf
        strong, pale = alert_colors(block.alert) if block.alert else ("#d0d7de", "")
        pdf.ln(LINE * 0.2)
        if pdf.get_y() + self.least(block) > pdf.page_break_trigger and not at_page_top(pdf):
            next_area(pdf)                 # no room for its title and first lines: on the next page
        self.boxed(lambda: self.quote_inside(block, strong), fill=rgb(pale) if pale else None,
                   bar=rgb(strong))
        pdf.ln(LINE * 0.5)

    def frame(self, block: Block) -> None:
        """::: frame: its blocks in a thin box, moved in from all four sides, with the
        box's corners in its colour (like an exam's front page)."""
        pdf = self.pdf
        pdf.ln(LINE * 0.3)
        if pdf.get_y() + self.least(block) > pdf.page_break_trigger and not at_page_top(pdf):
            next_area(pdf)
        def inside() -> None:
            saved, right = self.indent, pdf.r_margin
            self.indent += FRAME_PAD
            pdf.set_right_margin(right + FRAME_PAD)        # (the words stop short of its right side)
            pdf.ln(FRAME_PAD * 0.6)
            for inner in block.blocks:
                self.write(inner)
            pdf.ln(FRAME_PAD * 0.3)
            self.indent = saved
            pdf.set_right_margin(right)
        self.boxed(inside, border=rgb(badge_colors(block.style)[0]))
        pdf.ln(LINE * 0.5)

    def boxed(self, content, fill=None, bar=None, border=None) -> None:  # type: ignore[no-untyped-def]
        """Write content(), with a box behind it: a fill colour, a line down its left
        side (bar), a thin line all round with its corners in a colour (border), or
        some of them. The box can only be drawn once the content is in, when its size
        is known, so it is put behind it (behind()), on each page it is on."""
        pdf = self.pdf
        assert isinstance(pdf, NotesPDF)
        first, top = (pdf.page, pdf.column), pdf.get_y()
        start = len(pdf.pages[pdf.page].contents)         # where the box goes in, behind the words
        indent, width = self.indent, pdf.epw - self.indent
        content()
        last, bottom = (pdf.page, pdf.column), pdf.get_y()
        for area in pdf.areas(first, last):                # each page and column it is in
            above = top if area == first else pdf.t_margin
            below = bottom if area == last else pdf.ends.get(area, float(pdf.page_break_trigger or 0))
            if below - above < 0.5:                        # nothing of it here
                continue
            left = pdf.column_left(area[1]) + indent if pdf.columns > 1 else pdf.page_left + indent
            def box(above: float = above, below: float = below, left: float = left) -> None:
                if fill:
                    pdf.set_fill_color(*fill)
                    pdf.rect(left, above, width, below - above, style="F", round_corners=bar is None,
                             corner_radius=1.2)
                if bar:
                    pdf.set_draw_color(*bar)
                    pdf.set_line_width(0.8)
                    pdf.line(left + 0.4, above, left + 0.4, below)
                if border:
                    frame_lines(pdf, left, above, left + width, below, border)
            behind(pdf, area[0], start if area[0] == first[0] else 0, box)

    def code_lines(self, code: str) -> None:
        """A code block's lines, as they are: every space kept, a line too long for the
        page carried on below it."""
        pdf = self.pdf
        size = self.size * CODE_SCALE
        height = size / pdf.k * 1.45
        pdf.set_font(fonts(pdf).code, "", size)
        fits = max(10, int((pdf.epw - self.indent - 8) / pdf.get_string_width("M")))   # letters a line
        pdf.ln(2.5)
        chunks = [line[at:at + fits] for line in code.expandtabs(4).split("\n")
                  for at in range(0, max(len(line), 1), fits)]
        breaks = page_breaks(pdf, [height] * len(chunks))
        for row, chunk in enumerate(chunks):
            if row in breaks:
                next_area(pdf)
            top = pdf.get_y()
            pdf.set_text_color(*TEXT_COLOR)
            pdf.text(pdf.l_margin + self.indent + 4, top + height * 0.72, safe(chunk, pdf))   # this column
            pdf.set_y(top + height)
        pdf.ln(2.5)

    def quote_inside(self, block: Block, strong: str) -> None:
        self.pdf.ln(LINE * 0.3)
        saved = self.indent, self.italic, self.color
        self.indent += 5
        if block.alert:
            self.lines([bold_words(block.title)], indent=self.indent, color=rgb(strong))
            self.pdf.ln(-LINE * 0.25 if block.blocks else LINE * 0.3)   # (only a title: room under it)
        else:
            self.italic, self.color = True, MUTED               # grey, like the preview
        for inner in block.blocks:
            self.write(inner)
        self.indent, self.italic, self.color = saved
        self.pdf.set_text_color(*self.color)

    def lines(self, texts: list[str], indent: float = 0, italic: bool = False, marker=None,
              start: int = 1, color: tuple[int, int, int] | None = None, family: str = "",
              center: bool = False, underline: bool = False) -> None:
        """Each text as lines of words and formulas, wrapped to the page. marker(n)
        gives a list item's bullet or number, which goes before its first line. center
        puts each line in the middle; underline draws a line under its words."""
        pdf = self.pdf
        words = Words(pdf, self.size, gap=self.line - self.size / pdf.k, family=family)
        color = color or self.color
        for number, text in enumerate(texts, start=start):
            mark: list[Piece] = []
            if marker:
                bullet = marker(number).startswith(BULLET)        # a bullet is in the accent colour
                mark = words.pieces(marker(number), color=ACCENT if bullet else color)
            room = words.width(mark) + (pdf.get_string_width(" ") if mark else 0)
            pieces = words.pieces(text, "I" if italic else "", color)
            wrapped = words.wrap(pieces, pdf.epw - indent - room)
            heights = [words.line_height(line) for line in wrapped]
            breaks = page_breaks(pdf, heights)
            for row, (line, height) in enumerate(zip(wrapped, heights, strict=True)):
                if row in breaks:
                    next_area(pdf)
                top, left = pdf.get_y(), pdf.l_margin + indent     # (after a break: the new column's)
                if row == 0 and mark:
                    words.draw_line(mark, left, top, above=words.above(line))
                x = left + room
                if center:
                    x += max(0.0, (pdf.epw - indent - room - words.width(line)) / 2)
                words.draw_line(line, x, top)
                if underline:
                    under = top + words.gap / 2 + words.above(line) + 0.12 * words.em
                    pdf.set_draw_color(*color)
                    pdf.set_line_width(max(0.25, 0.06 * words.em))
                    pdf.line(x, under, x + words.width(line), under)
                    pdf.set_line_width(0.2)
                    pdf.set_draw_color(0)
                pdf.set_y(top + height)
        pdf.set_text_color(*self.color)

    def display(self, latex: str, number: str = "", left: bool = False) -> None:
        """A formula on its own line, in the middle of the column (or, left, a little in
        from its left side), and its equation number, if it has one, at the right: (1)."""
        pdf = self.pdf
        drawn = formula.draw(latex, SIZE * fonts(pdf).math_scale * 1.12, "#%02x%02x%02x" % TEXT_COLOR,
                             dpi=DPI, display=True)
        pdf.ln(LINE * FORMULA_GAP)
        top = pdf.get_y()
        if drawn is None:                                  # can't be drawn: show the LaTeX
            pdf.set_font(fonts(pdf).code, size=SIZE)
            pdf.multi_cell(0, LINE, safe(f"$${latex}$$", pdf), align="C")
            height = pdf.get_y() - top
        else:
            width, height = drawn.width / DPI * MM, drawn.height / DPI * MM
            room = pdf.epw - self.indent
            if width > room:                               # wider than the column: smaller
                width, height = room, height * room / width
            if top + height > pdf.page_break_trigger:      # no room left on this page
                next_area(pdf)
                top = pdf.get_y()
            space = pdf.epw - self.indent - width
            inset = 0 if self.in_item else LEFT_FORMULA    # under a list item: under its words
            x = pdf.l_margin + self.indent + (min(inset, max(0, space)) if left else max(0, space) / 2)
            pdf.image(io.BytesIO(drawn.png), x=x, y=top, w=width, h=height)
            pdf.set_y(top + height)
        if number:
            below = pdf.get_y()
            pdf.set_font(fonts(pdf).text, size=SIZE)
            pdf.set_xy(pdf.l_margin, top + height / 2 - LINE / 2)          # level with its middle
            pdf.cell(pdf.epw, LINE, f"({number})", align="R")
            pdf.set_xy(pdf.l_margin, below)
        pdf.ln(LINE * FORMULA_GAP)


class NotesPDF(FPDF):
    """An FPDF with columns, that remembers how far down each column its words
    went, for the boxes of quotes that go on over a break (FormulaWriter.boxed).

    A compact PDF (scale below 1) is laid out on a bigger page, then each page is
    shrunk to A4 at the end (shrink): smaller text, without changing every size."""
    GAP = 8.0                                   # mm between two columns

    def __init__(self, columns: int = 1, scale: float = 1.0) -> None:
        super().__init__(format=(A4[0] / scale, A4[1] / scale))
        self.columns, self.column, self.scale = columns, 0, scale
        self.page_left, self.page_right = self.l_margin, self.r_margin
        self.ends: dict[tuple[int, int], float] = {}   # (page, column) -> how far down it went
        self.typefaces = BUILT_IN               # (FPDF has a .fonts of its own)
        self.notes_folder: str | Path | None = None  # where a note's own fonts may be
        # A drawing with words beside it: (page, column, its bottom, the margins before)
        self.beside: tuple[int, int, float, float, float] | None = None

    def make_room(self, side: str, width: float, bottom: float) -> None:
        """Words go beside a drawing, width wide, until they get below bottom."""
        self.beside = (self.page, self.column, bottom, self.l_margin, self.r_margin)
        if side == "right":
            self.set_right_margin(self.r_margin + width + self.GAP / 2)
        else:
            self.set_left_margin(self.l_margin + width + self.GAP / 2)
        self.set_x(self.l_margin)

    def end_beside(self, below: bool = True) -> None:
        """The full width again; below: also go under the drawing."""
        if self.beside is None:
            return
        page, column, bottom, left, right = self.beside
        self.beside = None
        self.set_left_margin(left)
        self.set_right_margin(right)
        if below and (page, column) == (self.page, self.column):
            self.set_y(max(self.get_y(), bottom))
        self.set_x(self.l_margin)

    def past_beside(self) -> None:
        """If the words have gone below the drawing (or to the next page), the full width again."""
        if self.beside is not None:
            page, column, bottom = self.beside[:3]
            if (page, column) != (self.page, self.column) or self.get_y() >= bottom:
                self.end_beside(below=False)

    @property
    def column_width(self) -> float:
        return (self.w - self.page_left - self.page_right - self.GAP * (self.columns - 1)) / self.columns

    def column_left(self, column: int) -> float:
        return self.page_left + column * (self.column_width + self.GAP)

    def use_column(self, column: int) -> None:
        self.column = column
        self.set_left_margin(self.column_left(column))
        self.set_right_margin(self.w - self.column_left(column) - self.column_width)

    def next_area(self) -> None:
        """Go on in the next column, or on a new page after the last one."""
        self.end_beside(below=False)
        if self.column + 1 < self.columns:
            self.ends[(self.page, self.column)] = self.get_y()
            self.use_column(self.column + 1)
            self.set_xy(self.l_margin, self.t_margin)
        else:
            self.add_page()

    @property
    def accept_page_break(self) -> bool:
        """fpdf2 asks this before it starts a new page by itself (in write_html):
        with columns, the next column comes first."""
        if self.auto_page_break and self.column + 1 < self.columns:
            self.next_area()
            return False
        return self.auto_page_break

    def add_page(self, *args, **kwargs) -> None:  # type: ignore[no-untyped-def, override]
        if self.page:
            self.ends[(self.page, self.column)] = self.get_y()
        self.end_beside(below=False)                      # a new page has its full width
        if self.columns > 1:
            self.use_column(0)
        super().add_page(*args, **kwargs)

    def areas(self, first: tuple[int, int], last: tuple[int, int]) -> list[tuple[int, int]]:
        """Every (page, column) from first to last."""
        return [(page, column) for page in range(first[0], last[0] + 1) for column in range(self.columns)
                if first <= (page, column) <= last]

    def shrink(self) -> None:
        """Make every page A4, shrinking what is on it to fit (a compact PDF)."""
        if self.scale == 1:
            return
        for number in range(1, self.pages_count + 1):
            page = self.pages[number]
            width, height = page.dimensions()
            page.set_dimensions(width * self.scale, height * self.scale)
            page.contents[0:0] = b"q %.5f 0 0 %.5f 0 0 cm\n" % (self.scale, self.scale)
            page.contents += b"\nQ\n"
            for link in page.annots:                       # links move and shrink too
                corners = [float(n) * self.scale for n in str(link.rect).strip("[]").split()]
                link.rect = "[" + " ".join(f"{n:.2f}" for n in corners) + "]"


A4 = (210.0, 297.0)                             # mm


def next_area(pdf: FPDF) -> None:
    """The next column, or a new page."""
    if isinstance(pdf, NotesPDF):
        pdf.next_area()
    else:
        next_area(pdf)


def behind(pdf: FPDF, page: int, at: int, draw) -> None:  # type: ignore[no-untyped-def]
    """Do draw(), but put what it draws behind what is already on the page.

    A PDF page is a list of drawing commands, done in order, so a box drawn after
    the words would cover them. So draw() draws as usual, at the end of this page,
    and its commands are then moved back to place at on the given page. q and Q
    around them keep their colours from leaking into what comes after."""
    here = pdf.pages[pdf.page].contents
    start = len(here)
    saved = pdf.fill_color, pdf.draw_color, pdf.line_width
    draw()
    commands = bytes(here[start:])
    del here[start:]
    pdf.fill_color, pdf.draw_color, pdf.line_width = saved   # as if nothing was drawn
    pdf.pages[page].contents[at:at] = b"q\n" + commands + b"Q\n"


@dataclass
class Piece:
    """One word or formula on a line: how wide it is (mm), the space after it,
    and how far it reaches above and below the line the words sit on."""
    width: float
    space: float
    above: float
    below: float
    text: str = ""
    style: str = ""                                       # "B", "I", "U" ... ; "code" for the code font
    png: bytes = b""                                      # a formula's picture
    color: tuple[int, int, int] = TEXT_COLOR
    link: str = ""
    lead: float = 0                                       # mm before its letters (code's badge)
    fill: tuple[int, int, int] | None = None              # the box behind it: `code`, [EASY]{.green}
    soft: bool = False                                    # a line may break after it, with no space
                                                          # there: between two Khmer words
    breaks: bool = False                                  # the line ends after it (a line ending in \)
    family: str = ""                                      # its font, if not the words' own


WORD = re.compile(r"\S+\s*|\s+")                          # a word with the spaces after it
CODE_PAD = 0.8                                            # mm of badge on each side of `code`
CODE_SCALE = 0.88                                         # code letters are big: a little smaller
BADGE_PAD = 1.2                                           # mm of colour on each side of a badge


def joins(piece: Piece, after: Piece) -> bool:
    """True if the next piece is more of the same word, cut only where a line may
    break (Khmer words): it is drawn together with this one."""
    return (piece.soft and not piece.space and not piece.png and not after.png and not after.lead
            and (piece.style, piece.color, piece.link, piece.fill, piece.family) ==
            (after.style, after.color, after.link, after.fill, after.family))


class Words:
    """Lays words and formulas out in lines by hand. fpdf2's write() wraps words
    itself, but gives every line the same height, so a tall formula would run into
    the line above. Here each line is as tall as its tallest piece."""

    def __init__(self, pdf: FPDF, size: float, gap: float, family: str = ""):
        self.pdf, self.size, self.gap = pdf, size, gap   # points; mm between two lines
        self.em = size / pdf.k                            # the font's size in mm
        self.fonts = fonts(pdf)
        self.family = family or self.fonts.text           # the words' font (a heading's: Sora)
        # the Khmer letters' font, if they have their own (font: Georgia in a Khmer note)
        self.khmer = self.fonts.khmer_heading if self.family == self.fonts.heading else self.fonts.khmer
        self.letters: dict[tuple[str, str], dict[int, int]] = {}   # (family, style) -> its letters

    def pieces(self, text: str, style: str = "", color: tuple[int, int, int] = TEXT_COLOR) -> list[Piece]:
        """The text cut into words and formulas. style is for all of it: "B" in a table's
        header, "I" in a quote."""
        pdf = self.pdf
        found: list[Piece] = []
        for span in parse_inline(text.replace("\n", " ").replace("\t", " ")):
            if span.kind == "break":                       # a line that ended with \
                if found:
                    found[-1].breaks = True
                continue
            if span.kind == "math":
                drawn = formula.draw(span.text, self.size * self.fonts.math_scale, "#%02x%02x%02x" % color,
                                     dpi=DPI)
                if drawn is not None:
                    width, height, depth = (pixels / DPI * MM
                                            for pixels in (drawn.width, drawn.height, drawn.depth))
                    found.append(Piece(width, 0, height - depth, depth, png=drawn.png))
                    continue
                span = Span("code", f"${span.text}$")      # can't be drawn: its LaTeX
            letters = style + {"bold": "B", "italic": "I", "link": "U", "badge": "B"}.get(span.kind, "")
            kind = "code" if span.kind == "code" else "".join(sorted(set(letters), key="BIU".index))
            link = span.target if span.kind == "link" else ""
            own = ""                                       # [សាលា]{font="Moul"}: its font
            if span.kind == "font":
                chosen = note_font(pdf, span.target)
                own = (chosen[1] if self.family == self.fonts.heading else chosen[0]) if chosen else ""
            self.font(kind, own)
            words = f"[{span.text}]" if span.kind == "image" else span.text
            first = len(found)
            for word in WORD.findall(words):
                bare = safe(word.rstrip(), pdf)
                space = pdf.get_string_width(" ") * (len(word) - len(word.rstrip()))
                if not bare:                               # just spaces: they go after the last piece
                    if found:
                        found[-1].space += space
                    continue
                for khmer_word in word_breaks(bare) if has_khmer(bare) else [bare]:   # Khmer: a line
                    khmer_word = khmer_word.replace(ZERO_WIDTH_SPACE, "")              # may break between
                    upright = kind.replace("I", "") if has_khmer(khmer_word) else kind   # words. Khmer is
                    for part, part_style, family in self.by_font(khmer_word, upright, own):  # never
                        self.font(part_style, family)                                      # slanted
                        found.append(Piece(pdf.get_string_width(part), 0, 0.75 * self.em, 0.25 * self.em,
                                           part, part_style, b"", LINK_BLUE if link else color, link,
                                           family=family))
                    found[-1].soft = True
                found[-1].soft = False
                found[-1].space = space
                self.font(kind, own)
            if span.kind in ("code", "badge") and len(found) > first:   # a box behind it
                words_color, back = ((color, CODE_BACKGROUND) if span.kind == "code"
                                     else tuple(rgb(c) for c in badge_colors(span.target)))
                pad = CODE_PAD if span.kind == "code" else BADGE_PAD
                for piece in found[first:]:
                    piece.fill = back
                    piece.color = words_color if span.kind == "badge" else piece.color
                found[first].lead = pad                    # room for the box at both ends
                found[first].width += pad
                found[-1].width += pad
        return found

    def by_font(self, word: str, style: str, own: str = "") -> list[tuple[str, str, str]]:
        """The word cut where its font changes: (part, style, family). Khmer letters get
        their own font if they have one (self.khmer), and a letter the font lacks, like
        ∈, gets the fallback font (style "fallback"). Most words come back whole.
        own is a font the words chose for themselves: all their letters use it."""
        parts: list[tuple[str, str, str]] = []
        for letter in word:
            usual = self.khmer if self.khmer and KHMER.match(letter) else ""
            family = own if own and ord(letter) in self.letters_of(style, own) else usual   # (own lacks
            wanted = style if style == "code" or ord(letter) in self.letters_of(style, family) else "fallback"
            if not self.fonts.fallback and wanted == "fallback":                              # it: usual)
                wanted = style                             # no fallback font: as it is
            if parts and parts[-1][1:] == (wanted, family):
                parts[-1] = (parts[-1][0] + letter, wanted, family)
            else:
                parts.append((letter, wanted, family))
        return parts

    def letters_of(self, style: str, family: str) -> dict[int, int]:
        """The letters a font has (its "cmap")."""
        if (family, style) not in self.letters:
            self.font(style, family)
            self.letters[family, style] = self.pdf.current_font.cmap if self.fonts.unicode else {}
        return self.letters[family, style]

    def font(self, style: str, family: str = "") -> None:
        if style == "fallback":
            self.pdf.set_font(self.fonts.fallback, "", self.size)
        elif style == "code":
            self.pdf.set_font(self.fonts.code, "", self.size * CODE_SCALE)
        else:
            self.pdf.set_font(family or self.family, style, self.size)

    @staticmethod
    def width(pieces: list[Piece]) -> float:
        """How wide the pieces are on one line, without the space after the last."""
        return sum(p.width + p.space for p in pieces) - (pieces[-1].space if pieces else 0)

    @staticmethod
    def wrap(pieces: list[Piece], width: float) -> list[list[Piece]]:
        """The pieces as lines no wider than width. A line only breaks at a space:
        pieces with none between them, like "m" and the formula in m$^2$, stay
        together (unless together they are wider than a whole line). A formula is
        never cut."""
        words: list[list[Piece]] = [[]]                   # pieces with no space between them
        for piece in pieces:
            words[-1].append(piece)
            if piece.space or piece.soft or piece.breaks:  # (or between two Khmer words)
                words.append([])
        lines: list[list[Piece]] = [[]]
        used = 0.0
        for word in (word for word in words if word):
            size = sum(piece.width + piece.space for piece in word) - word[-1].space
            if lines[-1] and used + size > width + 0.01:
                lines.append([])
                used = 0
            if size > width:                               # too wide for a line: cut between its pieces
                for piece in word:
                    if lines[-1] and used + piece.width > width + 0.01:
                        lines.append([])
                        used = 0
                    lines[-1].append(piece)
                    used += piece.width + piece.space
            else:
                lines[-1] += word
                used += size + word[-1].space
            if word[-1].breaks:                            # a line ending with \: a new one
                lines.append([])
                used = 0
        return [line for line in lines if line] or [[]]

    def above(self, line: list[Piece]) -> float:
        """How far the line reaches above its baseline: its tallest piece."""
        return max([0.75 * self.em] + [p.above for p in line])

    def line_height(self, line: list[Piece]) -> float:
        below = max([0.25 * self.em] + [p.below for p in line])
        return self.above(line) + below + self.gap

    def draw_line(self, line: list[Piece], left: float, top: float, above: float | None = None) -> None:
        """Draw the line from left, its baseline above (or its tallest piece) below top."""
        pdf = self.pdf
        baseline = top + self.gap / 2 + (self.above(line) if above is None else above)
        x = left
        for number, piece in enumerate(line):
            if piece.fill and (number == 0 or line[number - 1].fill != piece.fill or piece.lead):
                self.badge(line[number:], x, baseline)
            if piece.png:
                pdf.image(io.BytesIO(piece.png), x=x, y=baseline - piece.above, w=piece.width,
                          h=piece.above + piece.below)
            elif not (number and joins(line[number - 1], piece)):   # drawn with the piece before
                self.font(piece.style, piece.family)
                pdf.set_text_color(*piece.color)
                text, last = piece.text, number
                while last + 1 < len(line) and joins(line[last], line[last + 1]):   # a word's
                    last += 1                              # syllables, drawn as one
                    text += line[last].text
                self.put(text, x + piece.lead, baseline)
            if piece.link:
                pdf.link(x, baseline - piece.above, piece.width, piece.above + piece.below, piece.link)
            x += piece.width + piece.space

    def put(self, text: str, x: float, baseline: float) -> None:
        """Write the text with its baseline at (x, baseline). fpdf2's text() can't shape
        Khmer; its cell() can, so a PDF with shaping on writes with cell() instead."""
        pdf = self.pdf
        if not pdf.text_shaping:
            pdf.text(x, baseline, text)
            return
        margin, pdf.c_margin = pdf.c_margin, 0
        pdf.set_xy(x, baseline - 0.3 * pdf.font_size)     # cell() puts the baseline 0.3 em down
        pdf.cell(text=text, h=0)
        pdf.c_margin = margin

    def badge(self, line: list[Piece], x: float, baseline: float) -> None:
        """A pale rounded box behind `code` or a badge, as far as it goes on this line."""
        fill = line[0].fill or CODE_BACKGROUND
        width = 0.0
        for number, piece in enumerate(line):
            if piece.fill != fill or (number and piece.lead):
                break
            width += piece.width
            if number + 1 < len(line) and line[number + 1].fill == fill and not line[number + 1].lead:
                width += piece.space                       # the space between two of its words
        self.pdf.set_fill_color(*fill)
        self.pdf.rect(x, baseline - 0.78 * self.em, width, 1.04 * self.em, style="F",
                      round_corners=True, corner_radius=0.7)


Lines = list[list[Piece]]  # a cell's words, wrapped: its lines, each a list of pieces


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

    def wrap(self, pieces: list[Piece], width: float) -> list[list[Piece]]:
        return self.words.wrap(pieces, width)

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
CORNER = 5.0            # mm: how long a ::: frame's coloured corners are


def frame_lines(pdf: FPDF, left: float, top: float, right: float, bottom: float,
                colour: tuple[int, int, int]) -> None:
    """A thin grey box, with a short thick bar in the colour along both sides of each corner."""
    pdf.set_draw_color(*RULE_COLOR)
    pdf.set_line_width(0.25)
    pdf.rect(left, top, right - left, bottom - top)
    pdf.set_draw_color(*colour)
    pdf.set_line_width(0.9)
    for x, y, across, down in ((left, top, 1, 1), (right, top, -1, 1), (left, bottom, 1, -1),
                               (right, bottom, -1, -1)):
        pdf.line(x, y, x + across * CORNER, y)                 # along the top or bottom
        pdf.line(x, y, x, y + down * CORNER)                   # and down or up the side


def at_page_top(pdf: FPDF) -> bool:
    return pdf.get_y() <= pdf.t_margin + 0.01


def page_breaks(pdf: FPDF, heights: list[float]) -> set[int]:
    """Where a block of lines (their heights, in mm) must go on to a new page: the
    lines that start one. Like a word processor, it never leaves the first line alone
    at the bottom of a page (an "orphan"), or the last line alone at the top of the
    next (a "widow"): a line moves over with it."""
    breaks: set[int] = set()
    y, row = pdf.get_y(), 0
    while row < len(heights):
        fits, bottom = 0, y
        while row + fits < len(heights) and bottom + heights[row + fits] <= pdf.page_break_trigger:
            bottom += heights[row + fits]
            fits += 1
        if row + fits == len(heights):                     # the rest fits
            break
        take = fits
        if len(heights) - row - take == 1 and take >= 2:
            take -= 1                                      # a widow: one more line goes over
        if row == 0 and take == 1:
            take = 0                                       # an orphan: the first line goes over
        if take == 0 and y <= pdf.t_margin + 0.01:
            take = max(fits, 1)                            # a whole page can't help: cut it here
        row += take
        breaks.add(row)
        y = pdf.t_margin
    return breaks


# A header and a footer go in the page's margins, in small grey letters, with a thin line.
TOP_WITH_HEADER = 21.0                                     # mm above the text, with a header
HEADER_SIZE = 8.5                                          # points
LOGO_HEIGHT = 7.0                                          # mm


@dataclass
class Margin:
    """Where a header or footer goes on the page (mm from the top), and how it looks."""
    which: str                                             # "header" or "footer"
    top: float                                             # its words' top
    rule: float                                            # its line
    away: float                                            # which way a second line goes: +1 or -1
    band: tuple[float, float]                              # a band's top and bottom


def margins(pdf: FPDF) -> list[Margin]:
    return [Margin("header", 10.0, 15.5, 1, (7.5, 15.5)),
            Margin("footer", pdf.h - 13.8, pdf.h - 15.5, -1, (pdf.h - 15.5, pdf.h - 7.5))]


def headers_and_footers(pdf: FPDF, settings: dict[str, str], values: dict[str, str],
                        notes_folder: str | Path = ".") -> None:
    """Write the header and footer on every page, once the pages are all there, so
    {pages} is known. Each is "left | centre | right", with **bold** and $maths$;
    {page}, {pages}, {title}, {date}, and any other setting of the note, are filled
    in. The other settings are in front_matter.py: first-header, page-start ..."""
    if not has_margins(settings):
        return
    pdf.set_auto_page_break(False)                         # writing in the margins is fine here
    if isinstance(pdf, NotesPDF):                          # across the page, not one column
        pdf.set_left_margin(pdf.page_left)
        pdf.set_right_margin(pdf.page_right)
    logo = logo_file(settings.get("logo", ""), notes_folder)
    pages = pdf.pages_count
    for page in range(1, pages + 1):
        pdf.page = page
        pdf.font_family = ""                               # fpdf2 thinks the font and colours are
        pdf.fill_color = pdf.draw_color = pdf.text_color = None   # set: they are on the last page,
        pdf.set_font(fonts(pdf).text, "", HEADER_SIZE)     # not this one
        for margin in margins(pdf):
            text = margin_text(settings, margin.which, page, pages, values)
            hidden = page == 1 and "first-header" in settings and not text   # (first-header: with
            pictured = logo if margin.which == "header" and not hidden else None   # nothing: no logo)
            if text or pictured:                           # a logo alone makes a header too
                margin_line(pdf, text, margin, settings, pictured)
    pdf.set_draw_color(0)
    pdf.set_text_color(*TEXT_COLOR)


def logo_file(name: str, notes_folder: str | Path) -> Path | None:
    """logo: images/logo.png, from the notes folder; None if there is no such picture."""
    if not name:
        return None
    path = Path(name).expanduser()
    path = path if path.is_absolute() else Path(notes_folder) / path
    return path if path.is_file() else None


def margin_line(pdf: FPDF, line: str, margin: Margin, settings: dict[str, str], logo: Path | None) -> None:
    """One header or footer: its band, its words in three parts, its line(s), its logo."""
    colour = settings.get(f"{margin.which}-color", "").strip().lower()
    band = settings.get(f"{margin.which}-band", "").strip().lower()
    strong, pale = badge_colors(band or colour) if (band or colour) else ("", "")
    words_colour = rgb(strong) if strong else MUTED
    left, right = pdf.l_margin, pdf.w - pdf.r_margin
    if band:                                               # a pale band behind it
        pdf.set_fill_color(*rgb(pale))
        pdf.rect(left, margin.band[0], right - left, margin.band[1] - margin.band[0], style="F")
    if logo is not None:                                   # the picture, then the words after it
        try:
            shown = pdf.image(str(logo), x=left + (1.5 if band else 0), y=margin.top - 2.2, h=LOGO_HEIGHT)
            left += shown.rendered_width + 2.5
        except (OSError, ValueError, FPDFException):        # not a picture fpdf2 can read: left out
            pass
    inset = 2.0 if band else 0.0                           # (in a band: not at its very edge)
    words = Words(pdf, HEADER_SIZE, gap=0)
    for text, align in zip(three_parts(line), "LCR", strict=True):
        if not text:
            continue
        pieces = words.pieces(text, color=words_colour)
        width = words.width(pieces)
        x = {"L": left + inset, "C": (pdf.l_margin + right - width) / 2, "R": right - inset - width}[align]
        words.draw_line(pieces, x, margin.top)
    rule = settings.get(f"{margin.which}-rule", "line").strip().lower()
    if rule == "none":
        return
    pdf.set_draw_color(*(rgb(strong) if strong else RULE_COLOR))
    pdf.set_line_width(0.2 if rule != "thick" else 0.5)
    pdf.line(pdf.l_margin, margin.rule, right, margin.rule)
    if rule == "double":                                   # a second line, a little away
        pdf.line(pdf.l_margin, margin.rule + 0.8 * margin.away, right, margin.rule + 0.8 * margin.away)


def rgb(color: str) -> tuple[int, int, int]:
    """"#1a7f37" -> (26, 127, 55)"""
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


def safe(text: str, pdf: FPDF | None = None) -> str:
    """The app's fonts have every letter (or DejaVu Sans does), so with them text
    goes in as it is. The built-in PDF fonts only have the letters of Windows' "cp1252": Latin
    letters, and dashes, curly quotes and ... too. Other letters become "?" instead
    of crashing. (fpdf2's add_font() can load a font with more letters.) fpdf2 wants
    them as Latin-1 text, which keeps each one's number: – is 150 in both.
    A letter with an accent the fonts don't have loses the accent: Erdős -> Erdos."""
    if pdf is not None and fonts(pdf).unicode:
        return text
    def plain(match: re.Match[str]) -> str:
        bare = unicodedata.normalize("NFKD", match[0])[0]      # ő -> o and its accent
        return bare if bare != match[0] and bare.encode("cp1252", "ignore") else "?"
    text = re.sub(r"[^\x00-\x7f]", lambda m: m[0] if m[0].encode("cp1252", "ignore") else plain(m), text)
    return text.encode("cp1252", "replace").decode("latin-1")
