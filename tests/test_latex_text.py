"""LaTeX in a note's words read as Markdown (markup/latex/text.py), and the underlined
and coloured words it can become."""
import tempfile
import unittest
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.exporters.html_renderer import inline_html
from marklatex.markup.alerts import word_color
from marklatex.markup.latex.text import with_latex_text
from marklatex.markup.parser import every_block, parse, parse_inline


class LatexTextTest(unittest.TestCase):

    def test_words(self):
        read = with_latex_text
        self.assertEqual(read(r"A \textbf{force} is a \emph{push}, \texttt{F} or \underline{pull}."),
                         "A **force** is a *push*, `F` or [pull]{.underline}.")
        self.assertEqual(read(r"\textcolor{red}{Careful} \sout{old} H\textsubscript{2}O "
                              r"x\textsuperscript{2}"),
                         "[Careful]{color=red} ~~old~~ H~2~O x^2^")
        self.assertEqual(with_latex_text(r"``Quoted'' \LaTeX\ldots{} 50\% \& more \textbf{\emph{both}}"),
                         "“Quoted” LaTeX… 50% & more ***both***")
        self.assertEqual(with_latex_text(r"\href{https://a.org}{the site}, \url{https://b.org}"),
                         "[the site](https://a.org), [https://b.org](https://b.org)")

    def test_formulas_and_code_are_left_alone(self):
        note = "\\textbf{Yes} $\\textbf{x} + 50\\%$ and `\\emph{code}`\n\n```\n\\textbf{code}\n```\n"
        self.assertEqual(with_latex_text(note),
                         "**Yes** $\\textbf{x} + 50\\%$ and `\\emph{code}`\n\n```\n\\textbf{code}\n```\n")
        self.assertEqual(with_latex_text("No LaTeX here, 50\\% off."), "No LaTeX here, 50\\% off.")

    def test_headings(self):
        note = "\\section{Forces}\\label{sec:f}\nWords.\n\\subsection*{Kinds}\n\\paragraph{Note} more."
        self.assertEqual(with_latex_text(note),
                         "## Forces {#sec:f}\n\nWords.\n\n### Kinds {-}\n\n**Note** more.")

    def test_lists(self):
        note = ("\\begin{itemize}\n  \\item One\n  \\begin{enumerate}[label=(\\alph*)]\n    \\item a\n"
                "    \\item b\n  \\end{enumerate}\n  \\item Two\n\\end{itemize}\n")
        self.assertEqual(with_latex_text(note), "- One\n  a) a\n  b) b\n- Two\n")
        blocks = parse(note)
        self.assertEqual(blocks[0].items, ["One", "Two"])
        self.assertEqual(blocks[0].nested[0][0].items, ["a", "b"])
        self.assertEqual(with_latex_text("\\begin{enumerate}[i.]\n\\item x\n\\item y\n\\end{enumerate}"),
                         "i. x\nii. y")
        definitions = parse("\\begin{description}\n\\item[Mass] matter\n"
                            "\\item[Weight] gravity\n\\end{description}")
        self.assertEqual(definitions[0].rows, [["Mass", "matter"], ["Weight", "gravity"]])

    def test_theorems_and_proofs(self):
        blocks = parse("\\begin{theorem}[Pythagoras]\n$a^2 + b^2 = c^2$\n\\end{theorem}\n\n"
                       "\\begin{proof}\nDraw it.\n\\end{proof}\n"
                       "\\begin{definition}\nA word.\n\\end{definition}\n")
        self.assertEqual([(block.alert, block.title) for block in blocks],
                         [("important", "Theorem 1 (Pythagoras)"), ("quote", "Proof"),
                          ("note", "Definition 1")])
        self.assertEqual(blocks[1].blocks[0].text, "Draw it. ∎")

    def test_tables_and_figures_with_captions(self):
        note = ("\\begin{table}[h]\n\\centering\n\\begin{tabular}{|l|c|r|}\n\\hline\n"
                "A & B & $C$ \\\\ \\hline\n"
                "1 & 2 & 3 \\\\\n\\end{tabular}\n\\caption{Results}\\label{tab:r}\n\\end{table}\n\n"
                "\\begin{figure}\n\\includegraphics[width=3cm]{cart.png}\n\\caption{A cart}\\label{fig:c}\n"
                "\\end{figure}\n\nSee Table~\\ref{tab:r}.")
        blocks = parse(note)
        self.assertEqual((blocks[0].kind, blocks[0].style), ("placed", "center"))    # \\centering
        blocks[:1] = blocks[0].blocks
        self.assertEqual([block.kind for block in blocks],
                         ["caption", "table", "paragraph", "caption", "paragraph"])
        self.assertEqual(blocks[1].rows, [["A", "B", "$C$"], ["1", "2", "3"]])
        self.assertEqual(blocks[1].align, ["left", "center", "right"])
        self.assertEqual(blocks[2].text, "![A cart](cart.png){width=3cm}")
        self.assertEqual((blocks[0].text, blocks[3].text), ("Table 1: Results", "Figure 1: A cart"))
        self.assertEqual(blocks[4].text, "See Table\u00a01.")

    def test_code_footnotes_and_a_whole_file(self):
        note = ("\\documentclass{article}\n\\usepackage{amsmath}\n\\begin{document}\n% a comment\n"
                "\\tableofcontents\nWords\\footnote{A source.}.\n"
                "\\begin{lstlisting}[language=Python]\nprint('$5')\n\\end{lstlisting}\n\\end{document}\n")
        self.assertEqual(with_latex_text(note),
                         "[TOC]\nWords[^latex1].\n```python\nprint('$5')\n```\n\n[^latex1]: A source.\n")
        self.assertEqual(parse(note)[-1].items, ["A source."])


