"""```plot blocks: graphs and drawings written as lines of words."""
import math
import tempfile
import unittest
from pathlib import Path

from markdown_notes.exporters import EXPORTERS
from markdown_notes.exporters.pdf.page import NotesPDF, layout
from markdown_notes.exporters.pdf.words import Piece, Words
from markdown_notes.markup import plot
from markdown_notes.markup.formula import mathtext_latex
from markdown_notes.markup.html_renderer import to_html
from markdown_notes.markup.plot import drawing, geometry, measure, parts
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


class KhmerWithMathsTest(unittest.TestCase):
    """Khmer words with a $formula$: matplotlib's formulas have no Khmer letters."""

    def test_as_one_formula(self):
        self.assertEqual(drawing.as_latex("ចម្ងាយ $d$ m"), r"\text{ចម្ងាយ }{d}\text{ m}")

    def test_drawn_as_our_formula(self):
        source = 'axes: x "$t$ (វិនាទី)", y "v"\npoint: (1, 1)\ntext: (1, 1) "ចំណុច $M$" right'
        with self.assertNoLogs("matplotlib.mathtext", level="WARNING"):
            drawn = plot.draw(source)
        self.assertIsNotNone(drawn)
        self.assertNotEqual(drawn.data, plot.draw(source.replace("ចំណុច ", "")).data)
        self.assertIn(b"<image", plot.draw(source, kind="svg").data)     # the label, as a picture


class MoreShapesTest(unittest.TestCase):
    """Ellipses, hatching, the area between two curves, equal scales, sizes ..."""

    def test_read(self):
        ellipse = plot.read_line("ellipse: (0, 0) radius 2 by 3, hatched")
        self.assertEqual((ellipse.numbers, ellipse.flags), ([2.0, 3.0], {"hatched"}))
        between = plot.read_line("fill: between y = x^2 and y = 1 for x from -1 to 1")
        self.assertEqual((between.formula, between.lower, between.numbers), ("x^2", "1", [-1.0, 1.0]))
        self.assertIn("equal", plot.read_line('axes: x "x", y "y", equal').words)
        self.assertEqual(plot.read_line("width: 8cm").numbers, [8.0])
        self.assertEqual(plot.read_line('text: (0, 0) "two \\\\ lines, $a \\\\ b$"').text,
                         "two\nlines, $a \\\\ b$")                    # not inside a formula
        self.assertTrue(plot.read("ellipse: (0, 0) radius 2")[1])          # needs two radii

    def test_equal_keeps_an_ellipse_tall(self):
        source = 'axes: x "x", y "y", equal\nellipse: (0, 0) radius 2 by 3'
        tall = plot.draw(source)
        self.assertGreater(tall.height, tall.width)
        flat = plot.draw(source.replace(", equal", ""))
        self.assertLess(flat.height, flat.width)                             # a graph's own shape

    def test_everything_draws(self):
        source = ('axes: x "x", y "y"\nfill: between y = 2 - x^2 and y = 1 for x from -1 to 1, hatched\n'
                  'arc: (0, 0) radius 1, from 0° to 270°, arrow\ncircle: (3, 0) radius 1, hatched, blue\n'
                  'text: (2, 2) "two \\\\ lines"')
        panels, problems = plot.read(source)
        self.assertEqual(problems, [])
        self.assertIsNotNone(plot.draw(source))

    def test_width_and_height_in_cm(self):
        small, big = (plot.draw(f"line: (0, 0) (4, 1)\nwidth: {cm}", dpi=100) for cm in (4, 8))
        self.assertAlmostEqual(big.width / small.width, 2, delta=0.15)
        graph = plot.draw('axes: x "x", y "y"\nline: (0, 0) (4, 1)\nwidth: 10\nheight: 6', dpi=100)
        self.assertAlmostEqual(graph.height, 100 * 6 / 2.54, delta=40)

    def test_axes_go_across_below_zero(self):
        painter = painted('axes: x "x", y "y"\ncurve: y = x^2 - 1 for x from -3 to 2')
        arrows = [text for text in painter.axes.texts if text.arrow_patch is not None]
        starts = sorted(arrow.xyann for arrow in arrows)                  # where each arrow starts
        self.assertLess(starts[0][0], -3)                                 # the x axis, from the left
        self.assertLess(min(y for _, y in starts), -1)                    # the y axis, from below

    def test_a_lines_label_goes_to_the_end_it_names(self):
        painter = painted('line: (0, 0) (4, 2), label "end" right')
        label = next(text for text in painter.axes.texts if text.get_text() == "end")
        self.assertEqual(label.xy, (4, 2))

    def test_a_numbered_x_axis_has_its_name_past_the_arrow(self):
        for words, side in (("", "right"), (", numbers", "left")):   # under the arrow, it would
            with self.subTest(words=words):                         # sit on the last number
                painter = painted(f'axes: x "time / s", y "v"{words}\ncurve: y = x for x from 0 to 5')
                name = next(text for text in painter.axes.texts if text.get_text() == "time / s")
                self.assertEqual(name.get_horizontalalignment(), side)


