import tempfile
import unittest
from pathlib import Path

from marklatex.markup.formulas import formula
from marklatex.markup.formulas.base import png_size
from marklatex.markup.formulas.formula import draw, ink, mathtext_latex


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


class ShortWaysTest(unittest.TestCase):
    """LaTeX that mathtext doesn't read the way LaTeX does, put the way it does."""

    def test_braces_left_out(self):
        for short, full in ((r"\frac12", r"\frac{1}{2}"), (r"\sqrt3", r"\sqrt{3}"),
                            (r"\frac ab", r"\frac{a}{b}"),
                            (r"x^\frac12", r"x^{\frac{1}{2}}"), (r"\sqrt[3]8", r"\sqrt[3]{8}"),
                            (r"\frac\pi2", r"\frac{\pi}{2}"), (r"\frac{1}{2}", r"\frac{1}{2}"),
                            (r"\frac{\sqrt3}2", r"\frac{\sqrt{3}}{2}")):
            with self.subTest(short):
                self.assertEqual(formula.with_braces(short), full)
                self.assertIsNotNone(draw(short, 15, "#000000"))

    def test_thin_spaces(self):
        self.assertEqual(formula.spaced(r"2\sin x + \cos x"), r"2\,\sin x + \cos x")
        self.assertEqual(formula.spaced(r"\int_0^1 f(x)\,dx"), r"\int_0^1 \,f(x)\,dx")
        self.assertEqual(formula.spaced(r"\int\limits_{a}^{b} x"), r"\int\limits_{a}^{b} \,x")
        self.assertEqual(formula.spaced(r"\int\ln x"), r"\int\,\ln x")

    def test_a_fraction_inside_a_fraction_is_smaller(self):
        self.assertEqual(formula.display_fractions(r"\frac{\frac{1}{2}}{3} + e^{\frac{1}{2}}"),
                         r"\dfrac{\frac{1}{2}}{3} + e^{\frac{1}{2}}")

    def test_big_brackets(self):
        self.assertEqual(formula.big_brackets(r"\Big( x \Big)"),
                         r"\left(\rlap{\phantom{\dfrac{1}{1}}} x \right)")
        self.assertEqual(formula.big_brackets(r"x \Big|_0^1"), "x |_0^1")             # no partner: as it is
        self.assertEqual(formula.big_brackets(r"\bigl[ x \bigr]"),
                         r"\left[\rlap{\phantom{\frac{1}{1}}} x \right]")
        small, big = draw(r"( x )", 20, "#000000"), draw(r"\Bigg( x \Bigg)", 20, "#000000")
        self.assertGreater(big.height, 1.5 * small.height)


class KhmerTest(unittest.TestCase):
    """Khmer words in a formula: mathtext has no Khmer letters (see khmer_ink)."""

    def test_drawn_in_their_place(self):
        alone, with_words = draw("x = 2", 20, "#000000"), draw(r"x = 2 \text{ ឬ } x = 3", 20, "#000000")
        self.assertGreater(with_words.width, 2 * alone.width)
        for latex in (r"I_{\text{ស្ត្រី}}", r"\frac{\text{ករណីស្រួល}}{\text{ករណីអាចមាន}}", r"\textbf{ដូចនេះ } x",
                      r"\begin{aligned} a &= 1 \quad \text{គេបាន} \\ b &= 2 \end{aligned}",
                      r"\arc{AB} \text{ និង } x"):
            with self.subTest(latex):
                self.assertIsNotNone(draw(latex, 15, "#000000"))

    def test_a_fraction_keeps_its_bar(self):
        # The bar under the top word is as wide as the bottom one: it must stay.
        found = ink(r"\frac{\text{ក}}{\text{ករណីអាចមាន}}", 30, 100, False)
        rows = [sum(found.mask.getpixel((x, y)) > 128 for x in range(found.mask.width))
                for y in range(found.mask.height)]
        self.assertGreater(max(rows), 0.8 * found.mask.width)

    def test_the_word_is_not_a_bar(self):
        found = ink(r"\text{ក}", 30, 100, False)                # one letter: no long line over it
        rows = [sum(found.mask.getpixel((x, y)) > 128 for x in range(found.mask.width))
                for y in range(found.mask.height)]
        self.assertLess(max(rows), 0.9 * found.mask.width)
        self.assertGreater(sum(rows), 0)


