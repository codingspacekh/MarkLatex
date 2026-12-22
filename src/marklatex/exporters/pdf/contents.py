"""The PDF's table of contents ([TOC]), and its outline (the headings a PDF reader lists
at its side, to jump to).

Each heading # to ### starts an outline section where it is written. A [TOC] keeps as
many pages as its headings need, from where it is; when the PDF is finished, and every
heading's page is known, the contents is written there: each heading, a dotted line, and
its page number as the footer writes it (page-start:, Khmer digits), all of it a link.
"""
import math
from collections.abc import Callable

from fpdf import FPDF
from fpdf.enums import XPos, YPos
from fpdf.outline import OutlineSection

from marklatex.exporters.pdf.fonts import fonts, safe, width_of
from marklatex.exporters.pdf.page import NotesPDF
from marklatex.exporters.pdf.style import LINE, MUTED, SIZE, TEXT_COLOR
from marklatex.markup.latex.references import CONTENTS, CONTENTS_LEVELS
from marklatex.markup.parser import parse_inline

ENTRY = LINE * 1.25                    # mm from one heading in the contents to the next
TITLE_SIZE = 16                        # points: as a ## heading
INDENT = 7.0                           # mm in for each level down


def plain(words: str) -> str:
    """A heading's words without their marks (**, `, $): for the outline and the contents."""
    return " ".join("".join(span.text for span in parse_inline(words)).split())


def start_section(pdf: FPDF, words: str, level: int) -> None:
    """A heading # to ### starts an outline section here."""
    if level <= CONTENTS_LEVELS and (name := plain(words)):
        pdf.start_section(safe(name, pdf), level - 1, strict=False)


def keep_pages(pdf: FPDF, headings: int, numbering: Callable[[int], str]) -> None:
    """[TOC]: the pages the contents of so many headings needs, from here (only the first
    [TOC] of a note: a PDF has one)."""
    if headings == 0 or getattr(pdf, "contents_kept", False):
        return
    pdf.contents_kept = True  # type: ignore[attr-defined]
    first = pdf.page_break_trigger - pdf.get_y() - 2 * LINE
    full = pdf.page_break_trigger - pdf.t_margin
    pages = 1 + max(0, math.ceil((headings * ENTRY - first) / full))
    page, top, bottom = pdf.page, pdf.t_margin, pdf.b_margin

    def write(pdf: FPDF, outline: list[OutlineSection]) -> None:
        # (the headers and footers are drawn by now, with page breaks off: on again here)
        auto, trigger_margin, saved_top = pdf.auto_page_break, pdf.b_margin, pdf.t_margin
        before = pdf.drawn() if isinstance(pdf, NotesPDF) else {}
        pdf.set_top_margin(top)
        pdf.set_auto_page_break(True, bottom)
        try:
            draw_contents(pdf, [section for section in outline if section.page_number > page], numbering)
        finally:
            pdf.set_top_margin(saved_top)
            pdf.set_auto_page_break(auto, trigger_margin)
        if isinstance(pdf, NotesPDF):                      # font-size: 9: the pages are shrunk already,
            for number in range(page, pdf.page + 1):       # so the contents on them is too
                pdf.shrink_drawn(number, before.get(number, (0, 0)))

    pdf.insert_toc_placeholder(write, pages=pages)


def draw_contents(pdf: FPDF, sections: list[OutlineSection], numbering: Callable[[int], str]) -> None:
    """Across the page, even with columns: one column while it is written."""
    columns = pdf.columns if isinstance(pdf, NotesPDF) else 1
    if isinstance(pdf, NotesPDF):
        pdf.columns, pdf.column = 1, 0
        pdf.turn_to(pdf.page)
        pdf.set_left_margin(pdf.page_left)
        pdf.set_right_margin(pdf.page_right)
    try:
        write_contents(pdf, sections, numbering)
    finally:
        if isinstance(pdf, NotesPDF):
            pdf.columns = columns


def write_contents(pdf: FPDF, sections: list[OutlineSection], numbering: Callable[[int], str]) -> None:
    names = fonts(pdf)
    pdf.set_x(pdf.l_margin)
    pdf.set_text_color(*TEXT_COLOR)
    pdf.set_font(names.heading, "B", TITLE_SIZE)
    pdf.cell(0, TITLE_SIZE / pdf.k * 1.4, CONTENTS, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(LINE * 0.3)
    top = min((section.level for section in sections), default=0)
    for section in sections:
        entry(pdf, section, section.level - top, numbering)


def entry(pdf: FPDF, section: OutlineSection, depth: int, numbering: Callable[[int], str]) -> None:
    """One heading: its words (bold at the top level), dots, and its page number."""
    names = fonts(pdf)
    link = pdf.add_link(page=section.page_number)
    number = safe(numbering(section.page_number), pdf)
    pdf.set_font(names.text, "B" if depth == 0 else "", SIZE)
    left = pdf.l_margin + depth * INDENT
    number_width = width_of(pdf, number)
    room = pdf.l_margin + pdf.epw - number_width - 6 - left
    words = section.name
    while words and width_of(pdf, words) > room:             # too long: cut, with …
        words = words[:-2].rstrip() + "…"
    pdf.set_xy(left, pdf.get_y())
    width = width_of(pdf, words) + 1
    pdf.cell(width, ENTRY, words, link=link, new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.set_text_color(*MUTED)
    pdf.set_font(names.text, "", SIZE)
    dots_from, dots_to = pdf.get_x() + 1, pdf.l_margin + pdf.epw - number_width - 2
    dot = width_of(pdf, ". ")
    if dots_to > dots_from + dot:
        count = int((dots_to - dots_from) / dot)
        pdf.set_x(dots_to - count * dot)
        pdf.cell(count * dot, ENTRY, ". " * count, link=link, new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.set_text_color(*TEXT_COLOR)
    pdf.set_font(names.text, "B" if depth == 0 else "", SIZE)
    pdf.set_x(pdf.l_margin + pdf.epw - number_width)
    pdf.cell(number_width, ENTRY, number, link=link, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