class DressedWordsTest(unittest.TestCase):

    def test_underlined_and_coloured_words(self):
        spans = parse_inline('[key]{.underline} [red $x$]{color=red} [hex]{color="#1a7f37"} [EASY]{.green}')
        self.assertEqual([(span.kind, span.text, span.target) for span in spans if span.kind != "text"],
                         [("underline", "key", ""), ("color", "red ", "red"), ("math", "x", ""),
                          ("color", "hex", "#1a7f37"), ("badge", "EASY", "green")])
        self.assertEqual(word_color("red"), "#d1242f")
        self.assertEqual(word_color("#abc"), "#aabbcc")
        self.assertEqual(word_color("nonsense"), "")
        self.assertEqual(inline_html("[a]{.underline} [b]{color=blue}"),
                         '<u>a</u> <span style="color: #0969da">b</span>')

    def test_in_the_pdf_and_latex(self):
        with tempfile.TemporaryDirectory() as folder:
            tex = Path(folder) / "n.tex"
            EXPORTERS["tex"].export("n", "[a]{.underline} [b]{color=red}\n", folder, tex)
            latex = tex.read_text(encoding="utf-8")
            pdf = Path(folder) / "n.pdf"
            EXPORTERS["pdf"].export("n", "\\textcolor{red}{Red} and \\underline{under}\n", folder, pdf)
            self.assertTrue(pdf.stat().st_size > 1000)
        self.assertIn(r"\uline{a}", latex)
        self.assertIn(r"\textcolor{colour1}{b}", latex)
        self.assertTrue(any(block.kind == "paragraph" for block in every_block(parse("[a]{.underline}"))))


