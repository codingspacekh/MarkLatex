import unittest

from markdown_notes.markup.highlighter import find_spans


def found(text):
    """[(tag, matched text), ...] so the tests are easy to read."""
    return [(tag, text[start:end]) for tag, start, end in find_spans(text)]


class HighlighterTest(unittest.TestCase):

    def test_heading(self):
        self.assertEqual(found("# Hello\nnot a heading"), [("heading", "# Hello")])

    def test_tags_and_note_links(self):                  # Day 60
        self.assertEqual(found("#school, see [[Science homework]]"),
                         [("tag", "#school"), ("wikilink", "[[Science homework]]")])

    def test_formulas(self):
        self.assertEqual(found("costs $5, area $\\pi r^2$"), [("math", "$\\pi r^2$")])
        self.assertEqual(found("$$\nx = 1\n$$"), [("math", "$$\nx = 1\n$$")])
        self.assertEqual(found(r"so \(x\)"), [("math", r"\(x\)")])
        self.assertEqual(found("\\[\nx\n\\]"), [("math", "\\[\nx\n\\]")])
        self.assertEqual(found("\\begin{equation}\nx\n\\end{equation}"),
                         [("math", "\\begin{equation}\nx\n\\end{equation}")])

    def test_comments(self):
        self.assertEqual(found("a <!-- not\nshown --> b"), [("comment", "<!-- not\nshown -->")])

    def test_bold_and_italic(self):
        self.assertEqual(found("**big** and *small*"),
                         [("italic", "*small*"), ("bold", "**big**")])

    def test_multiply_is_not_italic(self):
        self.assertEqual(found("2 * 3 * 4"), [])

    def test_list_markers(self):
        self.assertEqual(found("- eggs\n1. first\n-not a list"),
                         [("list", "-"), ("list", "1.")])

    def test_link_and_code(self):
        self.assertEqual(found("[site](https://a.b) `x`"),
                         [("link", "[site](https://a.b)"), ("code", "`x`")])

    def test_picture(self):
        self.assertEqual(found("![leaf](images/leaf.png)"), [("link", "![leaf](images/leaf.png)")])

    def test_code_block(self):
        text = "```\n# not a heading\n```"
        self.assertEqual(found(text)[-1], ("codeblock", text))     # drawn last, on top

    def test_code_block_moved_in(self):
        text = "  ```\n  # still code\n  ```"                       # as the parser reads it
        self.assertIn(("codeblock", text), found(text))

    def test_badges_and_fonts(self):
        self.assertEqual(found('[EASY]{.green} [ស]{font="Moul"}'),
                         [("link", "[EASY]{.green}"), ("link", '[ស]{font="Moul"}'), ("khmer", "ស")])


if __name__ == "__main__":
    unittest.main()
