"""paper: and margin: in a note's settings, for the PDF, the LaTeX file and the printed web page."""
import tempfile
import unittest
import warnings
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.markup.front_matter import length, paper

MM = 72 / 25.4                                  # PDF points in a millimetre


class PaperTest(unittest.TestCase):

    def test_lengths(self):
        self.assertEqual(length("2cm"), 20.0)
        self.assertAlmostEqual(length("1in"), 25.4)
        self.assertEqual(length("15 mm"), 15.0)
        self.assertEqual(length("2"), 20.0)              # a number alone: cm
        self.assertIsNone(length("wide"))

    def test_paper_and_margins(self):
        sheet = paper({"paper": "A5, landscape", "margin": "1cm 2cm 3cm"})
        self.assertEqual((sheet.name, sheet.width, sheet.height, sheet.landscape), ("a5", 210.0, 148.0, True))
        self.assertEqual(sheet.margins, {"top": 10.0, "right": 20.0, "bottom": 30.0, "left": 20.0})
        self.assertEqual(paper({"margin": "1cm", "margin-left": "3cm"}).margins,
                         {"top": 10.0, "right": 10.0, "bottom": 10.0, "left": 30.0})
        self.assertEqual(paper({"margin": "1cm 2cm"}).margins["right"], 20.0)
        self.assertEqual(paper({"margin": "1cm oops"}).margins, {})          # not all lengths: none
        self.assertFalse(paper({}).chosen)
        self.assertEqual((paper({"paper": "letter"}).width, paper({"orientation": "landscape"}).width),
                         (215.9, 297.0))

    def export(self, kind, settings):
        with tempfile.TemporaryDirectory() as folder, warnings.catch_warnings():
            warnings.simplefilter("ignore")
            path = Path(folder) / f"note.{kind}"
            text = (f"---\n{settings}\n---\n" if settings else "") + "Words " * 400 + "\n"
            EXPORTERS[kind].export("note", text, folder, path)
            if kind != "pdf":
                return path.read_text(encoding="utf-8")
            import pymupdf
            page = pymupdf.open(stream=path.read_bytes())[0]
            words = page.get_text("words")
            return (page.rect.width / MM, page.rect.height / MM, min(word[0] for word in words) / MM,
                    max(word[2] for word in words) / MM)

    def test_the_pdf(self):
        width, height, left, right = self.export("pdf", "paper: a5 landscape\nmargin: 1.5cm 2.5cm")
        self.assertEqual((round(width), round(height)), (210, 148))
        self.assertAlmostEqual(left, 25, delta=0.5)
        self.assertLessEqual(right, 210 - 25 + 0.5)
        width, height, left, _ = self.export("pdf", "paper: letter\nfont-size: 8\nmargin: 1in")
        self.assertEqual((round(width, 1), round(height, 1)), (215.9, 279.4))   # shrunk to letter
        self.assertAlmostEqual(left, 25.4, delta=0.5)                           # its margin on paper
        width, _, left, _ = self.export("pdf", "")
        self.assertEqual((round(width), round(left)), (210, 10))               # as before

    def test_latex_and_the_web_page(self):
        tex = self.export("tex", "paper: b5\nmargin: 2cm 3cm")
        self.assertIn(r"\usepackage[b5paper,top=20mm,right=30mm,bottom=20mm,left=30mm]{geometry}", tex)
        self.assertIn(r"\usepackage[margin=2cm]{geometry}", self.export("tex", ""))
        page = self.export("html", "paper: letter landscape")
        self.assertIn("@page { size: letter landscape; margin: 22mm 18mm 22mm 18mm; }", page)
        self.assertNotIn("@page", self.export("html", ""))


if __name__ == "__main__":
    unittest.main()