class SentenceSizeTest(unittest.TestCase):
    """In a sentence a sum is small, with its limits at the side, like LaTeX does."""

    def test_in_a_sentence(self):
        self.assertEqual(mathtext_latex(r"\sum_{k=1}^n k", display=False), "∑_{k=1}^n k")
        self.assertEqual(mathtext_latex(r"\lim_{x \to 0} f", display=False),
                         r"\operatorname{lim}_{x \to 0} f")
        self.assertEqual(mathtext_latex(r"\limsup_n a_n", display=False), r"{\mathrm{lim\,sup}}_{n}\, a_n")
        self.assertEqual(mathtext_latex(r"\max(a, b)", display=False), r"\max(a, b)")   # no limit: as it is

    def test_on_its_own_line(self):
        self.assertEqual(mathtext_latex(r"\sum_{k=1}^n k", display=True), r"\sum_{k=1}^n k")
        self.assertEqual(mathtext_latex(r"\lim_{x \to 0} f", display=True), r"\lim_{x \to 0} f")

    def test_limits_and_nolimits_choose(self):
        self.assertEqual(mathtext_latex(r"\sum\limits_{k} k", display=False), r"\sum_{k} k")
        self.assertEqual(mathtext_latex(r"\sum\nolimits_{k} k", display=True), "∑_{k} k")
        self.assertEqual(mathtext_latex(r"\displaystyle\sum_{k} k", display=False), r"\sum_{k} k")
        for latex in (r"\sum\nolimits_{k} k", r"\int_0^1 x\,dx", r"\bigcup_i A_i", r"\liminf_n a_n"):
            self.assertIsNotNone(draw(latex, 15, "#000000"), latex)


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


class ArcTest(unittest.TestCase):
    """\\arc{AB}: an arc as wide as AB, which mathtext doesn't have."""

    def top_row(self, latex: str) -> list[int]:
        """The columns with ink in the formula's top row."""
        found = ink(latex, 30, 100, False)
        top = next(y for y in range(found.mask.height)
                   if any(found.mask.getpixel((x, y)) > 128 for x in range(found.mask.width)))
        return [x for x in range(found.mask.width) if found.mask.getpixel((x, top)) > 128]

    def test_the_ways_to_write_it(self):
        for latex in (r"\arc{AB}", r"\overset{\frown}{AB}", r"\overarc{AB}", r"\wideparen{AB}"):
            with self.subTest(latex):
                self.assertEqual(formula.with_arcs(latex, wide=True),
                                 "AB".join(formula.stack_mark("over", 2)))
        self.assertEqual(formula.with_arcs(r"\arc{A_{1}B} + 1", wide=False), r"\overset{\frown}{A_{1}B} + 1")

    def test_an_arc_is_round_on_top(self):
        bar, arc = self.top_row(r"\overline{ABC}"), self.top_row(r"\arc{ABC}")
        self.assertGreater(len(arc), 0)
        self.assertLess(len(arc), len(bar) / 2)              # only its middle is at the top
        self.assertGreater(len(bar), 40)

    def test_a_vector_arrow_is_one_line_close_over_its_letters(self):
        self.assertEqual(formula.with_arcs(r"\overrightarrow{AB}", wide=True),
                         "AB".join(formula.stack_mark("over", 3)))
        found = ink(r"\overrightarrow{AB}", 30, 100, False)
        width = found.mask.width
        long_rows = [y for y in range(found.mask.height)
                     if sum(found.mask.getpixel((x, y)) > 128 for x in range(width)) > 0.7 * width]
        self.assertTrue(long_rows)
        self.assertLessEqual(long_rows[-1] - long_rows[0], 3)        # one line (the bars are rubbed out)
        self.assertGreater(long_rows[0], 0.3 * found.mask.height)     # down by the letters, not high above

    def test_drawn_the_small_way_if_matplotlib_changes(self):
        saved = formula.arc_ink
        formula.arc_ink = lambda latex, prop, dpi: None
        try:
            ink.cache_clear()
            self.assertIsNotNone(ink(r"\arc{AB}", 15, 72, False))
        finally:
            formula.arc_ink = saved
            ink.cache_clear()


if __name__ == "__main__":
    unittest.main()


