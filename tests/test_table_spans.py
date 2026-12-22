"""Table cells across columns (\\multicolumn) and down rows (\\multirow), written as in
LaTeX, in every output: the preview, the PDF, the web page and the LaTeX file."""
import tempfile
import unittest
import warnings
from pathlib import Path

import pymupdf

from marklatex.exporters import EXPORTERS
from marklatex.exporters.html_renderer import table_html
from marklatex.markup.latex.table_spans import Cell, continuing, merged, read_cell, runs_of
from marklatex.markup.parser import parse
from marklatex.markup.rich_text import Table, to_runs
from marklatex.markup.table_layout import PAD, STOPS, lay_out
from tests.screen import ROOT

TABLE = r"""| \multicolumn{3}{c}{Results of the experiment} | | |
|---|:-:|--:|
| \multirow{2}{*}{Mass} | 1 kg | 9.8 N |
| | 2 kg | 19.6 N |
| \multicolumn{2}{l}{Total} | 29.4 N |
| a | b | c |
"""


class ReadingTest(unittest.TestCase):

    def test_a_cell_says_how_far_it_reaches(self):
        self.assertEqual(read_cell(r"\multicolumn{2}{|c|}{Results}"),
                         ("Results", 2, 1, "center", (True, True)))
        self.assertEqual(read_cell(r"\multirow{3}{*}{Mass}"), ("Mass", 1, 3, "", (False, False)))
        self.assertEqual(read_cell(r"\multicolumn{2}{r}{\multirow{2}{*}{$x^2$}}"),
                         ("$x^2$", 2, 2, "right", (False, False)))
        self.assertEqual(read_cell(r"\multirow[t]{2}{4em}{a \textbf{b}}"),
                         (r"a \textbf{b}", 1, 2, "", (False, False)))
        self.assertEqual(read_cell("plain"), ("plain", 1, 1, "", (False, False)))

    def test_the_places_under_a_cell_down_rows_are_passed_over(self):
        rows = [[r"\multicolumn{3}{c}{T}", "", ""], [r"\multirow{2}{*}{M}", "1", "2"], ["", "3", "4"]]
        cells = merged(rows, 3)
        self.assertEqual(cells[0], [Cell("T", 0, 3, 1, "center")])
        self.assertEqual(cells[1], [Cell("M", 0, 1, 2), Cell("1", 1), Cell("2", 2)])
        self.assertEqual(cells[2], [Cell("3", 1), Cell("4", 2)])
        self.assertEqual(continuing(cells, 1), {0})               # no line under M's first row
        self.assertEqual(continuing(cells, 2), set())

    def test_a_cell_never_reaches_past_the_table(self):
        cells = merged([[r"\multicolumn{5}{c}{wide}"], [r"\multirow{4}{*}{tall}", "x"]], 2)
        self.assertEqual((cells[0][0].columns, cells[1][0].rows), (2, 1))

    def test_runs_of_following_numbers(self):
        self.assertEqual(runs_of([0, 1, 3, 5, 6]), [(0, 1), (3, 3), (5, 6)])


