"""The guides that explain the app say what the app really does: its messages, its
snippets and its settings. Change one of those and the test names the guide to change."""
import unittest
from pathlib import Path

from marklatex.markup import plot
from marklatex.markup.completion_lists import SNIPPETS
from marklatex.markup.formulas import formula
from marklatex.markup.front_matter import NOTE_SETTINGS
from marklatex.markup.note import read_note
from marklatex.models.starter_notes import guides

# a mistake in a drawing, and what "Fixing problems" says the app says
DRAWINGS = {
    "curv: y = x": "don't know how to draw 'curv'",
    "line: (0, 0)": "line needs 2 points, not 1",
    "line: A (1, 1)": "don't know the point 'A'",
    "line: (0, 0) (1, 1), purpel": "don't understand 'purpel'",
    "line: (0, 0) (1, 1), dashed blue": "don't understand 'dashed blue'",
    "text: (0, 0) hello": "don't understand 'hello'",
    "curve: y = 2x + for x from 0 to 3": "can't read the formula '2x +'",
    "curve: y = x² for x from 0 to 3": "can't read the formula 'x²'",
    "curve: y = |x| for x from 0 to 3": "can't read the formula '|x|'",
    r"curve: y = \frac{1}{x} for x from 1 to 3": r"can't read the formula '\frac{1}{x}'",
    "curve: y = sen(x) for x from 0 to 3": "don't know 'sen' in 'sen(x)'",
    "point: (1;2)": "a point is (x, y), or (x, y, z) in space",
}
VARIATIONS = {"x 0 1": "variation: no rows",
              "x: 0, 1\nf(x): 1": "the row f(x) has 1 values, but x has 2"}
STYLES = {
    "h2 { color: blu }": "\"color: blu\" isn't understood: it can be red, pale blue or #1a7f37",
    "h7 { color: blue }": 'there is no "h7" to style',
    "h2 { color: blue": '"h2" has a { but no }',
    "h2 { color = red }": '"color = red" isn\'t "name: value"',
    "h2 color: blue": '"h2 color: blue" is out of place',
}


def guide(name):
    return guides()[f"Cheat sheet - {name}"]


class FixingProblems(unittest.TestCase):
    def setUp(self):
        self.text = guide("Fixing problems").replace("\\|", "|")

    def test_the_messages_of_drawings(self):
        for mistake, message in DRAWINGS.items():
            with self.subTest(mistake):
                self.assertIn(message, " ".join(plot.read(mistake)[1]))
                self.assertIn(message, self.text)

    def test_the_messages_of_tables_of_variations(self):
        for mistake, message in VARIATIONS.items():
            with self.subTest(mistake):
                drawn = read_note(f"```variation\n{mistake}\n```", "Note").blocks[0].text
                self.assertIn(message, drawn)
                self.assertIn(message, self.text)

    def test_the_messages_of_styles(self):
        for mistake, message in STYLES.items():
            with self.subTest(mistake):
                problems = read_note(f"```style\n{mistake}\n```\n", "Note").problems
                self.assertIn(message, " ".join(problems))
                self.assertIn(message, self.text)
        missing = read_note("---\nstyle: school\n---\n", "Note", Path("nowhere")).problems
        self.assertIn(missing[0], self.text)

    def test_the_wrong_formulas_are_wrong_and_the_right_ones_right(self):
        formula.use_cache_folder(None)
        rows = self.text.split("| You wrote |")[1].splitlines()[2:]
        checked = 0
        for row in rows:
            if not row.startswith("|"):
                break
            wrong, _, right = (cell.strip() for cell in row.strip("|").split(" | "))
            wrong, right = wrong.strip("`"), right.split("`")[1]
            with self.subTest(row):
                if wrong not in ("x^10", "\\begin{cases} ..."):          # x^10 draws, but not as meant
                    self.assertIsNone(formula.draw(wrong, 15, "#000000"))
                if right != "\\en":
                    self.assertIsNotNone(formula.draw(right, 15, "#000000"))
            checked += 1
        self.assertGreater(checked, 8)


class WholeLists(unittest.TestCase):
    def test_writing_faster_has_every_snippet(self):
        text = guide("Writing faster")
        self.assertEqual([each.label for each in SNIPPETS if f"`{each.label}`" not in text], [])

    def test_every_setting_has_every_setting(self):
        text = guide("Every setting")
        self.assertEqual([name for name in NOTE_SETTINGS if f"`{name}:`" not in text], [])

    def test_start_here_leads_to_every_cheat_sheet(self):
        text = guide("Start here")
        self.assertEqual([name for name in guides() if name != "Cheat sheet - Start here"
                          and f"[[{name}]]" not in text], [])


if __name__ == "__main__":
    unittest.main()
