import unittest

from marklatex.markup.rich_text import Run, backlink_runs, to_runs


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


    def test_a_table_waits_to_be_laid_out(self):
        [table, gap] = to_runs("| Name | Score |\n|---|--:|\n| **Dara** | 18 |")
        self.assertEqual(table.align, ["", "right"])
        self.assertEqual(table.rows, [[[Run("Name", ("th",))], [Run("Score", ("th",))]],
                                      [[Run("Dara", ("td", "bold"))], [Run("18", ("td",))]]])
        self.assertEqual(gap, Run("\n", ("gap",)))                  # space after the table

    def test_a_diagram_says_where_it_is_drawn(self):
        runs = to_runs("```mermaid\nA --> B\n```")
        self.assertEqual([run.tags for run in runs],
                         [("caption",), ("codeblock", "gap_above", "gap_below"), ("gap",)])

    def test_formulas(self):
        self.assertIn(Run("x^2", ("p", "math")), to_runs("Then $x^2$ here"))
        self.assertEqual(to_runs("$$\nx^2\n$$"), [Run("x^2", ("math_block",)), Run("\n", ("math_block",))])
        self.assertEqual(to_runs("# Area $\\pi r^2$"),
                         [Run("Area ", ("h1",)), Run("\\pi r^2", ("h1", "math")), Run("\n", ("h1",))])

    def test_a_numbered_equation(self):                   # the number goes after a tab
        self.assertEqual(to_runs("\\begin{equation}\nx^2\n\\end{equation}"),
                         [Run("x^2", ("equation", "math_block")), Run("\t(1)", ("equation",)),
                          Run("\n", ("equation",))])

    def test_space_only_around_a_code_block_not_between_its_lines(self):
        runs = to_runs("```\none\ntwo\nthree\n```")
        self.assertEqual([(run.text, run.tags) for run in runs],
                         [("one\n", ("codeblock", "gap_above")), ("two\n", ("codeblock",)),
                          ("three\n", ("codeblock", "gap_below")), ("\n", ("gap",))])


class NestedListRunsTest(unittest.TestCase):

    def test_each_level_moves_in_with_its_own_bullet(self):
        runs = to_runs("- a\n  - b\n    - c")
        self.assertEqual([(r.text, r.tags) for r in runs if "marker" in r.tags],
                         [("•  ", ("li", "marker", "lists:•")), ("◦  ", ("li", "marker", "lists:•/•")),
                          ("▪  ", ("li", "marker", "lists:•/•/•"))])

    def test_the_tag_has_each_kind_of_marker_once(self):
        items = "\n".join(f"{number}. item" for number in range(1, 13))
        self.assertEqual(to_runs(items + "\n    a) in it")[-1].tags, ("li", "lists:0.|00./a)"))


class HeadingCodeTest(unittest.TestCase):

    def test_code_in_a_heading_stays_code(self):
        self.assertEqual(to_runs("## P1 Proof `Wk 1-3`"),
                         [Run("P1 Proof ", ("h2",)), Run("Wk 1-3", ("h2", "h2_code")), Run("\n", ("h2",))])


class PunctuationTest(unittest.TestCase):

    def test_a_comma_after_a_formula_goes_into_it(self):
        self.assertEqual(to_runs("in $[0, 1]$, then $x$.")[:4],
                         [Run("in ", ("p",)), Run("[0, 1],", ("p", "math")), Run(" then ", ("p",)),
                          Run("x.", ("p", "math"))])

    def test_only_punctuation_that_touches_it(self):
        runs = to_runs("$x$ , and $y$**,**")
        self.assertEqual(runs[1], Run(" , and ", ("p",)))           # a space between: not glued
        self.assertEqual(runs[3], Run(",", ("p", "bold")))         # bold: not glued


class QuoteRunsTest(unittest.TestCase):

    def test_a_list_in_a_quote_keeps_the_quote_look(self):
        runs = to_runs("> - one\n\nafter")
        self.assertEqual(runs[:3], [Run("•  ", ("quote_li", "marker", "lists:box/•")),
                                    Run("one", ("quote_li", "lists:box/•")),
                                    Run("\n", ("quote_li", "lists:box/•"))])
        self.assertEqual(runs[3], Run("\n", ("gap",)))        # so the next block doesn't touch it

    def test_an_alert_has_a_title_and_its_colour_on_every_run(self):
        runs = to_runs("> [!TIP] Tips\n> Go.")
        self.assertEqual(runs[0], Run("Tips\n", ("alert_title", "alert_tip", "alert_title_tip")))
        self.assertEqual(runs[1], Run("Go.", ("alert", "alert_tip")))


if __name__ == "__main__":
    unittest.main()


class AlertTitleTest(unittest.TestCase):

    def test_a_formula_in_a_title_is_a_formula(self):
        runs = to_runs("> [!IMPORTANT] Result 2. Pythagoras: $a^2 + b^2 = c^2$ always\n> Proof.")
        self.assertEqual([(run.text, "math" in run.tags) for run in runs[:3]],
                         [("Result 2. Pythagoras: ", False), ("a^2 + b^2 = c^2", True), (" always\n", False)])
        self.assertTrue(all("alert_title_important" in run.tags for run in runs[:3]))
