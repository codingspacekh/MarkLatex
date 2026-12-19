import unittest

from markdown_notes.markup.format import COMMANDS, Change, insert_image


def apply(text, change):
    """Do what the editor does with a Change, so we can check the result."""
    return text[:change.start] + change.new_text + text[change.end:]


def run(command, text, start, end):
    change = COMMANDS[command](text, start, end)
    new_text = apply(text, change)
    return new_text, new_text[change.select[0]:change.select[1]]


class FormatTest(unittest.TestCase):

    def test_bold_wraps_the_selection(self):
        self.assertEqual(run("bold", "a big cat", 2, 5), ("a **big** cat", "big"))

    def test_bold_twice_takes_it_off(self):
        text, _ = run("bold", "a big cat", 2, 5)
        self.assertEqual(run("bold", text, 4, 7), ("a big cat", "big"))

    def test_bold_with_marks_selected(self):
        self.assertEqual(run("bold", "a **big** cat", 2, 9), ("a big cat", "big"))

    def test_bold_with_nothing_selected(self):
        change = COMMANDS["bold"]("ab", 1, 1)
        self.assertEqual(change, Change(1, 1, "****", (3, 3)))   # cursor in the middle

    def test_italic_and_code(self):
        self.assertEqual(run("italic", "hi", 0, 2)[0], "*hi*")
        self.assertEqual(run("code", "x = 1", 0, 5)[0], "`x = 1`")

    def test_list_on_several_lines(self):
        text = "eggs\nmilk\nrice"
        self.assertEqual(run("list", text, 2, 7)[0], "- eggs\n- milk\nrice")
        self.assertEqual(run("list", "- eggs\n- milk", 0, 13)[0], "eggs\nmilk")

    def test_quote(self):
        self.assertEqual(run("quote", "one\ntwo", 5, 5)[0], "one\n> two")

    def test_heading_cycles(self):
        text = "Title\nbody"
        for expected in ("# Title", "## Title", "### Title", "Title"):
            text, _ = run("heading", text, 2, 2)
            self.assertEqual(text, expected + "\nbody")

    def test_link_selects_the_address(self):
        self.assertEqual(run("link", "see python", 4, 10),
                         ("see [python](https://)", "https://"))

    def test_link_with_nothing_selected(self):
        self.assertEqual(run("link", "", 0, 0), ("[link text](https://)", "link text"))

    def test_image_goes_on_its_own_line(self):
        change = insert_image("Look:", 5, 5, "cat", "images/cat.png")
        self.assertEqual(apply("Look:", change), "Look:\n![cat](images/cat.png)\n")

    def test_heading_leaves_a_line_of_tags_alone(self):
        self.assertEqual(run("heading", "#school #science", 0, 0)[0], "# #school #science")

    def test_image_alt_text_without_brackets(self):
        change = insert_image("", 0, 0, "photo [1]", "images/photo-1.png")
        self.assertEqual(change.new_text, "![photo 1](images/photo-1.png)\n")


if __name__ == "__main__":
    unittest.main()
