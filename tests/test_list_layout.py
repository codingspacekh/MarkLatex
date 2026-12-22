"""Lists line up as LaTeX's do, in the preview and the PDF: a list's words all start at one
place, as far in as its widest marker needs, and its markers end at one place before them."""
import tempfile
import unittest
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.markup.latex.text import with_latex_text
from marklatex.markup.list_layout import GAP, STEP, column
from marklatex.markup.rich_text import to_runs
from tests.screen import ROOT

if ROOT is not None:
    from marklatex.views.preview import Preview
try:
    import pymupdf
except ImportError:
    pymupdf = None

LONG = "words that go on " * 20
NOTE = f"""8. Eight
9. Nine {LONG}
10. Ten\\
    broken

    Under it {LONG}

    - Inner {LONG}

XXVIII. ក. Both
    ខ. Next
XXIX. Last
"""


class ColumnTest(unittest.TestCase):
    def test_as_wide_as_the_widest_marker_needs(self):
        self.assertEqual(column([3, 5], 10), STEP * 10)            # small ones: the least room
        self.assertEqual(column([3, 40], 10), 40 + GAP * 10)
        self.assertEqual(column([3, 5], 20), 2 * column([3, 5], 10))   # bigger words, more room


@unittest.skipIf(ROOT is None, "needs a screen")
class PreviewTest(unittest.TestCase):
    def setUp(self):
        self.preview = Preview(ROOT)
        self.addCleanup(self.preview.destroy)

    def margins(self, words):
        """(first line, other lines, tab stops) of the line these words are in, from its tags."""
        text = self.preview.text
        at = text.search(words, "1.0")
        found = [next((tag for tag in text.tag_names(index) if tag.startswith("margin_")), None)
                 for index in (f"{at} linestart", at)]
        self.assertNotIn(None, found)
        return [(int(str(text.tag_cget(tag, "lmargin1"))), int(str(text.tag_cget(tag, "lmargin2"))),
                 [int(str(stop)) for stop in text.tk.splitlist(text.tag_cget(tag, "tabs"))]) for tag in found]

    def show(self, note):
        self.preview.show_runs(to_runs(note))
        self.preview.finish()

    def test_words_and_wrapped_lines_start_at_one_place(self):
        self.show(NOTE)
        (first, words, stops), after = self.margins("Eight")
        self.assertEqual((stops, after[:2]), ([words], (words, words)))
        (ten, *_), _ = self.margins("Ten")
        self.assertLess(ten, first)                                # 10. starts further left ...
        for item in ("Nine", "Ten"):
            self.assertEqual(self.margins(item)[0][1:], (words, [words]))
        for under in ("broken", "Under it"):                       # after a \\, another paragraph
            self.assertEqual(self.margins(under)[0][:2], (words, words))
        self.assertGreater(self.margins("Inner")[0][1], words)

    def test_two_markers_on_a_line(self):
        self.show(NOTE)
        (_, words, stops), _ = self.margins("Both")
        self.assertEqual(len(stops), 2)
        self.assertEqual(self.margins("Next")[0][1:], (words, [words]))
        self.assertGreater(stops[0], self.margins("Last")[0][1])    # (inside XXVIII.'s words)

    def test_margins_grow_with_the_words(self):
        self.show(NOTE)
        small = self.margins("Eight")[0][1]
        self.preview.set_font(size=30)
        self.preview.finish()
        self.assertAlmostEqual(self.margins("Eight")[0][1], 2 * small, delta=2)

    def test_any_depth(self):
        self.show("\n".join("  " * level + f"- level{level}" for level in range(8)))
        places = [self.margins(f"level{level}")[0][1] for level in range(8)]
        steps = {after - before for before, after in zip(places, places[1:], strict=False)}
        self.assertTrue(all(step >= STEP * self.preview.size - 1 for step in steps), steps)

    def test_a_quad_is_an_em_wide(self):
        self.show("a&emsp;b")
        spaces = self.preview.text.get("1.1", "1.end").count("\u00a0")
        width = spaces * self.preview.marker_width("\u00a0", 1.0)
        self.assertAlmostEqual(width, self.preview.size, delta=self.preview.size / 4)


@unittest.skipIf(pymupdf is None, "pymupdf isn't installed")
class PDFTest(unittest.TestCase):
    def test_words_and_markers_line_up(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "note.pdf"
            EXPORTERS["pdf"].export("note", NOTE, folder, path)
            with pymupdf.open(path) as pdf:
                words = [word[:5] for word in pdf[0].get_text("words")]
        left = {text: x0 for x0, _, _, _, text in reversed(words)}
        right = {text: x1 for _, _, x1, _, text in reversed(words)}
        for word in ("Nine", "Ten", "broken", "Under"):
            self.assertAlmostEqual(left[word], left["Eight"], delta=0.3, msg=word)
        self.assertAlmostEqual(right["8."], right["10."], delta=0.3)
        self.assertGreater(left["Inner"] - left["Under"], 15)       # a step that is easy to see
        self.assertAlmostEqual(left["Both"], left["Next"], delta=0.3)
        self.assertAlmostEqual(right["XXVIII."], right["XXIX."], delta=0.3)


class QuadTest(unittest.TestCase):
    def test_read(self):
        self.assertEqual(with_latex_text(r"a\quad b \qquad{}c"), "a&emsp;b &emsp;&emsp;c")
        for same in (r"$a\quad b$", r"`\quad`", r"\quadruple"):
            self.assertEqual(with_latex_text(same), same)

    def test_latex_export(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "note.tex"
            EXPORTERS["tex"].export("note", r"a\quad b", folder, path)
            self.assertIn(r"a\quad{}b", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
