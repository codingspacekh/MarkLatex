"""```plot blocks, the newer lines: curves of t and θ, x^2 + y^2 = 4, regions,
bar charts, histograms, probability trees, circuit symbols, and shapes in space."""
import math
import unittest

from marklatex.markup import plot
from marklatex.markup.plot import charts, measure, solids
from marklatex.markup.plot.parts import KINDS, ON_A_WIRE


def items(source: str) -> list:  # type: ignore[type-arg]
    panels, problems = plot.read(source)
    assert not problems, problems
    return panels[0].items


def painted(source: str) -> "plot.Painter":
    from matplotlib.figure import Figure
    figure = Figure()
    painter = plot.Painter(figure.subplots(), plot.read(source)[0][0], plot.Colours(False, "#ffffff"))
    painter.paint()
    return painter


def texts(painter: "plot.Painter") -> list[str]:
    return [text.get_text() for text in painter.axes.texts]


class FormulaTest(unittest.TestCase):

    def test_functions_without_brackets(self):
        self.assertAlmostEqual(plot.value("cos t", t=0), 1)
        self.assertAlmostEqual(plot.value("sin 2t", t=math.pi / 4), 1)
        self.assertAlmostEqual(plot.value("1 + cos θ", theta=math.pi), 0)
        self.assertAlmostEqual(plot.value("ln x", math.e), 1)
        self.assertAlmostEqual(plot.value("sin x cos y", math.pi / 2, y=0), 1)

    def test_only_its_own_letters(self):
        """A curve's y = ... can't use y, nor a curve of t use x."""
        for source in ("curve: y = y + 1 for x from 0 to 1", "curve: (x, t) for t from 0 to 1",
                       "surface: z = t for x from 0 to 1"):
            with self.subTest(source):
                self.assertTrue(plot.read(source)[1])
        self.assertEqual(plot.read("fill: x^2 + y^2 <= 4")[1], [])


class CurveTest(unittest.TestCase):

    def test_curve_of_t(self):
        for source in ("curve: (cos t, sin t) for t from 0 to 2pi",
                       "curve: x = cos t, y = sin t for t from 0 to 2pi"):
            with self.subTest(source):
                points = measure.curve_points(items(source)[0])
                self.assertTrue(all(abs(math.hypot(x, y) - 1) < 1e-9 for x, y in points))
                self.assertAlmostEqual(points[0][0], 1)

    def test_polar(self):
        item = items("curve: r = 1 + cos θ for θ from 0 to 2pi")[0]
        self.assertEqual(item.along, "theta")
        first = measure.curve_points(item)[0]
        self.assertAlmostEqual(first[0], 2)                # r = 2 at θ = 0: the point (2, 0)
        self.assertAlmostEqual(first[1], 0)
        self.assertEqual(items("curve: r = 2 for t from 0 to pi")[0].along, "theta")

    def test_implicit(self):
        """x^2 + y^2 = 4: a circle, over the graph's x and y."""
        item = items("axes: x, y, x from -3 to 3, y from -3 to 3\ncurve: x^2 + y^2 = 4")[1]
        points = measure.curve_points(item)
        self.assertGreater(len(points), 100)
        self.assertTrue(all(abs(math.hypot(x, y) - 2) < 0.02 for x, y in points))

    def test_y_of_x_across_the_graph(self):
        """curve: y = x^2, with no for x from ...: across the axes' x."""
        item = items("axes: x, y, x from -2 to 3\ncurve: y = x^2")[1]
        self.assertEqual((item.along, item.numbers), ("x", [-2.0, 3.0]))

    def test_fill_inside_a_curve_of_t(self):
        painter = painted("fill: (cos t, sin t) for t from 0 to 2pi, pale blue")
        corners = painter.axes.patches[0].get_xy()
        self.assertTrue(all(abs(math.hypot(x, y) - 1) < 1e-6 for x, y in corners))

    def test_polar_fill_is_a_slice_from_o(self):
        corners = painted("fill: r = 2 for θ from 0 to pi/2").axes.patches[0].get_xy()
        self.assertEqual(tuple(corners[0]), (0.0, 0.0))

    def test_closed_curve_is_named_at_its_top_right(self):
        painter = painted("curve: (cos t, sin t) for t from 0 to 2pi, label \"circle\"")
        name = next(text for text in painter.axes.texts if text.get_text() == "circle")
        x, y = name.xy
        self.assertAlmostEqual(x, y, places=1)            # (0.71, 0.71), not its end (1, 0)


