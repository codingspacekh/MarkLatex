"""Marks inside a line (~~struck~~, H~2~O, x^2^, ==marked==, <kbd>), footnotes,
checkboxes, definition lists, and list numbers that skip: in every part of the app."""
import tempfile
import unittest
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.exporters.latex_exporter import LatexWriter
from marklatex.markup.html_renderer import to_html
from marklatex.markup.note import read_note
from marklatex.markup.numbering import list_marker
from marklatex.markup.parser import parse, parse_inline, task
from marklatex.markup.rich_text import to_runs

NOTE = """Water is H~2~O and $E = mc^2$ is x^2^ too.[^why] ~~Old~~ ==new== <kbd>Ctrl</kbd>

- [ ] to do
- [x] done

1. first
7. seventh

Catalyst
: speeds up a reaction.
: is not used up.

[^why]: Because **it is**.
"""


def kinds(text):
    return [(span.kind, span.text) for span in parse_inline(text)]


class ReadTest(unittest.TestCase):

    def test_marks(self):
        self.assertEqual(kinds("H~2~O"), [("text", "H"), ("sub", "2"), ("text", "O")])
        self.assertEqual(kinds("x^2^"), [("text", "x"), ("sup", "2")])
        self.assertEqual(kinds("~~gone~~"), [("strike", "gone")])
        self.assertEqual(kinds("==this=="), [("mark", "this")])
        self.assertEqual(kinds("<kbd>Ctrl</kbd>"), [("kbd", "Ctrl")])

    def test_what_stays_words(self):
        for text in ("about ~5 people", "x^2 and y^2", "a == b", "C~ 2 ~"):
            with self.subTest(text=text):
                self.assertEqual(kinds(text), [("text", text)])

    def test_footnotes_are_numbered_in_order_and_collected_at_the_end(self):
        blocks = parse("B[^b] then A[^a], B again[^b].\n\n[^a]: Alpha\n  goes on.\n[^b]: Beta\n[^c]: unused")
        self.assertEqual(blocks[0].text, "B[^1] then A[^2], B again[^1].")
        self.assertEqual((blocks[-1].kind, blocks[-1].items), ("footnotes", ["Beta", "Alpha goes on."]))

    def test_footnotes_in_code_are_code(self):
        blocks = parse("```\n[^a]: not a note\n```\n\nText[^a]")
        self.assertEqual(blocks[0].text, "[^a]: not a note")
        self.assertNotIn("footnotes", [block.kind for block in blocks])

    def test_checkboxes(self):
        self.assertEqual(task("[ ] to do"), (False, "to do"))
        self.assertEqual(task("[x] done"), (True, "done"))
        self.assertEqual(task("plain"), (None, "plain"))

    def test_definitions(self):
        block = next(block for block in parse(NOTE) if block.kind == "definitions")
        self.assertEqual(block.rows, [["Catalyst", "speeds up a reaction."], ["", "is not used up."]])

    def test_numbers_that_skip_are_kept(self):
        jumps, = [block for block in parse("1. a\n7. b\n12. c")]
        self.assertEqual([list_marker(jumps, n) for n in (1, 2, 3)], ["1.", "7.", "12."])
        steady, = parse("1. a\n1. b\n1. c")                  # Markdown counts these 1 2 3
        self.assertEqual([list_marker(steady, n) for n in (1, 2, 3)], ["1.", "2.", "3."])


class OutputTest(unittest.TestCase):

    def test_web_page(self):
        html = to_html(NOTE)
        for part in ("H<sub>2</sub>O", "x<sup>2</sup>", "<del>Old</del>", "<mark>new</mark>",
                     "<kbd>Ctrl</kbd>", '<a href="#fn-1" id="fnref-1">1</a>',
                     '<li id="fn-1">Because <strong>it is</strong>.',
                     'type="checkbox" class="task-list-item-checkbox" disabled checked',
                     '<li value="7">seventh</li>', "<dt>Catalyst</dt>", "<dd>is not used up.</dd>"):
            with self.subTest(part=part):
                self.assertIn(part, html)

    def test_preview(self):
        runs = to_runs(NOTE)
        pairs = [(run.text, run.tags) for run in runs if not hasattr(run, "rows")]
        self.assertIn(("2", ("p", "sub")), pairs)                # H~2~O
        self.assertIn(("2", ("p", "sup")), pairs)                # x^2^
        tags = dict(pairs)
        self.assertIn("strike", tags["Old"])
        self.assertIn("☐  ", tags)
        self.assertIn("7.  ", tags)
        self.assertIn("1.  ", tags)                       # the footnote's number at the end
        self.assertIn("dd", tags["speeds up a reaction."])

    def test_latex(self):
        writer = LatexWriter(Path("."), Path("note.tex"))
        latex = writer.document(read_note(NOTE, "Note"))
        for part in (r"H\textsubscript{2}O", r"\sout{Old}", r"\footnote{Because \textbf{it is}.}",
                     r"\item[$\square$] to do", r"\item[7.] seventh", r"\item[Catalyst]",
                     r"\usepackage[normalem]{ulem}"):
            with self.subTest(part=part):
                self.assertIn(part, latex)

    def test_pdf(self):
        try:
            import pymupdf
        except ImportError:
            self.skipTest("pymupdf reads the PDF back")
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "note.pdf"
        EXPORTERS["pdf"].export("Note", NOTE, folder.name, path)
        text = pymupdf.open(stream=Path(path).read_bytes())[0].get_text()
        for part in ("☐", "☑", "7.", "Catalyst", "Because", "Ctrl"):
            with self.subTest(part=part):
                self.assertIn(part, text)


if __name__ == "__main__":
    unittest.main()
