import unittest

from markdown_notes.markup.html_renderer import to_html
from markdown_notes.markup.parser import Block, Span, parse, parse_inline

try:
    import markdown  # the real library: pip install markdown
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
            Block("quote", "wise", blocks=[Block("paragraph", "wise")]),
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
        "> **Tips**\n>\n> - one\n> - two",                  # blocks inside a quote
        "- a\n    - b\n    - c\n- d",                          # a list inside a list
        "1. a\n    - b\n        - c\n2. d",
        "```\nprint('hi')\n```",
        "---",
        "[Python](https://www.python.org) and ![a cat](cat.png)",
        "line one\nline two\n\nnew paragraph",
        "x < y & z",
        "```python\nprint('hi')\n```",
        "| Name | Score |\n|:-----|------:|\n| Dara **x** | 18 |\n| Sophea | 9 |",
        "| a | b |\n|---|:---:|\n| 1 |",                     # a short row gets empty cells
        "| a \\| b | c |\n|---|---|\n| `x` | [y](z) |",       # \| is a | inside a cell
        "a | b\n--- | ---\n1 | 2",                             # the outside | can be left out
    ]

    def test_same_html(self):
        for text in self.CASES:
            with self.subTest(text=text):            # shows which case failed
                expected = markdown.markdown(text, extensions=["fenced_code", "tables"])
                self.assertEqual(to_html(text), expected)

    def test_one_difference_on_purpose(self):
        # The library makes "#ideas" a heading. For us it is a #tag (Day 60).
        self.assertEqual(markdown.markdown("#ideas"), "<h1>ideas</h1>")
        self.assertEqual(to_html("#ideas"), '<p><span class="tag">#ideas</span></p>')

    def test_a_table_may_follow_a_line_of_text(self):
        # Like GitHub. The library makes all of it one paragraph.
        text = "Scores:\n| a | b |\n|---|---|\n| 1 | 2 |"
        self.assertTrue(to_html(text).startswith("<p>Scores:</p>\n<table>"))


class MathTest(unittest.TestCase):

    def spans(self, text):
        return [(span.kind, span.text) for span in parse_inline(text)]

    def test_a_formula_in_a_sentence(self):
        self.assertEqual(self.spans("Area: $\\pi r^2$."),
                         [("text", "Area: "), ("math", "\\pi r^2"), ("text", ".")])

    def test_money_is_not_a_formula(self):
        self.assertEqual(self.spans("It costs $5 and $10."), [("text", "It costs $5 and $10.")])
        self.assertEqual(self.spans("$ x $"), [("text", "$ x $")])        # spaces inside
        self.assertEqual(self.spans("from $2$3"), [("text", "from $2$3")])  # a digit after

    def test_a_dollar_sign_written_with_a_backslash(self):
        self.assertEqual("".join(text for _, text in self.spans("\\$5")), "$5")

    def test_no_bold_or_italic_inside_a_formula(self):
        self.assertEqual(self.spans("$a*b*c$"), [("math", "a*b*c")])

    def test_a_formula_inside_bold_words(self):
        self.assertEqual(self.spans("**so $x = 2$ here**"),
                         [("bold", "so "), ("math", "x = 2"), ("bold", " here")])
        self.assertEqual(self.spans("*see $y$*"), [("italic", "see "), ("math", "y")])

    def test_a_formula_on_its_own_lines(self):
        self.assertEqual([(b.kind, b.text) for b in parse("$$\nx = 1\ny = 2\n$$")],
                         [("math", "x = 1\ny = 2")])
        self.assertEqual([(b.kind, b.text) for b in parse("Before\n$$ x $$\nAfter")],
                         [("paragraph", "Before"), ("math", "x"), ("paragraph", "After")])

    def test_a_stray_double_dollar_is_text(self):
        kinds = [b.kind for b in parse("$$\nnever closed\n\nnext")]
        self.assertEqual(kinds, ["paragraph", "paragraph"])
        self.assertEqual(parse("$$$$")[0].kind, "paragraph")

    def test_html_for_formulas(self):
        self.assertEqual(to_html("$x < 1$"), '<p><span class="math">x &lt; 1</span></p>')
        self.assertEqual(to_html("$$\nx\n$$"), '<div class="math display">x</div>')

    # The LaTeX way to write them works too.
    def test_backslash_brackets_in_a_sentence(self):
        self.assertEqual(self.spans(r"so \(e=mc^2\)."),
                         [("text", "so "), ("math", "e=mc^2"), ("text", ".")])
        self.assertEqual(self.spans(r"empty \( \)"), [("text", "empty "), ("text", r"\( \)")])

    def test_backslash_square_brackets_on_their_own_lines(self):
        self.assertEqual([(b.kind, b.text) for b in parse("\\[\nx = 1\n\\]")], [("math", "x = 1")])
        self.assertEqual([(b.kind, b.text) for b in parse(r"\[ x \]")], [("math", "x")])
        self.assertEqual(parse("\\[\nnever closed\n\nnext")[0].kind, "paragraph")

    def blocks(self, text):
        return [(b.kind, b.text, b.number) for b in parse(text)]

    def test_numbered_equations(self):
        note = ("\\begin{equation}\na\n\\end{equation}\n\n$$ b $$\n\n"
                "\\begin{equation} c \\end{equation}")
        self.assertEqual(self.blocks(note), [("math", "a", "1"), ("math", "b", ""), ("math", "c", "2")])

    def test_equation_star_has_no_number(self):
        self.assertEqual(self.blocks("\\begin{equation*}\na\n\\end{equation*}"), [("math", "a", "")])

    def test_tag_nonumber_and_label(self):
        note = ("\\begin{equation} a \\tag{A} \\end{equation}\n"
                "\\begin{equation} b \\nonumber \\end{equation}\n"
                "\\begin{equation} c \\label{eq:c} \\end{equation}\n"
                "$$ d \\tag{B} $$")
        self.assertEqual(self.blocks(note), [("math", "a", "A"), ("math", "b", ""),
                                             ("math", "c", "1"), ("math", "d", "B")])

    def test_html_for_a_numbered_equation(self):          # KaTeX draws the \tag
        self.assertEqual(to_html("\\begin{equation} x \\end{equation}"),
                         '<div class="math display">x \\tag{1}</div>')


