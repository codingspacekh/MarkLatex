import tempfile
import unittest
from pathlib import Path

from markdown_notes.markup import formula
from markdown_notes.markup.formula import draw, ink, mathtext_latex, png_size


class FormulaTest(unittest.TestCase):

    def test_a_formula_becomes_a_picture(self):
        drawn = draw("x_i^2", 15, "#000000")
        self.assertEqual(drawn.png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(png_size(drawn.png), (drawn.width, drawn.height))
        self.assertGreater(drawn.depth, 0)                     # the i hangs below the line

    def test_sharper_is_bigger(self):
        small, sharp = draw("x^2", 12, "#000000", dpi=72), draw("x^2", 12, "#000000", dpi=288)
        self.assertAlmostEqual(sharp.width / small.width, 4, delta=0.5)

    def test_latex_mathtext_does_not_know(self):
        self.assertEqual(mathtext_latex(r"a \le b \ge c", display=False), r"a \leq b \geq c")
        self.assertIsNotNone(draw(r"a \le b", 15, "#000000"))
        self.assertIsNone(draw(r"\begin{tabular}{c} a \end{tabular}", 15, "#000000"))
        self.assertIsNone(draw(r"\frac{a}{", 15, "#000000"))   # broken LaTeX
        self.assertIsNone(draw("   ", 15, "#000000"))

    def test_mod_binomials_and_big_brackets(self):
        self.assertEqual(mathtext_latex(r"a \equiv b \pmod{p}", display=False),
                         r"a \equiv b \ \ \ \ (\mathrm{mod}\ p)")
        for latex in (r"x \bmod k", r"\dbinom{n}{k}", r"\tbinom{n}{k}", r"\Big( x \Big)",
                      r"a \equiv b \pmod{p}"):
            self.assertIsNotNone(draw(latex, 15, "#000000"), latex)

    def test_a_formula_over_lines(self):
        self.assertEqual(mathtext_latex("a\n  + b", display=False), "a + b")
        self.assertIsNotNone(draw("a\n+ b", 15, "#000000"))

    def test_words_in_a_formula(self):                    # mathtext only knows the \math... kind
        self.assertEqual(mathtext_latex(r"\textbf{To boldly go}", display=False), r"\mathbf{To\ boldly\ go}")
        self.assertEqual(mathtext_latex(r"\textit{a b}", display=False), r"\mathit{a\ b}")
        self.assertEqual(mathtext_latex(r"C\textsc{anidae}", display=False), r"C\mathrm{anidae}")
        self.assertIsNotNone(draw(r"\textbf{To boldly go}", 15, "#000000"))

    def test_display_formulas_get_full_size_fractions(self):
        self.assertEqual(mathtext_latex(r"\displaystyle \frac{a}{b}", display=True), r"\dfrac{a}{b}")
        self.assertEqual(mathtext_latex(r"\frac{a}{b}", display=False), r"\frac{a}{b}")


class InkTest(unittest.TestCase):
    """A formula is read once, as grey ink; draw() only paints it."""

    def setUp(self):
        if draw("x", 15, "#000000") is None:
            self.skipTest("matplotlib isn't installed")

    def test_one_ink_many_colours(self):
        red, blue = draw(r"\sqrt{2}", 15, "#ff0000"), draw(r"\sqrt{2}", 15, "#0000ff")
        self.assertEqual((red.width, red.height, red.depth), (blue.width, blue.height, blue.depth))
        self.assertNotEqual(red.png, blue.png)

    def test_the_cache_folder_keeps_the_ink(self):
        with tempfile.TemporaryDirectory() as folder:
            formula.use_cache_folder(Path(folder))
            try:
                ink.cache_clear()
                first = ink(r"\frac{a}{b}", 15, 72, False)
                self.assertEqual(len(list(Path(folder).glob("*.png"))), 1)
                ink.cache_clear()                            # forget it: it must come from the file
                again = ink(r"\frac{a}{b}", 15, 72, False)
                self.assertEqual((again.depth, again.mask.tobytes()), (first.depth, first.mask.tobytes()))
                (next(Path(folder).glob("*.png"))).write_bytes(b"broken")
                ink.cache_clear()
                self.assertEqual(ink(r"\frac{a}{b}", 15, 72, False).depth, first.depth)   # drawn again
            finally:
                formula.use_cache_folder(None)
                ink.cache_clear()

    def test_the_cache_folder_does_not_grow_for_ever(self):
        with tempfile.TemporaryDirectory() as folder:
            for number in range(11):
                (Path(folder) / f"{number}.png").write_bytes(b"x")
            limit, formula.CACHE_LIMIT = formula.CACHE_LIMIT, 10
            try:
                formula.use_cache_folder(Path(folder))
                self.assertEqual(len(list(Path(folder).glob("*.png"))), 6)      # the older half went
            finally:
                formula.CACHE_LIMIT = limit
                formula.use_cache_folder(None)


if __name__ == "__main__":
    unittest.main()
