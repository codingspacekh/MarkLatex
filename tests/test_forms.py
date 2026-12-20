"""An exam's front page and its formulas: ::: frame, a table without a header row,
formulas: left, and a drawing beside the words."""
import tempfile
import unittest
from pathlib import Path

from markdown_notes.exporters import EXPORTERS
from markdown_notes.markup import plot
from markdown_notes.markup.html_renderer import to_html
from markdown_notes.markup.parser import parse
from markdown_notes.markup.rich_text import Table, to_runs

FORM = "::: frame red\n| | |\n|---|---|\n| Name: ...... | Maths |\n| Room: ...... | 150 minutes |\n:::"


class FrameTest(unittest.TestCase):

    def test_read(self):
        frame, = parse(FORM)
        self.assertEqual((frame.kind, frame.style), ("frame", "red"))
        table = frame.blocks[0]
        self.assertEqual((table.style, table.rows[0]), ("headless", ["Name: ......", "Maths"]))
        self.assertEqual(parse("::: frame\nWords\n:::")[0].style, "blue")      # its colour, or blue
        self.assertEqual(parse("::: frame pink\nWords\n:::")[0].style, "blue")

    def test_web_page(self):
        html = to_html(FORM)
        self.assertIn('<div class="frame frame-red">', html)
        self.assertIn('<table class="headless">', html)
        self.assertNotIn("<th", html)

    def test_preview(self):
        runs = to_runs(FORM)
        table = next(run for run in runs if isinstance(run, Table))
        self.assertFalse(table.header)
        self.assertTrue(any("frame_red" in run.tags for run in runs if not isinstance(run, Table)))

    def test_pdf(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "form.pdf"
        EXPORTERS["pdf"].export("Form", FORM + "\n\nAfter it", folder.name, path)
        self.assertGreater(path.stat().st_size, 1000)


class LeftFormulasTest(unittest.TestCase):

    def test_formulas_left(self):
        note = "---\nformulas: left\n---\n$$x^2$$\n\n> [!NOTE]\n> $$y$$"
        blocks = parse(note)
        self.assertEqual(blocks[0].style, "left")
        self.assertEqual(blocks[1].blocks[0].style, "left")                    # in a box too
        self.assertEqual(parse("$$x^2$$")[0].style, "")
        self.assertIn('class="math display left"', to_html(note))
        self.assertIn("math_left", to_runs(note)[0].tags)


class BesideTest(unittest.TestCase):

    def test_drawn_at_the_width_it_is_shown(self):
        source = 'place: right\naxes: x "x", y "y"\ncurve: y = x^2 for x from -2 to 2'
        self.assertTrue(plot.beside_source(source).endswith("\nwidth: 9.5"))
        own = source + "\nwidth: 6"
        self.assertEqual(plot.beside_source(own), own)                     # its own width stays


class FillTest(unittest.TestCase):
    """{fill}: a dotted line to write on, to the end of the line; {fill 4cm}: 4 cm of it."""

    def test_read(self):
        from markdown_notes.markup.parser import Span, fill_length, parse_inline
        self.assertEqual(parse_inline("Name: {fill}")[1], Span("fill", "", ""))
        self.assertEqual(parse_inline("x = {fill 4cm} N")[1], Span("fill", "", "4cm"))
        self.assertEqual(parse_inline("{filler}")[0].kind, "text")
        self.assertEqual((fill_length("4cm", 5), fill_length("12mm", 5), fill_length("3em", 5)), (40, 12, 15))
        self.assertIsNone(fill_length("", 5))

    def test_pdf_fills_share_what_is_left_of_the_line(self):
        from fpdf import FPDF

        from markdown_notes.exporters.pdf.words import Words
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", "", 11)
        words = Words(pdf, 11, 1)
        line, = words.wrap(words.pieces("Room {fill} Desk {fill} and {fill 3cm}"), 150)
        fills = [piece for piece in line if piece.dots]
        self.assertEqual(len(fills), 3)
        self.assertAlmostEqual(Words.width(line), 150)                  # to the line's end
        self.assertAlmostEqual(fills[0].width, fills[1].width)          # shared out evenly
        self.assertAlmostEqual(fills[2].width, 30)                      # its own length stays

    def test_web_page(self):
        html = to_html("Name: {fill}\\\nMark: {fill 1.5cm} / 30")
        self.assertIn('<span class="fill-line">Name: <span class="fill"></span></span>', html)
        self.assertIn('<span class="fill fixed" style="width: 1.5cm"></span> / 30', html)

    def test_latex(self):
        from markdown_notes.exporters.latex_exporter import LatexWriter
        latex = LatexWriter(Path("."), Path("note.tex")).inline("Name: {fill} x = {fill 4cm} N")
        self.assertIn(r"\dotfill{}", latex)
        self.assertIn(r"\makebox[4cm]{\dotfill}", latex)

    def test_preview(self):
        runs = to_runs("Name: {fill}")
        self.assertIn("." * 30, "".join(run.text for run in runs))

    def test_suggested(self):
        from markdown_notes.markup.completion import markdown_suggestions
        found = markdown_suggestions("Name: {fi", 9, False)
        self.assertEqual([item.label for item in found.items], ["fill", "fill 4cm"])


if __name__ == "__main__":
    unittest.main()
