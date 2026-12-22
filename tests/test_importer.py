"""Import LaTeX: a whole .tex file as a note, its settings, its files, and what is left to check."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from marklatex.markup.latex.importer import from_latex
from marklatex.markup.note import read_note
from marklatex.models.latex_files import LatexFiles, read_latex
from marklatex.models.note_store import NO_PROJECT, NoteStore
from marklatex.models.workspace import Workspace
from marklatex.presenters.file_presenter import FilePresenter
from tests.fakes import FakeWindow


class FakeFiles:
    def __init__(self, **files):
        self.files = {name.replace("__", "/").replace("_", "."): words for name, words in files.items()}
        self.copied = []

    def has(self, name):
        return name in self.files

    def read(self, name):
        return self.files.get(name)

    def add_picture(self, name):
        self.copied.append(name)
        return "images/" + name.rpartition("/")[2].replace(" ", "-")

    def add_drawing(self, name):
        return ("images/drawn.png", 6) if "drawn" in name else None

    def add_bibliography(self, name):
        self.copied.append(name)
        return name


def note(body, preamble="", options="", kind="article", **files):
    source = (f"\\documentclass[{options}]{{{kind}}}\n{preamble}\n\\begin{{document}}\n{body}\n"
              "\\end{document}\nafter")
    return from_latex(source, FakeFiles(**files))


def words(body, preamble="", **files):
    """Only the note's words, without its settings."""
    return read_note(note(body, preamble, **files).text, "n").body.strip()


def settings(preamble="", options="", body="Words", kind="article"):
    return read_note(note(body, preamble, options, kind).text, "n").settings


class PreambleTest(unittest.TestCase):
    def test_the_page(self):
        found = settings(r"\usepackage[top=2cm,hmargin=1.5cm]{geometry}\geometry{a5paper,landscape}",
                         "12pt,twocolumn")
        self.assertEqual(found, {"font-size": "12", "columns": "2", "paper": "a5", "orientation": "landscape",
                                 "margin-top": "2cm", "margin-left": "1.5cm", "margin-right": "1.5cm",
                                 "footer": "{page}"})
        self.assertNotIn("footer", settings(r"\pagestyle{empty}"))

    def test_lengths(self):
        found = settings("\\setlength{\\parindent}{0pt}\n\\setlength{\\parskip}{1em}\n\\linespread{1.5}")
        self.assertEqual([found[name] for name in ("indent", "paragraph-gap", "line-spacing")],
                         ["0pt", "1em", "1.5"])

    def test_headers(self):
        fancy = "\\usepackage{fancyhdr}\n"
        found = settings(fancy + "\\fancyhf{}\\fancyhead[L]{Maths \\textbf{9}}\\rhead{\\today}\n"
                         "\\fancyfoot[C]{Page \\thepage{} of \\pageref{LastPage}}")
        self.assertEqual(found["header"], "Maths 9 | | {date}")
        self.assertEqual(found["footer"], "| Page {page} of {pages} |")
        self.assertEqual(found["header-rule"], "line")
        found = settings(fancy + "\\lhead{A}\\renewcommand{\\headrulewidth}{0pt}")
        self.assertNotIn("header-rule", found)

    def test_headers_in_the_document(self):
        body = ("\\pagestyle{fancy}\\fancyhf{}\\fancyhead[L]{\\color{red}Maths}\n"
                "\\renewcommand{\\headrule}{{\\hrule height 0.8pt\\vspace{1pt}}}\n"
                "\\fancypagestyle{one}{\\fancyhf{}\\fancyhead[C]{Test}}\\thispagestyle{one}\n\nWords")
        made = read_note(note(body, "\\usepackage{fancyhdr}").text, "n")
        self.assertEqual((made.settings["header"], made.settings["first-header"]), ("Maths | |", "| Test |"))
        self.assertEqual(made.body.strip(), "Words")

    def test_exam_headers(self):
        found = settings("\\firstpageheader{Maths}{}{Name: \\underline{\\hspace{3cm}}}\n"
                         "\\runningheader{Maths}{}{\\thepage}", kind="exam")
        self.assertEqual(found["first-header"], "Maths | | Name: " + "_" * 16)
        self.assertEqual(found["header"], "Maths | | {page}")

    def test_title(self):
        made = note(r"\maketitle Hi", r"\title{Two\\lines\thanks{Draft}}\author{A \and B}\date{May}")
        self.assertIn("title: Two lines\n", made.text)
        self.assertEqual(read_note(made.text, "n").body.split(),
                         ["#", "Two", "lines", "*A,", "B*", "May", "Draft", "Hi"])

    def test_own_commands_and_theorems(self):
        own = ("\\newcommand{\\R}{\\mathbb{R}}\n\\newcommand\\school{St Mary's}\n"
               "\\renewcommand{\\thesection}{A}")
        self.assertEqual(words(r"\school{} has $\R$", own), r"St Mary's has $\mathbb{R}$")
        self.assertIn("[!NOTE] Rule 1", words("\\begin{rul}x\\end{rul}", r"\newtheorem{rul}{Rule}"))


