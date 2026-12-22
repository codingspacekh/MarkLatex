import io
import unittest

from PIL import Image

from marklatex.markup.formulas.formula import draw
from marklatex.markup.formulas.grid import (
    column_align,
    column_rules,
    grid_parts,
    row_rules,
    split_cells,
    split_top,
    trimmed,
)


class CuttingTest(unittest.TestCase):

    def test_text_and_grids(self):
        self.assertEqual(split_top(r"A = \begin{pmatrix} 1 \end{pmatrix} + B"),
                         [("text", "A = ", None), ("grid", r"\begin{pmatrix} 1 \end{pmatrix}", None),
                          ("text", " + B", None)])

    def test_a_grid_inside_a_grid_stays_inside(self):
        grid = r"\begin{pmatrix} \begin{vmatrix} a \end{vmatrix} \end{pmatrix}"
        self.assertEqual(split_top(grid), [("grid", grid, None)])

    def test_brackets_chosen_with_left_and_right(self):
        grid = r"\begin{array}{l} a \\ b \end{array}"
        self.assertEqual(split_top(r"x \left[ " + grid + r" \right."),
                         [("text", "x ", None), ("grid", grid, ("[", ""))])
        self.assertEqual(split_top(r"\left\{ " + grid + r" \right\}")[0][2], ("{", "}"))

    def test_boxes(self):
        self.assertEqual(split_top(r"y = \boxed{x + 1}"), [("text", "y = ", None), ("box", "x + 1", None)])
        self.assertEqual(split_top(r"\fbox{So $x = 2$}"), [("box", r"\text{So } x = 2", None)])

    def test_a_grid_never_closed(self):
        self.assertEqual(split_top(r"\begin{pmatrix} 1"), [])

    def test_a_space_before_a_grid_stays(self):
        self.assertEqual(trimmed("x\\ "), "x\\ ")                   # x\ : x and a space
        self.assertEqual(trimmed(" x\\\\ "), "x\\\\")                # x\\ : the end of a row
        self.assertIsNotNone(draw(r"x\ \begin{cases} 1 \\ 2 \end{cases}", 15, "#000000"))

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
        self.assertEqual(grid_parts(r"\begin{array}{r|l} a & b \end{array}"), ("array", "r|l", " a & b "))
        self.assertEqual(column_align("array", "r|l", 2), ["r", "l"])
        self.assertEqual(column_rules("|c|cc|"), {0, 1, 3})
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

    def test_a_box_round_an_answer(self):
        drawn = draw(r"y = \boxed{x + 1}", 30, "#000000")
        image = Image.open(io.BytesIO(drawn.png)).getchannel("A")
        right = max(x for x in range(image.width) if any(image.getpixel((x, y)) for y in range(image.height)))
        column = [image.getpixel((right, y)) > 128 for y in range(image.height)]
        self.assertGreater(sum(column), 0.8 * image.height)           # its right side: one tall line
        self.assertIsNotNone(draw(r"\fbox{So $x = 2$}", 15, "#000000"))
        self.assertIsNotNone(draw(r"\boxed{\begin{cases} a \\ b \end{cases}}", 15, "#000000"))

    def test_brackets_chosen_by_hand(self):
        rows = r"\begin{array}{l} z = 1 \\ z = 2 \end{array}"
        square, plain = draw(r"\left[" + rows + r"\right.", 20, "#000000"), draw(rows, 20, "#000000")
        self.assertGreater(square.width, plain.width)                 # a [ in front
        aligned = r"\begin{aligned} a &= 1 \\ b &= 2 \end{aligned}"
        self.assertIsNotNone(draw(r"\left\{" + aligned + r"\right.", 15, "#000000"))

    def test_lines_across_a_table(self):
        rows, lines = row_rules(split_cells(r"\hline x & 1 \\ \hline f & + \\ \hline"))
        self.assertEqual(rows, [["x", "1"], ["f", "+"]])
        self.assertEqual(lines, {0, 1, 2})

    def test_a_variation_table(self):
        table = (r"\begin{array}{c|ccc} x & -\infty & 1 & +\infty \\ \hline "
                 r"f(x) & \nearrow & 2 & \searrow \end{array}")
        drawn = draw(table, 30, "#000000")
        image = Image.open(io.BytesIO(drawn.png)).getchannel("A")
        wide, tall = image.width, image.height
        inked = [[image.getpixel((x, y)) > 128 for x in range(wide)] for y in range(tall)]
        full_rows = [y for y in range(tall) if sum(inked[y]) > 0.8 * wide]
        full_columns = [x for x in range(wide) if sum(inked[y][x] for y in range(tall)) > 0.8 * tall]
        self.assertTrue(full_rows)                                     # the \hline
        self.assertTrue(full_columns)                                  # the |

    def test_what_cannot_be_drawn(self):
        self.assertIsNone(draw(r"\begin{pmatrix} 1", 15, "#000000"))                 # never closed
        self.assertIsNone(draw(r"\begin{tabular}{c} 1 \end{tabular}", 15, "#000000"))  # unknown
        self.assertIsNone(draw(r"\begin{pmatrix} \frac{1}{ \end{pmatrix}", 15, "#000000"))


if __name__ == "__main__":
    unittest.main()
