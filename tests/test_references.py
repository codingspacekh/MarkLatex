"""\\ref{..} and \\eqref{..} to a note's equations, and its table of contents ([TOC]):
markup/latex/references.py, and how each export writes them."""
import tempfile
import unittest
from pathlib import Path

import pymupdf

from marklatex.exporters import EXPORTERS
from marklatex.exporters.html_renderer import to_html
from marklatex.markup.latex.references import heading_id
from marklatex.markup.parser import parse
from marklatex.markup.rich_text import block_runs

EQUATIONS = r"""\begin{equation} E = mc^2 \label{energy} \end{equation}

$$ F = ma \tag{N2}\label{newton} $$

\begin{equation} p = mv \end{equation}
"""

CONTENTS = """# Title

[TOC]

## Motion

### Speed

#### Too deep to list

## Energy
"""


def text_of(note: str) -> str:
    return " ".join(block.text for block in parse(note) if block.kind == "paragraph")


class ReferencesTest(unittest.TestCase):

    def test_eqref_and_ref(self):
        words = text_of(EQUATIONS + "\nBy \\eqref{energy}, equation \\ref{energy} and \\eqref{newton}.")
        self.assertEqual(words, "By (1), equation 1 and (N2).")

    def test_the_labels_are_taken_out_of_the_formulas(self):
        formulas = [block for block in parse(EQUATIONS) if block.kind == "math"]
        self.assertEqual([(block.text, block.number, block.label) for block in formulas],
                         [("E = mc^2", "1", "energy"), ("F = ma", "N2", "newton"), ("p = mv", "2", "")])

    def test_a_reference_before_its_equation(self):
        self.assertEqual(text_of("See \\eqref{energy} below.\n\n" + EQUATIONS), "See (1) below.")

    def test_a_label_no_equation_has(self):
        self.assertEqual(text_of(EQUATIONS + "\nSee \\ref{missing}."), "See ??.")

    def test_in_a_formula_and_a_footnote(self):
        blocks = parse(EQUATIONS + "\nSo $\\eqref{energy}$ holds.[^1]\n\n[^1]: From \\eqref{energy}.")
        self.assertIn("$(1)$", text_of(EQUATIONS + "\nSo $\\eqref{energy}$ holds."))
        footnotes = next(block for block in blocks if block.kind == "footnotes")
        self.assertEqual(footnotes.items, ["From (1)."])

    def test_code_is_left_alone(self):
        note = EQUATIONS + "\nWrite `\\eqref{energy}` for (1).\n\n```\n\\eqref{energy}\n```\n"
        self.assertIn("`\\eqref{energy}`", text_of(note))
        code = next(block for block in parse(note) if block.kind == "code")
        self.assertEqual(code.text, "\\eqref{energy}")