class SectionNumbersTest(unittest.TestCase):
    def headings(self, body, preamble=""):
        blocks = read_note(note(body, preamble, kind="book").text, "n").blocks
        return [block.text for block in blocks if block.kind == "heading"]

    def test_the_title_and_parts_have_none(self):
        self.assertEqual(self.headings("\\maketitle\n\\section{Limits}\n\\subsection{One}", r"\title{T}"),
                         ["T", "1 Limits", "1.1 One"])
        self.assertEqual(self.headings("\\maketitle\\part{P}\\chapter{A}\\section{B}\\chapter{C}",
                                       r"\title{T}"),
                         ["T", "P", "1 A", "1.1 B", "2 C"])

    def test_only_if_the_file_has_them(self):
        self.assertEqual(self.headings("\\section*{Limits}"), ["Limits"])
        self.assertEqual(self.headings("\\section{Limits}", "\\setcounter{secnumdepth}{0}"), ["Limits"])
        self.assertNotIn("{-}", note("\\section*{Limits}").text)


class WordsTest(unittest.TestCase):
    def test_comments(self):
        self.assertEqual(words("One % not this\n% nor this\ntwo 5\\% \\url{a.b/%20c}\n"
                               "\\begin{comment}\nno\n\\end{comment}"),
                         "One\ntwo 5% [a.b/%20c](a.b/%20c)")
        self.assertIn("% kept -- ~", words("\\begin{verbatim}\n% kept -- ~\n\\end{verbatim}"))

    def test_letters(self):
        latex = r"""Caf\'e na\"{\i}ve \c{c}a stra\ss e Erd\H{o}s \o{} pp.~3--5---so ``a'' `b'"""
        self.assertEqual(words(latex),
                         "Café naïve ça straße Erdős ø pp.\u00a03–5—so “a” ‘b'")

    def test_markdowns_marks_are_not_meant(self):
        self.assertEqual(words("2*3*4\n\n- no list\n\n2019. A year\n\n    not code"),
                         "2\\*3\\*4\n\n\\- no list\n\n2019\\. A year\n\nnot code")
        self.assertEqual(words(r"\verb|a_*b|"), "`a_*b`")

    def test_formulas_stay(self):
        self.assertEqual(words(r"$a--b~c$ and \(x*y*z\)"), r"$a--b~c$ and \(x*y*z\)")
        self.assertEqual(words(r"So \[ x = 1 \] and"), "So\n\\[ x = 1 \\]\nand")

    def test_lines_to_write_on(self):
        self.assertEqual(words(r"Name: \underline{\hspace{4cm}} \rule{2cm}{0.4pt} \hrulefill \dotfill"),
                         "Name: {fill solid 4cm} {fill solid 2cm} {fill solid} {fill}")
        self.assertEqual(words(r"\makebox[3cm]{\hrulefill} \rule{\linewidth}{1pt} \rule{0pt}{2ex}x"),
                         "{fill solid 3cm} {fill solid} x")

    def test_a_line_across_the_page(self):
        latex = "A\n\n\\noindent\\rule{\\textwidth}{1pt}\n\nB \\hrule C"
        self.assertEqual(words(latex), "A\n\n---\n\nB\n\n---\n\nC")

    def test_own_commands_with_lines(self):
        own = "\\newcommand{\\blank}[1]{\\underline{\\hspace{#1}}}"
        self.assertEqual(words("A \\blank{3cm} b", own), "A {fill solid 3cm} b")
        self.assertIn("\\blank", words("\\begin{verbatim}\n\\blank{3cm}\n\\end{verbatim}", own))

    def test_braces_and_badges(self):
        latex = "{\n\\colorbox{red}{\\textcolor{blue}{\\textbf{EASY}}}\n}\n"
        self.assertEqual(words(latex), "==**EASY**==")

    def test_boxes_round_words(self):
        latex = r"\parbox{5cm}{a $x_{1}$ b} \resizebox{\textwidth}{!}{c} \texorpdfstring{d}{e}"
        self.assertEqual(words(latex), "a $x_{1}$ b c d")
        self.assertIn("::: frame\n\n**Note**\n\nA\n\n:::",
                      words("\\begin{tcolorbox}[colback=red,title=Note]\nA\n\\end{tcolorbox}"))

    def test_no_meaning_in_a_note(self):
        made = note("\\thispagestyle{empty}\\setcounter{page}{3}A\\vspace{\\stretch{1}} "
                    "\\addcontentsline{toc}{a}{b}B")
        self.assertEqual(read_note(made.text, "n").body.split(), ["A", "B"])
        self.assertEqual(made.left, [])

    def test_a_list_in_a_list(self):
        text = words("\\begin{enumerate}\\item A\n\\begin{enumerate}\\item B\n\\item C\n"
                     "\\end{enumerate}\n\\end{enumerate}")
        self.assertEqual(text, "1. A\n   a) B\n   b) C")
        text = words("\\begin{enumerate}[label=\\Roman*., start=3]\\item A\n\\[\nx\n\\]\n"
                     "\\item B\\end{enumerate}")
        self.assertEqual(text, "III. A\n     \\[\n     x\n     \\]\nIV. B")

    def test_exam(self):
        made = note("\\begin{questions}\\question[3] A\n\\question[2] B \\fillin\n"
                    "\\begin{solution}S\\end{solution}\n\\end{questions}\nOf \\numpoints", kind="exam")
        self.assertIn("1. (3 points) A", made.text)
        self.assertIn("Of 5", made.text)
        self.assertIn("answers are in the note", made.left[0])


