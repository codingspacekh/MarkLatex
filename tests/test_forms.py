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


if __name__ == "__main__":
    unittest.main()
