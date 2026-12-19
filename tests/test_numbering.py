import unittest

from markdown_notes.markup.html_renderer import to_html
from markdown_notes.markup.numbering import list_marker, marker, starts_list, style_and_number
from markdown_notes.markup.parser import parse


class MarkerTest(unittest.TestCase):

    def test_each_kind(self):
        self.assertEqual([marker("I", n) for n in (1, 4, 9, 14, 1990)], ["I", "IV", "IX", "XIV", "MCMXC"])
        self.assertEqual([marker("a", n) for n in (1, 26, 27)], ["a", "z", "aa"])
        self.assertEqual([marker("ក", n) for n in (1, 2, 3)], ["ក", "ខ", "គ"])
        self.assertEqual(marker("១", 12), "១២")
        self.assertEqual(marker("1", 12), "12")

    def test_reading_a_marker(self):
        self.assertEqual(style_and_number("IV"), ("I", 4))
        self.assertEqual(style_and_number("ii"), ("i", 2))
        self.assertEqual(style_and_number("C"), ("A", 3))
        self.assertEqual(style_and_number("ខ"), ("ក", 2))
        self.assertEqual(style_and_number("១២"), ("១", 12))
        self.assertEqual(style_and_number("I"), ("I", 1))                # a list's first I: Roman
        self.assertEqual(style_and_number("I", "A"), ("A", 9))           # after H: a letter

    def test_what_starts_a_list(self):
        for line in ("1. a", "3) a", "A. a", "B) a", "II. a", "c. a", "ក. a", "១. a"):
            self.assertTrue(starts_list(line), line)
        for line in ("B. Russell wrote", "Word. a", "1.5 kg"):
            self.assertFalse(starts_list(line), line)


class NumberedListTest(unittest.TestCase):

    def test_style_and_start(self):
        blocks = parse("II. two\nIII. three\n\n$$x$$\n\nIV. four")
        self.assertEqual([(block.kind, block.style, block.start) for block in blocks],
                         [("numbered", "I", 2), ("math", "", 1), ("numbered", "I", 4)])
        self.assertEqual(blocks[0].items, ["two", "three"])
        self.assertEqual([list_marker(blocks[0], n) for n in (1, 2)], ["II.", "III."])

    def test_a_bracket_is_kept(self):
        block = parse("a) one\nb) two")[0]
        self.assertEqual(block.style, "a)")
        self.assertEqual(list_marker(block, 2), "b)")

    def test_another_kind_starts_a_new_list(self):
        blocks = parse("1. one\n2. two\na. first\nb. second")
        self.assertEqual([block.style for block in blocks], ["", "a"])

    def test_a_list_of_letters_goes_past_i(self):
        block = parse("\n".join(f"{letter}. x" for letter in "ABCDEFGHIJ"))[0]
        self.assertEqual((block.style, len(block.items)), ("A", 10))

    def test_a_paragraph_goes_on(self):
        blocks = parse("It was built\nc. 1990 by them.\n\nFirst\na. a list")
        self.assertEqual([block.kind for block in blocks], ["paragraph", "paragraph", "numbered"])

    def test_html(self):
        self.assertIn('<ol type="I" start="2">', to_html("II. two"))
        self.assertIn('<ol class="khmer-letters">', to_html("ក. មួយ"))
        self.assertIn('<ol class="bracket" type="a">', to_html("a) one"))


class SmallNoteTest(unittest.TestCase):

    def test_small_blocks(self):
        blocks = parse("Big\n\n::: small\nA note\n\n- a point\n:::")
        self.assertEqual([(block.kind, block.small) for block in blocks],
                         [("paragraph", False), ("paragraph", True), ("list", True)])
        self.assertIn('<div class="small"><p>A note</p></div>', to_html("::: small\nA note\n:::"))

    def test_preview_runs(self):
        from markdown_notes.markup.rich_text import to_runs
        runs = to_runs("::: small\nA **bold** note\n:::")
        self.assertTrue(all("small" in run.tags for run in runs))
        self.assertIn("small_bold", next(run for run in runs if run.text == "bold").tags)


if __name__ == "__main__":
    unittest.main()