class RegionTest(unittest.TestCase):

    def test_margins(self):
        import numpy
        xs, ys = numpy.meshgrid([0.0, 3.0], [0.0, 1.0])
        margins = measure.region(["x + y <= 2", "y >= 0"], xs, ys)
        self.assertEqual((margins >= 0).tolist(), [[True, False], [True, False]])
        self.assertAlmostEqual(float(margins[0][0]), 0.0)   # on y = 0: just inside
        both = measure.region(["0 < x < 2"], xs + 1, ys)    # two comparisons: true or false
        self.assertEqual(both.tolist(), [[1.0, -1.0], [1.0, -1.0]])

    def test_painted(self):
        painter = painted("axes: x, y, x from 0 to 4, y from 0 to 4\nfill: x + y <= 4, y >= x, pale green")
        self.assertTrue(painter.axes.collections)

    def test_nothing_true(self):
        painter = painted("axes: x, y, x from 0 to 4, y from 0 to 4\nfill: x > 10")
        self.assertFalse(painter.axes.collections)


class BarsTest(unittest.TestCase):

    def test_bars(self):
        item = items('bars: Mon 3, "Week 2" 5, blue, values, label "2023"')[0]
        self.assertEqual([(name, height) for name, _, _, height in item.bars], [("Mon", 3), ("Week 2", 5)])
        self.assertEqual((item.color, item.flags, item.labels), ("blue", {"values"}, [("2023", "")]))
        self.assertEqual(item.bars[0][1:3], (0.65, 1.35))  # around 1

    def test_two_lines_of_bars_share_each_place(self):
        first, second = items("bars: a 1, b 2\nbars: a 3, b 4")
        self.assertAlmostEqual(first.bars[0][2], second.bars[0][1])
        self.assertLess(first.bars[0][1], 1 < second.bars[0][2])

    def test_histogram(self):
        item = items("histogram: 0 to 10: 4, 10 to 30: 8, density")[0]
        self.assertEqual([bar[1:] for bar in item.bars], [(0, 10, 0.4), (10, 30, 0.4)])
        self.assertEqual(measure.bounds([item]), (0, 30, 0, 0.4))
        self.assertTrue(plot.read("histogram: 10 to 0: 4")[1])

    def test_painted(self):
        painter = painted("axes: x, y, numbers\nbars: Mon 3, Tue 5, values")
        self.assertEqual(len(painter.axes.patches), 2)
        self.assertIn("Mon", texts(painter))
        self.assertIn("5", texts(painter))                 # values: on top
        along_x = [text.get_text() for text in painter.axes.texts
                   if text.xy[1] == 0 and text.xy[0] != 0 and text.get_text()]
        self.assertEqual(along_x, ["Mon", "Tue"])          # no numbers along x: the names are there

    def test_a_bar_needs_its_height(self):
        self.assertTrue(plot.read("bars: Mon")[1])
        self.assertTrue(plot.read("bars: blue")[1])


class TreeTest(unittest.TestCase):

    SOURCE = "tree: A 0.3 (B 0.6, B' 0.4), A' 0.7 (B 1/2, B' 1/2), products"

    def test_read(self):
        item = items(self.SOURCE)[0]
        self.assertEqual([(b.name, b.chance) for b in item.tree], [("A", "0.3"), ("A'", "0.7")])
        self.assertEqual([b.name for b in item.tree[0].after], ["B", "B'"])
        self.assertEqual(item.flags, {"products"})

    def test_placed(self):
        branches = charts.placed(items(self.SOURCE)[0].tree)
        ends = [b.at for b in branches if b.last]
        self.assertEqual(ends, [(6.0, 0.0), (6.0, -1.0), (6.0, -2.0), (6.0, -3.0)])
        self.assertEqual(branches[0].start, (0.0, -1.5))   # the start: in the middle
        self.assertEqual(branches[1].start, branches[0].at)

    def test_products(self):
        self.assertEqual(charts.product(["0.3", "0.6"]), "0.18")
        self.assertEqual(charts.product(["3/8", "2/7"]), "3/28")
        self.assertEqual(charts.product(["p", "0.6"]), "p × 0.6")

    def test_painted(self):
        shown = texts(painted(self.SOURCE))
        self.assertIn("P(A ∩ B) = 0.18", shown)
        self.assertIn("P(A' ∩ B') = 7/20", shown)

    def test_bad_trees(self):
        for source in ("tree: A 0.3 (B 0.6", "tree:", "tree: A 0.3 ) B"):
            with self.subTest(source):
                self.assertTrue(plot.read(source)[1])


