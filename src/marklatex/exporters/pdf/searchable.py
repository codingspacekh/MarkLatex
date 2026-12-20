"""A formula in the PDF is a picture. Behind it goes its LaTeX, as invisible text, the way
a scanned page's words are put behind the scan: so a PDF reader finds z^2+4z+16=0 when
asked for it, and a formula copied out of the PDF is its LaTeX, ready to paste in a note.

The text is stretched to the picture's width, so selecting it marks the formula itself.
"""
from fpdf import FPDF
from fpdf.enums import TextMode

from marklatex.exporters.pdf.fonts import fonts, safe

POINTS_PER_MM = 72 / 25.4


def hidden_latex(pdf: FPDF, latex: str, x: float, top: float, width: float, height: float) -> None:
    """The formula's LaTeX, invisible, over the picture at (x, top), width x height mm."""
    text = safe(" ".join(latex.split()), pdf)
    if not text or width <= 0 or height <= 0:
        return
    family, style, size = pdf.font_family, pdf.font_style, pdf.font_size_pt
    mode, stretching = pdf.text_mode, pdf.font_stretching
    try:
        pdf.set_font(fonts(pdf).text, "", min(max(height * POINTS_PER_MM * 0.75, 3), 60))
        pdf.set_stretching(100)
        natural = pdf.get_string_width(text)
        if natural <= 0:
            return
        pdf.set_stretching(width / natural * 100)
        pdf.text_mode = TextMode.INVISIBLE
        pdf.text(x, top + height * 0.78, text)
    finally:
        pdf.text_mode = mode
        pdf.set_stretching(stretching)
        if family:
            pdf.set_font(family, style.replace("U", ""), size)
