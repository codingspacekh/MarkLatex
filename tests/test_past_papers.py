"""What writing a whole book of past exam papers found: words that vanished, spaces and
signs, lists that start with a formula, the contents page, and drawings' sizes."""
import io
import re
import tempfile
import unittest
from pathlib import Path

import pymupdf
from PIL import Image

from marklatex.exporters import EXPORTERS
from marklatex.exporters.html_renderer import to_html
from marklatex.markup import plot, variation
from marklatex.markup.formulas import formula
from marklatex.markup.parser import Span, as_written, parse, parse_inline
from marklatex.markup.rich_text import COLOR, inline_runs


def ink(latex: str, display: bool = True) -> formula.Formula:
    drawn = formula.draw(latex, 12, "#000000", dpi=100, display=display)
    assert drawn is not None, latex
    return drawn


def pixels(latex: str) -> int:
    """How much ink a formula has."""
    with Image.open(io.BytesIO(ink(latex).png)) as image:
        return sum(image.getchannel("A").histogram()[128:])


def pdf(note: str) -> pymupdf.Document:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "note.pdf"
        EXPORTERS["pdf"].export("note", note, Path(folder), path)
        return pymupdf.open(stream=path.read_bytes(), filetype="pdf")


def places(page: pymupdf.Page) -> dict[str, tuple[float, float]]:
    """Each word on the page, and where it starts (points)."""
    return {word[4]: (word[0], word[1]) for word in page.get_text("words")}


def image_widths(document: pymupdf.Document) -> list[float]:
    """The pictures' widths (cm)."""
    return [(info["bbox"][2] - info["bbox"][0]) / 72 * 2.54 for page in document
            for info in page.get_image_info()]


class LostWordsTest(unittest.TestCase):
    def test_a_space_at_a_cells_end(self):
        without = pixels(r"\begin{aligned} m &= 1 \\ n &= 2 \end{aligned}")
        for space in (r"\quad", r"\qquad", r"\ ", r"\quad ", r"\;"):
            with self.subTest(space=space):
                drawn = pixels(r"\begin{aligned} m" + space + r"&= 1 \\ n &= 2 \end{aligned}")
                self.assertAlmostEqual(drawn, without, delta=without * 0.1)

    def test_a_space_at_the_end(self):
        for latex in (r"x\quad", r"x\ ", r"\begin{cases} a \\ b \end{cases} x\quad"):
            with self.subTest(latex=latex):
                self.assertGreater(pixels(latex), pixels(latex.replace("x", "")) if "a" in latex else 0)

    def test_what_cannot_be_drawn_is_not_left_out(self):
        self.assertIsNone(formula.draw(r"\begin{aligned} \nosuchthing &= 1 \end{aligned}", 12, "#000000"))


class SpacingTest(unittest.TestCase):
    def test_a_space_before_a_brace(self):
        cases = r"\begin{cases} x \\ y \end{cases}"
        self.assertGreater(ink(r"a\qquad" + cases).width, ink("a" + cases).width + 20)
        self.assertGreater(ink(r"\begin{aligned} \hspace{2cm} &= 1 \\ x &= 2 \end{aligned}").width,
                           ink(r"\begin{aligned} x &= 1 \\ x &= 2 \end{aligned}").width + 20)

    def test_signs(self):
        for latex, drawn in ((r"(1,-2)", r"(1,{-}2)"), (r"x\to -1", r"x\to {-}1"), ("a-b", "a-b"),
                             (r"a\,-b", r"a\,-b"), (r"\text{(-1)}", r"\text{(-1)}"), ("3)-2", "3)-2"),
                             (r"\ln|-1-1|", r"\ln|{-}1-1|"), ("|x|-1", "|x|-1")):
            self.assertEqual(formula.mathtext_latex(latex, False), drawn)
        self.assertIn("{-}", formula.mathtext_latex(r"\left(-3\right)", False))

    def test_fractions_in_a_fraction_are_one_size(self):
        self.assertEqual(formula.display_fractions(r"\frac{1+\frac{1}{x}}{1-\frac{1}{x}}"),
                         r"\dfrac{1+\frac{1}{x}}{1-\frac{1}{x}}")
        self.assertEqual(formula.display_fractions(r"\frac{x^2}{\frac{1}{y}}+\frac{1}{2}"),
                         r"\dfrac{x^2}{\frac{1}{y}}+\dfrac{1}{2}")

    def test_operators(self):
        self.assertEqual(formula.spaced(r"\frac{1}{2}\lim x"), r"\frac{1}{2}\,\lim x")
        self.assertEqual(formula.spaced(r"2\sum k \cdot\lim x"), r"2\,\sum k \cdot\lim x")
        self.assertIn(formula.INTEGRAL_LEAN, formula.spaced(r"\int f", display=True))
        self.assertNotIn(formula.INTEGRAL_LEAN, formula.spaced(r"\int_0^1 f", display=True))

    def test_aligned_at_its_top(self):
        rows = r" a &= 1 \\ b &= 2 \end{aligned}"
        middle, top = ink(r"\begin{aligned}" + rows), ink(r"\begin{aligned}[t]" + rows)
        self.assertEqual(top.width, middle.width)                       # (no [t] printed)
        self.assertGreater(top.depth, middle.depth)


