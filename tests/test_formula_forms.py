"""LaTeX mathtext can't read, written so it can (markup/formulas/forms.py), and commands
from LaTeX's packages written as plain LaTeX (markup/packages.py)."""
import tempfile
import unittest
import warnings
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.markup.formulas.forms import ems, plain_forms
from marklatex.markup.formulas.formula import draw, ink
from marklatex.markup.formulas.packages import with_packages
from marklatex.markup.parser import every_block, parse, parse_inline

# Everyday LaTeX the preview and the PDF must draw: none may come out red.
DRAWN = r"""
\begin{smallmatrix} a & b \\ c & d \end{smallmatrix}
f(x) = \begin{dcases} \frac{1}{x} & x > 0 \\ 0 & x \le 0 \end{dcases}
\begin{rcases} a \\ b \end{rcases} \Rightarrow c
\begin{alignedat}{2} a &= b &\quad c &= d \\ x &= 1 & y &= 2 \end{alignedat}
\begin{CD} A @>f>> B \\ @VgVV @VVhV \\ C @>>k> D \end{CD}
\begin{CD} A @<<< B \\ @AAA @| \\ C @= D \end{CD}
\sum_{\begin{subarray}{l} i<n \\ j<m \end{subarray}} a_{ij}
\left( a \middle| b \right)
\pmb{x} + \scriptstyle y + \Large z
\colorbox{yellow}{x} + \fcolorbox{red}{white}{y}
a\hspace{1cm}b \mspace{18mu} c \kern 5pt d \mkern 3mu e
{n \choose k} = {a + b \over c}
\genfrac{(}{)}{0pt}{}{n}{k} + \genfrac{}{}{1pt}{0}{a}{b}
\cancelto{0}{x^2} + y
\iff \implies \impliedby \gets \mapsto \hookrightarrow
\varinjlim_n A_n + \varprojlim_n B_n + \varlimsup_{n} a_n + \varliminf_n b_n
a \& b
\square \blacksquare \Box \Diamond \lozenge \lnot p
\pounds 5 + \euro 3 + £7
\uline{x} + \sout{abc}
\mathop{\mathrm{Res}}_{z=0} f + \operatorname*{argmax}_x f
\imath \jmath \i \j
\mbox{word} \ensuremath{x} \raisebox{1pt}{x}
\rule{2cm}{0.4pt} x \rule{0pt}{3ex}
\widecheck{abc}
\underleftarrow{AB} + \underrightarrow{CD} + \underleftrightarrow{EF} + \overleftrightarrow{GH}
\dotsc \dotsb \dotsm \dotsi \dotso
\dv{f}{x} + \dv[2]{y}{t} + \dv{x} + \pdv{f}{x} + \pdv{f}{x}{y}
\abs{x-1} + \norm{\frac{v}{2}} + \eval{x^2}_0^1
\bra{\psi} \ket{\phi} + \braket{a}{b} + \braket{a|b} + \expval{A} + \mel{a}{H}{b}
\vb{F} = m \va{a} + \vu{n} + \grad f + \curl \vb{B} + \divergence \vb{E} + \laplacian u + \dd{x}
\pu{9.8 m/s^2} + \pu{-286 kJ mol-1} + \pu{1.2e3 Pa}
\prescript{14}{6}{\mathrm{C}} + \sfrac{1}{2} + \nicefrac{3}{4}
x \coloneqq 2 + y \eqqcolon z + \llbracket 1, n \rrbracket + 30\textdegree
""".strip().splitlines()


