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
        self.assertEqual(blocks[2].text, "![A cart](cart.png)")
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


if __name__ == "__main__":
    unittest.main()