def painted(source: str) -> "plot.Painter":
    from matplotlib.figure import Figure
    figure = Figure()
    painter = plot.Painter(figure.subplots(), plot.read(source)[0][0], plot.Colours(False, "#ffffff"))
    painter.paint()
    return painter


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
        left, right, bottom, top = measure.bounds(panels[0].items)
        self.assertLessEqual(left, -2)
        self.assertGreaterEqual(right, 5)
        self.assertLessEqual(bottom, -2)
        self.assertGreaterEqual(top, 2)

    def test_graph_paper_with_its_own_step_up(self):
        """every 0.05 by 0.2: a line every 0.05 across and every 0.2 up, in squares."""
        panels, problems = plot.read("squares: (0, 0) (1.2, 5), every 0.05 by 0.2\n"
                                     'axes: x "l / m", y "T² / s²", numbers')
        self.assertEqual(problems, [])
        self.assertEqual(panels[0].items[0].numbers, [0.05, 0.2])
        self.assertAlmostEqual(measure.y_scale(panels[0]), 0.25)
        plain, _ = plot.read("squares: (0, 0) (4, 4), every 2")
        self.assertEqual(measure.y_scale(plain[0]), 1.0)
        drawn = plot.draw("squares: (0, 0) (1.2, 5), every 0.05 by 0.2", 40, False, "#ffffff")
        self.assertEqual(drawn.problems, [])

    def test_bounds_hold_a_whole_resistor_and_cell(self):
        """A part on the edge of a circuit sticks out of its wire: all of it is drawn."""
        panels, _ = plot.read("wire: (0, 0) (0, 3) (6, 3) (6, 0) (0, 0)\n"
                              "cell: (0, 1) (0, 2)\nresistor: (2, 3) (4, 3)")
        left, right, bottom, top = measure.bounds(panels[0].items)
        self.assertLess(left, 0)                  # the cell's long plate, left of its wire
        self.assertGreater(top, 3)                # the resistor's box, above its wire
        self.assertEqual((right, bottom), (6, 0))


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
        self.assertLessEqual(drawn.height, measure.TALLEST * 100 + 10)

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


