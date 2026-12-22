"""Draws a note's page border (markup/page_border.py) on the pages of a PDF."""
from marklatex.exporters.pdf.page import NotesPDF, contents
from marklatex.exporters.pdf.style import rgb
from marklatex.markup.page_border import POINT, PageBorder, Stroke


def make_room(pdf: NotesPDF, border: PageBorder, header: bool, footer: bool) -> None:
    """Move the words, the header and the footer clear of the border, before the first page."""
    now = {"top": pdf.t_margin, "right": pdf.r_margin, "bottom": pdf.b_margin, "left": pdf.l_margin}
    on_paper = {side: size * pdf.scale for side, size in now.items()}
    pdf.set_page_margins(border.margins(on_paper, False, False))
    pdf.margin_shift = 0.0 if border.around_text else max(0.0, border.header_top / pdf.scale - 7.5)
    room = (border.gap + border.thick) / pdf.scale + 2.5 if border.around_text else pdf.margin_shift
    if header:                                             # (15.5: the header's line, 21: the words under it)
        pdf.set_top_margin(max(pdf.t_margin, (15.5 if border.around_text else 21.0) + room))
    if footer:
        pdf.set_auto_page_break(True, max(pdf.b_margin, (15.5 if border.around_text else 20.0) + room))
    pdf.text_top, pdf.text_bottom = pdf.t_margin, pdf.b_margin


def draw_page_border(pdf: NotesPDF, border: PageBorder | None) -> None:
    """Call it once every page is there: it goes behind what is on each."""
    if border is None:
        return
    for page in range(1, pdf.pages_count + 1):
        if not border.on(page):
            continue
        left, right = pdf.sides(page)                      # (facing pages: each has its own)
        sides = {side: size * pdf.scale for side, size in (
            ("left", left), ("right", right), ("top", pdf.text_top), ("bottom", pdf.text_bottom))}
        strokes = border.strokes(pdf.w * pdf.scale, pdf.h * pdf.scale, sides)
        colour = " ".join(f"{part / 255:.3f}" for part in rgb(border.colour))
        drawn = [f"q {colour} RG {colour} rg",
                 *(commands(stroke, pdf.h, pdf.scale) for stroke in strokes), "Q\n"]
        contents(pdf, page)[0:0] = "\n".join(drawn).encode("ascii")


def commands(stroke: Stroke, page_height: float, scale: float) -> str:
    """The PDF's own commands for a line. (A PDF counts points, from the page's bottom.)"""
    to = 1 / POINT / scale
    parts = []
    for name, numbers in stroke.path:
        points = [f"{number * to:.3f}" if place % 2 == 0 else f"{page_height / POINT - number * to:.3f}"
                  for place, number in enumerate(numbers)]
        parts.append(" ".join([*points, {"M": "m", "L": "l", "C": "c", "Z": "h"}[name]]))
    if not stroke.width:
        return " ".join([*parts, "f"])
    on, off = (part * to for part in stroke.dash or (0, 0))
    dash = f"[{on:.3f} {off:.3f}] 0 d {0 if on else 1} J" if stroke.dash else "[] 0 d 0 J"
    return " ".join([f"{stroke.width * to:.3f} w {dash}", *parts, "S"])
