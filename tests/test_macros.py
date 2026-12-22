"""A note's own commands, \\newcommand and the like (markup/formulas/macros.py)."""
import unittest

from marklatex.markup.formulas.macros import with_macros
from marklatex.markup.latex.text import with_latex_text
from marklatex.markup.parser import parse


class MacrosTest(unittest.TestCase):

    def test_a_command_is_written_out_in_every_formula(self):
        note = "$\\newcommand{\\R}{\\mathbb{R}}$\n\nLet $x \\in \\R$ and $$y \\in \\R^2$$\n"
        self.assertEqual(with_macros(note), "\n\nLet $x \\in \\mathbb{R}$ and $$y \\in \\mathbb{R}^2$$\n")

    def test_arguments_and_a_default(self):
        note = ("$\\newcommand{\\abs}[1]{\\left|#1\\right|}\\newcommand{\\pow}[2][2]{#2^{#1}}$ "
                "$\\abs{x-1} + \\abs x + \\pow{a} + \\pow[3]{b}$")
        self.assertEqual(with_macros(note).strip(),
                         "${\\left|x-1\\right|} + {\\left|x\\right|} + {a^{2}} + {b^{3}}$")

    def test_operators_and_def(self):
        note = "$\\DeclareMathOperator{\\tr}{tr}\\def\\half{\\frac12}$ $\\tr A = \\half$"
        self.assertEqual(with_macros(note).strip(), "$\\operatorname{tr} A = \\frac12$")

    def test_a_command_in_a_command(self):
        note = "$\\newcommand{\\R}{\\mathbb{R}}\\newcommand{\\Rn}{\\R^n}$ $x \\in \\Rn$"
        self.assertEqual(with_macros(note).strip(), "$x \\in \\mathbb{R}^n$")

    def test_one_that_uses_itself_stops(self):
        note = "$\\newcommand{\\loop}{\\loop x}$ $\\loop$"
        self.assertIn("x", with_macros(note))                 # (and it ends)

    def test_code_is_left_as_written(self):
        note = ("$\\newcommand{\\R}{\\mathbb{R}}$ `$\\R$` and\n\n"
                "```latex\n\\newcommand{\\Q}{\\mathbb{Q}} $\\R$\n```\n"
                "$\\R$ costs \\$5\n")
        out = with_macros(note)
        self.assertIn("`$\\R$`", out)
        self.assertIn("```latex\n\\newcommand{\\Q}{\\mathbb{Q}} $\\R$\n```", out)
        self.assertIn("$\\mathbb{R}$ costs \\$5", out)

    def test_a_note_without_any_is_the_same(self):
        note = "# Title\n\n$x^2$ and `\\newcommand` in code"
        self.assertEqual(with_macros(note), note)

    def test_every_part_of_the_app_gets_them(self):
        blocks = parse("$\\newcommand{\\R}{\\mathbb{R}}$\n\n$$x \\in \\R$$\n")
        self.assertEqual([block.text for block in blocks if block.kind == "math"], ["x \\in \\mathbb{R}"])


class WordsTest(unittest.TestCase):
    """Commands defined and used in the words."""

    def test_in_words_and_formulas(self):
        note = ("\\newcommand{\\school}{Sisowath}\n\\newcommand{\\R}{\\ensuremath{\\mathbb{R}}}\n"
                "\\newcommand{\\key}[2][red]{\\textcolor{#1}{#2}}\n\n"
                "At \\school{}, \\R{} and $x \\in \\R$: \\key{a}.\n")
        self.assertEqual(with_macros(note), "\nAt Sisowath, $\\mathbb{R}$ and $x \\in {\\mathbb{R}}$: "
                                            "\\textcolor{red}{a}.\n")

    def test_environments_and_colours(self):
        note = ("\\newenvironment{rule}[1]{\\textbf{#1}: }{ (end)}\n\\definecolor{brand}{HTML}{1A7F37}\n"
                "\\begin{rule}{Name}words\\end{rule} \\textcolor{brand}{x}")
        self.assertEqual(with_macros(note), "\\textbf{Name}: words (end) \\textcolor{#1a7f37}{x}")

    def test_code_is_left(self):
        note = "\\newcommand{\\a}{b}\n`\\a` \\a\n\n```\n\\newcommand{\\a}{c}\n```\n"
        self.assertEqual(with_macros(note), "`\\a` b\n\n```\n\\newcommand{\\a}{c}\n```\n")


class NeverEndingTest(unittest.TestCase):
    def test_a_command_made_of_itself_twice(self):
        body = "\\newcommand{\\a}{\\a\\a x}\nWords \\a and $\\a$."
        self.assertLess(len(with_macros(body)), 300_000)

    def test_latex_with_nothing_in_it(self):
        self.assertEqual(with_latex_text("A \\hspace{} \\emph{b}"), "A {space 0pt}*b*")
        parse("\\begin{thebibliography}{9}\n\\end{thebibliography}")
