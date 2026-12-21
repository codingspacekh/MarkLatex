"""The PDF's speed-ups give exactly what fpdf2 would on its own (page.py, fonts.py, words.py)."""
import unittest

from fpdf import FPDF

from marklatex.exporters.pdf.fonts import load_fonts, width_of
from marklatex.exporters.pdf.page import NotesPDF, left_to_right
from marklatex.exporters.pdf.words import Words

TEXTS = ["ចលនាត្រង់ស្មើ v = 12 m/s", "Newton's 2nd law, F = ma.", "ល្បឿន ១២ ម៉ែត្រ", "(3.2)", " ", ""]


def khmer_pdf() -> NotesPDF:
    pdf = NotesPDF()
    pdf.typefaces = load_fonts(pdf, khmer=True)       # (Khmer: text shaping on)
    pdf.add_page()
    pdf.set_font(pdf.typefaces.text, "", 11.5)
    return pdf


def fragments(found) -> list:
    return [(fragment.characters, fragment.font_style, fragment.font_size_pt) for fragment in found]


class BidiTest(unittest.TestCase):

    def test_left_to_right(self):
        self.assertTrue(all(left_to_right(text) for text in TEXTS))
        self.assertFalse(left_to_right("x = שלום"))       # Hebrew
        self.assertFalse(left_to_right("السرعة"))          # Arabic
        self.assertFalse(left_to_right("a\u202eb"))       # a right-to-left override

    def test_same_fragments_as_fpdf(self):
        pdf = khmer_pdf()
        self.assertTrue(pdf.text_shaping)
        for text in TEXTS + ["السرعة v"]:
            with self.subTest(text):
                ours = fragments(pdf._preload_bidirectional_text(text, False))
                theirs = fragments(FPDF._preload_bidirectional_text(pdf, text, False))
                self.assertEqual(ours, theirs)

    def test_same_widths_as_fpdf(self):
        pdf = khmer_pdf()
        for text in TEXTS:
            with self.subTest(text):
                self.assertEqual(width_of(pdf, text), FPDF.get_string_width(pdf, text))


class RememberedTest(unittest.TestCase):

    def test_width_follows_the_font(self):
        pdf = khmer_pdf()
        normal = width_of(pdf, "Force")
        pdf.set_font(pdf.typefaces.text, "B", 11.5)
        self.assertNotEqual(width_of(pdf, "Force"), normal)
        pdf.set_font(pdf.typefaces.text, "", 20)
        self.assertGreater(width_of(pdf, "Force"), normal)

    def test_pieces_leave_the_font_as_cutting_them_does(self):
        pdf = khmer_pdf()
        words = Words(pdf, 11.5, gap=1)
        first = words.pieces("**1.**")                    # a list's marker, in bold
        bold = (pdf.font_style, width_of(pdf, " "))
        pdf.set_font(pdf.typefaces.text, "", 20)          # something else in between
        again = words.pieces("**1.**")
        self.assertEqual((pdf.font_style, width_of(pdf, " ")), bold)
        self.assertIsNot(again, first)                    # its own list ...
        self.assertEqual(again, first)                    # ... of the same pieces


if __name__ == "__main__":
    unittest.main()
