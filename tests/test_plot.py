"""```plot blocks: graphs and drawings written as lines of words."""
import tempfile
import unittest
from pathlib import Path

from markdown_notes.exporters import EXPORTERS
from markdown_notes.exporters.pdf_exporter import NotesPDF, Piece, Words, layout
from markdown_notes.markup import plot
from markdown_notes.markup.formula import mathtext_latex
from markdown_notes.markup.html_renderer import to_html
from markdown_notes.markup.rich_text import to_runs

GRAPH = """axes: x "t", y "v"
curve: y = 2 x + 1 for x from 0 to 4, orange, label "v = u + at"
fill: under y = 2 x + 1 for x from 0 to 4, pale orange
point: (2, 5)
text: (2, 6) "here", above"""

try:
    import pymupdf
except ImportError:                                    # only needed to look inside the PDF
    pymupdf = None


class FormulaTest(unittest.TestCase):
    """The y = ... of a curve: worked out safely, written the way people write it."""

    def test_written_like_maths(self):
        self.assertAlmostEqual(plot.value("2 pi"), 6.2832, places=3)
        self.assertEqual(plot.value("2(x - 1)", 3), 4)
        self.assertEqual(plot.value("x^2 + 3x", 2), 10)
        self.assertAlmostEqual(plot.value("sin(pi / 2)"), 1)
        self.assertAlmostEqual(plot.value("e^(-x)", 1), 0.3679, places=3)
        self.assertAlmostEqual(plot.value("3 × 2 − 1"), 5)

    def test_no_answer_is_nan(self):
        self.assertNotEqual(plot.value("sqrt(x)", -1), plot.value("sqrt(x)", -1))   # nan
        self.assertNotEqual(plot.value("1 / x", 0), plot.value("1 / x", 0))

    def test_only_maths_can_run(self):
        for unsafe in ("__import__('os')", "open('x')", "x.__class__", "[x for x in y]", "lambda: 1",
                       "exec('1')", "sin.__globals__", "y + 1"):
            with self.subTest(unsafe), self.assertRaises(plot.PlotError):
                plot.value(unsafe)


class ReadTest(unittest.TestCase):

    def test_lines_become_items(self):
        panels, problems = plot.read(GRAPH)
        self.assertEqual(problems, [])
        items = panels[0].items
        self.assertEqual([item.kind for item in items], ["axes", "curve", "fill", "point", "text"])
        curve = items[1]
        self.assertEqual(curve.formula, "2 x + 1")
        self.assertEqual(curve.color, "orange")
        self.assertEqual(curve.labels, [("v = u + at", "")])
        self.assertEqual(items[3].points, [(2.0, 5.0)])
        self.assertEqual((items[4].text, items[4].side), ("here", "above"))

    def test_brackets_in_quotes_are_words(self):
        item = plot.read_line('text: (1, 2) "speed (bigger)"')
        self.assertEqual(item.points, [(1.0, 2.0)])
        self.assertEqual(item.text, "speed (bigger)")

    def test_problems_name_their_line(self):
        panels, problems = plot.read("line: (0, 0) (1, 1)\nzigzag: (1, 1)\nline: (0, 0)\n"
                                     "curve: y = os.system(1) for x from 0 to 1")
        self.assertEqual(len(panels[0].items), 1)
        self.assertEqual(len(problems), 3)
        self.assertTrue(problems[0].startswith("line 2"))
        self.assertIn("2 points", problems[1])
        self.assertIn("line 4", problems[2])

    def test_error_bars(self):
        item = plot.read_line("points: (1, 1.2 ± 0.3) (2, 1.6 ± 0.2), error bars")
        self.assertEqual(item.points, [(1.0, 1.2), (2.0, 1.6)])
        self.assertEqual(item.errors, [0.3, 0.2])

    def test_panels_side_by_side(self):
        panels, _ = plot.read('panel: "one"\nline: (0, 0) (1, 1)\npanel: "two"\nline: (0, 1) (1, 0)')
        self.assertEqual([panel.title for panel in panels], ["one", "two"])

    def test_bounds_hold_everything(self):
        panels, _ = plot.read("circle: (0, 0) radius 2\npoint: (5, 1)")
        left, right, bottom, top = plot.bounds(panels[0].items)
        self.assertLessEqual(left, -2)
        self.assertGreaterEqual(right, 5)
        self.assertLessEqual(bottom, -2)
        self.assertGreaterEqual(top, 2)


