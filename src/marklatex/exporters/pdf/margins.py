"""Headers and footers: the words, page numbers, rules, bands and logo in
every page's margins (header:, footer:, logo: ...)."""
from dataclasses import dataclass
from pathlib import Path

from fpdf import FPDF, FPDFException

from marklatex.exporters.pdf.fonts import fonts
from marklatex.exporters.pdf.page import NotesPDF
from marklatex.exporters.pdf.style import MUTED, RULE_COLOR, TEXT_COLOR, rgb
from marklatex.exporters.pdf.words import NO_OWN, Words, own_font
from marklatex.markup.front_matter import (
    has_margins,
    logo_path,
    margin_look,
    margin_setting,
    margin_text,
    three_parts,
)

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
    other: float                                           # the line on its words' other side (both)


def margins(pdf: FPDF) -> list[Margin]:
    top = pdf.margin_shift if isinstance(pdf, NotesPDF) else 0.0       # (inside a page border)
    end = pdf.h - top
    return [Margin("header", top + 10.0, top + 15.5, 1, (top + 7.5, top + 15.5), top + 8.5),
            Margin("footer", end - 13.8, end - 15.5, -1, (end - 15.5, end - 7.5), end - 8.5)]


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
    logo = logo_path(settings, notes_folder)
    pages = pdf.pages_count
    for page in range(1, pages + 1):
        pdf.page = page
        if isinstance(pdf, NotesPDF):                      # (facing pages: each has its own)
            pdf.turn_to(page)
        pdf.font_family = ""                               # fpdf2 thinks the font and colours are
        pdf.fill_color = pdf.draw_color = pdf.text_color = None   # set: they are on the last page,
        pdf.set_font(fonts(pdf).text, "", HEADER_SIZE)     # not this one
        for margin in margins(pdf):
            text = margin_text(settings, margin.which, page, pages, values)
            own = margin_setting(settings, margin.which, page, pages) != margin.which   # first- or last-
            hidden = own and not text                      # (first-header: with nothing: no logo)
            pictured = logo if margin.which == "header" and not hidden else None
            if text or pictured:                           # a logo alone makes a header too
                margin_line(pdf, text, margin, settings, pictured)
    pdf.set_draw_color(0)
    pdf.set_text_color(*TEXT_COLOR)


def margin_line(pdf: FPDF, line: str, margin: Margin, settings: dict[str, str], logo: Path | None) -> None:
    """One header or footer: its band, its words in three parts, its line(s), its logo."""
    look = margin_look(settings, margin.which)
    band, ink, line_colour = look.back(), look.ink(), look.line()
    words_colour = rgb(ink) if ink else MUTED
    left, right = pdf.l_margin, pdf.w - pdf.r_margin
    if band:                                               # a pale band behind it
        pdf.set_fill_color(*rgb(band))
        pdf.rect(left, margin.band[0], right - left, margin.band[1] - margin.band[0], style="F")
    if logo is not None:                                   # the picture, then the words after it
        try:
            shown = pdf.image(str(logo), x=left + (1.5 if band else 0), y=margin.top - 2.2, h=LOGO_HEIGHT)
            left += shown.rendered_width + 2.5
        except (OSError, ValueError, FPDFException):        # not a picture fpdf2 can read: left out
            pass
    inset = 2.0 if band else 0.0                           # (in a band: not at its very edge)
    own = own_font(pdf, settings.get(f"{margin.which}-font", ""), "", NO_OWN)      # header-font: Moul
    words = Words(pdf, HEADER_SIZE, gap=0, own=own)
    taken: list[tuple[float, float]] = []                  # where its words are, across the page
    for text, align in zip(three_parts(line), "LCR", strict=True):
        if not text:
            continue
        pieces = words.pieces(text, color=words_colour)
        width = words.width(pieces)
        x = {"L": left + inset, "C": (pdf.l_margin + right - width) / 2, "R": right - inset - width}[align]
        words.draw_line(pieces, x, margin.top)
        taken.append((x, x + width))
    rule = look.rule
    if rule == "none":
        return
    if rule == "bar":
        bar(pdf, taken, margin, rgb(line_colour) if line_colour else TEXT_COLOR)
        return
    pdf.set_draw_color(*(rgb(line_colour) if line_colour else RULE_COLOR))
    pdf.set_line_width(0.2 if rule != "thick" else 0.5)
    pdf.line(pdf.l_margin, margin.rule, right, margin.rule)
    if rule == "double":                                   # a second line, a little away
        pdf.line(pdf.l_margin, margin.rule + 0.8 * margin.away, right, margin.rule + 0.8 * margin.away)
    if rule == "both":                                     # one on the words' other side too
        pdf.line(pdf.l_margin, margin.other, right, margin.other)


BAR = (0.2, 0.9)                                           # of the page's width; mm thick


def bar(pdf: FPDF, taken: list[tuple[float, float]], margin: Margin, colour: tuple[int, int, int]) -> None:
    """header-rule: bar: a short thick line level with the words, beside them: at their left
    if they are at the page's right, else at their right."""
    if not taken:
        return
    left, right = min(start for start, _ in taken), max(end for _, end in taken)
    width, middle = BAR[0] * (pdf.w - pdf.l_margin - pdf.r_margin), margin.top + 2.0
    before = left - pdf.l_margin > pdf.w - pdf.r_margin - right
    start = max(pdf.l_margin, left - 2.5 - width) if before else right + 2.5
    end = left - 2.5 if before else min(pdf.w - pdf.r_margin, right + 2.5 + width)
    if end > start:
        pdf.set_fill_color(*colour)
        pdf.rect(start, middle - BAR[1] / 2, end - start, BAR[1], style="F")