class NamedPointTest(unittest.TestCase):
    """A = (0, 0), then A anywhere a point goes; and points worked out from others."""

    def names(self, source: str) -> dict:  # type: ignore[type-arg]
        names: dict = {}  # type: ignore[type-arg]
        for line in source.strip().split("\n"):
            found = parts.DEFINITION.match(line)
            plot.define(found[1], found[2], names)
        return names

    def near(self, a, b) -> None:  # type: ignore[no-untyped-def]
        self.assertAlmostEqual(a[0], b[0], places=6)
        self.assertAlmostEqual(a[1], b[1], places=6)

    def test_names_go_where_points_go(self):
        source = 'A = (0, 0)\nB = (4, 0)\nC = (1, 3)\npolygon: A B C\nangle: A from B to C, "x"'
        panels, problems = plot.read(source)
        self.assertEqual(problems, [])
        self.assertEqual(panels[0].items[0].points, [(0, 0), (4, 0), (1, 3)])
        self.assertEqual(panels[0].items[1].points, [(0, 0), (4, 0), (1, 3)])

    def test_a_name_in_quotes_is_words(self):
        panels, _ = plot.read('A = (1, 2)\ntext: A "A is here"')
        self.assertEqual(panels[0].items[0].text, "A is here")

    def test_constructions(self):
        names = self.names("""A = (0, 0)
B = (4, 0)
C = (0, 4)
M = midpoint A B
F = foot of C on A B
X = meet A (4, 4), B C
T = on A B at 1/4
P = 2 from A at 90°
Q = 2 from A at 90
R = 3 from A towards B
G = centroid of A B C
O = centre of A B C
I = incentre of (0, 0) (6, 0) (0, 8)
S, U = tangents from (2, 0) to circle A radius 1
W = tangent from (2, 0) to circle A through (0, 1)
V = A + (1, 2)""")
        self.near(names["M"], (2, 0))
        self.near(names["F"], (0, 0))
        self.near(names["X"], (2, 2))
        self.near(names["T"], (1, 0))
        self.near(names["P"], (0, 2))
        self.near(names["Q"], (0, 2))                       # an angle alone is in degrees too
        self.near(names["R"], (3, 0))
        self.near(names["G"], (4 / 3, 4 / 3))
        self.near(names["O"], (2, 2))
        self.near(names["I"], (2, 2))
        self.near(names["S"], (0.5, 3 ** 0.5 / 2))         # the one anticlockwise first
        self.near(names["U"], (0.5, -(3 ** 0.5) / 2))
        self.near(names["V"], (1, 2))
        self.near(names["W"], names["S"])
        with self.assertRaises(plot.PlotError):
            self.names("A = (0, 0)\nB = (1, 0)\nX = meet A B, (0, 1) (1, 1)")    # parallel

    def test_problems_name_the_unknown_point(self):
        _, problems = plot.read("A = (0, 0)\nline: A Z\nM = halfway A A")
        self.assertIn("'Z'", problems[0])
        self.assertIn("can't work out a point", problems[1])

    def test_degrees_in_formulas(self):
        self.assertAlmostEqual(plot.value("cos(60°)"), 0.5)
        self.assertAlmostEqual(plot.value("90°"), math.pi / 2)