class ContentsTest(unittest.TestCase):

    def test_the_headings_after_it(self):
        toc = next(block for block in parse(CONTENTS) if block.kind == "toc")
        self.assertEqual(toc.rows, [["2", "Motion"], ["3", "Speed"], ["2", "Energy"]])

    def test_toc_in_any_case_but_alone_on_its_line(self):
        self.assertTrue(any(block.kind == "toc" for block in parse("[toc]\n\n# A")))
        self.assertFalse(any(block.kind == "toc" for block in parse("See [TOC] here.\n\n# A")))

    def test_preview(self):
        words = "".join(run.text for run in block_runs(parse(CONTENTS)) if hasattr(run, "text"))
        self.assertIn("Contents\nMotion\n      Speed\nEnergy\n", words)

    def test_web_page_links_to_the_headings(self):
        page = to_html(CONTENTS)
        self.assertIn('<a href="#motion">Motion</a>', page)
        self.assertIn('<h2 id="motion">Motion</h2>', page)
        self.assertEqual(heading_id("Newton's *laws* of $F=ma$"), "newton-s-laws-of-f-ma")

    def test_latex(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "note.tex"
            EXPORTERS["tex"].export("Note", CONTENTS, folder, path)
            latex = path.read_text(encoding="utf-8")
        self.assertIn("\\tableofcontents", latex)
        self.assertIn("\\subsection*{Motion}\n\\addcontentsline{toc}{subsection}{Motion}", latex)
        self.assertNotIn("{section}{Title}", latex)            # above the contents: not in it
        self.assertNotIn("{Too deep to list}\n\\addcontentsline", latex)

    def test_pdf(self):
        try:
            import pymupdf
        except ImportError:
            self.skipTest("pymupdf reads the PDF back")
        note = "---\npage-start: 5\ncolumns: 2\nfooter: {page}\n---\n" + CONTENTS.replace(
            "## Energy", "\\newpage\n\n## Energy")                     # the contents: page 5
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "note.pdf"
            EXPORTERS["pdf"].export("Note", note, folder, path)
            document = pymupdf.open(stream=path.read_bytes(), filetype="pdf")   # (Windows: not left open)
            first = document[0].get_text()
            outline = document.get_toc()
            links = [link["page"] for link in document[0].get_links()]
        self.assertIn("Contents", first)
        self.assertRegex(first, r"Motion[ .]*\n?6")                  # its page, as the footer
        self.assertRegex(first, r"Energy[ .]*\n?7")                  # writes it
        self.assertNotIn("Too deep", first.split("Contents")[1].split("Motion\n")[0])
        self.assertIn([3, "Speed", 2], outline)                # the PDF's outline, at its side
        self.assertEqual(sorted(set(links)), [1, 2])           # each line links to its page


NAMED = r"""## Waves {#sec:w}

Figure: One {#fig:a}

Figure: Two {#fig:b}

> [!NOTE] Theorem 3 (Name) {#thm:n}
> Words

\begin{equation} x \label{e} \end{equation}

"""


class KindsOfReferenceTest(unittest.TestCase):
    def last(self, words: str, settings: str = "---\nsection-numbers: yes\n---\n") -> str:
        return parse(settings + NAMED + words)[-1].text.replace("\u00a0", " ")

    def test_words_and_numbers(self):
        for written, shown in {
            r"\autoref{fig:a}, \autoref{sec:w}, \autoref{e}": "Figure 1, section 1, Equation 1",
            r"\cref{fig:a}, \cref{e}, \cref{sec:w}, \cref{thm:n}": "fig. 1, eq. (1), section 1, theorem 3",
            r"\Cref{fig:a}, \Cref{e}": "Figure 1, Equation (1)",
            r"\cref{fig:a,fig:b}, \cref{fig:a,e}": "figs. 1 and 2, fig. 1 and eq. (1)",
            r"\nameref{sec:w}, \ref{thm:n}, \cref{none}": "Waves, 3, ??",
        }.items():
            with self.subTest(written):
                self.assertEqual(self.last(written), shown)

    def test_page_numbers(self):
        note = ("On page \\pageref{fig:b}, \\pageref{sec:w}.\n\n\\newpage\n\n"
                + NAMED.replace("Figure: Two", "\\newpage\n\nFigure: Two"))
        with tempfile.TemporaryDirectory() as folder:
            for kind in ("pdf", "html", "tex"):
                EXPORTERS[kind].export("n", note, Path(folder), Path(folder) / f"n.{kind}")
            html, tex = ((Path(folder) / f"n.{kind}").read_text(encoding="utf-8") for kind in ("html", "tex"))
            with pymupdf.open(Path(folder) / "n.pdf") as pdf:
                self.assertIn("On page 3, 2.", pdf[0].get_text())
        self.assertIn('<a href="#to-fig-b">Figure\u00a02</a>', html)
        self.assertIn('id="to-fig-b"', html)
        self.assertIn(r"\pageref{to-fig-b}", tex)
        self.assertIn(r"\label{to-fig-b}", tex)


if __name__ == "__main__":
    unittest.main()
