"""An emoji as a small picture, for what can't draw letters in colour (LaTeX)."""
from fpdf import FPDF

from marklatex.assets import EMOJI_FONT


def emoji_picture(emoji: str) -> bytes:
    """A PDF, 20 points square, with the emoji filling it."""
    pdf = FPDF(unit="pt", format=(20, 20))
    pdf.set_auto_page_break(False)
    pdf.set_margin(0)
    pdf.c_margin = 0
    pdf.add_page()
    pdf.add_font("emoji", "", EMOJI_FONT)
    pdf.set_font("emoji", "", 20)
    pdf.set_text_shaping(True)
    pdf.set_xy(0, 0)
    pdf.cell(w=20, h=20, text=emoji)
    return bytes(pdf.output())
