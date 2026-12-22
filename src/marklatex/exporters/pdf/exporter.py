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
from marklatex.exporters.pdf.fonts import load_fonts
from marklatex.exporters.pdf.margins import TOP_WITH_HEADER, headers_and_footers
from marklatex.exporters.pdf.page import NotesPDF, layout
from marklatex.exporters.pdf.style import SIZE, TEXT_COLOR
from marklatex.markup.front_matter import (
    has_header,
    hyphenates,
    justified,
    margin_values,
    page_number,
    paper,
)
from marklatex.markup.note import Note

FOOTER_ROOM = 20.0      # mm under the text, at least, when there is a footer (fpdf2's own: 20)


class PdfExporter(Exporter):
    label = "PDF document"
    extension = ".pdf"

    def write(self, note: Note, notes_folder: Path, path: Path) -> None:
        """fpdf2 can draw simple HTML, so most of the note goes in as HTML. But it can't
        put a picture inside a line of text, or a box behind words, so some blocks are
        written here instead (drawn_here): word by word (BlockWriter), or cell by cell
        (TableWriter)."""
        settings, title = note.settings, note.title
        sheet = paper(settings)                            # paper: a5 landscape, margin: 2cm
        pdf = NotesPDF(*layout(settings), size=(sheet.width, sheet.height))
        if sheet.margins:
            pdf.set_page_margins(sheet.margins)
        pdf.justify, pdf.hyphenate = justified(settings), hyphenates(settings)
        pdf.numbering = lambda page: page_number(settings, page)   # (the contents' page numbers)
        pdf.notes_folder = notes_folder                    # (its fonts folder: note_font)
        pdf.typefaces = load_fonts(pdf, note.khmer, settings)   # (a Khmer header or page numbers too)
        pdf.set_title(title)
        if has_header(settings):                            # room for it above the text
            pdf.set_top_margin(max(TOP_WITH_HEADER, pdf.t_margin if sheet.margins.get("top") else 0))
        footer = any(settings.get(name) for name in ("footer", "first-footer", "last-footer"))
        if footer and pdf.b_margin < FOOTER_ROOM:          # and for the footer below it
            pdf.set_auto_page_break(True, FOOTER_ROOM)
        pdf.add_page()
        pdf.set_font(pdf.typefaces.text, size=SIZE)
        pdf.set_text_color(*TEXT_COLOR)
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
        headers_and_footers(pdf, settings, margin_values(settings, title), notes_folder)
        pdf.shrink()
        pdf.output(str(path))