class OutputsTest(unittest.TestCase):

    def test_the_web_page_has_colspan_and_rowspan(self):
        page = table_html(parse(TABLE)[0])
        self.assertIn('<th colspan="3" style="text-align: center;">Results of the experiment</th>', page)
        self.assertIn('<td rowspan="2">Mass</td>', page)
        self.assertIn("<tr>\n<td style=\"text-align: center;\">2 kg</td>", page)   # nothing for Mass's place
        self.assertNotIn("multicolumn", page)

    def test_a_table_without_them_is_written_as_before(self):
        page = table_html(parse("| a | b |\n|---|---|\n| 1 | 2 |\n")[0])
        self.assertEqual(page, "<table>\n<thead>\n<tr>\n<th>a</th>\n<th>b</th>\n</tr>\n</thead>\n"
                               "<tbody>\n<tr>\n<td>1</td>\n<td>2</td>\n</tr>\n</tbody>\n</table>")

    def test_the_latex_file_has_multicolumn_multirow_and_cline(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "t.tex"
            EXPORTERS["tex"].export("t", TABLE, folder, path)
            tex = path.read_text(encoding="utf-8")
        self.assertIn(r"\usepackage{multirow}", tex)
        self.assertIn(r"\multicolumn{3}{|c|}{\textbf{Results of the experiment}} \\ \hline", tex)
        self.assertIn(r"\multirow{2}{*}{Mass} & 1 kg & 9.8 N \\ \cline{2-3}", tex)
        self.assertIn("\n & 2 kg & 19.6 N \\\\ \\hline", tex)
        self.assertIn(r"\multicolumn{2}{|l|}{Total} & 29.4 N \\ \hline", tex)

    def test_the_pdf_draws_each_cell_once_across_its_columns(self):
        import pymupdf
        with tempfile.TemporaryDirectory() as folder, warnings.catch_warnings():
            warnings.simplefilter("ignore")
            path = Path(folder) / "t.pdf"
            EXPORTERS["pdf"].export("t", TABLE, folder, path)
            page = pymupdf.open(stream=path.read_bytes())[0]
            words = {word[4]: word[:4] for word in page.get_text("words")}
            lines = [item for drawing in page.get_drawings() for item in drawing["items"] if item[0] == "l"]
        title = words["Results"][1]
        self.assertEqual(round(words["experiment"][1]), round(title))       # on one line
        left, right = words["a"][0], words["c"][2]
        middle = (words["Results"][0] + words["experiment"][2]) / 2
        self.assertAlmostEqual(middle, (left + right) / 2, delta=8)          # in the middle of all 3
        mass = (words["Mass"][1] + words["Mass"][3]) / 2
        one, two = words["1"][1], words["2"][3]
        self.assertAlmostEqual(mass, (one + two) / 2, delta=2)               # in the middle of its rows
        under_first = [line for line in lines if words["1"][3] < line[1].y < words["2"][1]]
        self.assertTrue(under_first)
        self.assertTrue(all(min(line[1].x, line[2].x) > words["Mass"][2] for line in under_first))


class PreviewTest(unittest.TestCase):

    def table(self):
        return next(item for item in to_runs(TABLE) if isinstance(item, Table))

    def test_rows_with_merged_cells_have_their_own_tab_stops(self):
        runs, stops = lay_out(self.table(), 600, lambda text: 10 * len(text))
        lines, own = [], []
        line, tags = "", set()
        for run in runs:
            line += run.text
            tags |= {tag for tag in run.tags if tag.startswith(STOPS)}
            if run.text == "\n":
                lines.append(line)
                own.append(tags)
                line, tags = "", set()
        self.assertEqual(lines[0], "\tResults of the experiment\t\n")       # one cell, not three
        self.assertEqual(lines[2], "\t2 kg\t19.6 N\t\n")                       # Mass's place is passed over
        self.assertEqual(len(own[0]), 1)
        place, side = next(iter(own[0]))[len(STOPS):].split(",")[:2]
        self.assertEqual(side, "center")
        self.assertEqual(int(place), (stops[0] + stops[-2] - PAD) // 2)      # the middle of the table
        self.assertEqual(own[1], set())                                        # an ordinary row: the table's

    @unittest.skipIf(ROOT is None, "needs a screen")
    def test_the_preview_shows_the_title_in_the_middle(self):
        from marklatex.views.preview import Preview
        preview = Preview(ROOT)
        self.addCleanup(preview.destroy)
        preview.show_runs(to_runs(TABLE))
        preview.finish()
        text = preview.text
        self.assertIn("Results of the experiment", text.get("1.0", "end"))
        named = [name for name in text.tag_names() if name.startswith(STOPS)]
        self.assertTrue(named)
        self.assertTrue(all(text.tag_cget(name, "tabs") for name in named))


class FillTest(unittest.TestCase):
    TABLE = ("| \\rowcolor{gray} a | b |\n|:--|--:|\n| \\cellcolor[HTML]{FFD6D6} c | $x$ |\n"
             "| \\multicolumn{2}{c}{\\cellcolor{yellow} d} | |\n")

    def test_read(self):
        block = parse(self.TABLE)[0]
        cells = [cell for row in merged(block.rows, len(block.align)) for cell in row]
        self.assertEqual([(cell.text, cell.fill, cell.row_fill) for cell in cells if cell.text],
                         [("a", "", "pale gray"), ("b", "", ""), ("c", "#ffd6d6", ""), ("$x$", "", ""),
                          ("d", "pale yellow", "")])

    def test_every_output(self):
        with tempfile.TemporaryDirectory() as folder:
            for kind in ("pdf", "html", "tex"):
                EXPORTERS[kind].export("n", self.TABLE, Path(folder), Path(folder) / f"n.{kind}")
            html, tex = ((Path(folder) / f"n.{kind}").read_text(encoding="utf-8") for kind in ("html", "tex"))
            with pymupdf.open(Path(folder) / "n.pdf") as pdf:
                fills = {tuple(round(part * 255) for part in shape["fill"])
                         for shape in pdf[0].get_drawings() if shape.get("fill")}
        self.assertIn((255, 214, 214), fills)
        self.assertIn("background: #ffd6d6;", html)
        self.assertIn(r"\usepackage{colortbl}", tex)
        self.assertEqual((tex.count(r"\rowcolor{"), tex.count(r"\cellcolor{")), (1, 2))


if __name__ == "__main__":
    unittest.main()
