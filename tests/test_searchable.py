"""Formulas in the PDF can be searched and copied: their LaTeX is behind each picture,
invisible (exporters/pdf/searchable.py)."""
import tempfile
import unittest
from pathlib import Path

from marklatex.exporters import EXPORTERS

NOTE = """Solve $z^2+4z+16=0$ in a sentence, and on its own line:

$$\\int_0^1 \\sqrt{x}\\,dx = \\frac{2}{3}$$

| x | $x^2$ |
|---|---|
| 3 | $\\frac{9}{1}$ |
"""


class SearchableTest(unittest.TestCase):

    def setUp(self):
        try:
            import pymupdf
        except ImportError:
            self.skipTest("pymupdf reads the PDF back")
        self.pymupdf = pymupdf
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "note.pdf"
        EXPORTERS["pdf"].export("Note", NOTE, folder.name, self.path)
        self.page = pymupdf.open(stream=self.path.read_bytes(), filetype="pdf")[0]   # (Windows: not open)

    def test_every_formula_is_found(self):
        for latex in ("z^2+4z+16=0", "\\int_0^1 \\sqrt{x}\\,dx = \\frac{2}{3}", "x^2", "\\frac{9}{1}"):
            with self.subTest(latex):
                self.assertTrue(self.page.search_for(latex))

    def test_found_where_the_picture_is(self):
        """Selecting the LaTeX marks the formula's picture, not somewhere else."""
        found = self.page.search_for("z^2+4z+16=0")[0]
        pictures = [self.page.get_image_bbox(image) for image in self.page.get_images(full=True)]
        self.assertTrue(any(abs(found.x0 - box.x0) < 1 and abs(found.x1 - box.x1) < 1 for box in pictures))

    def test_it_is_invisible(self):
        """The page looks the same with the hidden text taken away."""
        import numpy
        shown = numpy.frombuffer(self.page.get_pixmap(dpi=60).samples, numpy.uint8)
        for block in self.page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    if "\\" in span["text"] or "^" in span["text"]:
                        self.page.add_redact_annot(span["bbox"], fill=False)
        self.page.apply_redactions(images=self.pymupdf.PDF_REDACT_IMAGE_NONE)
        hidden = numpy.frombuffer(self.page.get_pixmap(dpi=60).samples, numpy.uint8)
        self.assertEqual(shown.tobytes(), hidden.tobytes())


if __name__ == "__main__":
    unittest.main()
