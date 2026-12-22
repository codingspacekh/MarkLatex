"""What an exam paper needs: a line break inside a paragraph or list item (a line
ending with \\), words under a list item lined up with its words, and drawings
beside the words that are wider, with bigger words and a chosen range."""
import tempfile
import unittest
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.exporters.html_renderer import to_html
from marklatex.exporters.pdf.words import Piece, Words
from marklatex.markup import plot, variation
from marklatex.markup.parser import LINE_BREAK, parse, parse_inline
from marklatex.markup.plot import drawing, measure
from marklatex.markup.rich_text import to_runs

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
        close = [run for run in runs if "line_break" in run.tags]    # all of the line: Tk looks
        self.assertEqual([run.text for run in close], ["II.  ", "Find a", "\n"])   # at its first letter
        after = runs[runs.index(close[-1]) + 1]
        self.assertIn("lists:II.|III.", after.tags)           # under the item's words (preview.py)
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
        document = pymupdf.open(stream=Path(path).read_bytes())
        self.addCleanup(document.close)
        return document[0]


class DrawingOptionsTest(unittest.TestCase):

    def test_beside_share(self):
        self.assertEqual(plot.share("place: right\naxes:"), plot.SHARE)
        self.assertEqual(plot.share("place: right 50%\naxes:"), 0.5)
        self.assertEqual(plot.share("place: left 95%"), drawing.WIDEST_SHARE)
        self.assertEqual(plot.placement("place: right 50%"), "right")
        items = plot.read("place: right 55%\naxes:")[0][0].items
        self.assertEqual(items[0].words, ["right"])
        self.assertIn('style="width: 50%"', to_html("```plot\nplace: right 50%\naxes:\n```"))
        small = "place: right 50%\naxes: x, y, equal\ncircle: (0, 0) radius 1"
        self.assertTrue(plot.beside_source(small, 8).endswith("\nwidth: 8.4"))   # drawn that wide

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
        self.assertEqual(measure.bounds(items), (-3.0, 3.0, -2.0, 2.0))
        self.assertTrue(plot.read("axes: x from 1 to 1")[1])        # an empty range: a problem


class ListOnTheLineTest(unittest.TestCase):
    """VI. ក. ...: a question's parts start on its line."""

    def test_read(self):
        block, = parse("VI. ក. Find it\\\n       more words\n    ខ. Then this\nVII. Last")
        self.assertEqual(block.items, ["", "Last"])
        inner, = block.nested[0]
        self.assertEqual((inner.style, inner.items), ("ក", [f"Find it{LINE_BREAK}\nmore words", "Then this"]))
        self.assertEqual(parse("I. B. Russell wrote")[0].items, ["B. Russell wrote"])

    def test_preview_keeps_one_line(self):
        runs = to_runs("VI. ក. Find it\n    ខ. Then this")
        text = "".join(run.text for run in runs)
        self.assertTrue(text.startswith("VI.  ក.  Find it\n"))

    @unittest.skipIf(pymupdf is None, "pymupdf isn't installed")
    def test_pdf(self):
        page = LineBreakTest.export(self, "VI. ក. Find it\n    ខ. Then this")
        six, first, second = (page.search_for(words)[0] for words in ("VI.", "ក.", "ខ."))
        self.assertAlmostEqual(six.y0, first.y0, delta=1)       # on one line
        self.assertAlmostEqual(first.x0, second.x0, delta=1)    # the parts line up


class FenceTest(unittest.TestCase):

    def test_moved_in_a_little(self):
        block, = parse("  ```python\n  x = 1\n    y = 2\n  ```")
        self.assertEqual((block.kind, block.language, block.text), ("code", "python", "x = 1\n  y = 2"))
        parts, drawing = parse("V. ១. text\n\n    ```plot\n    axes:\n    ```")[0].nested[0]
        self.assertEqual((parts.items, drawing.language), (["text"], "plot"))   # (1 space in from ១.)


