import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from marklatex.exporters import EXPORTERS
from marklatex.exporters.base import Exporter
from marklatex.exporters.pdf.blocks import drawn_here
from marklatex.exporters.pdf.tables import TableWriter
from marklatex.markup.parser import parse
from marklatex.models.note_store import NoteStore
from marklatex.models.workspace import Workspace
from marklatex.presenters.export_presenter import ExportPresenter
from tests.fakes import FakeWindow

NOTE = "# Trip\n\nWe saw a **big** fish. ![fish](images/fish.png)"


class ExporterTest(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        (self.folder / "images").mkdir()
        Image.new("RGB", (40, 20), "blue").save(self.folder / "images" / "fish.png")

    def test_every_exporter_follows_the_rules(self):
        for exporter in EXPORTERS.values():
            self.assertIsInstance(exporter.load(), Exporter)          # loaded when first used
            self.assertTrue(exporter.extension.startswith("."))

    def test_the_app_starts_without_loading_the_pdf_library(self):
        """fpdf takes half a second to load: only an export should wait for it."""
        check = "import sys, marklatex.app; print('fpdf' in sys.modules)"
        result = subprocess.run([sys.executable, "-c", check], capture_output=True, encoding="utf-8",
                                env={**os.environ, "PYTHONPATH": str(Path(__file__).parents[1] / "src")})
        self.assertEqual(result.stdout.strip(), "False", result.stderr)

    def test_html_is_a_whole_page_with_the_picture_inside(self):
        path = self.folder / "trip.html"
        EXPORTERS["html"].export("Trip", NOTE, self.folder, path)
        page = path.read_text(encoding="utf-8")
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertIn("<title>Trip</title>", page)
        self.assertIn("<strong>big</strong>", page)
        self.assertIn('src="data:image/png;base64,', page)

    def test_pdf(self):
        path = self.folder / "trip.pdf"
        EXPORTERS["pdf"].export("Trip", NOTE + "\n\nKhmer: សួស្តី", self.folder, path)
        self.assertEqual(path.read_bytes()[:5], b"%PDF-")   # every PDF starts like this

    def test_pdf_skips_a_missing_picture(self):
        path = self.folder / "trip.pdf"
        EXPORTERS["pdf"].export("Trip", "![gone](images/gone.png)", self.folder, path)
        self.assertTrue(path.exists())

    def test_html_shows_alt_text_for_a_missing_picture(self):
        path = self.folder / "trip.html"
        EXPORTERS["html"].export("Trip", "![gone](images/gone.png)", self.folder, path)
        self.assertIn("<p>[gone]</p>", path.read_text(encoding="utf-8"))
    def test_html_draws_diagrams_only_when_there_are_some(self):
        path = self.folder / "trip.html"
        EXPORTERS["html"].export("Trip", NOTE, self.folder, path)
        self.assertNotIn("<script", path.read_text(encoding="utf-8"))
        EXPORTERS["html"].export("Trip", "```mermaid\nA --> B\n```", self.folder, path)
        page = path.read_text(encoding="utf-8")
        self.assertIn('<pre class="mermaid">', page)
        self.assertIn("mermaid.initialize", page)

    def test_html_draws_formulas_only_when_there_are_some(self):
        path = self.folder / "trip.html"
        EXPORTERS["html"].export("Trip", NOTE, self.folder, path)
        self.assertNotIn("katex", path.read_text(encoding="utf-8"))
        EXPORTERS["html"].export("Trip", "Area: $\\pi r^2$", self.folder, path)
        self.assertIn("katex.render", path.read_text(encoding="utf-8"))

    def test_pdf_with_formulas(self):
        path = self.folder / "maths.pdf"
        note = ("# Area $\\pi r^2$\n\nThe area is $A = \\pi r^2$, and **so**.\n\n"
                "$$\nx = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}\n$$\n\n"
                "- a list $x_1$\n\n> a quote $y$\n\n$\\begin{tabular}{c} a \\end{tabular}$ can't be drawn\n\n"
                "| x | $x^2$ |\n|---|---|\n| 2 | 4 |")
        EXPORTERS["pdf"].export("Maths", note, self.folder, path)
        self.assertEqual(path.read_bytes()[:5], b"%PDF-")
        self.assertIn(b"/Image", path.read_bytes())           # the formulas are pictures

    def test_pdf_with_numbered_equations(self):
        path = self.folder / "numbered.pdf"
        note = ("\\begin{equation}\nE = mc^2\n\\end{equation}\n\n"
                "\\begin{equation} \\begin{tabular}{c} a \\end{tabular} \\end{equation}")   # can't be drawn
        EXPORTERS["pdf"].export("Numbered", note, self.folder, path)
        self.assertEqual(path.read_bytes()[:5], b"%PDF-")

    def test_pdf_with_a_matrix(self):
        path = self.folder / "matrix.pdf"
        note = "The matrix $\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}$, and\n\n" \
               "$$\n\\begin{cases}\nx + y = 3 \\\\\nx - y = 1\n\\end{cases}\n$$"
        EXPORTERS["pdf"].export("Matrix", note, self.folder, path)
        self.assertIn(b"/Subtype /Image", path.read_bytes())    # pictures ...
        self.assertNotIn(b"/Courier", path.read_bytes())        # ... not LaTeX written out

    def test_which_blocks_the_pdf_draws_itself(self):
        note = "words\n\n![a](b.png)\n\n| a |\n|---|\n\n> said\n\n```\nx\n```\n\n---"
        [plain, picture, table, quote, code, rule] = parse(note)
        self.assertEqual([drawn_here(b) for b in (plain, picture, table, quote, code, rule)],
                         [True, False, True, True, True, True])

    def test_a_letter_the_font_lacks_comes_from_the_fallback(self):
        from fpdf import FPDF

        from marklatex.exporters.pdf.fonts import load_fonts
        from marklatex.exporters.pdf.page import NotesPDF
        from marklatex.exporters.pdf.words import Words
        pdf = NotesPDF()
        pdf.typefaces = load_fonts(pdf)
        if not pdf.typefaces.fallback:
            self.skipTest("the app's fonts or DejaVu Sans aren't there")
        pdf.add_page()
        pieces = Words(pdf, 11, gap=1).pieces("x∈A")
        self.assertEqual([(p.text, p.style) for p in pieces], [("x", ""), ("∈", "fallback"), ("A", "")])
        self.assertIsInstance(pdf, FPDF)

    def test_safe_keeps_what_the_fonts_have(self):
        from marklatex.exporters.pdf.fonts import safe
        self.assertEqual(safe("Erdős–Szekeres ≤ é"), "Erdos\x96Szekeres ? \xe9")

    def test_pdf_keeps_dashes_and_curly_quotes(self):
        path = self.folder / "dashes.pdf"
        EXPORTERS["pdf"].export("Dashes", "2026–27, “quoted” … — done\n\n- item", self.folder, path)
        try:
            import pymupdf
        except ImportError:
            self.skipTest("pymupdf isn't installed")
        text = pymupdf.open(stream=Path(path).read_bytes())[0].get_text()
        self.assertIn("2026–27, “quoted” … — done", text)
        self.assertNotIn("?", text)                                      # the bullet too

    def test_pdf_with_a_table(self):
        path = self.folder / "scores.pdf"
        table = "| Name | Score |\n|:--|--:|\n| **Dara** [x](y) `z` | 18 |\n| Sophea | |"
        EXPORTERS["pdf"].export("Scores", table, self.folder, path)
        self.assertEqual(path.read_bytes()[:5], b"%PDF-")

    def test_pdf_table_cells_wrap_but_never_cut_a_formula(self):
        from fpdf import FPDF
        pdf = FPDF()
        pdf.add_page()
        writer = TableWriter(pdf)
        pieces = writer.pieces("one two three $\\frac{a}{b}$ four", header=False)
        self.assertEqual([p.text for p in pieces], ["one", "two", "three", "", "four"])   # "" : the formula
        self.assertTrue(pieces[3].png)
        lines = writer.words.wrap(pieces, pieces[0].width + pieces[0].space + pieces[1].width)
        self.assertEqual([[p.text for p in line] for line in lines],
                         [["one", "two"], ["three", ""], ["four"]])

    def test_pdf_with_a_list_inside_a_list(self):
        path = self.folder / "nested.pdf"
        EXPORTERS["pdf"].export("Nested", "1. one\n   - $x^2$\n     - deep\n2. two", self.folder, path)
        self.assertEqual(path.read_bytes()[:5], b"%PDF-")

    def test_pdf_with_quotes_and_alerts(self):
        path = self.folder / "alerts.pdf"
        note = ("> **Tips**\n>\n> - one $x$\n> - two\n\n> [!TIP] Tips & tricks\n> - $\\frac{a}{b}$\n\n"
                "> [!WARNING]\n> ```\n> code in a box\n> ```\n> | a | $b$ |\n> |---|---|\n> | 1 | 2 |")
        EXPORTERS["pdf"].export("Alerts", note, self.folder, path)
        self.assertEqual(path.read_bytes()[:5], b"%PDF-")

    def test_html_picture_with_an_ampersand_in_its_name(self):
        Image.new("RGB", (4, 4), "red").save(self.folder / "images" / "fish&chips.png")
        path = self.folder / "trip.html"
        EXPORTERS["html"].export("Trip", "![x](images/fish&chips.png)", self.folder, path)
        self.assertIn('src="data:image/png;base64,', path.read_text(encoding="utf-8"))



class FakeExporter(Exporter):
    """A pretend strategy: the presenter can't tell the difference."""
    label, extension = "Text", ".txt"

    def write(self, note, notes_folder, path):
        path.write_text(note.text.upper(), encoding="utf-8")


class ExportPresenterTest(unittest.TestCase):

    def test_uses_the_chosen_strategy(self):
        with tempfile.TemporaryDirectory() as folder:
            workspace, window = Workspace(), FakeWindow()
            presenter = ExportPresenter(workspace, NoteStore(folder), window,
                                        exporters={"txt": FakeExporter()})
            presenter.export("txt")
            self.assertEqual(window.errors, ["Open a note to export first."])
            workspace.open("A", "shout")
            window.export_path = Path(folder) / "a.txt"
            presenter.export("txt")
            self.assertEqual(window.export_path.read_text(encoding="utf-8"), "SHOUT")
            self.assertIn("Exported A", window.status)


if __name__ == "__main__":
    unittest.main()