class FilesNextToItTest(unittest.TestCase):
    def test_files_put_in(self):
        made = note("\\input{one}\n% \\input{no}\n\\include{two.tex}", one_tex="First % c\n\\input{one}",
                    two_tex="\\section{Second}")
        self.assertIn("First", made.text)
        self.assertIn("\\newpage\n\n## Second", made.text)
        self.assertEqual(len(made.left), 1)                # one can't be in itself
        self.assertIn("“gone.tex” was not found", note("\\input{gone}").left[0])

    def test_pictures(self):
        body = r"\includegraphics[width=0.5\textwidth]{cat} \includegraphics{plot} \includegraphics{no.png}"
        made = note(body, r"\graphicspath{{fig/}}", fig__cat_png="", fig__plot_pdf="")
        self.assertIn("![](images/cat.png){width=50%}", made.text)
        self.assertEqual(["PDF" in line for line in made.left], [False, True])
        made = note(r"\includegraphics{drawn} \includegraphics[scale=0.5]{drawn.pdf}", drawn_pdf="")
        self.assertIn("![](images/drawn.png){width=6cm} ![](images/drawn.png){width=3cm}", made.text)
        self.assertEqual(made.left, [])

    def test_references(self):
        made = note(r"\cite{a}\bibliographystyle{plain}\bibliography{refs}", refs_bib="@book{a, title={T}}")
        self.assertIn("bibliography: refs.bib", made.text)
        self.assertIn("\\printbibliography", made.text)
        self.assertEqual(made.left, [])
        made = note("\\begin{thebibliography}{9}\\bibitem{e} Euclid.\\end{thebibliography}")
        self.assertIn("bibliography", [block.kind for block in read_note(made.text, "n").blocks])

    def test_what_is_left(self):
        made = note("\\odd{a} \\ref{x} \\cite{y} \\SI{3}{m}\n\\begin{tikzpicture}\\draw;\\end{tikzpicture}")
        self.assertIn("1 TikZ drawing", made.left[0])
        self.assertTrue(made.left[1].endswith(": \\odd."), made.left[1])
        blocks = read_note(made.text, "n").blocks
        self.assertEqual([block.text.count("```") for block in blocks if block.kind == "code"], [0])


class ImportCommandTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        (self.home / "tex" / "fig").mkdir(parents=True)
        self.store = NoteStore(self.home / "notes")
        self.window, self.opened = FakeWindow(), []
        self.files = FilePresenter(self.store, Workspace(), self, self.window)
        self.path = self.home / "tex" / "Test 1.tex"
        Image.new("RGB", (4, 4), "red").save(self.home / "tex" / "fig" / "my cat.png")
        self.path.write_text("\\section*{Hi}\\includegraphics{fig/my cat} \\odd", encoding="utf-8")

    def refresh(self):
        pass

    def open(self, name):
        self.opened.append(name)

    def test_a_note_with_its_picture(self):
        self.window.latex_to_import = str(self.path)
        self.files.import_latex()
        self.files.import_latex()                          # again: another note, the same picture
        self.assertEqual(self.opened, ["Test 1", "Test 1 2"])
        self.assertIn("![](images/my-cat.png)", self.store.read("Test 1"))
        self.assertEqual([path.name for path in (self.store.folder / "images").iterdir()], ["my-cat.png"])
        self.assertIn("\\odd", self.window.info_text)

    @unittest.skipUnless(sys.platform == "darwin" or shutil.which("pdftoppm"), "nothing to draw a PDF with")
    def test_a_pdf_picture(self):
        from fpdf import FPDF
        pdf = FPDF(unit="mm", format=(60, 30))
        pdf.add_page()
        pdf.line(5, 5, 50, 20)
        pdf.output(str(self.path.parent / "plot.pdf"))
        place, width = LatexFiles(self.path.parent, self.store).add_drawing("plot.pdf")
        self.assertEqual(place, "images/plot.png")
        self.assertAlmostEqual(width, 6, places=1)
        with Image.open(self.store.folder / place) as picture:
            self.assertGreater(picture.width, 1000)
        (self.path.parent / "bad.pdf").write_bytes(b"%PDF-1.4 cut off")
        self.assertIsNone(LatexFiles(self.path.parent, self.store).add_drawing("bad.pdf"))

    def test_no_project_or_no_file(self):
        self.files.import_latex()
        self.assertEqual(self.opened, [])
        self.files.import_path(self.home / "gone.tex")
        self.assertIn("gone.tex", self.window.errors[0])
        self.store.close()
        self.files.import_latex()
        self.assertEqual(self.window.errors[1], NO_PROJECT)

    def test_opening_a_tex_file_offers_it(self):
        self.window.confirm_answer = True
        self.files.open_path(self.path)
        self.assertEqual(self.opened, ["Test 1"])
        self.window.confirm_answer = False
        self.files.open_path(self.path)
        self.assertEqual(self.opened, ["Test 1"])
        self.assertEqual(self.files.workspace.active.text, self.path.read_text(encoding="utf-8"))

    def test_old_letters_and_another_bibliography(self):
        self.path.write_bytes("Café".encode("cp1252"))
        self.assertEqual(read_latex(self.path), "Café")
        self.path.write_bytes("Café".encode("utf-16"))
        self.assertEqual(read_latex(self.path), "Café")
        (self.path.parent / "refs.bib").write_text("new")
        (self.store.folder / "refs.bib").write_text("another note's")
        files = LatexFiles(self.path.parent, self.store)
        self.assertEqual([files.add_bibliography("refs.bib") for _ in range(2)], ["refs-2.bib"] * 2)
        self.assertEqual((self.store.folder / "refs.bib").read_text(), "another note's")
        self.assertFalse(files.has("a\0b"))


if __name__ == "__main__":
    unittest.main()
