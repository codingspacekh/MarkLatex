"""A note made of other notes (includes.py): ![[Note]], \\input{} and \\include{}."""
import tempfile
import unittest
import warnings
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.markup.latex.includes import with_includes
from marklatex.markup.note import notes_in, read_note


def kinds(note):
    return [(block.kind, block.text) for block in note.blocks]


class IncludesTest(unittest.TestCase):

    def setUp(self):
        made = tempfile.TemporaryDirectory()
        self.addCleanup(made.cleanup)
        self.folder = Path(made.name)
        (self.folder / "Chapter 1.md").write_text("---\ntitle: Not this\n---\n## One\n\nFirst $x^2$.\n",
                                                  encoding="utf-8")
        (self.folder / "Chapter 2.md").write_text("## Two\n\nSecond.\n\n![[Book]]\n", encoding="utf-8")
        (self.folder / "intro.tex").write_text("\\section{Intro}\nSome \\textbf{bold}.\n", encoding="utf-8")

    def test_notes_go_in_where_they_are_named(self):
        text = "# Book\n\n\\input{intro}\n\n![[chapter 1]]\n\n\\include{Chapter 2}\n"
        note = read_note(text, "Book", self.folder)
        self.assertEqual(kinds(note)[:7], [("heading", "Book"), ("heading", "Intro"),
                                           ("paragraph", "Some **bold**."), ("heading", "One"),
                                           ("paragraph", "First $x^2$."), ("pagebreak", ""),
                                           ("heading", "Two")])
        self.assertEqual(note.title, "Book")                  # its own settings, not the chapter's
        self.assertEqual(note.blocks[-1].alert, "warning")    # Chapter 2 names the book: not again
        self.assertIn("already this note", note.blocks[-1].text)

    def test_what_stays_as_it_is(self):
        text = "![[Missing]]\n\n![[cat.png]]\n\n```\n![[Chapter 1]]\n```\n\nSee ![[Chapter 1]] here.\n"
        found = kinds(read_note(text, "Book", self.folder))
        self.assertEqual(found[0][0], "quote")
        self.assertIn("no note “Missing”", found[0][1])
        self.assertEqual(found[1:], [("paragraph", "![[cat.png]]"), ("code", "![[Chapter 1]]"),
                                     ("paragraph", "See ![[Chapter 1]] here.")])

    def test_without_a_folder_nothing_goes_in(self):
        self.assertEqual(kinds(read_note("![[Chapter 1]]\n", "Book")), [("paragraph", "![[Chapter 1]]")])

    def test_a_note_outside_the_folder_is_not_found(self):
        self.assertIsNone(notes_in(self.folder)("../secret"))
        self.assertEqual(notes_in(self.folder)("CHAPTER 2")[0], "Chapter 2")

    def test_never_deeper_than_eight(self):
        def find(name):
            number = int(name)
            return name, f"{number}\n\n![[{number + 1}]]\n"
        text = with_includes("![[1]]\n", find)
        self.assertIn("\n8\n", text)
        self.assertNotIn("\n9\n", text)

    def test_the_pdf_has_the_chapters(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            path = self.folder / "book.pdf"
            EXPORTERS["pdf"].export("Book", "# Book\n\n![[Chapter 1]]\n", self.folder, path)
            import pymupdf
            words = pymupdf.open(stream=path.read_bytes())[0].get_text()
        self.assertIn("One", words)
        self.assertIn("First", words)

    def test_a_book_of_contents_then_chapters_has_no_empty_page(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            path = self.folder / "book.pdf"
            book = "\\tableofcontents\n\n\\include{Chapter 1}\n\n\\newpage\n\nEnd.\n"
            EXPORTERS["pdf"].export("Book", book, self.folder, path)
            import pymupdf
            pages = [page.get_text() for page in pymupdf.open(stream=path.read_bytes())]
        self.assertEqual(len(pages), 3)                     # the contents, chapter 1, the end
        self.assertIn("Contents", pages[0])
        self.assertIn("First", pages[1])


if __name__ == "__main__":
    unittest.main()