class ListTest(unittest.TestCase):
    def test_an_item_that_starts_with_a_formula(self):
        for note in ("3. $$x = 1$$\n4. next", "3. $$\n   x = 1\n   $$\n4. next",
                     "3.  \n   $$x = 1$$\n4. next"):
            with self.subTest(note=note):
                block, = parse(note)
                self.assertEqual((block.items, block.start), (["", "next"], 3))
                self.assertEqual([(inner.kind, inner.text) for inner in block.nested[0]], [("math", "x = 1")])
        self.assertEqual(parse("- $$ is money")[0].items, ["$$ is money"])

    def test_its_number_is_printed_level_with_it(self):
        page = pdf("ab\n\n3. $$\\frac{1}{2}$$\n4. next\n\n- $$y$$")[0]
        words = places(page)
        self.assertIn("3.", words)
        formula_box = page.get_image_info()[0]["bbox"]
        self.assertTrue(formula_box[1] < words["3."][1] < formula_box[3])
        self.assertIn("•", page.get_text())

    def test_grid_keeps_numbers(self):
        grid, = parse("::: grid 2\n1. one\n2. $$\\frac12$$\n:::")
        self.assertEqual(grid.rows, [["1. one", r"2. $\displaystyle \frac12$"]])
        self.assertEqual(parse("::: grid 2\n- **A.** x\n- y\n:::")[0].rows, [["**A.** x", "y"]])
        self.assertEqual(parse("::: grid\n- a\n  - b\n:::")[0].kind, "list")       # (b was lost)

    def test_nested_lists_go_beside_a_drawing(self):
        page = pdf("```plot\nplace: right\naxes: x \"x\", y \"y\"\ncurve: y = x for x from 0 to 2\n```\n\n"
                   "1. first\n   - inner\n\n     $$x$$\n2. second")[0]
        self.assertLess(places(page)["second"][1], page.get_image_info()[0]["bbox"][3])


class WordsTest(unittest.TestCase):
    def test_escapes(self):
        for written, shown in ((r"1\. a\*b\* \_c\_ \# (d\)", "1. a*b* _c_ # (d)"), (r"\*a\*", "*a*"),
                               ("a&nbsp;b &amp; c &nosuch;", "a\xa0b & c &nosuch;"),
                               (r"a\\b \, c", r"a\\b \, c")):
            self.assertEqual(parse_inline(written), [Span("text", shown)])
        self.assertEqual(parse_inline(r"\#tag"), [Span("text", "#tag")])
        self.assertEqual(parse_inline(r"`\*` $\{a\}$")[0], Span("code", r"\*"))
        self.assertEqual(parse_inline(r"`\*` $\{a\}$")[2], Span("math", r"\{a\}"))

    def test_as_written(self):
        for words in ("a * b * c", "x_1 [y](z) `c` $d$ <kbd>e</kbd> #f", "~~g~~ ==h== &amp;"):
            self.assertEqual(parse_inline(as_written(words)), [Span("text", words)])

    def test_colour(self):
        spans = parse_inline(r"[a **b** $x \in [0, 1]$]{color=red} c")
        self.assertEqual([(span.kind, span.text, span.color) for span in spans],
                         [("color", "a ", ""), ("bold", "b", "red"), ("color", " ", ""),
                          ("math", r"x \in [0, 1]", "red"), ("text", " c", "")])
        self.assertEqual(parse_inline("[it costs $5]{color=red} and $6")[0],
                         Span("color", "it costs $5", "red"))
        self.assertRegex(to_html("[**b** $x$]{color=red}"),
                         r'<span style="color: #\w+"><strong>b</strong></span>.*<span class="math">')
        runs = inline_runs("[**b** $x$]{color=red}, c", "p")
        self.assertTrue(all(COLOR + "red" in run.tags for run in runs if run.text in ("b", "x")))

    def test_a_coloured_formula_in_the_pdf(self):
        pixmap = pdf("[$x^2$]{color=red}")[0].get_pixmap()
        colours = zip(*(pixmap.samples[part::3] for part in range(3)), strict=True)
        self.assertTrue(any(red > 150 and green < 110 and blue < 110 for red, green, blue in colours))


