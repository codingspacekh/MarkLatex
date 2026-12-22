"""The LaTeX export: a note as a .tex file for XeLaTeX."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.exporters.latex_exporter import display, escape, maths

XELATEX = shutil.which("xelatex")


class LatexTest(unittest.TestCase):

    def export(self, text: str) -> str:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.path = self.folder / "My note.tex"
        EXPORTERS["tex"].export("My note", text, folder.name, self.path)
        return self.path.read_text(encoding="utf-8")

    def test_letters_latex_fonts_lack(self):
        """α and ≤ in words, ₁ and Khmer in code: in DejaVu Sans and Kantumruy Pro, copied
        next to the .tex; plain letters, and the space between Khmer words, are left alone."""
        latex = self.export("The angle α ≤ 90°, x₁ = 2.\n\n```\nសួស្តី\u200bពិភពលោក\n```")
        self.assertIn(r'\XeTeXcharclass "03B1=\marklatexsymbols', latex)
        self.assertIn(r'\XeTeXcharclass "2264=\marklatexsymbols', latex)
        self.assertIn(r'\XeTeXcharclass "2081=\marklatexsymbols', latex)
        self.assertIn(r'\XeTeXcharclass "179F=\marklatexkhmer', latex)
        self.assertIn(r'\XeTeXcharclass "17D2=\marklatexkhmer', latex)     # a vowel sign: with its letter
        self.assertIn('\\XeTeXcharclass "200B=4096', latex)                # passed over
        self.assertNotIn('"00B0=', latex)                     # ° : Latin Modern has it
        self.assertIn(r"\XeTeXinterchartoks 0 \marklatexsymbols={\begingroup\marklatexsymbolfont}", latex)
        self.assertIn(r'\iffontchar\font"1780 \else\marklatexkhmerfont\fi', latex)
        fonts = self.path.parent / "My-note-files" / "fonts"
        self.assertTrue((fonts / "DejaVuSans.ttf").is_file())
        self.assertTrue((fonts / "KantumruyPro-Regular.ttf").is_file())

    def test_no_fallback_for_plain_words(self):
        self.assertNotIn("XeTeXinterchartokenstate", self.export("Café – “naïve” … 5 €"))

    def test_task_boxes_without_amssymb(self):
        """The boxes as letters: unicode-math has no \\square, and amssymb after it stops
        XeLaTeX (\\eth already defined)."""
        latex = self.export("- [ ] to do\n- [x] done")
        self.assertIn("\\item[$□$] to do", latex)
        self.assertIn("\\item[$⊠$] done", latex)
        self.assertNotIn("amssymb", latex)

    def test_a_whole_document(self):
        tex = self.export("# Title\n\nSome words.")
        self.assertTrue(tex.startswith("% Made by MarkLatex. Compile it with XeLaTeX"))
        self.assertIn(r"\documentclass[11pt,a4paper]{article}", tex)
        self.assertIn(r"\begin{document}", tex)
        self.assertTrue(tex.rstrip().endswith(r"\end{document}"))
        self.assertIn(r"\section*{Title}", tex)
        self.assertNotIn("KantumruyPro", tex)                  # no Khmer: LaTeX's own font

    def test_special_letters(self):
        self.assertEqual(escape("50% of a_b & {c} #1 $5 ~ ^"),
                         r"50\% of a\_b \& \{c\} \#1 \$5 \textasciitilde{} \textasciicircum{}")
        tex = self.export("Costs 5\\$ and **bold** *italic* `x_1` $x_1^2$ [site](https://a.b/c%20d#e)")
        self.assertIn(r"Costs 5\$ and \textbf{bold} \textit{italic} \texttt{x\_1} $x_1^2$", tex)
        self.assertIn(r"\href{https://a.b/c\%20d\#e}{site}", tex)

    def test_lists(self):
        tex = self.export("II. Two\nIII. Three\n    ក. one\n    ខ. two\n\n- a\n- b")
        self.assertIn(r"\begin{enumerate}[label=\Roman*., start=2]", tex)
        self.assertIn(r"\item[ក.] one", tex)
        self.assertIn(r"\item[ខ.] two", tex)
        self.assertIn(r"\begin{itemize}", tex)
        self.assertIn(r"\begin{enumerate}[label=\alph*), start=1]", self.export("a) x\nb) y"))

    def test_question_parts_on_one_line(self):
        tex = self.export("VI. ក. Find it\n    ខ. Then this")
        self.assertIn("\\item \n\\begin{enumerate}\n\\item[ក.] Find it", tex)

    def test_line_breaks_and_working_under_an_item(self):
        tex = self.export("1. Find a\\\n   then b\n\n   More words\n\n   $$x = 1$$")
        self.assertIn("\\item Find a\\newline\nthen b\n\nMore words\n\\[\nx = 1\n\\]", tex)

    def test_formulas(self):
        self.assertEqual(display("x^2"), "\\[\nx^2\n\\]\n")
        self.assertIn(r"\begin{aligned}a &= 1 \\ b &= 2\end{aligned}", display(r"a &= 1 \\ b &= 2"))
        self.assertIn(r"\begin{gathered}", display(r"a \\ b"))
        self.assertIn(r"\tag{3}", display("y", "3"))
        self.assertEqual(maths(r"x = 2 \text{ ឬ } x = 3"), r"x = 2 \text{ ឬ } x = 3")   # left as it is
        self.assertEqual(maths("x ឬ y"), r"x \text{ឬ} y")                               # put in \text
        self.assertEqual(maths(r"\mathrm{ចូល} + \mathrm{d}x"), r"\text{ចូល} + \mathrm{d}x")
        self.assertEqual(maths(r"\arc{AB} = 90°"), r"\overset{\frown}{AB} = 90^{\circ}")
        self.assertIn("fleqn", self.export("---\nformulas: left\n---\n$$x$$"))

    def test_tables(self):
        tex = self.export("| A | B |\n|:--|--:|\n| 1 | 2 |")
        self.assertIn(r"\begin{tabular}{|l|r|}", tex)
        self.assertIn(r"\textbf{A} & \textbf{B} \\ \hline", tex)
        self.assertIn(r"1 & 2 \\ \hline", tex)
        form = self.export("| | |\n|---|---|\n| Name | Room |")
        self.assertIn(r"\begin{tabularx}{\linewidth}{|X|X|}", form)
        self.assertNotIn(r"\textbf", form)

    def test_boxes(self):
        tex = self.export("> [!TIP]\n> Read it twice.\n\n::: frame red\nName\n:::\n\n## Lesson {.band .blue}")
        self.assertIn(r"\usepackage{tcolorbox}", tex)
        self.assertIn("title={Tip}", tex)
        self.assertIn("colframe=colour", tex)
        self.assertIn(r"\definecolor{colour1}{HTML}", tex)

    def test_khmer(self):
        tex = self.export("សួស្តី $x$")
        self.assertIn(r"\setmainfont{KantumruyPro}[Path=./My-note-files/fonts/", tex)
        self.assertIn('\\XeTeXlinebreaklocale "km"', tex)
        self.assertTrue((self.folder / "My-note-files" / "fonts" / "KantumruyPro-Regular.ttf").is_file())

    def test_header_and_footer(self):
        from PIL import Image
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        (Path(folder.name) / "images").mkdir()
        Image.new("RGB", (10, 10), "red").save(Path(folder.name) / "images" / "logo.png")
        text = ("---\nheader: **School** | Maths | {date}\nfooter: Page {page} of {pages}\npage-start: 81\n"
                "first-header:\nheader-rule: double\nlogo: images/logo.png\n---\nWords")
        path = Path(folder.name) / "out" / "exam.tex"
        path.parent.mkdir()
        EXPORTERS["tex"].export("Exam", text, folder.name, path)
        tex = path.read_text(encoding="utf-8")
        self.assertIn(r"\setcounter{page}{81}", tex)
        self.assertIn(r"\pagestyle{fancy}", tex)
        self.assertIn(r"\fancyhead[C]{Maths}", tex)
        self.assertIn(r"\fancyfoot[C]{Page \thepage{} of \pageref*{LastPage}}", tex)   # "Page 1 of 4"
        self.assertIn(r"\includegraphics[height=7mm]{exam-files/pictures/logo.png}", tex)
        self.assertIn(r"\thispagestyle{firstpage}", tex)
        last = text.replace("first-header:", "last-footer: The end")
        EXPORTERS["tex"].export("Exam", last, folder.name, path)
        tex = path.read_text(encoding="utf-8")
        self.assertIn(r"\fancyfoot[C]{The end}", tex)
        self.assertIn(r"\AtEndDocument{\thispagestyle{lastpage}}", tex)
        self.assertIn(r"\hrule height 0.8pt", tex)
        self.assertTrue((path.parent / "exam-files" / "pictures" / "logo.png").is_file())
        khmer = self.export("---\nfooter: {page}\npage-digits: khmer\n---\nx")
        self.assertIn(r"\renewcommand{\thepage}{\expandafter\khmerdigits", khmer)

    def test_a_drawing(self):
        tex = self.export("```plot\naxes: x, y\ncurve: y = x^2 for x from -2 to 2\nalign: left\n```")
        self.assertIn(r"\noindent\includegraphics[width=", tex)
        self.assertIn("{My-note-files/drawings/drawing-1.pdf}", tex)
        drawn = self.folder / "My-note-files" / "drawings" / "drawing-1.pdf"
        self.assertTrue(drawn.read_bytes().startswith(b"%PDF"))
        beside = self.export("```plot\nplace: right 50%\naxes: x, y\n```\n\nWords beside it")
        self.assertIn(r"\begin{wrapfigure}{r}{0.50\linewidth}", beside)
        self.assertIn(r"\usepackage{wrapfig}", beside)

    def test_a_table_of_variations_is_a_drawing(self):
        tex = self.export("```variation\nx: 0, 1\nf(x): 0, ↗, 1\n```")
        self.assertIn("drawing-1.pdf", tex)

    def test_code_and_pictures(self):
        tex = self.export("```python\nprint('100%')\n```\n\n```mermaid\ngraph TD\n```\n\n"
                          "![cat](images/none.png)")
        self.assertIn("\\begin{verbatim}\nprint('100%')\n\\end{verbatim}", tex)
        self.assertIn("% A Mermaid diagram", tex)
        self.assertIn("[cat]", tex)                               # a missing picture: its name

    def test_code_with_emoji(self):
        tex = self.export("```\nicon: ⚠️ {a} \\b\n```")
        self.assertIn("\\begin{Verbatim}[commandchars=\\\\\\{\\}]\n"
                      "icon: \\emoji{26a0} \\{a\\} \\textbackslash{}b\n\\end{Verbatim}", tex)
        self.assertIn("\\usepackage{fancyvrb}", tex)

    def test_a_star_in_a_formula(self):                    # (LaTeX's formula font has none)
        tex = self.export("$a \\bigstar b$")
        self.assertIn("\\def\\bigstar{\\text{★}}", tex)
        self.assertIn('\\XeTeXcharclass "2605=\\marklatexsymbols', tex)
        self.assertNotIn("\\bigstar", self.export("$a \\star b$"))

    def test_no_invisible_letter_at_the_end_of_a_word(self):    # (XeTeX would never leave its font)
        self.assertIn("A ★ b, \\textbf{★} c\u200bd", self.export("A ★\u200b b, **★\u200b** c\u200bd"))

    @unittest.skipIf(XELATEX is None, "xelatex isn't installed")
    def test_xelatex_makes_a_pdf(self):
        self.export("---\nheader: សាលា | | {page}\nformulas: left\n---\n# មេរៀន\n\n"
                    "I. គណនា $\\lim_{x\\to 0} \\frac{\\sin x}{x}$\\\n   រួចសង់ក្រាប\n\n"
                    "   $$\\boxed{\\text{ដូចនេះ } x = 1}$$\n\n| a | b |\n|---|---|\n| 1 | 2 |")
        result = subprocess.run([XELATEX, "-interaction=nonstopmode", self.path.name], cwd=self.folder,
                                capture_output=True, timeout=300)
        self.assertEqual(result.returncode, 0, result.stdout[-2000:])
        self.assertTrue(self.path.with_suffix(".pdf").is_file())


if __name__ == "__main__":
    unittest.main()
