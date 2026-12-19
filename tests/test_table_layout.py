import unittest

from markdown_notes.markup.rich_text import Run, to_runs
from markdown_notes.markup.table_layout import (
    GAP,
    PAD,
    column_widths,
    grid_rows,
    grid_widths,
    lay_out,
    run_size,
    tab_stops,
    wrap,
)


def measure(text):
    return 10 * len(text)                    # pretend every letter is 10 pixels wide


def table(text):
    return to_runs(text)[0]


def lines(runs):
    """The text of the laid out table, one string per line, cells split up."""
    return [line.split("\t")[1:-1] for line in "".join(run.text for run in runs).splitlines()]


NOTES = "| Name | Notes |\n|---|---|\n| Dara | came early and asked good things |"


class TableLayoutTest(unittest.TestCase):

    def test_a_table_that_fits_stays_on_one_line_a_row(self):
        runs, stops = lay_out(table(NOTES), None, measure)
        self.assertEqual(lines(runs), [["Name", "Notes"], ["Dara", "came early and asked good things"]])
        self.assertEqual(stops, tab_stops([40, 320], ["", ""]))

    def test_a_long_cell_takes_more_lines_when_room_is_short(self):
        runs, stops = lay_out(table(NOTES), 250, measure)
        self.assertEqual(lines(runs), [["Name", "Notes"], ["Dara", "came early and"],
                                       ["", "asked good"], ["", "things"]])
        self.assertLessEqual(stops[-2], 250)                      # the table's right side

    def test_a_word_too_long_for_its_column_is_cut(self):
        runs, _ = lay_out(table("| a |\n|---|\n| abcdefghij |"), 2 * PAD + 40, measure)
        self.assertEqual(lines(runs), [["a"], ["abcd"], ["efgh"], ["ij"]])

    def test_bold_stays_bold_on_the_next_line(self):
        cell = [Run("one ", ("td",)), Run("two three", ("td", "bold"))]
        self.assertEqual(wrap(cell, 70, run_size(measure)),
                         [[Run("one ", ("td",)), Run("two", ("td", "bold"))], [Run("three", ("td", "bold"))]])

    def test_rows_are_shaded_and_spaced(self):
        runs, _ = lay_out(table("| a |\n|---|\n| 1 |\n| 2 |"), None, measure)
        tags = {run.text: run.tags for run in runs if run.text.strip()}
        self.assertEqual(tags["a"], ("th", "row_top", "row_bottom"))
        self.assertEqual(tags["1"], ("td", "row_top", "row_bottom"))
        self.assertEqual(tags["2"], ("td", "stripe", "row_top", "row_bottom"))   # every 2nd row

    def test_column_widths(self):
        natural, least = [40, 300], [40, 60]
        self.assertEqual(column_widths(natural, least, None), [40, 300])   # any width is fine
        self.assertEqual(column_widths(natural, least, 400), [40, 300])    # it fits
        self.assertEqual(column_widths(natural, least, 200), [40, 160])    # the long one gives way
        self.assertEqual(column_widths(natural, least, 50), [25, 25])      # even the words don't fit

    def test_a_very_long_word_does_not_squeeze_the_other_columns(self):
        # Two short columns, and one with a web address: one 500 pixel "word".
        self.assertEqual(column_widths([70, 90, 500], [70, 90, 500], 400), [70, 90, 240])

    def test_tab_stops(self):
        # Name: 40 wide, at PAD.  Score: 50 wide, right side.  Day: 60 wide, middle.
        stops = tab_stops([40, 50, 60], ["", "right", "center"])
        x2 = PAD + 40 + GAP
        x3 = x2 + 50 + GAP
        self.assertEqual(stops, [PAD, "left", x2 + 50, "right", x3 + 30, "center", x3 + 60 + PAD, "left"])


class FormulaInTableTest(unittest.TestCase):
    """A formula is a picture: measure_math says how wide, and it is never cut."""

    def test_a_formula_is_measured_by_its_picture(self):
        _, stops = lay_out(table("| a |\n|---|\n| $\\frac{\\pi}{6}$ |"), None, measure, lambda latex: 30)
        self.assertEqual(stops, [PAD, "left", PAD + 30 + PAD, "left"])   # 30 wide, not 10 a letter

    def test_a_formula_is_never_cut_or_split(self):
        cell = [Run("x ", ("td",)), Run(r"\frac{a b}{c}", ("td", "math")), Run(" y", ("td",))]
        lines = wrap(cell, 25, run_size(measure, lambda latex: 40))
        self.assertIn([Run(r"\frac{a b}{c}", ("td", "math"))], lines)   # whole, on a line of its own


if __name__ == "__main__":
    unittest.main()


class GridWidthsTest(unittest.TestCase):
    def test_equal_shares(self):
        self.assertEqual(grid_widths([10, 20, 30], 300), [100, 100, 100])

    def test_a_wide_column_keeps_its_width(self):
        self.assertEqual(grid_widths([10, 10, 10, 150], 300), [50, 50, 50, 150])

    def test_too_wide_gives_none(self):
        self.assertIsNone(grid_widths([200, 200], 300))

    def test_answers_go_on_fewer_rows_when_narrow(self):
        cells = ["A", "B", "C", "D", "E", ""]
        self.assertEqual(grid_rows(cells, [10] * 6, 100, 10, 5, ""), [["A", "B", "C", "D", "E"]])
        self.assertEqual(grid_rows(cells, [30] * 6, 100, 5, 5, ""), [["A", "B", "C"], ["D", "E", ""]])
        self.assertEqual(grid_rows(cells, [90] * 6, 100, 5, 5, ""), [["A"], ["B"], ["C"], ["D"], ["E"]])