class WordsInFormulasTest(unittest.TestCase):
    """\\text{...}: mathtext writes what is in it as it is, so LaTeX in it, and the letters
    the formula fonts hold wrongly, are taken out first."""

    def test_a_degree_sign_in_words_stays_one(self):
        self.assertEqual(mathtext_latex(r"25\,\text{°C}", False), r"25\,{\degree }\text{C}")
        self.assertEqual(mathtext_latex(r"\text{at 20 °C}", False), r"\text{at 20 }{\degree }\text{C}")
        self.assertEqual(mathtext_latex(r"90^\circ + 45°", False), r"90\degree  + 45\degree")

    def test_bold_italic_and_maths_in_words(self):
        for latex, written in ((r"\text{the \textbf{bold} word}", r"\text{the }\mathbf{bold}\text{ word}"),
                               (r"\text{an \emph{odd} one}", r"\text{an }\mathit{odd}\text{ one}"),
                               (r"\text{if $x > 0$, 50\% off}", r"\text{if }{x > 0}\text{, 50% off}")):
            self.assertEqual(mathtext_latex(latex, False), written)
        for latex in (r"\text{if $x > 0$}", r"\text{\{a\}~b}", r"\text{ចម្ងាយ ៥ °C}", r"\mbox{a \textit{b}}"):
            self.assertIsNotNone(draw(latex, 15, "#000000"), latex)

    def test_letters_the_fonts_hold_wrongly(self):
        for letter, latex in (("±", r"\pm"), ("µ", r"\mu"), ("x²", "x^{2}"), ("§", r"\S"),
                              ("½", r"{}^{1}\!/{}_{2}")):
            with self.subTest(letter=letter):
                self.assertEqual(draw(letter, 15, "#000000").png, draw(latex, 15, "#000000").png)
        for code in range(0xA0, 0xC5):                   # every one draws, in maths and in words
            if code > 0xA0:                              # (a space alone draws nothing)
                self.assertIsNotNone(draw(chr(code), 15, "#000000"), hex(code))
            self.assertIsNotNone(draw(r"\text{a " + chr(code) + " b}", 15, "#000000"), hex(code))

    def test_other_names_for_brackets_grow_too(self):
        for name, plain in ((r"\lbrace", r"\{"), (r"\lvert", "|"), (r"\lVert", r"\Vert")):
            right = name.replace(r"\l", r"\r", 1)
            plain_right = {r"\{": r"\}"}.get(plain, plain)
            with self.subTest(name=name):
                named = draw(rf"\left{name} \frac{{a}}{{b}} \right{right}", 15, "#000000")
                self.assertEqual(named.png, draw(rf"\left{plain} \frac{{a}}{{b}} \right{plain_right}", 15,
                                                 "#000000").png)

    def test_the_latex_file_keeps_a_degree_sign_in_words(self):
        from marklatex.exporters.latex_exporter import maths
        self.assertEqual(maths(r"25\,\text{°C} + 45°"), r"25\,\text{°C} + 45^{\circ}")
        self.assertEqual(maths(r"\text{at \textbf{20 °C}}"), r"\text{at \textbf{20 °C}}")


class MoreCommandsTest(unittest.TestCase):
    """LaTeX that mathtext doesn't have, which the app draws: braces, \\cancel, \\stackrel ..."""

    def test_they_all_draw(self):
        for latex in (r"\overbrace{a+b}^{n}", r"\underbrace{a+b}_{n}", r"\cancel{x}", r"\bcancel{x}",
                      r"\stackrel{?}{=}", r"\smash{x}", r"\hphantom{x} y", r"y\vphantom{\frac12}",
                      r"\sideset{}{'}\sum_{n=1}^{N} a_n", r"\overbrace{1+\cdots+1}^{n\ \text{times}}"):
            for display in (True, False):
                with self.subTest(latex, display=display):
                    self.assertIsNotNone(draw(latex, 14, "#000000", dpi=100, display=display))

    def test_marks_step_in_width(self):
        """Each bar of a stack is STEP wider than the one under it, and \\cancel's bar
        under is CANCEL wider: so no fraction's line is ever taken for one."""
        self.assertEqual(formula.stack_mark("over", 2), (r"\overline{\overline{", r"}\hspace{0.0211}}"))
        self.assertIn(r"\hspace{0.0252}", mathtext_latex(r"\cancel{x}", True))
        self.assertNotIn(r"\overline{", mathtext_latex(r"\cancel{x}", True, wide_arcs=False))

    def test_a_brace_is_drawn_where_its_bars_were(self):
        found = ink(r"\overbrace{abc}^{n}", 30, 100, True)
        plain = ink(r"\overline{abc}", 30, 100, True)
        assert found is not None and plain is not None
        self.assertGreater(found.mask.height, plain.mask.height)       # room for the brace and n

    def test_an_arc_in_a_fraction_keeps_the_fraction_line(self):
        """The fraction's line is as wide as the arc's bars, and as near: it stays a line."""
        import numpy
        found = ink(r"\frac{\overset{\frown}{AB}}{\overset{\frown}{AB}}", 30, 100, True)
        assert found is not None
        pixels = numpy.asarray(found.mask)
        long_rows = [y for y in range(pixels.shape[0]) if (pixels[y] > 200).sum() > pixels.shape[1] * 0.8]
        self.assertTrue(long_rows)                                         # the fraction's line

    def test_sideset(self):
        from marklatex.markup.formulas.base import sidesets
        self.assertEqual(sidesets(r"\sideset{}{'}\sum_{n=1}^{N} a_n"), r"\sum_{n=1}^{N}{}^{\prime } a_n")
        self.assertEqual(sidesets(r"\sideset{_a^b}{_c^d}\prod x"), r"{}_a^b\prod{}_c^d x")
