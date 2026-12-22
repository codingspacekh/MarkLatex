"""The PDF exporter: a note in, a PDF file out."""
from pathlib import Path

from marklatex.exporters.base import Exporter
from marklatex.exporters.pdf.blocks import (
    BlockWriter,
    HtmlWriter,
    beside_side,
    drawn_here,
    flows_beside,
)
from marklatex.exporters.pdf.fonts import fonts, load_fonts
from marklatex.exporters.pdf.margins import TOP_WITH_HEADER, headers_and_footers
from marklatex.exporters.pdf.page import NotesPDF, layout
from marklatex.exporters.pdf.page_border import draw_page_border, make_room
from marklatex.exporters.pdf.style import DPI, SIZE, TEXT_COLOR, rgb
from marklatex.exporters.pdf.tables import TableWriter
from marklatex.exporters.pdf.watermark import draw_watermark
from marklatex.markup.alerts import word_color
from marklatex.markup.formulas.batch import Request, draw_ahead
from marklatex.markup.front_matter import (
    has_header,
    hyphenates,
    justified,
    margin_values,
    page_number,
    page_start,
    paper,
)
from marklatex.markup.latex.references import PAGE
from marklatex.markup.note import Note
from marklatex.markup.page_border import page_border
from marklatex.markup.parser import Block, block_words, every_block, parse_inline
from marklatex.markup.spacing import spacing
from marklatex.markup.watermark import watermark


def formula_requests(blocks: list[Block], math_scale: float) -> list[Request]:
    """The formulas the PDF will draw, as it draws them: in the words (Words.cut), in
    tables (TableWriter) and on lines of their own (display_formula). Ones in headings
    and small words are left out: they are few, and drawn when they come."""
    words, table, display = SIZE * math_scale, TableWriter.SIZE * math_scale, SIZE * math_scale * 1.12
    found: list[Request] = []
    for block in every_block(blocks):
        if block.kind == "math":
            found.append((block.text, display, DPI, True))
            continue
        if block.kind == "table":
            texts = [cell for row in block.rows for cell in row]
            size = SIZE * math_scale if block.plain else table     # (a ::: grid: as big as the words)
        elif block.kind == "definitions":
            texts, size = [part for row in block.rows for part in row], words
        elif block.kind in ("paragraph", "list", "numbered"):
            texts, size = [block.text, *block.items], words
        else:
            continue
        found += [(span.text, size, DPI, False) for text in texts for span in parse_inline(text)
                  if span.kind == "math"]
    return found


MOST_TIMES = 4          # a note with page numbers in its words is written at most so many times
FOOTER_ROOM = 20.0      # mm under the text, at least, when there is a footer (fpdf2's own: 20)


class PdfExporter(Exporter):
    label = "PDF document"
    extension = ".pdf"

    def write(self, note: Note, notes_folder: Path, path: Path) -> None:
        """A note with a \\pageref in it is written again, like LaTeX's, till the page numbers it
        shows are the pages things are on."""
        pages: dict[str, int] = {}
        for _ in range(MOST_TIMES if any(PAGE in words for block in every_block(note.blocks)
                                         for words in block_words(block)) else 1):
            pdf = self.compose(note, notes_folder, pages)
            if pdf.label_pages == pages:
                break
            pages = pdf.label_pages
        pdf.output(str(path))

    def compose(self, note: Note, notes_folder: Path, pages: dict[str, int]) -> NotesPDF:
        """fpdf2 can draw simple HTML, so most of the note goes in as HTML. But it can't
        put a picture inside a line of text, or a box behind words, so some blocks are
        written here instead (drawn_here): word by word (BlockWriter), or cell by cell
        (TableWriter). pages: the page of each \\label, if it is known."""
        settings, title = note.settings, note.title
        sheet = paper(settings)                            # paper: a5 landscape, margin: 2cm
        pdf = NotesPDF(*layout(settings), size=(sheet.width, sheet.height))
        if sheet.margins:
            pdf.set_page_margins(sheet.margins)
        pdf.justify, pdf.hyphenate = justified(settings), hyphenates(settings)
        pdf.ink = rgb(word_color(settings.get("text-color", "")) or "#%02x%02x%02x" % TEXT_COLOR)
        pdf.spacing = spacing(settings)                    # indent:, paragraph-gap:, line-spacing: ...
        pdf.facing, pdf.first_number = sheet.facing, page_start(settings) or 1   # margin-inside:
        pdf.numbering = lambda page: page_number(settings, page)   # (the contents' page numbers)
        pdf.known_pages = pages
        pdf.notes_folder = notes_folder                    # (its fonts folder: note_font)
        pdf.typefaces = load_fonts(pdf, note.khmer, settings)   # (a Khmer header or page numbers too)
        draw_ahead(formula_requests(note.blocks, fonts(pdf).math_scale))   # many formulas: helpers
        pdf.set_title(title)
        if has_header(settings):                            # room for it above the text
            pdf.set_top_margin(max(TOP_WITH_HEADER, pdf.t_margin if sheet.margins.get("top") else 0))
        footer = any(settings.get(name) for name in ("footer", "first-footer", "last-footer"))
        if footer and pdf.b_margin < FOOTER_ROOM:          # and for the footer below it
            pdf.set_auto_page_break(True, FOOTER_ROOM)
        border = page_border(settings)
        if border is not None:
            make_room(pdf, border, has_header(settings), footer)
        pdf.add_page()
        pdf.set_font(pdf.typefaces.text, size=SIZE)
        pdf.set_text_color(*pdf.ink)
        html = HtmlWriter(pdf, notes_folder)
        blocks = note.blocks
        for number, block in enumerate(blocks):
            if pdf.beside is not None and not flows_beside(block):
                html.flush()
                pdf.end_beside()                           # it goes under the drawing
            if beside_side(block, pdf):                    # place: right: words go beside it
                html.flush()
                BlockWriter(pdf, html).beside(block, beside_side(block, pdf))
            elif drawn_here(block):
                html.flush()
                following = blocks[number + 1:number + 3]   # the next block, and the one after it
                BlockWriter(pdf, html).write(block, *following)
            else:
                html.waiting.append(block)
            if pdf.beside is not None:                     # beside a drawing: one block at a time,
                html.flush()                               # to see when the words get past it
                pdf.past_beside()
        html.flush()
        values = margin_values(settings, title)
        headers_and_footers(pdf, settings, values, notes_folder)
        draw_watermark(pdf, watermark(settings, values), notes_folder)
        draw_page_border(pdf, border)
        pdf.shrink()
        return pdf
