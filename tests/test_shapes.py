"""Numbers in coloured shapes, boxes round words, lists' own markers, looks inside looks, table
lines, and what else a printed book needs: facing pages, a font for headings, a bar in the header."""
import tempfile
import unittest
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.exporters.html_renderer import inline_html, to_html
from marklatex.markup import plot, variation
from marklatex.markup.front_matter import paper
from marklatex.markup.grid import arrange, in_order
from marklatex.markup.list_looks import bullet_looks, dressed, number_looks, shown_marker
from marklatex.markup.note import note_fonts, read_note
from marklatex.markup.parser import parse, parse_inline
from marklatex.markup.rich_text import to_runs
from marklatex.markup.shapes import corners, shape_of, size
from tests.screen import ROOT

if ROOT is not None:
    from marklatex.views.preview import Preview
try:
    import pymupdf
except ImportError:
    pymupdf = None

BOOK = "---\nlist-numbers: I pink square, ក yellow diamond, 1 blue circle\nbullets: • red, –\n---\n"
LISTS = BOOK + "I. ក. first\n    ខ. second\n        - dot\n            - dash\nII. last\n\n1. one\n"


def exported(kind, text):
    """A web page's or LaTeX file's text; for a PDF, its pages: [[(left, top, word)] ...] and drawings."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"t.{kind}"
        EXPORTERS[kind].export("t", text, Path(folder), path)
        if kind != "pdf":
            return path.read_text(encoding="utf-8")
        with pymupdf.open(path) as pdf:
            return [([(word[0], word[1], word[4]) for word in page.get_text("words")], page.get_drawings(),
                     page.rect.width) for page in pdf]


class ShapeTest(unittest.TestCase):
    def test_read(self):
        for look in (".circle .blue", ".blue .circle", ".circle color=blue"):
            span, = parse_inline(f"[1]{{{look}}}")
            self.assertEqual((span.kind, span.text), ("shape", "1"))
            self.assertEqual(shape_of(span.target).name, "circle")
        self.assertEqual(shape_of(".square color=#8ed6fb").colour, "#8ed6fb")
        self.assertTrue(shape_of(".square .solid .red").solid)
        self.assertIsNone(shape_of(".blue"))
        self.assertNotEqual(parse_inline("[1]{.circles}")[0].kind, "shape")
        self.assertEqual(parse_inline("[1]{.blue}")[0].kind, "badge")

    def test_a_wide_word_gets_a_wide_shape(self):
        self.assertEqual(*size("circle", 1, 10))
        self.assertGreater(size("circle", 40, 10)[0], 40)
        self.assertEqual(len(corners(20, 10)), 8)

    def test_exports(self):
        text = "[1]{.circle .blue} and [so $x$ is **it**]{.box}"
        html = inline_html(text)
        self.assertIn('class="shape circle"', html)
        self.assertIn("<strong>it</strong>", html)
        tex = exported("tex", text)
        self.assertIn(r"\usepackage{tikz}", tex)
        self.assertIn(r"\noteshape{rounded rectangle}", tex)
        self.assertIn(r"\fbox{so $x$ is \textbf{it}}", tex)


class LooksInLooksTest(unittest.TestCase):
    def test_a_badge_holds_bold_words_and_formulas(self):
        text = "[**x** and $y^2$]{.red}"
        html = inline_html(text)
        self.assertIn("<strong>x</strong>", html)
        self.assertIn('class="math', html)
        self.assertNotIn("**", exported("tex", text))
        runs = to_runs(text)
        self.assertFalse([run for run in runs if "**" in run.text])
        self.assertTrue([run for run in runs if "math" in run.tags and "badge_red" in run.tags])

    def test_bold_reaches_coloured_words(self):
        for text in (r"**\textcolor{red}{x}**", "**[x]{color=red}**"):
            span, = parse_inline(read_note(text, "t").blocks[0].text)
            self.assertEqual((span.kind, span.color), ("bold", "red"))
        self.assertEqual(inline_html("***x***"), "<strong><em>x</em></strong>")
        self.assertEqual([span.also for span in parse_inline("**a *b* c**")], [(), ("bold",), ()])

    def test_stars_that_multiply_are_left_alone(self):
        self.assertEqual("".join(span.text for span in parse_inline("2*3*4 and **b**")), "2*3*4 and b")


class ListLooksTest(unittest.TestCase):
    def test_settings(self):
        looks = number_looks("I pink square, 1 red, ក bold")
        self.assertEqual(dressed("IV.", looks["I"]), "[IV]{.square .pink}")
        self.assertEqual(dressed("2.", looks["1"]), "[2.]{color=red}")
        self.assertEqual(dressed("ក.", looks["ក"]), "**ក.**")
        self.assertEqual(len(number_looks("blue circle")), 7)                    # every kind
        self.assertEqual(bullet_looks("dash, star red"), ["–", "[★]{color=red}"])
        self.assertEqual(number_looks("nonsense"), {})

    def test_each_level_has_its_own(self):
        blocks = read_note(LISTS, "t").blocks
        self.assertEqual(shown_marker(blocks[0], 2), "[II]{.square .pink}")
        inner = blocks[0].nested[0][0]
        self.assertEqual(shown_marker(inner, 1), "[ក]{.diamond .yellow}")
        dots = inner.nested[1][0]
        self.assertEqual(shown_marker(dots, 1), "[•]{color=red}")
        self.assertEqual(shown_marker(dots.nested[0][0], 1), "–")

    def test_only_in_a_list_div(self):
        inside, outside = (block.mark for block in parse("::: list blue circle\n1. a\n:::\n\n1. b"))
        self.assertIn("circle", inside)
        self.assertEqual(outside, "")

    def test_exports(self):
        html = exported("html", LISTS)
        self.assertIn('<ol class="marked">', html.replace("<ol type=\"I\"", "<ol"))
        self.assertIn(r"\item[{\noteshape{rectangle}", exported("tex", LISTS))

    @unittest.skipIf(pymupdf is None, "pymupdf reads the PDF back")
    def test_pdf(self):
        (words, drawings, _), = exported("pdf", LISTS)
        at = {word: (x, y) for x, y, word in words}
        self.assertAlmostEqual(at["first"][0], at["second"][0], delta=0.5)
        self.assertLess(at["II"][0], at["last"][0])
        self.assertGreaterEqual(len(drawings), 5)                               # the five shapes


class GridAndTableTest(unittest.TestCase):
    def test_down_each_column(self):
        self.assertEqual(arrange(list("abcde"), 2, "", True), [["a", "d"], ["b", "e"], ["c", ""]])
        self.assertEqual(arrange(list("abcde"), 2, ""), [["a", "b"], ["c", "d"], ["e", ""]])
        for down in (True, False):
            self.assertEqual(in_order(arrange(list("abcd"), 3, "", down), down)[:4], list("abcd"))
        grid, = parse("::: grid 2 down\n1. a\n2. b\n3. c\n4. d\n:::")
        self.assertEqual(grid.rows, [["1. a", "3. c"], ["2. b", "4. d"]])
        self.assertIn('class="grid down"', to_html("::: grid 2 down\n1. a\n2. b\n3. c\n:::"))

    def test_table_lines(self):
        table = "| a | b |\n|---|---|\n| 1 | 2 |"
        self.assertEqual(parse(f"::: table no-lines\n{table}\n:::")[0].style, "no-lines")
        self.assertIn('<table class="no-lines">', to_html(f"::: table no-lines\n{table}\n:::"))
        self.assertNotIn("hline", exported("tex", f"::: table no-lines\n{table}\n:::"))
        self.assertEqual(exported("tex", f"::: table no-lines box\n{table}\n:::").count(r"\hline"), 2)
        form = "::: table no-lines\n| | |\n|---|---|\n| Name | {fill} |\n:::"
        self.assertIn('class="headless no-lines"', to_html(form))

    @unittest.skipIf(pymupdf is None, "pymupdf reads the PDF back")
    def test_table_lines_in_the_pdf(self):
        table = "| a | b |\n|---|---|\n| 1 | 2 |"
        count = {kind: len(exported("pdf", f"::: table {kind}\n{table}\n:::")[0][1])
                 for kind in ("no-lines", "box", "all-lines")}
        plain = len(exported("pdf", table)[0][1])
        self.assertLess(count["no-lines"], plain)
        self.assertGreater(count["all-lines"], count["box"])

    def test_solid_fill(self):
        fill = parse_inline("Name: {fill solid 4cm}")[1]
        self.assertEqual((fill.kind, fill.target, fill.also), ("fill", "4cm", ("solid",)))
        self.assertIn(r"\hrulefill", exported("tex", "Name: {fill solid}"))
        self.assertIn("fill solid", to_html("Name: {fill solid}"))


class BookPageTest(unittest.TestCase):
    def test_facing_margins(self):
        sheet = paper({"margin-inside": "3cm", "margin-outside": "1cm"})
        self.assertTrue(sheet.facing)
        self.assertEqual((sheet.margins["left"], sheet.margins["right"]), (30, 10))
        text = "---\nmargin-inside: 3cm\nmargin-outside: 1cm\n---\nOne\n\n\\newpage\n\nTwo\n"
        self.assertIn("inner=30mm", exported("tex", text))
        self.assertIn("@page :left { margin-left: 10mm; margin-right: 30mm; }", exported("html", text))
        if pymupdf is not None:
            lefts = [min(x for x, _, _ in words) / 72 * 25.4 for words, _, _ in exported("pdf", text)]
            self.assertAlmostEqual(lefts[0], 30, delta=0.3)
            self.assertAlmostEqual(lefts[1], 10, delta=0.3)
            turned = exported("pdf", text.replace("---\nOne", "page-start: 2\n---\nOne"))
            self.assertAlmostEqual(min(x for x, _, _ in turned[0][0]) / 72 * 25.4, 10, delta=0.3)

    def test_heading_font(self):
        fonts = note_fonts({"heading-font": "Georgia"}, khmer=True)
        self.assertEqual(fonts.heading, "Georgia")
        self.assertNotEqual(fonts.text, "Georgia")
        self.assertEqual(note_fonts({"heading-font": "x"}, False, lambda name: False).own_heading, False)
        self.assertIn("--heading-fonts: 'Georgia'", exported("html", "---\nheading-font: Georgia\n---\n# Hi"))

    def test_header_rules_in_latex(self):
        text = "---\nheader: | | Book\nheader-rule: bar\nfooter: a\nfooter-rule: both\nfirst-header:\n---\nHi"
        tex = exported("tex", text)
        self.assertIn(r"\rule[0.35ex]{0.2\headwidth}{2.5pt}", tex)
        self.assertEqual(tex.count(r"\vskip16pt\hrule"), 2)                      # every page, and page 1
        plain = exported("tex", "---\nheader: a\nfirst-header:\n---\nHi")
        first = plain[plain.index("fancypagestyle{firstpage}"):]
        self.assertIn(r"\renewcommand{\headrulewidth}{0pt}", first)            # no words: no line

    @unittest.skipIf(pymupdf is None, "pymupdf reads the PDF back")
    def test_bar_is_beside_the_words(self):
        (words, drawings, width), = exported("pdf", "---\nheader: | | Book\nheader-rule: bar\n---\nHi")
        book = next(x for x, _, word in words if word == "Book")
        bar = drawings[0]["rect"]
        self.assertLess(bar.x1, book)
        self.assertGreater(bar.x1, book - 12)
        self.assertGreater(bar.width, 0.1 * width)


class KeepTogetherTest(unittest.TestCase):
    @unittest.skipIf(pymupdf is None, "pymupdf reads the PDF back")
    def test_a_questions_line_stays_with_its_parts(self):
        """Whatever is above it, "Question" is never the last line of a page."""
        for lines in range(30, 46):
            text = "line<br>" * lines + "end\n\n1. Question\n    - Part one\n    - Part two\n"
            for words, _, _ in exported("pdf", text):
                found = [word for _, _, word in words]
                if "Question" in found:
                    self.assertIn("Part", found, lines)

    @unittest.skipIf(pymupdf is None, "pymupdf reads the PDF back")
    def test_a_questions_line_stays_with_the_picture_beside_its_parts(self):
        drawing = "    ```plot\n    place: right\n    circle: (0, 0) radius 1\n    ```\n"
        for lines in range(28, 44, 3):
            text = "line<br>" * lines + f"end\n\n1. Question\n\n{drawing}\n    - Part one\n    - Part two\n"
            for words, _, _ in exported("pdf", text):
                found = [word for _, _, word in words]
                if "Question" in found:
                    self.assertIn("Part", found, lines)

    @unittest.skipIf(pymupdf is None, "pymupdf reads the PDF back")
    def test_an_item_is_wide_again_below_a_picture(self):
        text = ("```plot\nplace: right 50%\ncircle: (0, 0) radius 1\n```\n\n1. "
                + "words that go on " * 60)
        (words, _, width), = exported("pdf", text)
        lines = {}
        for x, y, _ in words:
            lines[round(y)] = max(x, lines.get(round(y), 0))
        self.assertLess(lines[min(lines)], 0.6 * width)
        self.assertGreater(max(lines.values()), 0.8 * width)

    @unittest.skipIf(pymupdf is None, "pymupdf reads the PDF back")
    def test_an_items_paragraphs_are_equally_far_apart(self):
        (words, _, _), = exported("pdf", "1. one\n\n    two\n\n    three\n")
        at = {word: y for _, y, word in words}
        self.assertAlmostEqual(at["two"] - at["one"], at["three"] - at["two"], delta=1)


class VariationTest(unittest.TestCase):
    def test_zero_on_a_dotted_line(self):
        for zero in ("0|", "0 |"):
            drawn = variation.to_plot(f"x: 1, 2, 3\nf'(x): +, {zero}, -\nf(x): 0, 4, 0")
            self.assertEqual(drawn.count("dotted"), 2)
            self.assertEqual(plot.problems(drawn), [])

    def test_an_arrow_through_a_value(self):
        drawn = variation.to_plot("x: 1, 2, 3\nf'(x): +, 0, +\nf(x): 0, through 2, 4")
        self.assertEqual(drawn.count("arrow:"), 1)
        self.assertIn('"$2$"', drawn)
        self.assertNotIn("through", drawn)

    def test_ends_at_the_tables_sides(self):
        table = "x: 1, 2, 3\nf'(x): +, 0, -\nf(x): 0, 4, 0"
        def width(text):
            return float(variation.to_plot(text).split("width: ")[1].split()[0])
        self.assertLess(width(table + "\nends: close"), width(table))
        self.assertNotIn("caption", variation.to_plot(table + "\nends: close"))


class WebKhmerTest(unittest.TestCase):
    def test_lines_end_between_words(self):
        html = exported("html", "អាស៊ីមតូតនិងសមីការ")
        self.assertIn('<span class="km">អាស៊ីមតូត<wbr>និង<wbr>សមីការ</span>', html)


@unittest.skipIf(ROOT is None, "needs a screen")
class PreviewTest(unittest.TestCase):
    def setUp(self):
        self.preview = Preview(ROOT)
        self.addCleanup(self.preview.destroy)

    def show(self, text):
        from marklatex.markup.rich_text import block_runs
        self.preview.show_runs(block_runs(read_note(text, "t").blocks))
        self.preview.finish()
        return self.preview.text

    def test_numbers_in_shapes_are_pictures(self):
        text = self.show(LISTS)
        self.assertGreaterEqual(len(text.image_names()), 4)
        self.assertNotIn("{", text.get("1.0", "end"))

    def test_a_centred_badge_has_no_colour_before_it(self):
        text = self.show("::: center\n[Easy]{.red}\n:::")
        self.assertIn("code_margin", text.tag_names("1.1"))

    def test_a_wide_formula_fits(self):
        ROOT.update()
        text = self.show("$$" + "+".join(f"x_{{{n}}}" for n in range(30)) + "$$")
        picture = text.tk.call("image", "width", text.image_names()[0])
        self.assertLessEqual(picture, max(60, self.preview.line_width))


if __name__ == "__main__":
    unittest.main()
