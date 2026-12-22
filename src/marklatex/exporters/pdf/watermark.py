"""Draws a note's watermark (markup/watermark.py) on every page of a PDF."""
from pathlib import Path

from fpdf import FPDFException
from PIL import Image

from marklatex.exporters.pdf.fonts import fonts
from marklatex.exporters.pdf.page import NotesPDF, behind
from marklatex.exporters.pdf.style import TEXT_COLOR, rgb
from marklatex.exporters.pdf.words import NO_OWN, Words, own_font
from marklatex.markup.khmer import has_khmer
from marklatex.markup.watermark import LETTER, Watermark


def draw_watermark(pdf: NotesPDF, mark: Watermark | None, notes_folder: str | Path) -> None:
    """Call it once every page is there: what is behind a page's words goes in first."""
    if mark is None:
        return
    picture = Path(notes_folder) / mark.picture if mark.picture else None
    if picture is not None and not picture.is_file():
        return
    last = pdf.page
    for page in range(1, pdf.pages_count + 1):
        pdf.page = page
        pdf.font_family = ""                               # (fpdf2 thinks they are set: on the last page)
        pdf.fill_color = pdf.draw_color = pdf.text_color = None   # type: ignore[assignment]

        def draw() -> None:
            if picture is not None:
                put_picture(pdf, mark, picture)
            else:
                put_words(pdf, mark)
        if mark.over:
            draw()
        else:
            behind(pdf, page, 0, draw)
    pdf.page = last
    pdf.font_family = ""
    pdf.set_font(fonts(pdf).text, "", 10)
    pdf.set_draw_color(0)
    pdf.set_text_color(*TEXT_COLOR)


def put_picture(pdf: NotesPDF, mark: Watermark, picture: Path) -> None:
    width = mark.points / pdf.scale / pdf.k if mark.points else mark.width(pdf.w, pdf.h)
    try:
        with Image.open(picture) as opened:
            height = width * opened.height / opened.width
        if height > 0.86 * pdf.h:
            width, height = width * 0.86 * pdf.h / height, 0.86 * pdf.h
        with pdf.local_context(fill_opacity=mark.opacity, stroke_opacity=mark.opacity), \
                pdf.rotation(mark.angle, pdf.w / 2, pdf.h / 2):
            pdf.image(str(picture), x=(pdf.w - width) / 2, y=(pdf.h - height) / 2, w=width)
    except (OSError, ValueError, FPDFException):            # not a picture fpdf2 can read: left out
        return


def put_words(pdf: NotesPDF, mark: Watermark) -> None:
    own = own_font(pdf, mark.font, "", NO_OWN)
    size = mark.points / pdf.scale
    apart = 0 if has_khmer(mark.words) else 0.05           # (two pale letters that touch are darker there)
    if not size:                                           # as big as its width lets it be
        pdf.set_char_spacing(100 * apart)
        trial = Words(pdf, 100, gap=0, own=own)
        wide = trial.width(trial.pieces(mark.words, "B")) or 1.0
        size = min(100 * mark.width(pdf.w, pdf.h) / wide, LETTER * min(pdf.w, pdf.h) * pdf.k)
    pdf.set_char_spacing(size * apart)
    words = Words(pdf, size, gap=0, own=own)
    line = words.pieces(mark.words, "B", rgb(mark.colour))
    left, middle = (pdf.w - words.width(line)) / 2, pdf.h / 2
    with pdf.local_context(fill_opacity=mark.opacity, stroke_opacity=mark.opacity), \
            pdf.rotation(mark.angle, pdf.w / 2, middle):
        words.draw_line(line, left, middle - words.em * 0.4)     # (its capitals' middle on the page's)
    pdf.set_char_spacing(0)