class PageTest(unittest.TestCase):
    def test_contents_on_a_small_page(self):
        note = "# Book\n\n[TOC]\n\n\\newpage\n\n## Alpha\n\nwords"
        plain, small = pdf(note)[0], pdf("---\nfont-size: 8\n---\n" + note)[0]
        self.assertEqual(plain.rect, small.rect)
        book, alpha = places(small)["Book"], places(small)["Alpha"]
        self.assertAlmostEqual(alpha[0], book[0], delta=4)
        self.assertLess(alpha[1], places(plain)["Alpha"][1])
        link = small.get_links()[0]["from"]
        self.assertTrue(link.contains(pymupdf.Point(alpha[0] + 2, alpha[1] + 4)))
        self.assertGreater(places(small)["2"][0], small.rect.width * 0.8)


class DrawingTest(unittest.TestCase):
    GRAPH = 'axes: x "x", y "y"\ncurve: y = x^2 for x from -2 to 2\n'

    def test_problems_are_named(self):
        note = f"```plot\n{self.GRAPH}curv: x_1^2\n```"
        self.assertIn("plot: line 3: don't know how to draw 'curv'", pdf(note)[0].get_text())
        self.assertIn('class="plot-problem"', to_html(note))
        self.assertNotIn("plot-problem", to_html(f"```plot\n{self.GRAPH}```"))
        nothing = pdf("```plot\nnosuch: thing\n```")[0].get_text()
        self.assertIn("nosuch: thing", nothing)
        self.assertIn("plot: line 1", nothing)
        with tempfile.TemporaryDirectory() as folder:
            EXPORTERS["tex"].export("note", note, Path(folder), Path(folder) / "note.tex")
            self.assertIn("plot: line 3", (Path(folder) / "note.tex").read_text(encoding="utf-8"))

    def test_as_wide_as_it_says(self):
        for width in (5, 10):
            printed = image_widths(pdf(f"```plot\n{self.GRAPH}width: {width}\n```"))[0]
            self.assertAlmostEqual(printed, width, delta=0.1)
        drawn = plot.draw(f"{self.GRAPH}width: 9\nheight: 6", dpi=100)
        assert drawn is not None
        self.assertAlmostEqual(drawn.width / 100 * 2.54, 9, delta=0.1)
        self.assertAlmostEqual(drawn.height / 100 * 2.54, 6, delta=0.1)

    def test_variation_tables_are_the_same_width(self):
        table = "```variation\nx: 0, 1, 2\nf'(x): +, 0, -\n%sf(x): 0, 1, 0\nwidth: 12\n```\n\n"
        widths = image_widths(pdf(table % "" + table % "g(x): +, 0, -\nh(x): 1, 2, 1\n"))
        self.assertEqual([round(width, 1) for width in widths], [12, 12])

    def test_a_tall_name_has_a_tall_row(self):
        def row(name: str) -> float:
            lines = variation.to_plot(f"x: 0, 1, 2\n{name}: +, 0, -\nf(x): 0, 1, 0")
            rules = [float(found) for found in re.findall(r"line: \(0, (-?[\d.]+)\)", lines)]
            return rules[0] - rules[1]
        self.assertGreater(row(r"\dfrac{x+1}{x-1}"), row(r"\frac{x}{2}"))
        self.assertGreater(row(r"\frac{x}{2}"), row("f'(x)"))


if __name__ == "__main__":
    unittest.main()
