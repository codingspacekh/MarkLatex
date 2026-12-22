"""align: justify and hyphenate: yes (hyphenation.py, and the PDF's lines)."""
import tempfile
import unittest
import warnings
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.exporters.pdf.words import Piece, spread
from marklatex.markup.front_matter import hyphenates, justified
from marklatex.markup.hyphenation import hyphenated, places

TEXT = ("Electromagnetic radiation is a self-propagating wave of the electromagnetic field, characterised "
        "by its frequency and wavelength. Maxwell's equations, formulated in the nineteenth century, unified "
        "electricity, magnetism and optics into a single theoretical framework.\n")


class HyphenationTest(unittest.TestCase):

    def test_tex_breaks(self):
        self.assertEqual(hyphenated("hyphenation"), "hy-phen-ation")
        self.assertEqual(hyphenated("electromagnetic"), "elec-tro-mag-netic")
        self.assertEqual(hyphenated("Mathematics"), "Math-e-mat-ics")
        self.assertEqual(hyphenated("associate"), "as-so-ciate")        # written out in the file
        self.assertEqual(places("table"), (2,))                         # 2 letters before, 3 after
        self.assertEqual(places("word"), ())                            # too short
        self.assertEqual(places("x2y-z"), ())                           # not just letters

    def test_settings(self):
        self.assertTrue(justified({"align": "justify"}))
        self.assertTrue(hyphenates({"align": "justify"}))
        self.assertFalse(hyphenates({"align": "justify", "hyphenate": "no"}))
        self.assertTrue(hyphenates({"hyphenate": "yes"}))
        self.assertFalse(justified({}) or hyphenates({}))

    def test_spread_shares_what_is_left_among_the_spaces(self):
        line = [Piece(10, 2, 3, 1, "a"), Piece(10, 2, 3, 1, "b"), Piece(10, 2, 3, 1, "c")]
        wide = spread(line, 40)
        self.assertEqual([piece.space for piece in wide], [5, 5, 2])
        self.assertIs(spread(line, 80), line)                           # much too short: left as it is


class PdfTest(unittest.TestCase):

    def lines(self, settings):
        import pymupdf
        with tempfile.TemporaryDirectory() as folder, warnings.catch_warnings():
            warnings.simplefilter("ignore")
            path = Path(folder) / "note.pdf"
            text = (f"---\n{settings}\ncolumns: 2\n---\n" if settings else "---\ncolumns: 2\n---\n") + TEXT
            EXPORTERS["pdf"].export("note", text, folder, path)
            page = pymupdf.open(stream=path.read_bytes())[0]
            found: dict[float, list] = {}
            for word in page.get_text("words"):
                found.setdefault(round(word[3], 1), []).append(word)
        return [sorted(words) for _, words in sorted(found.items())]

    def test_justified_lines_reach_the_column_edge(self):
        lines = self.lines("align: justify")
        rights = [line[-1][2] for line in lines[:-1]]
        self.assertLess(max(rights) - min(rights), 0.6)                 # every line but the last
        self.assertLess(lines[-1][-1][2], max(rights) - 5)              # the last stays short
        self.assertTrue(any(line[-1][4].endswith("-") and line[-1][4] != "self-propagating"
                            for line in lines))                         # some word broken
        plain = self.lines("")
        self.assertGreater(max(line[-1][2] for line in plain) - min(line[-1][2] for line in plain[:-1]), 3)
        self.assertFalse(any(line[-1][4].endswith("-") for line in plain))

    def test_web_page_and_latex(self):
        with tempfile.TemporaryDirectory() as folder:
            text = "---\nalign: justify\n---\nWords.\n"
            EXPORTERS["html"].export("n", text, folder, Path(folder) / "n.html")
            page = (Path(folder) / "n.html").read_text(encoding="utf-8")
            self.assertIn("p, li, dd { text-align: justify; hyphens: auto; -webkit-hyphens: auto; }", page)
            EXPORTERS["tex"].export("n", "---\nalign: left\nhyphenate: no\n---\nWords.\n", folder,
                                    Path(folder) / "n.tex")
            tex = (Path(folder) / "n.tex").read_text(encoding="utf-8")
            self.assertIn(r"\AtBeginDocument{\raggedright}", tex)
            self.assertIn(r"\hyphenpenalty=10000", tex)


if __name__ == "__main__":
    unittest.main()