class GeometryDrawingTest(unittest.TestCase):

    def test_every_new_kind_draws(self):
        source = """A = (0, 0)
B = (6, 0)
C = (2, 4)
O = centre of A B C
polygon: A B C, sides "6" "" "c", red
circle: through A B C, blue
circle: inside A B C, dashed
circle: O through A, dotted
label: A, B below right, C "C(2, 4)" above, O
length: A C "5", blue
right angle: (2, 0) from B to C
ticks: A C, B C, 2
angle: C from A to B, double, "θ"
arc: O from A to B, "arc AB"
arc: A radius 2, from 0° to 60°
sector: B radius 1.5, from 90 to 180, fill pale red"""
        panels, problems = plot.read(source)
        self.assertEqual(problems, [])
        self.assertIsNotNone(plot.draw(source))

    def test_arcs_go_anticlockwise_and_in_degrees(self):
        item = plot.read_line("arc: (0, 0) radius 2, from 0° to 90°")
        self.assertEqual(geometry.arc_of(item)[1:], (2, 0, 90))
        item = plot.read_line("arc: (0, 0) from (0, 1) to (1, 0)")      # 90° round to 360°
        self.assertEqual(geometry.arc_of(item)[2:], (90, 360))
        self.assertEqual(plot.read("sector: (0, 0) radius 2")[1][0][:6], "line 1")

    def test_circles(self):
        through = plot.read_line("circle: through (0, 0) (4, 0) (0, 4)")
        self.assertEqual(geometry.circle_of(through), ((2.0, 2.0), 8 ** 0.5))
        centre, size = geometry.circle_of(plot.read_line("circle: inside (0, 0) (6, 0) (0, 8)"))
        self.assertAlmostEqual(size, 2)
        self.assertEqual(plot.read("circle: through (0, 0) (1, 1) (2, 2)")[1][0][:6], "line 1")

    def test_labels_and_sides(self):
        item = plot.read_line('label: (0, 0) "A", (1, 1) "B" left above')
        self.assertEqual(item.labels, [("A", ""), ("B", "above left")])
        with self.assertRaises(plot.PlotError):
            plot.read_line('label: (0, 0) "A" upward')

    def test_written_order_is_drawn_order(self):
        from matplotlib.figure import Figure
        panels, _ = plot.read("line: (0, 0) (1, 1), grey\npolygon: (0, 0) (1, 0) (1, 1), fill pale red")
        axes = Figure().subplots()
        plot.Painter(axes, panels[0], plot.Colours(False, "#ffffff")).paint()
        self.assertLess(axes.lines[0].get_zorder(), axes.patches[0].get_zorder())   # the grid line under


    def test_a_caption_goes_under_the_labels(self):
        from matplotlib.figure import Figure
        source = 'polygon: (0, 0) (4, 0) (0, 3)\nlength: (0, 0) (4, 0) "4" below\ncaption: "a triangle"'
        panels, _ = plot.read(source)
        axes = Figure().subplots()
        plot.Painter(axes, panels[0], plot.Colours(False, "#ffffff")).paint()
        renderer = axes.figure.canvas.get_renderer()
        texts = {words.get_text(): words for words in axes.texts}
        length, caption = texts["4"], texts["a triangle"]
        self.assertLess(caption.get_window_extent(renderer).y1, length.get_window_extent(renderer).y0)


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


class MeetTest(unittest.TestCase):
    """meet: two lines, a line through a point at an angle, a line and a circle, two circles."""

    def names(self, source: str) -> dict:  # type: ignore[type-arg]
        names: dict = {}  # type: ignore[type-arg]
        for line in source.strip().split("\n"):
            found = parts.DEFINITION.match(line)
            plot.define(found[1], found[2], names)
        return names

    def near(self, a, b) -> None:  # type: ignore[no-untyped-def]
        self.assertAlmostEqual(a[0], b[0], places=6)
        self.assertAlmostEqual(a[1], b[1], places=6)

    def test_a_line_at_an_angle(self):
        names = self.names("B = (0, 0)\nD = meet B at 45°, (2, 0) (2, 5)")
        self.near(names["D"], (2, 2))

    def test_a_line_and_a_circle_nearest_first(self):
        names = self.names("O = (0, 0)\nP = (3, 0)\n"
                           "A, B = meet P O, circle O radius 1\nC = meet P O, circle O radius 1")
        self.near(names["A"], (1, 0))                        # nearest P first
        self.near(names["B"], (-1, 0))
        self.near(names["C"], (1, 0))                        # one name: the first

    def test_two_circles(self):
        names = self.names("X, Y = meet circle (0, 0) radius 5, circle (6, 0) through (1, 0)")
        self.near(names["X"], (3, 4))                        # on the left of the way from 1st to 2nd
        self.near(names["Y"], (3, -4))

    def test_things_that_do_not_meet(self):
        for source in ("A = meet (0, 0) (1, 0), circle (0, 5) radius 1",
                       "A = meet circle (0, 0) radius 1, circle (5, 0) radius 1",
                       "A = meet (0, 0) (1, 0), (0, 1) (1, 1)",
                       "A = meet (0, 0) (1, 0)"):
            with self.subTest(source), self.assertRaises(plot.PlotError):
                self.names(source)


