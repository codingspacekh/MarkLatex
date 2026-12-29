"""Return and Tab in lists, quotes and tables (markup/typing_help.py). ▮ is the cursor."""
import unittest

from marklatex.markup.typing_help import on_return, on_tab


def press(key, text):
    """The text after the key, with ▮ where the cursor is; None if the key does its usual work."""
    at = text.index("▮")
    text = text.replace("▮", "")
    change = key(text, at)
    if change is None:
        return None
    text = text[:change.start] + change.new_text + text[change.end:]
    return text[:change.select[0]] + "▮" + text[change.select[0]:]


class ReturnTest(unittest.TestCase):

    def check(self, before, after):
        self.assertEqual(press(on_return, before), after)

    def test_lists_go_on(self):
        self.check("- milk▮", "- milk\n- ▮")
        self.check("  * a▮", "  * a\n  * ▮")
        self.check("- [x] done▮", "- [x] done\n- [ ] ▮")
        self.check("- a▮b", "- a\n- ▮b")

    def test_numbers(self):
        self.check("9. nine▮\n10. ten", "9. nine\n10. ▮\n11. ten")       # the ones after it count on
        self.check("ក. a▮", "ក. a\nខ. ▮")
        self.check("ii) x▮", "ii) x\niii) ▮")
        self.check("H. x\nI. y▮", "H. x\nI. y\nJ. ▮")                    # the letter, not Roman 1
        self.check("1. one\n   more\n\n2. two▮\n\n3. three", "1. one\n   more\n\n2. two\n3. ▮\n\n4. three")

    def test_an_empty_item_ends_it(self):
        self.check("- milk\n- ▮", "- milk\n▮")
        self.check("> a\n> ▮", "> a\n▮")
        self.check("> - a\n> - ▮", "> - a\n> ▮")

    def test_quotes(self):
        self.check("> [!NOTE] Title▮", "> [!NOTE] Title\n> ▮")
        self.check("> - a▮", "> - a\n> - ▮")

    def test_tables(self):
        self.check("| a | b |▮", "| a | b |\n|:--|:--|\n| ▮ |  |")
        self.check("| a | b |\n|:--|:--|\n| 1 | 2 |▮", "| a | b |\n|:--|:--|\n| 1 | 2 |\n| ▮ |  |")
        self.check("| a | b |\n|:--|:--|\n|  |  |▮", "| a | b |\n|:--|:--|\n▮")
        self.check("| a | b |▮\n|:--|:--|", None)

    def test_its_usual_work(self):
        for text in ("words▮", "- - -▮", "**bold**▮", "-▮ x", "B. Russell wrote▮", "```python\n- a▮",
                     "$$\n|x|▮", "---\ntitle: a▮"):
            with self.subTest(text):
                self.check(text, None)


class TabTest(unittest.TestCase):

    def check(self, before, after):
        self.assertEqual(press(on_tab, before), after)

    def test_the_next_cell(self):
        self.check("| a▮ | b |\n|:--|:--|", "| a | b▮ |\n|:--|:--|")
        self.check("| a | b |\n|--|--|\n| c | d▮ |", "| a | b |\n|--|--|\n| c | d |\n| ▮ |  |")

    def test_the_next_row(self):
        self.check("| a | b▮ |\n|:--|:--|\n|  |  |", "| a | b |\n|:--|:--|\n| ▮ |  |")
        self.check("| a | b▮ |\n|:--|:--|\n\nwords", "| a | b |\n|:--|:--|\n| ▮ |  |\n\nwords")

    def test_a_list_in_a_list(self):
        self.check("- a\n- ▮", "- a\n  - ▮")
        self.check("1. a\n2. ▮", "1. a\n   1. ▮")

    def test_its_usual_work(self):
        for text in ("words▮", "- ▮", "- a\n- b▮", "```\n| a▮ | b |"):
            with self.subTest(text):
                self.check(text, None)


if __name__ == "__main__":
    unittest.main()
