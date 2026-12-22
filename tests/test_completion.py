"""Suggestions while typing (markup/completion.py): plain strings in, a list out."""
import unittest

from marklatex.markup.completion import CURSOR, accept, suggest, where


def labels(text: str, forced: bool = False) -> list[str] | None:
    found = suggest(text, len(text), forced)
    return None if found is None else [item.label for item in found.items]


def after(text: str, label: str) -> tuple[str, int]:
    """The text once the suggestion called label is put in, and where the cursor is."""
    found = suggest(text, len(text))
    assert found is not None
    item = next(item for item in found.items if item.label == label)
    change = accept(found, item)
    return text[:change.start] + change.new_text + text[change.end:], change.select[0]


class WhereTest(unittest.TestCase):

    def test_places(self):
        self.assertEqual(where("---\ntitle: A", 12)[0], "settings")
        self.assertEqual(where("---\ntitle: A\n---\nWords", 20)[0], "text")
        self.assertEqual(where("```plot\ncurve", 13)[0], "plot")
        self.assertEqual(where("```plot\na\n```\nWords", 20)[0], "text")
        self.assertEqual(where("```variation\nx", 14)[0], "variation")
        self.assertEqual(where("```python\nx", 11)[0], "code")
        self.assertEqual(where("so $x + ", 8)[0], "math")
        self.assertEqual(where("so $x$ and ", 11)[0], "text")
        self.assertEqual(where("$$\nx = ", 7)[0], "math")
        self.assertEqual(where("$$x$$\nwords", 11)[0], "text")          # opened and closed on one line


class SuggestTest(unittest.TestCase):

    def test_latex(self):
        self.assertEqual(labels("so $\\fr"), ["\\frac"])
        self.assertIn("\\alpha", labels("$$\nx = \\al"))
        self.assertEqual(after("$\\fr", "\\frac"), ("$\\frac{}{}", 7))     # the cursor in the first { }
        self.assertEqual(after("$\\begin{ca", "\\begin{cases}")[0], "$\\begin{cases}  \\\\ \\end{cases}")

    def test_a_lone_backslash_waits(self):
        self.assertIsNone(labels("a line that breaks \\"))                # (a line break, not a command)
        self.assertTrue(labels("a line \\", forced=True))                  # unless Ctrl+Space

    def test_words_outside_formulas(self):
        self.assertIn("\\newpage", labels("\\new"))

    def test_settings(self):
        self.assertEqual(labels("---\nform"), ["formulas"])
        self.assertEqual(after("---\nform", "formulas"), ("---\nformulas: ", 14))
        self.assertIsNone(labels("---\nformulas: "))
        self.assertEqual(labels("---\nformulas: ", forced=True), ["left"])
        self.assertEqual(labels("---\nheader-rule: do"), ["double"])

    def test_plot(self):
        self.assertEqual(labels("```plot\ncur"), ["curve"])
        self.assertEqual(after("```plot\ncur", "curve")[0], "```plot\ncurve: y =  for x from -3 to 3")
        self.assertEqual(labels("```plot\nline: (0, 0) (1, 1), da"), ["dashed"])
        self.assertIn("pale blue", labels("```plot\nline: (0, 0) (1, 1), pa"))
        self.assertIsNone(labels('```plot\ntext: (0, 0) "da'))             # inside "words"
        self.assertIsNone(labels("```plot\nA = (1, 2"))                    # a named point
        self.assertEqual(labels("```plot\naxes: x, y, x fr"), ["x from"])

    def test_every_plot_line_has_a_start(self):
        from marklatex.markup.completion import PLOT_LINES
        from marklatex.markup.plot.parts import KINDS
        self.assertEqual(set(KINDS), set(PLOT_LINES))
        for kind, start in PLOT_LINES.items():
            with self.subTest(kind):
                self.assertTrue(start.startswith("frame" if kind == "frame" else kind + ":"))

    def test_variation(self):
        self.assertEqual(labels("```variation\nfr"), ["frame"])
        self.assertIsNone(labels("```variation\nx: 1, 2"))

    def test_markdown(self):
        self.assertEqual(labels("```pl"), ["plot"])
        self.assertEqual(after("```pl", "plot"), ("```plot\n\n```", 8))
        self.assertEqual(labels(":::fr"), ["frame"])
        self.assertEqual(labels("::: frame r"), ["red"])
        self.assertEqual(labels("> [!W"), ["WARNING"])
        self.assertEqual(labels("## Answer {.center .ba"), ["band"])
        self.assertIsNone(labels("Just some words"))
        self.assertIsNone(labels("```python\n\\fr"))                       # not in code

    def test_nothing_new(self):
        self.assertIsNone(labels("$\\infty"))                              # already all typed
        self.assertNotIn(CURSOR, after("$\\inf", "\\infty")[0])


class PictureWidthTest(unittest.TestCase):
    def test_width_after_a_picture(self):
        line = "![cat](cat.png){"
        [only] = suggest(line, len(line)).items
        self.assertEqual((only.label, only.text), ("width", f"width={CURSOR}%}}"))


if __name__ == "__main__":
    unittest.main()