class CircuitTest(unittest.TestCase):

    def test_every_symbol(self):
        for kind in sorted(ON_A_WIRE):
            text = ' "G"' if kind == "meter" else ""
            with self.subTest(kind):
                painter = painted(f'wire: (0, 0) (4, 0)\n{kind}: (1, 0) (2, 0){text}, label "X"')
                self.assertIn("X", texts(painter))

    def test_the_drawing_has_room_for_them(self):
        top = measure.bounds(items("capacitor: (0, 0) (1, 0)"))[3]
        self.assertAlmostEqual(top, 0.45)

    def test_ground(self):
        self.assertEqual(len(painted("ground: (0, 0)").axes.lines), 4)

    def test_switch(self):
        open_end = painted("switch: (0, 0) (1, 0)").axes.lines[1].get_xydata()[-1]
        closed_end = painted("switch: (0, 0) (1, 0), closed").axes.lines[1].get_xydata()[-1]
        self.assertGreater(open_end[1], 0.1)
        self.assertAlmostEqual(closed_end[1], 0)


class SpaceTest(unittest.TestCase):

    def test_a_cube_has_three_hidden_edges(self):
        cube = solids.solid_of(items("cube: (0, 0, 0), side 2")[0])
        self.assertEqual(sum(not seen for _, seen in cube.lines), 3)
        self.assertEqual(len(cube.lines), 12)
        self.assertEqual(len(cube.faces), 3)                # the front, the top and the right

    def test_hidden_edges_meet_at_the_back_corner(self):
        cube = solids.solid_of(items("box: (0, 0, 0) (1, 1, 1)")[0])
        hidden = [ends for ends, seen in cube.lines if not seen]
        corner = plot.point("0, 0, 0")[0]                  # at the back (x 0), left (y 0), bottom (z 0)
        self.assertTrue(all(corner in ends for ends in hidden))

    def test_named_points_in_space(self):
        item = items("A = (0, 0, 0)\nB = (1, 2, 3)\nbox: A B")[0]
        self.assertEqual(item.space, [(0.0, 0.0, 0.0), (1.0, 2.0, 3.0)])

    def test_prism_and_pyramid(self):
        prism = solids.solid_of(items("prism: (0, 0, 0) (2, 0, 0) (0, 2, 0), height 3")[0])
        self.assertEqual(len(prism.lines), 9)
        pyramid = solids.solid_of(items("pyramid: (0, 0, 0) (2, 0, 0) (2, 2, 0) (0, 2, 0) to (1, 1, 3)")[0])
        self.assertEqual(len(pyramid.lines), 8)
        self.assertTrue(any(not seen for _, seen in pyramid.lines))

    def test_round_solids(self):
        for source in ("cone: (0, 0) radius 2, height 3", "cylinder: (0, 0) radius 1, height 2",
                       "sphere: (0, 0) radius 1", "cone: (0, 0) radius 2, height -3"):
            with self.subTest(source):
                solid = solids.solid_of(items(source)[0])
                self.assertTrue(solid.lines and solid.faces)
                if "-3" not in source:                     # the back of its round end: dashed
                    self.assertTrue(any(not seen for _, seen in solid.lines))
        tip = solids.solid_of(items("cone: (0, 0) radius 2, height 3")[0]).lines[-1][0][0]
        self.assertEqual(tip, (0, 3))

    def test_wrong(self):
        for source in ("box: (0, 0) (1, 1)", "cube: (0, 0, 0)", "prism: (0, 0, 0) (1, 0, 0) (0, 1, 0)",
                       "cone: (0, 0) radius 1", "sphere: (0, 0)", "surface: x^2"):
            with self.subTest(source):
                self.assertTrue(plot.read(source)[1])

    def test_surface_back_to_front(self):
        item = items("surface: z = x^2 + y^2 for x from -1 to 1, y from -1 to 1")[0]
        faces = solids.surface(item).faces
        self.assertEqual(len(faces), solids.MESH ** 2)
        self.assertEqual(len(painted("surface: z = x y for x from -1 to 1").axes.collections), 1)

    def test_surface_with_holes(self):
        faces = solids.surface(items("surface: z = sqrt(x) for x from -1 to 1")[0]).faces
        self.assertEqual(len(faces), solids.MESH ** 2 // 2)


class EveryKindTest(unittest.TestCase):

    NOT_DRAWN = {"legend", "panels", "panel", "place", "width", "height", "font", "align", "frame"}

    def test_every_kind_is_drawn(self):
        for kind in KINDS:
            if kind not in self.NOT_DRAWN:
                with self.subTest(kind):
                    self.assertTrue(hasattr(plot.Painter, "draw_" + kind.replace(" ", "_")))

    def test_whole_drawings(self):
        """Each, drawn as a picture and for a web page, with nothing it can't draw."""
        for source in ("tree: A 0.5 (B 0.5, C 0.5), D 0.5", "bars: a 1, b 2",
                       "axes 3d: x, y, z\nsurface: z = x y for x from -1 to 1, y from -1 to 1",
                       "cylinder: (0, 0) radius 1, height 2, fill pale blue",
                       "axes: x, y, x from -2 to 2, y from -2 to 2\nfill: y >= x^2, hatched\ncurve: x y = 1"):
            with self.subTest(source):
                drawn = plot.draw(source)
                self.assertIsNotNone(drawn)
                self.assertEqual(drawn.problems, [])
                self.assertIn("<svg", plot.svg_data(source))


class MarksTest(unittest.TestCase):

    def test_marks_stay_small_on_a_flat_graph(self):
        """A mark's size is in points: the same on a graph 50 across and 0.7 up as on any other."""
        painter = painted("axes: x, y, numbers\ncurve: y = 0.7 x / 50 for x from 0 to 50")
        marks = [line for line in painter.axes.lines if line.get_marker() in ("|", "_")]
        self.assertGreater(len(marks), 5)
        self.assertEqual({line.get_markersize() for line in marks}, {5.2})

    def test_numbers_never_cover_each_other(self):
        for width in (2.5, 4, 9):
            with self.subTest(width):
                source = f"axes: x, y, numbers 1\ncurve: y = x for x from -8 to 8\nwidth: {width}"
                painter = painted(source)
                painter.axes.figure.set_size_inches(width / 2.54, width / 2.54)
                numbers = [text for text in painter.axes.texts if text.get_text().strip("−-").isdigit()]
                painter.keep_apart(numbers)
                left = [text for text in numbers if text.axes is not None]
                boxes = [text.get_window_extent(painter.measuring()).padded(-1) for text in left]
                self.assertIn("0", [text.get_text() for text in left])
                for number, box in enumerate(boxes):
                    self.assertFalse(any(box.overlaps(other) for other in boxes[:number]))

    def test_exact_axes_stop_at_their_range(self):
        asked = "axes: x, y, x from -8 to 8, y from -4 to 9"
        self.assertEqual(painted(asked + ", exact").view, (-8, 8, -4, 9))
        self.assertGreater(painted(asked).view[1], 8.5)

    def test_frame_is_as_wide_as_asked(self):
        source = "axes: x, y\ncurve: y = x for x from 0 to 5\nwidth: 8\n"
        self.assertEqual(plot.problems(source + "frame"), [])
        plain, boxed = plot.draw(source, dpi=100), plot.draw(source + "frame", dpi=100)
        self.assertAlmostEqual(boxed.width, plain.width, delta=4)
        self.assertNotEqual(boxed.data, plain.data)


if __name__ == "__main__":
    unittest.main()