class VariationTest(unittest.TestCase):

    TABLE = "x: 1, 2, +\\infty\nf'(x): ||, -, 0, +,\nf(x): || +\\infty, 2.4, +\\infty"

    def test_a_plot(self):
        block, = parse(f"```variation\n{self.TABLE}\n```")
        self.assertEqual(block.language, "plot")
        panels, problems = plot.read(block.text)
        self.assertEqual(problems, [])
        arrows = [item for item in panels[0].items if item.kind == "arrow"]
        self.assertEqual(len(arrows), 2)
        down, up = arrows
        self.assertGreater(down.points[0][1], down.points[1][1])      # +∞ down to 2.4,
        self.assertLess(up.points[0][1], up.points[1][1])             # then up to +∞
        self.assertIsNotNone(plot.draw(block.text))

    def test_levels(self):
        self.assertEqual(variation.level("up", "down"), "high")
        self.assertEqual(variation.level("down", "up"), "low")
        self.assertEqual(variation.level("up", "up"), "middle")
        self.assertEqual(variation.level("", "down"), "high")

    def test_own_arrows_and_short_signs(self):
        source = variation.to_plot("x: 0, 1, 2\nf(x): 3, ↘, 1, ↗, 4")
        self.assertEqual(sum(line.startswith("arrow:") for line in source.split("\n")), 2)
        signs = variation.to_plot("x: -\\infty, -1, 2, +\\infty\nf'(x): +, 0, -, 0, +")
        self.assertEqual(signs.count('"$0$"'), 2)

    def test_frame_and_align(self):
        source = variation.to_plot("x: 1, 2\nf(x): 1, ↗, 2\nframe\nalign: left")
        self.assertIn("rect: (0, 0)", source)
        self.assertEqual(plot.alignment(source), "left")
        self.assertEqual(plot.read(source)[1], [])
        self.assertEqual(plot.alignment("axes:"), "center")
        self.assertIn('style="text-align: left"', to_html(f"```plot\n{source}\n```"))
        self.assertIn("plot_left", to_runs(f"```plot\n{source}\n```")[0].tags)

    def test_problem(self):
        source = variation.to_plot("x: 1, 2\nf(x): 1, 2, 3, 4")
        self.assertIn("caption:", source)
        self.assertEqual(plot.read(source)[1], [])


class SpaceTest(unittest.TestCase):

    def test_a_point_in_space(self):
        self.assertEqual(plot.point("0, 2, 3")[0], (2.0, 3.0))       # y across, z up
        x, y = plot.point("1, 0, 0")[0]
        self.assertLess(x, 0)                                       # x comes toward us: down left
        self.assertLess(y, 0)

    def test_axes(self):
        painter = painted("axes 3d: x, y, z \"h\", 3\npoint: (1, 1, 1)")
        names = {text.get_text() for text in painter.axes.texts}
        self.assertTrue({"x", "y", "h", "O"} <= names)
        self.assertIsNotNone(plot.draw("axes 3d: x, y, z\nline: (2, 0, 0) (0, 2, 0)"))


def painted(source: str) -> "plot.Painter":
    from matplotlib.figure import Figure
    figure = Figure()
    painter = plot.Painter(figure.subplots(), plot.read(source)[0][0], plot.Colours(False, "#ffffff"))
    painter.paint()
    return painter


@unittest.skipIf(pymupdf is None, "pymupdf isn't installed")
class PageTest(unittest.TestCase):

    def test_a_drawing_beside_the_words_in_a_list_item(self):
        note = ("1. Question\n\n   ```plot\n   place: right\n   axes: x, y\n"
                "   curve: y = x for x from 0 to 3\n   ```\n\n   Words beside it")
        page = LineBreakTest.export(self, note)
        words, = page.search_for("Words beside")
        picture = page.get_image_info()[0]["bbox"]
        self.assertLess(words.x1, picture[0])                      # at its left,
        self.assertLess(words.y0, picture[3])                      # not under it

    def test_a_formula_beside_a_drawing(self):
        note = ("```plot\nplace: right\naxes: x, y\ncurve: y = x for x from 0 to 3\n```\n\n"
                "Words\n\n$$x^2 + 1$$")
        page = LineBreakTest.export(self, note)
        drawing, formula = sorted((info["bbox"] for info in page.get_image_info()), key=lambda box: box[0])
        self.assertLess(formula[1], drawing[3])                     # beside it, not under it

    def test_a_formula_under_an_item_starts_under_its_words(self):
        page = LineBreakTest.export(self, "---\nformulas: left\n---\n1. Question\n\n   $$x^2 + 1$$")
        question, = page.search_for("Question")
        formula = page.get_image_info()[0]["bbox"]
        self.assertAlmostEqual(formula[0], question.x0, delta=2)

    def test_a_drawing_keeps_its_width_on_a_small_page(self):
        note = "---\nfont-size: 9\n---\n```plot\nwidth: 10\naxes: x, y\ncurve: y = x for x from 0 to 3\n```"
        page = LineBreakTest.export(self, note)
        left, _, right, _ = page.get_image_info()[0]["bbox"]
        self.assertAlmostEqual((right - left) / 72 * 2.54, 10, delta=0.1)


if __name__ == "__main__":
    unittest.main()
