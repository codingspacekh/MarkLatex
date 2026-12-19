import io
import unittest

from PIL import Image

from markdown_notes.markup.formula import draw
from markdown_notes.markup.formula_grid import column_align, grid_parts, split_cells, split_top


class CuttingTest(unittest.TestCase):

    def test_text_and_grids(self):
        self.assertEqual(split_top(r"A = \begin{pmatrix} 1 \end{pmatrix} + B"),
                         [("text", "A = "), ("grid", r"\begin{pmatrix} 1 \end{pmatrix}"), ("text", " + B")])

    def test_a_grid_inside_a_grid_stays_inside(self):
        grid = r"\begin{pmatrix} \begin{vmatrix} a \end{vmatrix} \end{pmatrix}"
        self.assertEqual(split_top(grid), [("grid", grid)])

    def test_a_grid_never_closed(self):
        self.assertEqual(split_top(r"\begin{pmatrix} 1"), [])

    def test_rows_and_cells(self):
        self.assertEqual(split_cells(r" 1 & 2 \\ 3 & 4 "), [["1", "2"], ["3", "4"]])

    def test_a_backslash_pair_after_the_last_row(self):
        self.assertEqual(split_cells(r"a \\ b \\"), [["a"], ["b"]])

    def test_extra_space_after_a_row_is_ignored(self):
        self.assertEqual(split_cells(r"a \\[4pt] b"), [["a"], ["b"]])

    def test_no_cutting_inside_braces_or_an_inner_grid(self):
        self.assertEqual(split_cells(r"\frac{a}{b} & \begin{matrix} c & d \end{matrix}"),
                         [[r"\frac{a}{b}", r"\begin{matrix} c & d \end{matrix}"]])

    def test_array_columns(self):
        self.assertEqual(grid_parts(r"\begin{array}{r|l} a & b \end{array}"), ("array", "rl", " a & b "))
        self.assertIsNone(grid_parts(r"\begin{tabular}{c} a \end{tabular}"))      # not a formula

    def test_how_columns_line_up(self):
        self.assertEqual(column_align("aligned", "", 4), ["r", "l", "r", "l"])   # x &= 1: on the =
        self.assertEqual(column_align("cases", "", 2), ["l", "l"])
        self.assertEqual(column_align("pmatrix", "", 2), ["c", "c"])
        self.assertEqual(column_align("array", "rc", 3), ["r", "c", "c"])


class DrawingTest(unittest.TestCase):

    def test_every_kind_is_drawn(self):
        for kind in ("matrix", "pmatrix", "bmatrix", "Bmatrix", "vmatrix", "Vmatrix", "cases", "aligned"):
            with self.subTest(kind):
                self.assertIsNotNone(draw(rf"\begin{{{kind}}} a & b \\ c & d \end{{{kind}}}", 15, "#000000"))
        self.assertIsNotNone(draw(r"\begin{array}{rl} a & b \end{array}", 15, "#000000"))

    def test_rows_make_it_taller(self):
        one = draw(r"\begin{pmatrix} 1 \end{pmatrix}", 15, "#000000")
        three = draw(r"\begin{pmatrix} 1 \\ 2 \\ 3 \end{pmatrix}", 15, "#000000")
        self.assertGreater(three.height, 2.5 * one.height)

    def test_its_middle_is_on_the_line_of_a_fraction_bar(self):
        drawn = draw(r"\begin{pmatrix} 1 \\ 2 \\ 3 \end{pmatrix}", 20, "#000000")
        above = drawn.height - drawn.depth
        self.assertAlmostEqual(above - drawn.depth, 2 * 0.25 * 20, delta=2)   # 0.25 em above the middle

    def test_with_text_around_it_and_a_space_between(self):
        self.assertIsNotNone(draw(r"\det A = \begin{vmatrix} a & b \\ c & d \end{vmatrix} = ad - bc",
                                  15, "#000000"))
        self.assertIsNotNone(draw(r"\begin{matrix} a \end{matrix} \quad \begin{matrix} b \end{matrix}",
                                  15, "#000000"))

    def test_in_the_colour_asked_for(self):
        drawn = draw(r"\begin{bmatrix} 1 \end{bmatrix}", 30, "#ff0000")
        image = Image.open(io.BytesIO(drawn.png)).convert("RGBA")
        pixels = zip(*(channel.tobytes() for channel in image.split()), strict=True)   # (r, g, b, a)
        inked = [pixel for pixel in pixels if pixel[3] == 255]
        self.assertTrue(inked)
        self.assertTrue(all(pixel[:3] == (255, 0, 0) for pixel in inked))

    def test_what_cannot_be_drawn(self):
        self.assertIsNone(draw(r"\begin{pmatrix} 1", 15, "#000000"))                 # never closed
        self.assertIsNone(draw(r"\begin{tabular}{c} 1 \end{tabular}", 15, "#000000"))  # unknown
        self.assertIsNone(draw(r"\begin{pmatrix} \frac{1}{ \end{pmatrix}", 15, "#000000"))


if __name__ == "__main__":
    unittest.main()