class SquaredPaperTest(unittest.TestCase):

    def painted(self, source: str):  # type: ignore[no-untyped-def]
        from matplotlib.figure import Figure
        panels, problems = plot.read(source)
        self.assertEqual(problems, [])
        axes = Figure().subplots()
        plot.Painter(axes, panels[0], plot.Colours(False, "#ffffff")).paint()
        return panels[0], axes

    def test_squares_are_lines_under_what_comes_after(self):
        panel, axes = self.painted("axes: x, y\nsquares: (0, 0) (4, 2)\n"
                                   "polygon: (0, 0) (4, 0) (0, 2), fill pale red")
        self.assertEqual(len(axes.lines), 5 + 3)           # 5 lines down, 3 across
        self.assertTrue(measure.keeps_shape(panel))            # squares stay square
        self.assertLess(max(line.get_zorder() for line in axes.lines[:8]), axes.patches[0].get_zorder())

    def test_numbers_on_the_axes(self):
        _, axes = self.painted("axes: x, y, numbers 2\npoint: (6, 4)")
        texts = {text.get_text() for text in axes.texts}
        self.assertTrue({"2", "4", "6", "0"} <= texts)
        self.assertNotIn("1", texts)

    def test_a_nice_step(self):
        self.assertEqual(measure.nice_step(10), 2)
        self.assertEqual(measure.nice_step(100), 20)
        self.assertEqual(measure.nice_step(3), 0.5)
        self.assertEqual(measure.number_text(-2.5), "−2.5")


class PlaceTest(unittest.TestCase):

    def test_placed_beside_the_words(self):
        self.assertEqual(plot.placement("place: right\nline: (0, 0) (1, 1)"), "right")
        self.assertEqual(plot.placement("line: (0, 0) (1, 1)\nPlace: Left"), "left")
        self.assertEqual(plot.placement("line: (0, 0) (1, 1)"), "")
        self.assertEqual(plot.read("place: right\nline: (0, 0) (1, 1)")[1], [])
        self.assertIn("right or left", plot.read("place: up\nline: (0, 0) (1, 1)")[1][0])

    def test_the_web_page_floats_it(self):
        html = to_html("```plot\nplace: right\nline: (0, 0) (1, 1)\n```")
        self.assertIn('class="plot plot-right"', html)


class ProjectionsTest(unittest.TestCase):
    """projections: A: the dashed lines from a point to the axes, flat or in space."""

    def test_a_flat_point_goes_down_and_across(self):
        panels, problems = plot.read("P = (3, 2)\nprojections: P")
        self.assertEqual(problems, [])
        item = panels[0].items[0]
        self.assertEqual(item.points, [(3.0, 0.0), (3.0, 2.0), (3.0, 2.0), (0.0, 2.0)])
        self.assertIn("dashed", item.flags)
        self.assertEqual(item.color, "grey")

    def test_a_point_in_space_goes_to_the_floor_and_the_axes(self):
        panels, problems = plot.read("B = (3, 1, 5)\nprojections: B, dotted, red")
        self.assertEqual(problems, [])
        item = panels[0].items[0]
        flat = parts.flat
        self.assertEqual(item.points, [flat(3, 0, 0), flat(3, 1, 0), flat(3, 1, 0), flat(0, 1, 0),
                                       flat(3, 1, 0), flat(3, 1, 5), flat(3, 1, 5), flat(0, 1, 5),
                                       flat(0, 1, 5), flat(0, 0, 5)])
        self.assertEqual((item.color, "dotted" in item.flags, "dashed" in item.flags), ("red", True, False))

    def test_lines_along_an_axis_are_left_out(self):
        item = plot.read_line("projections: (2, 0, 1)")
        flat = parts.flat
        self.assertEqual(item.points, [flat(2, 0, 0), flat(2, 0, 1), flat(2, 0, 1), flat(0, 0, 1)])

    def test_an_unknown_point_is_a_problem(self):
        _, problems = plot.read("projections: Q")
        self.assertEqual(len(problems), 1)
        self.assertIn("'Q'", problems[0])

    def test_numbered_axes_in_space_draw(self):
        drawn = plot.draw("axes 3d: x, y, z, 6, numbers\nA = (2, 0, 1)\nprojections: A\npoint: A")
        self.assertIsNotNone(drawn)
        self.assertEqual(drawn.problems, [])
        self.assertIn("numbers", plot.read_line("axes 3d: x, y, z, numbers").flags)
