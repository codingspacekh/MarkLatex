"""Lines of equations written as in LaTeX (equations.py), units (units.py), and the
everyday LaTeX the formula pictures used to get wrong (formula.py)."""
import io
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from marklatex.exporters import EXPORTERS
from marklatex.exporters.html_renderer import to_html
from marklatex.markup.formulas import formula
from marklatex.markup.formulas.units import with_units
from marklatex.markup.parser import parse
from marklatex.markup.rich_text import block_runs

ALIGN = r"""\begin{align}
f(x) &= (x+1)^2 \nonumber \\
     &= x^2 + 2x + 1 \label{square} \\
g(x) &= 3 \tag{G}
\end{align}"""


def formulas(note: str) -> list:
    return [block for block in parse(note) if block.kind == "math"]


class LinesTest(unittest.TestCase):

    def test_align_numbers_each_row(self):
        block, = formulas(ALIGN)
        self.assertEqual(block.environment, "align")
        self.assertEqual(block.row_numbers, ["", "1", "G"])
        self.assertTrue(block.text.startswith(r"\begin{aligned}"))

    def test_counting_goes_on_after_it(self):
        blocks = formulas(ALIGN + "\n\n\\begin{equation}\nE = mc^2\n\\end{equation}")
        self.assertEqual(blocks[1].number, "2")

    def test_a_reference_to_a_row(self):
        words = [b.text for b in parse(ALIGN + "\n\nBy \\eqref{square}.") if b.kind == "paragraph"]
        self.assertEqual(words, ["By (1)."])

    def test_starred_and_gather(self):
        block, = formulas("\\begin{align*}\na &= b \\\\\nc &= d\n\\end{align*}")
        self.assertEqual(block.row_numbers, ["", ""])
        block, = formulas("\\begin{gather}\na = b \\\\\nc = d\n\\end{gather}")
        self.assertEqual((block.environment, block.row_numbers), ("gather", ["1", "2"]))
        self.assertIn(r"\begin{gathered}", block.text)

    def test_multline_has_one_number(self):
        block, = formulas("\\begin{multline}\na + b \\\\\n+ c\n\\end{multline}")
        self.assertEqual((block.environment, block.number, block.row_numbers), ("multline", "1", []))

    def test_intertext_puts_words_between_rows(self):
        blocks = parse("\\begin{align}\na &= b \\\\\n\\intertext{so}\nc &= d\n\\end{align}")
        self.assertEqual([(b.kind, b.row_numbers or b.text) for b in blocks],
                         [("math", ["1"]), ("paragraph", "so"), ("math", ["2"])])

    def test_eqnarray_and_alignat(self):
        block, = formulas("\\begin{eqnarray}\nx &=& 1\n\\end{eqnarray}")
        self.assertIn("x &= 1", block.text)
        block, = formulas("\\begin{alignat}{2}\nx &= 1 & y &= 2\n\\end{alignat}")
        self.assertNotIn("{2}", block.text)

    def test_each_row_drawn_where_its_number_goes(self):
        block, = formulas(ALIGN)
        drawn = formula.draw(block.text, 15, "black", 150, True)
        self.assertEqual(len(drawn.rows), 3)
        tops = [top for top, _, _ in drawn.rows]
        self.assertEqual(tops, sorted(tops))
        row = formula.row_of(drawn, 1)
        self.assertEqual(row.width, drawn.width)            # as wide: the rows still line up
        self.assertLess(row.height, drawn.height)

    def test_preview_gives_each_row_a_line(self):
        runs = [run for run in block_runs(parse(ALIGN)) if hasattr(run, "tags")]
        self.assertEqual([run.text for run in runs if run.text.startswith("\t")], ["\t", "\t(1)", "\t(G)"])

    def test_latex_file_and_web_page(self):
        html = to_html(ALIGN)
        self.assertIn(r"\begin{align*}", html)
        self.assertIn(r"\tag{1}", html)

        from marklatex.exporters.latex_exporter import LatexExporter  # noqa: F401  (loads)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "note.tex"
            EXPORTERS["tex"].export("Note", ALIGN, folder, path)
            latex = path.read_text(encoding="utf-8")
        self.assertIn("\\begin{align}\nf(x) &= (x+1)^2 \\notag \\\\\n&= x^2 + 2x + 1 \\tag{1}", latex)


class UnitsTest(unittest.TestCase):

    def test_units(self):
        cases = {
            r"$\SI{9.81}{\metre\per\second\squared}$": r"${9.81\,\mathrm{m}\,\mathrm{s}^{-2}}$",
            r"\qty{2.5}{\kilo\gram}": r"$2.5\,\mathrm{kg}$",
            r"\SI{3}{m/s}": r"$3\,\mathrm{m/s}$",
            r"\num{6.02e23}": r"$6.02\times 10^{23}$",
            r"\ang{30}": r"$30^{\circ}$",
            r"\SI{4.7}{\kilo\ohm}": r"$4.7\,\mathrm{k\Omega}$",
            r"\SI{2}{\square\metre}": r"$2\,\mathrm{m}^{2}$",
            r"\SI{20}{\celsius}": r"$20\,{}^{\circ}\mathrm{C}$",
            "`\\SI{1}{\\metre}`": "`\\SI{1}{\\metre}`",
        }
        for written, plain in cases.items():
            with self.subTest(written):
                self.assertEqual(with_units(written), plain)


class EverydayLatexTest(unittest.TestCase):
    """What the pictures used to draw wrong, or not at all."""

    def drawn(self, latex: str, display: bool = True):
        return formula.draw(latex, 15, "black", 150, display)

    def test_now_drawn(self):
        for latex in (r"x = 1 + \cfrac{1}{1 + \cfrac[l]{1}{x}}", r"\color{red} x + \textcolor{blue}{y}",
                      r"\bm{\beta}", r"\check{x}", r"a \not= b", r"x \not\in A"):
            with self.subTest(latex):
                self.assertIsNotNone(self.drawn(latex))

    def test_not_is_the_struck_sign(self):
        self.assertEqual(self.drawn(r"a \not= b").png, self.drawn(r"a \neq b").png)

    def test_brackets_at_least_their_own_size(self):
        plain, left = self.drawn(r"[x]"), self.drawn(r"\left[ x \right]")
        self.assertGreaterEqual(left.height, plain.height)

    def test_display_binomial_is_full_size(self):
        inline, display = self.drawn(r"\binom{n}{k}", display=False), self.drawn(r"\binom{n}{k}")
        self.assertGreater(display.height, inline.height * 1.3)

    def test_multline_rows_step_right(self):
        drawn = self.drawn(r"\begin{multlined} a + b + c \\ + d + e + f \end{multlined}")
        with Image.open(io.BytesIO(drawn.png)) as picture:
            alpha = picture.getchannel("A")
            def left_edge(top: int, bottom: int) -> int:
                return alpha.crop((0, top, picture.width, bottom)).getbbox()[0]
            (top1, _, bottom1), (top2, _, bottom2) = drawn.rows
            self.assertGreater(left_edge(top2, bottom2), left_edge(top1, bottom1))


if __name__ == "__main__":
    unittest.main()
