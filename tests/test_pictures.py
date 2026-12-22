"""Pictures with a width, side by side, and in a table's cells, in every output."""
import re
import tempfile
import unittest
from pathlib import Path

import pymupdf
from PIL import Image

from marklatex.exporters import EXPORTERS
from marklatex.exporters.pictures import picture_size, svg_size
from marklatex.markup.latex.text import with_latex_text
from marklatex.markup.parser import parse, parse_inline
from marklatex.markup.rich_text import PICTURE, Run, Table, block_runs
from marklatex.markup.table_layout import FITTED, lay_out

MM = 72 / 25.4


class PictureSizeTest(unittest.TestCase):
    def test_width_is_read(self):
        [cat, _, dog] = parse_inline("![a](a.png){width=45%} ![b](b.png){ width = \"4cm\" }")
        self.assertEqual((cat.width, dog.width), ("45%", "4cm"))
        self.assertEqual(parse_inline("![a](a.png)")[0].width, "")
        self.assertEqual(parse_inline("![a](a.png){width=wide}")[1].text, "{width=wide}")

    def test_own_size(self):
        self.assertEqual(svg_size('<svg width="96" height="48">'), (25.4, 12.7))
        self.assertEqual(svg_size('<svg viewBox="0 0 96 48">'), (25.4, 12.7))
        self.assertIsNone(svg_size("<svg>"))
        self.assertIsNone(picture_size(Path("no such.png")))


class PictureOutputTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        Image.new("RGB", (800, 400), "blue").save(self.folder / "a.png")
        Image.new("RGB", (96, 96), "red").save(self.folder / "b.png")

    def export(self, note, kind):
        path = self.folder / f"note.{kind}"
        EXPORTERS[kind].export("note", note, self.folder, path)
        return path

    def boxes(self, note):
        """Each picture's (left, top, width) in the PDF, mm."""
        with pymupdf.open(self.export(note, "pdf")) as pdf:
            found = [info["bbox"] for page in pdf for info in page.get_image_info()]
        return [(box[0] / MM, box[1] / MM, (box[2] - box[0]) / MM) for box in found]

    def test_pdf_side_by_side(self):
        [one, two] = self.boxes("![a](a.png){width=45%} ![a](a.png){width=45%}")
        self.assertAlmostEqual(one[1], two[1], places=1)
        self.assertGreater(two[0], one[0] + one[2] - 0.1)
        self.assertAlmostEqual(one[2], two[2], places=1)

    def test_pdf_widths(self):
        self.assertAlmostEqual(self.boxes("![a](a.png){width=4cm}")[0][2], 40, delta=0.2)
        self.assertAlmostEqual(self.boxes("![a](a.png)")[0][2], 105.8, delta=0.2)
        self.assertAlmostEqual(self.boxes("![b](b.png)")[0][2], 25.4, delta=0.2)      # its own size

    def test_pdf_table_and_grid(self):
        [cell] = self.boxes("| A | B |\n|---|---|\n| ![a](a.png){width=3cm} | words |")
        self.assertAlmostEqual(cell[2], 30, delta=0.2)
        for note in ("| ![a](a.png) | ![a](a.png) | ![a](a.png) |\n|---|---|---|\n| 1 | 2 | 3 |",
                     "::: grid 3\n- ![a](a.png)\n- ![a](a.png)\n- ![a](a.png)\n:::"):
            found = self.boxes(note)
            self.assertEqual(len(found), 3)
            self.assertLess(max(box[1] for box in found) - min(box[1] for box in found), 0.1)
            self.assertLess(max(left + width for left, _, width in found), 210)

    def test_pdf_missing_picture(self):
        with pymupdf.open(self.export("| A |\n|---|\n| ![gone](gone.png){width=3cm} |", "pdf")) as pdf:
            self.assertIn("[gone]", pdf[0].get_text())

    def test_web_page(self):
        path = self.export("![a](a.png){width=45%}\n\n| A |\n|---|\n| ![a](a.png){width=50%} |\n\n"
                           "::: grid 2\n- ![a](a.png){width=25%}\n- b ![a](a.png)\n:::", "html")
        page = path.read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'<img [^>]*?style="width: ([^"]*)"', page),
                         ["45%", "min(50vw, 380px)", "50%"])
        self.assertIn('class="grid pictures"', page)
        self.assertNotIn('src="a.png"', page)              # (each is in the page itself)

    def test_latex_file(self):
        written = self.export("![a](a.png){width=45%} ![a](a.png){width=4cm}\n\n"
                              "| A |\n|---|\n| ![b](b.png) |", "tex").read_text(encoding="utf-8")
        self.assertIn(r"\includegraphics[width=0.45\columnwidth", written)
        self.assertIn(r"\includegraphics[width=4cm", written)
        self.assertNotIn(r"\par\noindent\includegraphics", written)


class PicturePreviewTest(unittest.TestCase):
    def test_a_run_says_how_wide(self):
        run = next(run for run in block_runs(parse("![a](a.png){width=45%}")) if "image" in run.tags)
        self.assertIn(PICTURE + "45%", run.tags)

    def test_a_table_makes_its_pictures_smaller(self):
        def picture(run):
            return next((int(tag[len(FITTED):]) for tag in run.tags if tag.startswith(FITTED)), 400)
        rows = [[[Run("a", ("body", "image"), "a.png")], [Run("b", ("body", "image"), "b.png")]]]
        for plain in (False, True):
            runs, _ = lay_out(Table(rows, ["", ""], plain=plain), 500, lambda run: 8 * len(run.text)
                              if hasattr(run, "text") else 8 * len(run), None, picture)
            wide = [picture(run) for run in runs if "image" in run.tags]
            self.assertEqual(len(wide), 2)
            self.assertLess(sum(wide), 500)


class LatexPicturesTest(unittest.TestCase):
    def test_widths(self):
        for said, width in (("width=0.4\\textwidth", "{width=40%}"), ("width=\\linewidth", "{width=100%}"),
                            ("angle=90, width = 3.5cm", "{width=3.5cm}"), ("scale=0.5", "")):
            read = with_latex_text(rf"\includegraphics[{said}]{{a.png}}").strip()
            self.assertEqual(read, f"![](a.png){width}")

    def test_subfigures_side_by_side(self):
        one = ("\\begin{subfigure}[b]{0.45\\textwidth}\n\\includegraphics[width=\\textwidth]{a.png}\n"
               "\\caption{A}\n\\end{subfigure}")
        note = with_latex_text(f"\\begin{{figure}}\n{one}\\hfill\n{one}\n\\caption{{Both}}\n\\end{{figure}}")
        self.assertIn("::: grid 2\n- ![A](a.png){width=45%} \\\n  (a) A\n- ![A]", note)
        self.assertIn("(b) A", note)

    def test_subfloats(self):
        one = r"\subfloat[A]{\includegraphics[width=0.3\textwidth]{a.png}}"
        note = with_latex_text(f"\\begin{{figure}}\n{one}\\quad\n{one}\n{one}\n"
                               "\\caption{All}\n\\end{figure}")
        self.assertIn("::: grid 3", note)
        self.assertIn("(c) A", note)


if __name__ == "__main__":
    unittest.main()