class FormsTest(unittest.TestCase):

    def test_lengths(self):
        self.assertAlmostEqual(ems("1cm"), 2.845)
        self.assertAlmostEqual(ems(" 18mu "), 1.0)
        self.assertAlmostEqual(ems("-2 pt"), -0.2)
        self.assertIsNone(ems(r"\fill"))

    def test_written_so_mathtext_reads_it(self):
        for latex, display, written in [
            (r"a \over b", False, r"\frac{a}{b}"),
            (r"{n \choose k} + 1", False, r"{\binom{n}{k}} + 1"),
            (r"\left( a+1 \over b \right)", False, r"\left(\frac{a+1}{b}\right)"),
            (r"\genfrac{(}{)}{0pt}{}{n}{k}", True, r"\genfrac{(}{)}{0}{0}{n}{k}"),
            (r"\genfrac{}{}{}{1}{a}{b}", True, r"{\frac{a}{b}}"),
            (r"x\hspace{1cm}y\kern2pt", False, r"x\hspace{2.845}y\hspace{0.2}"),
            (r"\hspace{\fill}", False, r"\hspace{\fill}"),            # not a length: left
            (r"\rule{2cm}{0.4pt}\rule{0pt}{3ex}", False, r"\underline{\hspace{5.69}}"),
            (r"\colorbox{yellow}{x y}\mbox{z}", False, r"\text{x y}\text{z}"),
            (r"\raisebox{1pt}[0pt][0pt]{x}\ensuremath{y}", False, "{x}{y}"),
            (r"\cancelto{0}{x}", False, r"{\cancel{x}}^{0}"),
            (r"\operatorname*{argmax}_x f", True, r"{\underset{x}{\operatorname{argmax}}}\, f"),
            (r"\operatorname*{argmax}_x f", False, r"\operatorname{argmax}_{x} f"),
            (r"\mathop{\mathrm{Res}}\limits_{z=0}", False, r"{\underset{z=0}{{\mathrm{Res}}}}\,"),
            (r"\varlimsup_{n} a_n", True, r"{\underset{n}{\overline{\lim}}}\, a_n"),
        ]:
            self.assertEqual(plain_forms(latex, display), written, latex)

    def test_a_commutative_diagram_is_an_array(self):
        written = plain_forms(r"\begin{CD} A @>f>> B \\ @VgVV @. \\ C @= D \end{CD}", True)
        self.assertTrue(written.startswith(r"\begin{array}{ccc}A & \xrightarrow[]{"), written)
        self.assertIn(r"\llap{g\,}\left\downarrow", written)
        self.assertIn(r"C & = & D\end{array}", written)

    def test_everyday_latex_is_drawn(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for latex in DRAWN:
                blocks = [block for block in every_block(parse(f"$$\n{latex}\n$$\n")) if block.kind == "math"]
                self.assertEqual(len(blocks), 1, latex)
                self.assertIsNotNone(draw(blocks[0].text, 15, "#000000", display=True), latex)
                spans = [span for block in every_block(parse(f"So ${latex}$.\n"))
                         for span in parse_inline(block.text) if span.kind == "math"]
                self.assertIsNotNone(draw(spans[0].text, 15, "#000000"), latex)

    def test_arrows_under_and_both_ways_have_their_line_by_the_letters(self):
        plain = ink("AB", 30, 100, True)
        for latex in (r"\underrightarrow{AB}", r"\underleftrightarrow{AB}"):
            found = ink(latex, 30, 100, True)
            self.assertGreater(found.depth, plain.depth, latex)        # it hangs below
        over = ink(r"\overleftrightarrow{AB}", 30, 100, True)
        width = over.mask.width
        long_rows = [y for y in range(over.mask.height)
                     if sum(over.mask.getpixel((x, y)) > 128 for x in range(width)) > 0.7 * width]
        self.assertTrue(long_rows)
        self.assertLessEqual(long_rows[-1] - long_rows[0], 3)        # one line

    def test_colon_equals_is_one_sign(self):
        self.assertIsNotNone(draw("x := 2", 15, "#000000"))
        self.assertNotEqual(draw("x := 2", 15, "#000000").width, draw("x : = 2", 15, "#000000").width)


class PackagesTest(unittest.TestCase):

    def test_physics(self):
        for latex, written in [
            (r"\abs{x}", r"{\left\vert x\right\vert }"),
            (r"\norm{v}", r"{\left\Vert v\right\Vert }"),
            (r"\dv{f}{x}", r"\frac{\mathrm{d} f}{\mathrm{d} x}"),
            (r"\dv[2]{y}{t}", r"\frac{\mathrm{d}^{2} y}{\mathrm{d} t^{2}}"),
            (r"\dv{x}", r"\frac{\mathrm{d}}{\mathrm{d} x}"),
            (r"\pdv{f}{x}{y}", r"\frac{\partial^{2} f}{\partial x\,\partial y}"),
            (r"\eval{x^2}_0^1", r"\left. x^2 \right\vert _0^1"),
            (r"\braket{a|b} = \braket{a}{b}",
             r"{\left\langle a|b\right\rangle} = {\left\langle a \vert b\right\rangle}"),
            (r"\dd{x} + \grad f", r"\,\mathrm{d}x + \nabla f"),
        ]:
            self.assertEqual(with_packages(f"${latex}$"), f"${written}$", latex)

    def test_units_fractions_and_others(self):
        self.assertEqual(with_packages(r"$\pu{-286 kJ mol-1}$"), r"${-286\,\mathrm{kJ\,mol^{-1}}}$")
        self.assertEqual(with_packages(r"$\pu{1.2e3 m/s^2}$"), r"${1.2\times 10^{3}\,\mathrm{m/s^{2}}}$")
        self.assertEqual(with_packages(r"$\nicefrac{1}{2}$"), r"${{}^{1}\!/{}_{2}}$")
        self.assertEqual(with_packages(r"$\prescript{14}{6}{C}$"), r"${{}^{14}_{6}{C}}$")
        self.assertEqual(with_packages(r"$x \coloneqq \llbracket 1, n \rrbracket$"), r"$x := [\![ 1, n ]\!]$")

    def test_a_bar_they_make_leaves_a_table_cell_whole(self):
        blocks = parse("| a | b |\n|--|--|\n| $\\abs{x}$ | $\\ket{\\psi}$, $\\eval{x}_0^1$ |\n")
        self.assertEqual(len(blocks[0].rows[-1]), 2)
        for latex in (r"\abs{x}", r"\norm{v}", r"\bra{a}", r"\ket{b}", r"\mel{a}{H}{b}", r"\eval{x^2}_0^1"):
            written = with_packages(f"${latex}$")
            self.assertNotIn("|", written, latex)
            self.assertIsNotNone(draw(written.strip("$"), 15, "#000000"), latex)

    def test_only_in_formulas_and_a_notes_own_command_first(self):
        self.assertEqual(with_packages(r"`\abs{x}` and \abs{x}"), r"`\abs{x}` and \abs{x}")
        note = "$\\newcommand{\\abs}[1]{|#1|}$ $\\abs{x}$\n"
        self.assertEqual([block.text for block in parse(note)], [r"${|x|}$"])

    def test_the_latex_file_loads_what_they_need(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "note.tex"
            note = ("$$\n\\begin{dcases} a & b \\end{dcases}\n$$\n\n"
                    "$$\n\\begin{CD} A @>>> B \\end{CD}\n$$\n\n$\\cancelto{0}{x} + \\uline{y}$\n")
            EXPORTERS["tex"].export("note", note, folder, path)
            latex = path.read_text(encoding="utf-8")
        for package in ("mathtools", "amscd", "cancel", "ulem"):
            self.assertIn(f"{{{package}}}", latex, package)
        self.assertLess(latex.index("{mathtools}"), latex.index("{unicode-math}"))


class LatexLookTest(unittest.TestCase):
    """Commands that must not look like others (or must look the same)."""

    @staticmethod
    def ink(latex: str) -> bytes:
        drawn = draw(with_packages(f"${latex}$").strip("$"), 20, "#000000", display=True)
        assert drawn is not None
        return drawn.png

    def test_same_and_different(self):
        for one, other, same in ((r"\iff", r"\Longleftrightarrow", True),
                                 (r"\implies", r"\Longrightarrow", True),
                                 (r"\bra{a}\ket{b}", r"\braket{a|b}", True),
                                 (r"\xcancel{x}", r"\cancel{x}", False),
                                 (r"\bcancel{x}", r"\cancel{x}", False), (r"{\Large x}", "x", False),
                                 (r"{\scriptstyle x}", "x", False), (r"\textcolor{red}{x}", "x", False),
                                 (r"\widecheck{abc}", r"\check{abc}", False)):
            with self.subTest(one):
                (self.assertEqual if same else self.assertNotEqual)(self.ink(one), self.ink(other))


if __name__ == "__main__":
    unittest.main()