class MoreLatexTextTest(unittest.TestCase):
    """Commands and environments of whole LaTeX files."""

    def test_groups(self):
        read = with_latex_text
        self.assertEqual(read(r"{\bf old} {\it style} {\tt code} {\bfseries\itshape both}"),
                         "**old** *style* `code` ***both***")
        self.assertEqual(read(r"{\color{red} red} and {\Large big {\bf bold}}."),
                         '[red]{color=red} and [big **bold**]{style="size: 1.44em"}.')
        self.assertEqual(read(r"\small small, no braces"), "small, no braces")
        self.assertEqual(read("{\\bf\n- a\n- b\n}"), "- a\n- b")          # a list: only its braces go

    def test_marks_and_letters(self):
        read = with_latex_text
        self.assertEqual(read(r"\hl{marked} \st{gone} \ul{line}"), "==marked== ~~gone~~ [line]{.underline}")
        self.assertEqual(read(r"\texttt{\textbackslash{}a\_b \textasciitilde}"), r"`\a_b ~`")
        html = inline_html(read(r"\textbackslash{} \textasciitilde{} \textless b\textgreater"))
        self.assertEqual(html, "\\ ~ &lt; b&gt;")
        note = read(r"Words\marginpar{At the side}.")
        self.assertEqual(note, "Words[^latex1].\n\n[^latex1]: At the side")

    def test_colours(self):
        self.assertEqual(with_latex_text(r"\textcolor[HTML]{1A7F37}{a} \textcolor{red}{b}"),
                         "[a]{color=#1a7f37} [b]{color=red}")
        self.assertRegex(with_latex_text(r"\textcolor{red!50}{b}"), r"^\[b\]\{color=#[0-9a-f]{6}\}$")

    def test_the_top_of_a_file(self):
        note = with_latex_text("\\documentclass{article}\n\\hypersetup{\n  colorlinks=true,\n}\n"
                               "\\title{T}\\author{A \\and B}\\date{May}\n"
                               "\\begin{document}\n\\maketitle\nHi\n"
                               "\\appendix\n\\end{document}\n")
        self.assertEqual(note.split(), ["#", "T", "{-}", "*A,", "B*", "May", "Hi"])

    def test_own_theorems_share_a_counter(self):
        note = with_latex_text("\\newtheorem{thm}{Theorem}\n\\newtheorem{lem}[thm]{Lemma}\n"
                               "\\newtheorem*{rem}{Remark}\n"
                               "\\begin{thm}[Name]\\label{t}\nA\n\\end{thm}\n\\begin{lem}\nB\n\\end{lem}\n"
                               "\\begin{rem}\nC\n\\end{rem}\n")
        titles = [line.partition("] ")[2] for line in note.split("\n") if "[!" in line]
        self.assertEqual(titles, ["Theorem 1 (Name) {#t}", "Lemma 2", "Remark"])

    def test_exam_questions(self):
        note = with_latex_text("\\begin{questions}\n\\question[5] One\n\\begin{parts}\n\\part a\n\\part b\n"
                               "\\end{parts}\n\\question Two\n\\begin{choices}\n\\choice x\n\\end{choices}\n"
                               "\\end{questions}")
        self.assertEqual([line for line in note.split("\n") if line],
                         ["1. (5 points) One", "   a) a", "   b) b", "2. Two", "   A. x"])

    def test_long_tables(self):
        note = with_latex_text("\\begin{longtable}{l*{2}{c}}\n"
                               "\\caption{Long}\\label{tab:l}\\\\\nY & A & B \\\\\n"
                               "\\endfirsthead\nagain & A & B \\\\\n\\endhead\n"
                               "foot\n\\endfoot\n1 & 2 & 3 \\\\\n"
                               "\\end{longtable}")
        self.assertEqual(note.strip().split("\n"), ["Table: Long {#tab:l}", "| Y | A | B |", "|:--|:-:|:-:|",
                                                    "| 1 | 2 | 3 |"])
        note = with_latex_text("\\begin{tabularx}{\\textwidth}{XX}\na & b \\\\\n\\end{tabularx}")
        self.assertIn("| a | b |", note)

    def test_figures(self):
        note = with_latex_text("\\begin{figure}\n\\begin{subfigure}{3cm}\n"
                               "\\includegraphics{a.png}\n\\caption{A}\n"
                               "\\end{subfigure}\n\\begin{subfigure}{3cm}\n\\includegraphics{b.png}\n\\caption{B}\n"
                               "\\end{subfigure}\n\\caption{Both}\\label{f}\n\\end{figure}")
        self.assertEqual([line for line in note.split("\n") if line],
                         ["::: grid 1", "- ![A](a.png) \\", "  (a) A", "- ![B](b.png) \\", "  (b) B", ":::",
                          "Figure: Both {#f}"])
        self.assertIn("Figure: W", with_latex_text("\\begin{wrapfigure}{r}{3cm}\n\\includegraphics{a.png}\n"
                                                   "\\caption{W}\n\\end{wrapfigure}"))

    def test_other_environments(self):
        read = with_latex_text
        self.assertEqual(read("\\begin{minipage}[t]{3cm}\nWords\n\\end{minipage}").strip(), "Words")
        self.assertEqual(read("\\begin{whatever}\nWords\n\\end{whatever}").strip(), "Words")
        self.assertIn("```tikz\n\\begin{tikzpicture}",
                      read("\\begin{tikzpicture}\n\\draw;\n\\end{tikzpicture}"))
        self.assertEqual(read("\\begin{displaymath}\nx\n\\end{displaymath}"), "\\[\nx\n\\]")
        self.assertIn("\\begin{cases}", read("\\textbf{a} \\begin{cases} x \\end{cases}"))
        self.assertNotIn("newpage", read("\\begin{titlepage}\nT\n\\end{titlepage}").partition("T")[0])
        self.assertIn("newpage", read("Above\n\n\\begin{titlepage}\nT\n\\end{titlepage}").partition("T")[0])

    def test_tikz_is_drawn_by_the_latex_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "note.tex"
            note = "\\begin{tikzpicture}\n\\draw (0,0);\n\\end{tikzpicture}\n"
            EXPORTERS["tex"].export("note", note, Path(folder), path)
            written = path.read_text(encoding="utf-8")
        self.assertIn("\\usepackage{tikz}", written)
        self.assertIn("\n\\begin{tikzpicture}\n\\draw (0,0);\n\\end{tikzpicture}\n", written)
        self.assertNotIn("verbatim", written.partition("\\begin{document}")[2])


if __name__ == "__main__":
    unittest.main()