class NestedListTest(unittest.TestCase):

    def test_a_list_inside_a_list(self):
        [block] = parse("- Fruit\n  - apples\n  1. pears\n- Bread")
        self.assertEqual(block.items, ["Fruit", "Bread"])
        self.assertEqual(block.nested, {0: [Block("list", items=["apples"]),
                                            Block("numbered", items=["pears"])]})

    def test_two_spaces_are_enough_like_on_github(self):
        [block] = parse("1. one\n  - a\n    - deep\n2. two")
        self.assertEqual(block.nested[0][0].nested, {0: [Block("list", items=["deep"])]})

    def test_moved_in_words_belong_to_the_item(self):
        [block] = parse("- one\n  more words\n- two")
        self.assertEqual((block.items, block.nested), (["one\nmore words", "two"], {}))

    def test_a_list_still_ends_at_another_kind(self):
        self.assertEqual([b.kind for b in parse("- a\n1. b")], ["list", "numbered"])


class QuoteTest(unittest.TestCase):

    def test_a_list_inside_a_quote(self):
        [quote] = parse("> **Tips**\n>\n> - one\n> - two")
        self.assertEqual(quote.blocks, [Block("paragraph", "**Tips**"), Block("list", items=["one", "two"])])
        self.assertEqual(quote.alert, "")

    def test_alerts_like_on_github(self):
        [tip, warning] = parse("> [!TIP] Tips & tricks\n> - one\n\n> [!warning]\n> Careful.")
        self.assertEqual((tip.alert, tip.title), ("tip", "Tips & tricks"))
        self.assertEqual(tip.blocks, [Block("list", items=["one"])])
        self.assertEqual((warning.alert, warning.title), ("warning", "Warning"))     # no title: its kind
        self.assertEqual(warning.blocks, [Block("paragraph", "Careful.")])

    def test_an_unknown_kind_is_a_plain_quote(self):
        [quote] = parse("> [!HINT] no")
        self.assertEqual((quote.alert, quote.blocks), ("", [Block("paragraph", "[!HINT] no")]))

    def test_alert_html_is_like_githubs(self):
        self.assertEqual(to_html("> [!NOTE]\n> Hi"), '<div class="markdown-alert markdown-alert-note">\n'
                         '<p class="markdown-alert-title">Note</p>\n<p>Hi</p>\n</div>')


class CommentTest(unittest.TestCase):

    def test_comments_are_not_shown(self):
        self.assertEqual([(b.kind, b.text) for b in parse("<!-- note to self -->\nShown <!-- not --> here")],
                         [("paragraph", "Shown  here")])

    def test_a_comment_over_lines(self):
        self.assertEqual([b.text for b in parse("A\n\n<!-- one\n\ntwo -->\n\nB")], ["A", "B"])

    def test_in_a_code_block_it_is_code(self):
        self.assertEqual([(b.kind, b.text) for b in parse("```\n<!-- x -->\n```")],
                         [("code", "<!-- x -->")])
        self.assertEqual(parse("Write `<!-- x -->` for one")[0].text, "Write `<!-- x -->` for one")


class TableTest(unittest.TestCase):

    def test_a_table(self):
        [table] = parse("| Name | Score |\n|:--|--:|\n| Dara | 18 |")
        self.assertEqual(table.kind, "table")
        self.assertEqual(table.rows, [["Name", "Score"], ["Dara", "18"]])
        self.assertEqual(table.align, ["left", "right"])

    def test_a_long_row_is_cut_to_the_header(self):
        [table] = parse("| a | b |\n|---|---|\n| 1 | 2 | 3 |")
        self.assertEqual(table.rows[1], ["1", "2"])

    def test_not_a_table(self):
        self.assertEqual(parse("a | b\n\nc")[0].kind, "paragraph")     # no line of dashes
        self.assertEqual(parse("| a | b |\n|---|")[0].kind, "paragraph")  # 2 cells, 1 dash cell
        self.assertEqual([b.kind for b in parse("text\n---")], ["paragraph", "rule"])

    def test_a_table_ends_at_a_blank_line(self):
        kinds = [b.kind for b in parse("| a |\n|---|\n| 1 |\n\n| not a table |")]
        self.assertEqual(kinds, ["table", "paragraph"])

    def test_the_language_of_a_code_block(self):
        [code] = parse("```mermaid\nflowchart LR\n  A --> B\n```")
        self.assertEqual((code.language, code.text), ("mermaid", "flowchart LR\n  A --> B"))

    def test_a_diagram_becomes_something_mermaid_can_draw(self):
        self.assertEqual(to_html("```mermaid\nA --> B\n```"), '<pre class="mermaid">A --&gt; B\n</pre>')


if __name__ == "__main__":
    unittest.main()
