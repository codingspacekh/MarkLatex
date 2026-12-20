"""A logo in the header of every PDF page: the Logo button writes logo: in the
note's settings (format.set_setting), and the PDF draws it."""
import tempfile
import unittest
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.markup.format import set_setting
from marklatex.markup.front_matter import has_header

try:
    import pymupdf
except ImportError:
    pymupdf = None


class SetSettingTest(unittest.TestCase):

    def apply(self, text, start=0, end=0):
        change = set_setting(text, start, end, "logo", "images/logo.png")
        return text[:change.start] + change.new_text + text[change.end:], change.select

    def test_a_note_without_settings(self):
        text, select = self.apply("# Exam", 2, 6)
        self.assertEqual(text, "---\nlogo: images/logo.png\n---\n\n# Exam")
        self.assertEqual(text[select[0]:select[1]], "Exam")            # the same words still chosen

    def test_added_to_the_settings(self):
        text, _ = self.apply("---\ntitle: Exam\n---\nWords")
        self.assertEqual(text, "---\ntitle: Exam\nlogo: images/logo.png\n---\nWords")

    def test_an_old_logo_is_changed(self):
        text, select = self.apply("---\nlogo: old.png\nheader: A\n---\nWords", 40, 40)
        self.assertEqual(text, "---\nlogo: images/logo.png\nheader: A\n---\nWords")
        self.assertEqual(select, (40 + len("images/logo.png") - len("old.png"),) * 2)

    def test_a_logo_makes_a_header(self):
        self.assertTrue(has_header({"logo": "images/logo.png"}))


@unittest.skipIf(pymupdf is None, "pymupdf isn't installed")
class LogoPdfTest(unittest.TestCase):

    def export(self, settings: str) -> "pymupdf.Document":
        from PIL import Image
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        (Path(folder.name) / "images").mkdir()
        Image.new("RGB", (40, 40), "red").save(Path(folder.name) / "images" / "logo.png")
        path = Path(folder.name) / "note.pdf"
        EXPORTERS["pdf"].export("Note", f"---\n{settings}\n---\nPage one\n\n\\newpage\n\nPage two",
                                folder.name, path)
        document = pymupdf.open(stream=Path(path).read_bytes())
        self.addCleanup(document.close)
        return document

    def logos(self, page: "pymupdf.Page") -> list:
        return [info for info in page.get_image_info() if info["bbox"][1] < 40]   # in the header

    def test_a_logo_on_its_own_makes_a_header(self):
        document = self.export("logo: images/logo.png")
        self.assertEqual([len(self.logos(page)) for page in document], [1, 1])

    def test_with_words_and_an_empty_first_header(self):
        document = self.export("logo: images/logo.png\nheader: School\nfirst-header:")
        self.assertEqual([len(self.logos(page)) for page in document], [0, 1])   # not on page 1
        document = self.export("logo: images/logo.png\nheader: School\nfirst-header: Front page")
        self.assertEqual([len(self.logos(page)) for page in document], [1, 1])

    def test_a_missing_picture_is_left_out(self):
        document = self.export("logo: images/nothing.png\nheader: School")
        self.assertEqual([len(self.logos(page)) for page in document], [0, 0])


if __name__ == "__main__":
    unittest.main()
