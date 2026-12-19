import unittest

from markdown_notes.markup.html_renderer import to_html
from markdown_notes.markup.parser import Block, Span, parse, parse_inline

try:
    import markdown                    # the real library: pip install markdown
except ImportError:
    markdown = None


class ParserTest(unittest.TestCase):

    def test_blocks(self):
        text = "# Title\n\nSome words\nmore words\n\n- a\n- b\n\n1. one\n\n> wise\n\n---"
        self.assertEqual(parse(text), [
            Block("heading", "Title", level=1),
            Block("paragraph", "Some words\nmore words"),
            Block("list", items=["a", "b"]),
            Block("numbered", items=["one"]),
            Block("quote", "wise"),
            Block("rule"),
        ])

    def test_code_block_keeps_everything(self):
        text = "```\n# not a heading\n- not a list\n```"
        self.assertEqual(parse(text), [Block("code", "# not a heading\n- not a list")])

    def test_a_heading_needs_a_space(self):
        self.assertEqual(parse("#tag")[0].kind, "paragraph")      # this will be a #tag

    def test_inline_spans(self):
        self.assertEqual(parse_inline("a **b** *c* `d` [e](f)"), [
            Span("text", "a "), Span("bold", "b"), Span("text", " "),
            Span("italic", "c"), Span("text", " "), Span("code", "d"),
            Span("text", " "), Span("link", "e", "f"),
        ])

    def test_tags_and_note_links(self):                  # Day 60
        self.assertEqual(parse_inline("#todo see [[Welcome]]"), [
            Span("tag", "#todo"), Span("text", " see "), Span("wikilink", "Welcome", "Welcome"),
        ])

    def test_no_marks_inside_code(self):
        self.assertEqual(parse_inline("`**x**`"), [Span("code", "**x**")])

    def test_html_is_escaped(self):
        self.assertEqual(to_html("1 < 2 & <b>"), "<p>1 &lt; 2 &amp; &lt;b&gt;</p>")

    def test_hash_at_the_end_of_a_heading_stays(self):
        self.assertEqual(parse("# Learn C#")[0].text, "Learn C#")
        self.assertEqual(parse("## Closed ##")[0].text, "Closed")     # closing marks go

    def test_picture_address_must_have_no_spaces(self):
        # why NoteStore.add_image() gives copied pictures names without spaces
        self.assertEqual(parse_inline("![a](images/my cat.png)")[0].kind, "text")

    def test_note_links_in_html_have_a_working_address(self):
        self.assertIn('href="Science%20homework.html"', to_html("[[Science homework]]"))


@unittest.skipUnless(markdown, "the markdown library is not installed")
class CompareWithLibraryTest(unittest.TestCase):
    """Our parser should give the same HTML as the real markdown library."""

    CASES = [
        "# Heading 1\n\n## Heading 2",
        "Some **bold**, *italic* and `code`.",
        "- eggs\n- milk\n- rice",
        "1. first\n2. second",
        "> A quote",
        "```\nprint('hi')\n```",
        "---",
        "[Python](https://www.python.org) and ![a cat](cat.png)",
        "line one\nline two\n\nnew paragraph",
        "x < y & z",
    ]

    def test_same_html(self):
        for text in self.CASES:
            with self.subTest(text=text):            # shows which case failed
                expected = markdown.markdown(text, extensions=["fenced_code"])
                self.assertEqual(to_html(text), expected)

    def test_one_difference_on_purpose(self):
        # The library makes "#ideas" a heading. For us it is a #tag (Day 60).
        self.assertEqual(markdown.markdown("#ideas"), "<h1>ideas</h1>")
        self.assertEqual(to_html("#ideas"), '<p><span class="tag">#ideas</span></p>')


if __name__ == "__main__":
    unittest.main()
