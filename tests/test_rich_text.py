import unittest

from markdown_notes.markup.rich_text import Run, backlink_runs, tab_stops, to_runs


class RichTextTest(unittest.TestCase):

    def test_heading_and_paragraph(self):
        self.assertEqual(to_runs("# Hi\n\nA **big** cat"), [
            Run("Hi\n", ("h1",)),
            Run("A ", ("p",)), Run("big", ("p", "bold")), Run(" cat", ("p",)),
            Run("\n", ("p",)),
        ])

    def test_lines_of_a_paragraph_join_up(self):
        self.assertEqual(to_runs("one\ntwo")[0], Run("one two", ("p",)))

    def test_lists_get_markers(self):
        runs = to_runs("1. eggs\n2. milk")
        self.assertEqual([run.text for run in runs], ["1.  ", "eggs", "\n", "2.  ", "milk", "\n"])

    def test_link_keeps_its_target(self):
        runs = to_runs("[Python](https://python.org)")
        self.assertEqual(runs[0], Run("Python", ("p", "link"), "https://python.org"))

    def test_small_headings(self):
        self.assertEqual(to_runs("##### tiny")[0].tags, ("h3",))

    def test_linked_from_line(self):
        runs = backlink_runs(["A", "B"])
        self.assertEqual([run.text for run in runs], ["Linked from:  ", "A", ",  ", "B", "\n"])
        self.assertEqual(runs[1].target, "note:A")
        self.assertEqual(backlink_runs([]), [])


    def test_a_table_has_a_tab_before_every_cell(self):
        runs = to_runs("| Name | Score |\n|---|--:|\n| Dara | 18 |\n| Sophea | 9 |")
        lines = "".join(run.text for run in runs).splitlines()
        self.assertEqual(lines, ["\tName\tScore\t", "\tDara\t18\t", "\tSophea\t9\t", ""])
        self.assertTrue(all("table:,right:0" in run.tags for run in runs[:-1]))
        self.assertEqual(runs[-1], Run("\n", ("gap",)))               # space after the table
        self.assertIn("th", runs[1].tags)                        # "Name": the header row
        self.assertIn("stripe", next(run for run in runs if run.text == "Sophea").tags)

    def test_each_table_gets_its_own_tag(self):
        runs = to_runs("| a |\n|---|\n\n| b |\n|:-:|")
        tags = {tag for run in runs for tag in run.tags if tag.startswith("table:")}
        self.assertEqual(tags, {"table::0", "table:center:1"})

    def test_tab_stops(self):
        rows = [["Name", "Score", "Day"], ["Dara", "18", "Monday"]]
        stops = tab_stops(rows, ["", "right", "center"], lambda words: 10 * len(words), gap=20, pad=5)
        # Name: 40 wide at 5.  Score: 50 wide at 65, its right side 115.
        # Day: 60 wide at 135, its middle 165.  The end: 135 + 60 + 5.
        self.assertEqual(stops, [5, "left", 115, "right", 165, "center", 200, "left"])

    def test_a_diagram_says_where_it_is_drawn(self):
        runs = to_runs("```mermaid\nA --> B\n```")
        self.assertEqual([run.tags for run in runs],
                         [("caption",), ("codeblock", "gap_above", "gap_below"), ("gap",)])

    def test_space_only_around_a_code_block_not_between_its_lines(self):
        runs = to_runs("```\none\ntwo\nthree\n```")
        self.assertEqual([(run.text, run.tags) for run in runs],
                         [("one\n", ("codeblock", "gap_above")), ("two\n", ("codeblock",)),
                          ("three\n", ("codeblock", "gap_below")), ("\n", ("gap",))])


if __name__ == "__main__":
    unittest.main()
