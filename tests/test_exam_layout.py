"""What an exam paper needs: a line break inside a paragraph or list item (a line
ending with \\), words under a list item lined up with its words, and drawings
beside the words that are wider, with bigger words and a chosen range."""
import tempfile
import unittest
from pathlib import Path

from markdown_notes.exporters import EXPORTERS
from markdown_notes.exporters.pdf_exporter import Piece, Words
from markdown_notes.markup import plot
from markdown_notes.markup.html_renderer import to_html
from markdown_notes.markup.parser import LINE_BREAK, parse, parse_inline
from markdown_notes.markup.rich_text import to_runs

try:
    import pymupdf
except ImportError:                                        # (it only checks the PDFs)
    pymupdf = None

ITEM = "II. Find a\\\n    then find b\n    on the same line\nIII. Next"


class LineBreakTest(unittest.TestCase):

    def test_read(self):
        item = parse(ITEM)[0].items[0]
        self.assertEqual(item, f"Find a{LINE_BREAK}\nthen find b\non the same line")
        self.assertEqual(parse("one  \ntwo")[0].text, f"one{LINE_BREAK}\ntwo")   # two spaces too
        self.assertEqual(parse("one\\")[0].text, "one")                # at the very end: nothing
        self.assertEqual(parse("$$a \\\\\nb$$")[0].text, "a \\\\\nb")   # a formula's \\ stays
        self.assertEqual([span.kind for span in parse_inline(f"a{LINE_BREAK}\nb")], ["text", "break", "text"])

    def test_web_page(self):
        self.assertIn("<li>Find a<br />\nthen find b", to_html(ITEM))
        nested = to_html("1. Question\n\n   More words\n\nAfter")
        self.assertIn("<li>Question<p>More words</p></li>", nested.replace("\n", ""))

    def test_preview(self):
        runs = to_runs(ITEM)
        breaks = [run for run in runs if "line_break" in run.tags]
        self.assertEqual([run.text for run in breaks], ["\n"])
        after = runs[runs.index(breaks[0]) + 1]
        self.assertIn("hang", after.tags)                     # under the item's words
        self.assertTrue(after.text.startswith("then"))

    def test_pdf_wrap(self):
        one, two, three = Piece(5, 1, 3, 1), Piece(5, 1, 3, 1, breaks=True), Piece(5, 0, 3, 1)
        self.assertEqual(Words.wrap([one, two, three], 100), [[one, two], [three]])
        self.assertEqual(Words.wrap([one, two], 100), [[one, two]])          # no empty line after

    @unittest.skipIf(pymupdf is None, "pymupdf isn't installed")
    def test_pdf(self):
        page = self.export(ITEM)
        find_a, = page.search_for("Find a")
        then, = page.search_for("then find b")
        self.assertGreater(then.y0, find_a.y0 + 2)            # on a line of its own
        self.assertAlmostEqual(then.x0, find_a.x0, delta=1)   # under the item's words

    @unittest.skipIf(pymupdf is None, "pymupdf isn't installed")
    def test_words_under_an_item_go_under_its_words(self):
        page = self.export("III. The question\n\n    More words about it\n\n    $$x^2$$\n\nAfter")
        question, = page.search_for("The question")
        more, = page.search_for("More words")
        after, = page.search_for("After")
        self.assertAlmostEqual(more.x0, question.x0, delta=1)
        self.assertLess(after.x0, question.x0 - 5)

    def export(self, text: str) -> "pymupdf.Page":
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "note.pdf"
        EXPORTERS["pdf"].export("Note", text, folder.name, path)
        document = pymupdf.open(path)
        self.addCleanup(document.close)
        return document[0]


class DrawingOptionsTest(unittest.TestCase):

    def test_beside_share(self):
        self.assertEqual(plot.share("place: right\naxes:"), plot.SHARE)
        self.assertEqual(plot.share("place: right 50%\naxes:"), 0.5)
        self.assertEqual(plot.share("place: left 95%"), plot.WIDEST_SHARE)
        self.assertEqual(plot.placement("place: right 50%"), "right")
        items = plot.read("place: right 55%\naxes:")[0][0].items
        self.assertEqual(items[0].words, ["right"])
        self.assertIn('style="width: 50%"', to_html("```plot\nplace: right 50%\naxes:\n```"))
        small = "place: right 50%\naxes: x, y, equal\ncircle: (0, 0) radius 1"
        self.assertTrue(plot.beside_source(small, 8).endswith("\nwidth: 10.8"))   # drawn that wide

    def test_font(self):
        self.assertEqual(plot.read("font: 12\naxes:")[0][0].items[0].numbers, [12])
        problems = plot.read("font: 100\naxes:")[1]
        self.assertTrue(problems)
        small, big = plot.draw("axes:, numbers\ncurve: y = x for x from 0 to 4"), \
            plot.draw("font: 14\naxes:, numbers\ncurve: y = x for x from 0 to 4")
        self.assertIsNotNone(small)
        self.assertIsNotNone(big)

    def test_axis_range(self):
        source = "axes: x, y, x from 3 to -3, y from -2 to 2\ncurve: y = x for x from 0 to 1"
        items = plot.read(source)[0][0].items
        self.assertEqual(items[0].ranges, {"x": (-3.0, 3.0), "y": (-2.0, 2.0)})
        self.assertEqual(plot.bounds(items), (-3.0, 3.0, -2.0, 2.0))
        self.assertTrue(plot.read("axes: x from 1 to 1")[1])        # an empty range: a problem


if __name__ == "__main__":
    unittest.main()
