"""A note's own fonts: font:, khmer-font: and [words]{font="..."} (markup/font_finder.py)."""
import shutil
import tempfile
import unittest
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.exporters.html_exporter import font_css
from marklatex.exporters.html_renderer import inline_html
from marklatex.markup.completion import suggest
from marklatex.markup.font_finder import APP_FONTS, find_font, fonts_named, key, missing_fonts, style_of
from marklatex.markup.note import NoteFonts, note_fonts, read_note
from marklatex.markup.parser import Span, parse, parse_inline
from marklatex.markup.rich_text import FONT, inline_runs
from marklatex.models.note_store import NoteStore
from marklatex.models.workspace import Workspace
from marklatex.presenters.export_presenter import ExportPresenter
from tests.fakes import FakeWindow

KHMER_NOTE = ('---\nfont: Source Sans 3\n---\n# ផ្នែក Part\n\n'
              'គណនា the limit, [សាលា]{font="Sora"} and [Sok]{font="Source Code Pro"}.\n')


class FolderTest(unittest.TestCase):
    """A notes folder with a fonts folder in it, holding a copy of an app font."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        (self.folder / "fonts").mkdir()
        shutil.copy(APP_FONTS / "SourceCodePro-Regular.ttf", self.folder / "fonts")


class FinderTest(FolderTest):

    def test_names(self):
        self.assertEqual(key("Khmer OS Battambang"), key("khmer-os  battambang"))
        self.assertEqual([style_of(words) for words in ("Regular", "Bold", "Italic", "Bold Italic")],
                         ["", "B", "I", "BI"])
        self.assertIsNone(style_of("Light"))                       # a weight we don't use

    def test_the_notes_fonts_folder_comes_first(self):
        font = find_font("source code pro", self.folder)
        self.assertIsNotNone(font)
        self.assertEqual(font.family, "Source Code Pro")
        self.assertEqual(font.file("B").parent, self.folder / "fonts")   # no bold: the regular one
        self.assertEqual(find_font("Kantumruy Pro").file("B").name, "KantumruyPro-Bold.ttf")
        self.assertIsNone(find_font("No Such Font At All", self.folder))

    def test_fonts_a_note_names(self):
        text = '[a]{font="Moul"} and [b]{font=Sora} and [c]{.red}'
        self.assertEqual(fonts_named({"font": "Georgia", "khmer-font": "Moul"}, parse(text)),
                         ["Georgia", "Moul", "Sora"])
        missing = missing_fonts("---\nfont: No Such Font At All\n---\n" + text, self.folder)
        self.assertEqual(missing[0], "No Such Font At All")
        self.assertNotIn("Sora", missing)                         # (one of the app's)


class CollectionTest(FolderTest):
    """A .ttc file: several fonts in one (the Mac's Palatino, Baskerville, Khmer MN)."""

    def setUp(self):
        super().setUp()
        from fontTools.ttLib import TTCollection, TTFont
        collection = TTCollection()
        collection.fonts = [TTFont(APP_FONTS / name) for name in
                            ("SourceSans3-Regular.ttf", "SourceSans3-Bold.ttf", "SourceSans3-It.ttf")]
        collection.save(self.folder / "fonts" / "Collected.ttc")

    def test_each_font_in_it_is_found(self):
        font = find_font("Source Sans 3", self.folder)
        self.assertEqual(font.file("B"), self.folder / "fonts" / "Collected.ttc")
        self.assertEqual([font.face(style) for style in ("", "B", "I", "BI")], [0, 1, 2, 1])

    def test_every_export_can_use_it(self):
        text = "---\nfont: Source Sans 3\n---\nSome **bold** and *italic* words"
        (self.folder / "out").mkdir()
        pdf = self.folder / "out" / "note.pdf"
        EXPORTERS["pdf"].export("Note", text, self.folder, pdf)
        self.assertIn(b"Bold", pdf.read_bytes())                    # the bold font, from inside it
        tex = self.folder / "out" / "note.tex"
        EXPORTERS["tex"].export("Note", text, self.folder, tex)
        self.assertIn("{Collected.ttc}[Path=./note-files/fonts/, FontIndex=0, BoldFont=Collected.ttc, "
                      "BoldFeatures={FontIndex=1}", tex.read_text(encoding="utf-8"))
        self.assertTrue((self.folder / "out" / "note-files" / "fonts" / "Collected.ttc").exists())
        css = font_css(read_note(text, "Note"), self.folder)[1]
        self.assertNotIn("base64", css)                              # a browser can't take a .ttc


class RulesTest(unittest.TestCase):
    """note.note_fonts: which font writes what, for every exporter."""

    def test_rules(self):
        self.assertEqual(note_fonts({}, False), NoteFonts("Source Sans 3", "Sora", ""))
        self.assertEqual(note_fonts({}, True), NoteFonts("Kantumruy Pro", "Kantumruy Pro", "Kantumruy Pro"))
        self.assertEqual(note_fonts({"font": "Georgia"}, False),
                         NoteFonts("Georgia", "Georgia", "", chosen=True))
        self.assertEqual(note_fonts({"font": "Georgia", "khmer-font": "Moul"}, True),
                         NoteFonts("Georgia", "Georgia", "Moul", split=True, chosen=True))
        self.assertEqual(note_fonts({"khmer-font": "Moul"}, True), NoteFonts("Moul", "Moul", "Moul"))
        nowhere = note_fonts({"font": "Nowhere"}, False, found=lambda name: False)
        self.assertEqual(nowhere.text, "Source Sans 3")                      # can't be found: as if not set

    def test_a_note_is_read_once(self):
        note = read_note("---\ntitle: Exam\nheader: ទំព័រ {page}\n---\n# Hi", "file name")
        self.assertEqual((note.title, note.khmer, note.blocks[0].text), ("Exam", True, "Hi"))   # Khmer header


class InlineTest(unittest.TestCase):

    def test_parse(self):
        self.assertEqual(parse_inline('A [សាលា]{font="Moul"} b')[1], Span("font", "សាលា", "Moul"))
        self.assertEqual(parse_inline("[Hi]{font=Georgia}")[0], Span("font", "Hi", "Georgia"))
        self.assertEqual(parse_inline("[Hi]{.red}")[0].kind, "badge")             # still a badge

    def test_preview_and_web_page(self):
        self.assertIn(FONT + "Moul", inline_runs('[សាលា]{font="Moul"}', "p")[0].tags)
        html = inline_html('[A]{font="Moul\'s"}')
        self.assertIn("font-family: 'Mouls', var(--fonts)", html)               # no quote to end it early


class ExportTest(FolderTest):

    def export(self, kind: str, text: str) -> Path:
        path = self.folder / f"note.{kind}"
        EXPORTERS[kind].export("note", text, self.folder, path)
        return path

    def page_fonts(self, text: str) -> str:
        """The names of the fonts the PDF's pages use (every font put in is kept in
        the file, used or not, so the file itself doesn't tell)."""
        try:
            import pymupdf
        except ImportError:
            self.skipTest("needs pymupdf")
        with pymupdf.open(stream=Path(self.export("pdf", text)).read_bytes()) as document:
            return " ".join(font[3] for page in document for font in page.get_fonts())

    def test_pdf_has_the_chosen_fonts(self):
        note = '---\nfont: Source Code Pro\n---\n# Hi\n\nWords and [these]{font="Sora"}.'
        used = self.page_fonts(note)
        self.assertIn("SourceCodePro", used)
        self.assertIn("Sora", used)
        self.assertNotIn("SourceSans3", used)                       # the usual font isn't used

    def test_pdf_khmer_letters_keep_their_font(self):
        used = self.page_fonts(KHMER_NOTE)
        self.assertIn("SourceSans3", used)                          # the Latin letters
        self.assertIn("KantumruyPro", used)                         # the Khmer ones
        self.assertIn("SourceCodePro", used)                        # [Sok]{font="Source Code Pro"}
        self.assertNotIn("DejaVu", used)        # Sora has no Khmer: សាលា is in the note's Khmer font

    def test_pdf_without_the_font(self):
        self.assertIn("SourceSans3", self.page_fonts("---\nfont: No Such Font At All\n---\nWords"))

    def test_web_page(self):
        note = "---\nfont: Source Code Pro\nkhmer-font: Moul\n---\nគណនា words"
        page = self.export("html", note).read_text(encoding="utf-8")
        self.assertIn("--fonts: 'Source Code Pro', 'Moul', system-ui", page)
        self.assertIn("@font-face { font-family: 'Source Code Pro'; src: url(data:font/ttf;base64,", page)
        links, css = font_css(read_note("Words", "note"), self.folder)
        self.assertEqual((links, css), ("", ""))                    # no fonts chosen: nothing

    def test_latex(self):
        tex = self.export("tex", KHMER_NOTE).read_text(encoding="utf-8")
        self.assertIn(r"\setmainfont{SourceSans3-Regular.ttf}[Path=./note-files/fonts/", tex)
        self.assertIn(r"\newfontfamily\khmerfont{KantumruyPro}", tex)
        self.assertIn(r"\section*{{\khmerfont ផ្នែក} Part}", tex)
        self.assertIn(r"\notefontA{សាលា}", tex)                     # its own font, not \khmerfont
        self.assertTrue((self.folder / "note-files" / "fonts" / "Sora-Bold.ttf").is_file())

    def test_latex_one_font(self):
        tex = self.export("tex", "---\nfont: Source Code Pro\n---\nWords").read_text(encoding="utf-8")
        self.assertIn(r"\setmainfont{SourceCodePro-Regular.ttf}", tex)
        self.assertNotIn("khmerfont", tex)


class SuggestTest(unittest.TestCase):
    FONTS = ("Battambang", "Georgia", "Moul")

    def labels(self, text: str) -> list[str]:
        found = suggest(text, len(text), True, self.FONTS)
        return [] if found is None else [item.label for item in found.items]

    def test_fonts(self):
        self.assertEqual(self.labels("---\nfont: Ge"), ["Georgia"])
        self.assertEqual(self.labels("---\nkhmer-font: "), ["Battambang", "Moul", "Georgia"])    # Khmer first
        self.assertEqual(self.labels('A [x]{font="M'), ["Moul"])
        self.assertEqual(self.labels("A [x]{f"), ["font"])


class MissingFontTest(FolderTest):

    def test_told_after_a_pdf(self):
        workspace, window = Workspace(), FakeWindow()
        workspace.open("A", "---\nfont: No Such Font At All\n---\nWords")
        window.export_path = self.folder / "a.pdf"
        ExportPresenter(workspace, NoteStore(self.folder), window).export("pdf")
        self.assertEqual(getattr(window, "info", None), "Fonts not found")


if __name__ == "__main__":
    unittest.main()