class DrawTest(unittest.TestCase):

    def test_a_picture_and_its_problems(self):
        drawn = plot.draw(GRAPH + "\nnonsense")
        self.assertIsNotNone(drawn)
        self.assertEqual(drawn.data[:8], b"\x89PNG\r\n\x1a\n")
        self.assertGreater(drawn.width, drawn.height)
        self.assertEqual(len(drawn.problems), 1)

    def test_sharper_is_bigger(self):
        small, sharp = plot.draw(GRAPH, dpi=50), plot.draw(GRAPH, dpi=150)
        self.assertAlmostEqual(sharp.width / small.width, 3, delta=0.3)

    def test_dark_is_different(self):
        self.assertNotEqual(plot.draw(GRAPH).data, plot.draw(GRAPH, dark=True, paper="#1e1e1e").data)

    def test_nothing_to_draw(self):
        self.assertIsNone(plot.draw("hello"))
        self.assertIsNone(plot.draw(""))

    def test_a_tall_drawing_keeps_its_shape(self):
        drawn = plot.draw("rect: (0, 0) (1, 3)", dpi=100)
        self.assertAlmostEqual(drawn.height / drawn.width, 3, delta=0.4)
        self.assertLessEqual(drawn.height, plot.TALLEST * 100 + 10)

    def test_svg_for_web_pages(self):
        self.assertIn("<svg", plot.svg_data(GRAPH))

    def test_every_kind_draws(self):
        everything = """axes: x, y
line: (0, 0) (4, 4), dashed, label "l"
arrow: (0, 1) (2, 1), both ends
path: (0, 0) (1, 2) (2, 0), smooth, arrow
wire: (0, 0) (0, 3)
polygon: (1, 1) (2, 1) (2, 2)
rect: (3, 3) (4, 4), fill pale blue, label "box"
circle: (2, 2) radius 1, dotted
points: (1, 1 ± 0.2) (2, 2 ± 0.2), marker ×, error bars
caption: "all of them"
angle: (0, 0) from (1, 0) to (1, 1)
arrows: (0, 4) to (4, 4), 4, down 1
marks: (0, -1) to (4, -1), 5, red, squares
grid: (0, 5) to (2, 6), every 1, "×"
ring: (6, 2) radius 1, 8, squares
resistor: (5, 0) (5, 2)
cell: (6, 0) (6, 2)
legend: top right"""
        drawn = plot.draw(everything)
        self.assertIsNotNone(drawn)
        self.assertEqual(drawn.problems, [])


class AngleTest(unittest.TestCase):

    def arc(self, source: str):  # type: ignore[no-untyped-def]
        from matplotlib.figure import Figure
        from matplotlib.patches import Arc
        panels, _ = plot.read(source)
        axes = Figure().subplots()
        plot.Painter(axes, panels[0], plot.Colours(False, "#ffffff")).paint()
        return next(patch for patch in axes.patches if isinstance(patch, Arc))

    def test_the_small_angle(self):
        arc = self.arc("angle: (0, 0) from (1, 0) to (0, 1)")
        self.assertAlmostEqual(arc.theta2 - arc.theta1, 90)

    def test_the_small_angle_across_the_left(self):          # directions near 180° and -180°
        arc = self.arc("angle: (0, 0) from (-1, 0.1) to (-1, -0.3)")
        self.assertAlmostEqual(arc.theta2 - arc.theta1, 22.4, delta=0.5)


