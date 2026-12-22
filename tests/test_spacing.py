"""Spaces set by numbers and names (markup/spacing.py), in the preview and every export."""
import tempfile
import unittest
from pathlib import Path

import pymupdf

from marklatex.exporters import EXPORTERS
from marklatex.markup.note import read_note
from marklatex.markup.parser import parse, parse_inline
from marklatex.markup.rich_text import Table, block_runs
from marklatex.markup.spacing import Length, evaluate, latex_length, lengths_in, spacing, with_lengths

NAMES = {"answer": "3cm", "big": "2*answer", "loop": "loop"}


def blocks(text):
    return read_note(text, "t").blocks


def exported(kind, text):
    """The text of the file a note is exported to; for a PDF, {word: (left, bottom) in mm}."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"t.{kind}"
        EXPORTERS[kind].export("t", text, Path(folder), path)
        if kind != "pdf":
            return path.read_text(encoding="utf-8")
        with pymupdf.open(path) as pdf:
            return {word[4]: (word[0] / 72 * 25.4, word[3] / 72 * 25.4)
                    for page in pdf for word in page.get_text("words")}


class LengthTest(unittest.TestCase):
    def test_lengths(self):
        for text, length in {"3cm": "30mm", "3 cm": "30mm", "2": "20mm", "1in": "25.4mm", "1.5em": "1.5em",
                             "answer": "30mm", "2*answer": "60mm", "2 answer": "60mm", "answer/2": "15mm",
                             "big + 5mm - 1em": "65mm+-1em", "50%": "50%", "line/4": "25%"}.items():
            self.assertEqual(str(evaluate(text, NAMES)), length, text)

    def test_not_lengths(self):
        for text in ("", "nope", "loop", "3cm*2cm", "2**3cm", "3 +", "1/0", "3kg", "* 2cm"):
            self.assertIsNone(evaluate(text, NAMES), text)

    def test_written_and_read_again(self):
        length = evaluate("3cm - 1em + 10%", {})
        self.assertEqual(Length.read(str(length)), length)
        self.assertEqual(length.css(), "calc(30mm + -1em + 10%)")
        self.assertEqual(length.latex(), r"\dimexpr 30mm+-1em+0.1\linewidth\relax")
        self.assertEqual(length.size(em=4, width=100), 36)
        self.assertEqual(Length(mm=-5).size(4, 100), 0)            # never less than nothing

    def test_worked_out_in_the_note(self):
        self.assertEqual(with_lengths("a {space 2*answer} b {space nope} {fill 4cm}", NAMES),
                         "a {space 60mm} b {space nope} {fill 4cm}")
        self.assertEqual(with_lengths("::: indent big\nx\n:::", NAMES), "::: indent 60mm\nx\n:::")

    def test_the_settings(self):
        said = spacing({"indent": "yes", "paragraph-gap": "0", "line-spacing": "1.5", "list-indent": "x"})
        self.assertEqual((said.indent, said.paragraph_gap, said.line, said.list_indent),
                         (Length(em=1.5), Length(), 1.5, None))
        self.assertEqual(spacing({"line-spacing": "wide"}), spacing({}))


class ReadingTest(unittest.TestCase):
    def test_code_and_formulas_are_left_alone(self):
        note = blocks("`{space 2}` and $x_{space 2}$ and {space 2}\n\n```\n{vspace 2}\n```")
        self.assertEqual(note[0].text, "`{space 2}` and $x_{space 2}$ and {space 20mm}")
        self.assertEqual(note[1].text, "{vspace 2}")

    def test_down_the_page(self):
        self.assertEqual([(block.kind, block.text or block.style) for block in blocks("a {vspace 1cm} b\nc")],
                         [("paragraph", "a"), ("space", "1cm"), ("paragraph", "b\nc")])
        note = blocks("1. one {vspace 1cm} more\n2. two")
        self.assertEqual((len(note), note[0].items), (1, ["one", "two"]))
        self.assertEqual([block.kind for block in note[0].nested[0]], ["space", "paragraph"])
        self.assertEqual([block.kind for block in blocks("> a {vspace 1cm} b")[0].blocks],
                         ["paragraph", "space", "paragraph"])

    def test_first_lines(self):
        note = blocks("---\nindent: 1cm\n---\nOne\n\n{noindent}Two\n\n- item\n\n> quote\n\n"
                      "::: indent 2cm\nIn\n:::")
        self.assertEqual([block.first for block in note], ["10mm", "", "", "", ""])
        self.assertEqual(note[1].text, "Two")
        self.assertEqual((note[4].style, note[4].blocks[0].first), ("20mm", "10mm"))
        self.assertEqual(blocks("{noindent}One")[0].text, "One")      # (no indent: nothing to do)

    def test_blocks_in_blocks(self):
        frame = parse("::: frame red\n::: center\nin\n:::\n:::\n\nafter")
        self.assertEqual([block.kind for block in frame], ["frame", "paragraph"])
        self.assertEqual(frame[0].blocks[0].kind, "placed")

    def test_latex(self):
        def words(text):
            return blocks(text)[0].text
        self.assertEqual(words(r"a\hspace{2cm}b \hfill c\,d"), "a{space 2cm}b {space}c{space 0.17em}d")
        self.assertEqual(words(r"\textbf{x}\hspace*{1cm}y"), "**x**{space 1cm}y")
        self.assertEqual([block.kind for block in blocks("a\n\n\\bigskip\n\nb")],
                         ["paragraph", "space", "paragraph"])
        note = read_note("\\setlength{\\parindent}{1cm}\n\\setlength{\\ans}{3cm}\n\nx\\hspace{2\\ans}y", "t")
        self.assertEqual((note.blocks[0].text, note.blocks[0].first), ("x{space 60mm}y", "10mm"))
        self.assertEqual(latex_length(r"0.5\linewidth"), "0.5*line")
        self.assertEqual(lengths_in(r"\doublespacing"), {"line-spacing": "1.65"})

    def test_latex_places(self):
        for name, side in (("center", "center"), ("flushright", "right")):
            note = blocks(f"\\begin{{{name}}}\nwords\n\\end{{{name}}}")
            self.assertEqual([(block.kind, block.style) for block in note], [("placed", side)])
        item = blocks("1. one\n\n   \\begin{center}\n   mid\n   \\end{center}\n2. two")
        self.assertEqual((len(item), item[0].nested[0][0].kind), (1, "placed"))

    def test_br(self):
        self.assertEqual([span.kind for span in parse_inline("a<br>b<br/>c")],
                         ["text", "break", "text", "break", "text"])


class PreviewTest(unittest.TestCase):
    def test_a_space_that_takes_what_is_left(self):
        runs = block_runs(blocks("1. Question {space} [2 marks]"))
        self.assertTrue(all("spread:1" in run.tags for run in runs[:-1]))   # its marker too (Tk)
        self.assertEqual([run.text for run in runs if "stretch" in run.tags], ["\t"])

    def test_not_a_tab_in_a_table(self):
        table = block_runs(blocks("| a {space} b |\n|---|\n| 1 |"))[0]
        self.assertIsInstance(table, Table)
        self.assertNotIn("\t", "".join(run.text for run in table.rows[0][0]))

    def test_where_lines_start(self):
        runs = block_runs(blocks("::: indent 1cm\n::: indent 5mm\nwords\n:::\n\n| a |\n|---|\n| 1 |\n:::"))
        self.assertIn("inside:10mm+5mm", runs[0].tags)
        self.assertEqual(next(run for run in runs if isinstance(run, Table)).inside, "10mm")

    def test_heading(self):
        runs = block_runs(blocks("# A {space 1cm} B"))
        self.assertEqual([run.text for run in runs], ["A ", " ", " B\n"])


class ExportTest(unittest.TestCase):
    NOTE = ("---\nindent: 1cm\nanswer: 3cm\n---\nOne {space answer}two {space} right\n\n{vspace answer}\n\n"
            "{noindent}Three\n\n::: center\nmiddle\n:::\n\n::: indent answer\n{noindent}inside\n:::")

    def test_pdf(self):
        at = exported("pdf", self.NOTE)
        left = at["Three"][0]
        self.assertAlmostEqual(at["One"][0], left + 10, delta=0.2)
        self.assertGreater(at["two"][0] - at["One"][0], 30)
        self.assertGreater(at["right"][0], 180)
        self.assertGreater(at["Three"][1] - at["One"][1], 30 + 6)
        self.assertAlmostEqual(at["inside"][0], left + 30, delta=0.2)
        self.assertTrue(95 < at["middle"][0] < 105)

    def test_pdf_changes_with_the_setting(self):
        near, far = (exported("pdf", f"---\ngap: {gap}\n---\na{{space gap}}b\n\n{{vspace gap}}\n\nc")
                     for gap in ("1cm", "4cm"))
        self.assertAlmostEqual(far["b"][0] - near["b"][0], 30, delta=0.2)
        self.assertAlmostEqual(far["c"][1] - near["c"][1], 30, delta=0.2)

    def test_pdf_with_small_text_keeps_its_centimetres(self):
        at = exported("pdf", "---\nfont-size: 9\n---\n{space 1cm}a\n\n{space 6cm}b")
        self.assertAlmostEqual(at["b"][0] - at["a"][0], 50, delta=0.2)

    def test_pdf_line_spacing_and_gaps(self):
        text = "one<br>two\n\nthree"
        usual = exported("pdf", text)
        wide = exported("pdf", "---\nline-spacing: 2\nparagraph-gap: 0\n---\n" + text)
        line, wide_line = (at["two"][1] - at["one"][1] for at in (usual, wide))
        self.assertAlmostEqual(wide_line, 2 * line, delta=0.2)
        self.assertAlmostEqual(wide["three"][1] - wide["two"][1], wide_line, delta=0.2)

    def test_pdf_list_indent(self):
        at = exported("pdf", "---\nlist-indent: 2cm\n---\nx\n\n- a\n  - b")
        self.assertAlmostEqual(at["a"][0] - at["x"][0], 20, delta=0.2)
        self.assertAlmostEqual(at["b"][0] - at["a"][0], 20, delta=0.2)

    def test_pdf_no_break_spaces_at_a_lines_start(self):
        at = exported("pdf", "a\n\n&nbsp;&nbsp;&nbsp;&nbsp;b")
        self.assertGreater(at["b"][0], at["a"][0] + 2)

    def test_web_page(self):
        page = exported("html", self.NOTE)
        for part in ('<span class="space" style="width: 30mm"></span>', '<span class="stretch"></span>',
                     '<div style="height: 30mm"></div>', '<div class="center">\n<p>middle</p>',
                     '<div style="margin-left: 30mm">\n<p>inside</p>'):
            self.assertIn(part, page)
        self.assertIn('<p style="text-indent: 10mm">', exported("html", "---\nindent: 1cm\n---\nwords"))
        self.assertIn("line-height: 2.4;", exported("html", "---\nline-spacing: 1.5\n---\nwords"))

    def test_latex(self):
        tex = exported("tex", self.NOTE)
        for part in (r"\hspace*{\firstlineindent}One \hspace*{30mm}two \hspace*{\fill} right",
                     r"\setlength{\firstlineindent}{10mm}", r"\vspace*{30mm}", "\n\nThree",
                     "\\begin{center}\nmiddle\n\\end{center}", r"\begin{adjustwidth}{30mm}{0pt}"):
            self.assertIn(part, tex)


if __name__ == "__main__":
    unittest.main()