class PlacesTest(unittest.TestCase):
    """A plot block in the preview, the web page and the PDF."""

    def test_preview_gets_one_plot_run(self):
        runs = to_runs(f"before\n\n```plot\n{GRAPH}\n```\n\nafter")
        plots = [run for run in runs if "plot" in run.tags]
        self.assertEqual(plots[0].text, GRAPH)

    def test_web_page_gets_a_picture(self):
        html = to_html(f"```plot\n{GRAPH}\n```")
        self.assertIn('<figure class="plot"><img', html)
        self.assertIn("data:image/svg+xml;base64,", html)

    def test_web_page_shows_the_code_if_it_cannot_draw(self):
        self.assertIn("<pre", to_html("```plot\nhello\n```"))

    def test_pdf_gets_a_picture(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "plot.pdf"
            EXPORTERS["pdf"].export("Plot", f"# Speed\n\n```plot\n{GRAPH}\n```\n", folder, path)
            data = path.read_bytes()
        self.assertIn(b"/Image", data)


class LineBreakTest(unittest.TestCase):
    """kg m$^2$: the unit and its power are one word, never on two lines."""

    def piece(self, width: float, space: float) -> Piece:
        return Piece(width, space, 3, 1)

    def test_breaks_only_at_spaces(self):
        kg, m, squared, s = self.piece(5, 1), self.piece(3, 0), self.piece(2, 1), self.piece(3, 0)
        lines = Words.wrap([kg, m, squared, s], 9)
        self.assertEqual(lines, [[kg], [m, squared, s]])        # not "kg m" then "²"

    def test_a_word_wider_than_a_line_is_cut(self):
        parts = [self.piece(4, 0) for _ in range(5)]
        lines = Words.wrap(parts, 9)
        self.assertEqual([len(line) for line in lines], [2, 2, 1])


class SpacingTest(unittest.TestCase):
    """mathtext leaves a gap before a lone sign up high: e^- and 90^\\circ."""

    def test_signs_and_degrees(self):
        self.assertEqual(mathtext_latex("e^- + e^+", False), r"e^{\minus} + e^{+}")
        self.assertEqual(mathtext_latex("e^{-}", False), r"e^{\minus}")
        self.assertEqual(mathtext_latex(r"90^\circ", False), r"90\degree")
        self.assertEqual(mathtext_latex(r"\theta / {}^\circ C", False).split(), r"\theta / \degree C".split())
        self.assertEqual(mathtext_latex(r"x^{-1} \circ f", False), r"x^{-1} \circ f")   # left alone


class ColumnsTest(unittest.TestCase):

    def test_settings(self):
        self.assertEqual(layout({}), (1, 1.0))
        self.assertEqual(layout({"columns": "2", "font-size": "9.2"}), (2, 0.8))
        self.assertEqual(layout({"columns": "nine"}), (1, 1.0))
        self.assertEqual(layout({"columns": "12"})[0], 3)

    def test_two_columns_side_by_side(self):
        pdf = NotesPDF(columns=2)
        pdf.add_page()
        self.assertLess(pdf.epw, pdf.w / 2)
        left = pdf.l_margin
        pdf.next_area()
        self.assertEqual(pdf.page, 1)                          # the next column, same page
        self.assertGreater(pdf.l_margin, left + pdf.epw)
        pdf.next_area()
        self.assertEqual((pdf.page, pdf.l_margin), (2, left))  # then a new page

    @unittest.skipIf(pymupdf is None, "pymupdf isn't installed")
    def test_compact_pdf_is_shorter_and_still_a4(self):
        note = "\n\n".join(f"Paragraph {n}: " + "some words here " * 30 for n in range(40))
        with tempfile.TemporaryDirectory() as folder:
            pages = {}
            for name, settings in (("plain", ""), ("compact", "---\ncolumns: 2\nfont-size: 9\n---\n")):
                path = Path(folder) / f"{name}.pdf"
                EXPORTERS["pdf"].export("Long", settings + note, folder, path)
                with pymupdf.open(path) as document:
                    pages[name] = len(document)
                    self.assertAlmostEqual(document[0].rect.width, 595.3, delta=0.5)   # A4
                    self.assertIn("Paragraph 0", document[0].get_text())
        self.assertLess(pages["compact"], pages["plain"] * 0.75)

    def test_web_page_prints_in_columns(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "page.html"
            EXPORTERS["html"].export("Long", "---\ncolumns: 2\nfont-size: 9\n---\nwords", folder, path)
            page = path.read_text(encoding="utf-8")
        self.assertIn("column-count: 2", page)
        self.assertIn("font-size: 9pt", page)


if __name__ == "__main__":
    unittest.main()
