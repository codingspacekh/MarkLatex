"""Coloured badges ([EASY]{.green}), headings in a band (## Lesson {.band}), answers
in a grid (::: grid) and the two extra boxes ([!QUOTE] and [!EXAMPLE])."""
import tempfile
import unittest
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.exporters.html_renderer import to_html
from marklatex.exporters.pdf.blocks import bold_words
from marklatex.markup.parser import Span, parse, parse_inline
from marklatex.markup.rich_text import Table, to_runs
from marklatex.markup.table_layout import lay_out

try:
    import pymupdf
except ImportError:                                    # only needed to read the PDF back
    pymupdf = None

ANSWERS = "::: grid\n- **A.** $30°$\n- **B.** $45°$\n- **C.** $60°$\n- **D.** $90°$\n:::"


class BadgeTest(unittest.TestCase):
    def test_a_badge_is_words_and_a_colour(self):
        self.assertEqual(parse_inline("Example 1 [EASY]{.green}"),
                         [Span("text", "Example 1 "), Span("badge", "EASY", "green")])

    def test_a_link_is_still_a_link(self):
        self.assertEqual(parse_inline("[site](https://a.org)"), [Span("link", "site", "https://a.org")])

    def test_square_brackets_alone_stay_words(self):
        self.assertEqual(parse_inline("[EASY] {.green}"), [Span("text", "[EASY] {.green}")])

    def test_the_web_page_gets_its_colour_class(self):
        self.assertIn('<span class="badge badge-red">HARD</span>', to_html("[HARD]{.red}"))

    def test_the_preview_tags_it_with_its_colour(self):
        runs = to_runs("Try [HARD]{.red}")
        self.assertIn(("p", "badge", "badge_red"), [run.tags for run in runs])

    def test_a_badge_in_a_heading_keeps_the_heading_size(self):
        runs = to_runs("# Module 9 [Geometry]{.blue}")
        self.assertIn(("h1", "badge_blue"), [run.tags for run in runs])

    def test_a_box_title_is_bold_around_its_badge(self):
        self.assertEqual(bold_words("Example 4 [HARD]{.red}"), "**Example 4** [HARD]{.red}")


class BandTest(unittest.TestCase):
    def test_classes_come_off_the_heading(self):
        heading = parse("## Lesson 1 {.band}")[0]
        self.assertEqual((heading.text, heading.style), ("Lesson 1", "band"))

    def test_a_colour_too(self):
        self.assertEqual(parse("## Lesson {.band .blue}")[0].style, "band blue")

    def test_braces_in_a_heading_without_a_dot_stay(self):
        self.assertEqual(parse("## Sets {1, 2}")[0].text, "Sets {1, 2}")

    def test_the_web_page_gets_the_class(self):
        self.assertEqual(to_html("## Lesson {.band .blue}"), '<h2 class="band blue">Lesson</h2>')

    def test_the_preview_tags_it_with_its_colour(self):
        runs = to_runs("## Lesson {.band}")
        self.assertTrue(all("band_ink" in run.tags for run in runs))


class HeadingLookTest(unittest.TestCase):
    """## Answer {.center .underline .blue} and ## Title {.band .pale .orange}."""

    def test_the_preview_tags(self):
        tags = to_runs("## Answer {.center .underline .blue}")[0].tags
        self.assertTrue({"centered", "underlined", "heading_blue"} <= set(tags))
        self.assertIn("band_pale_orange", to_runs("## Title {.band .pale .orange}")[0].tags)

    def test_the_web_page_styles(self):
        page = folder_page("## Answer {.center .blue}")
        self.assertIn(".center { text-align: center; }", page)
        self.assertIn(".band.pale.orange", page)


def folder_page(text: str) -> str:
    folder = tempfile.TemporaryDirectory()
    try:
        path = Path(folder.name) / "note.html"
        EXPORTERS["html"].export("Note", text, folder.name, path)
        return path.read_text(encoding="utf-8")
    finally:
        folder.cleanup()


class GridTest(unittest.TestCase):
    def test_a_grid_is_a_plain_table(self):
        grid = parse(ANSWERS + "\n\nAfter")[0]
        self.assertTrue(grid.plain)
        self.assertEqual(grid.rows, [["**A.** $30°$", "**B.** $45°$", "**C.** $60°$", "**D.** $90°$"]])
        self.assertEqual(parse(ANSWERS + "\n\nAfter")[1].text, "After")

    def test_a_count_gives_the_columns(self):
        grid = parse("::: grid 2\n- a\n- b\n- c\n:::")[0]
        self.assertEqual(grid.rows, [["a", "b"], ["c", ""]])

    def test_long_answers_take_fewer_columns(self):
        items = "".join(f"- answer number {n} is a long sentence about angles\n" for n in range(4))
        self.assertEqual(len(parse(f"::: grid\n{items}:::")[0].align), 1)

    def test_another_div_just_holds_its_blocks(self):
        self.assertEqual([block.kind for block in parse("::: note\nHello\n:::")], ["paragraph"])

    def test_a_paragraph_stops_at_a_div(self):
        self.assertEqual(parse("Choose one:\n" + ANSWERS)[0].text, "Choose one:")

    def test_the_web_page_has_as_many_columns_as_fit(self):
        page = to_html(ANSWERS)
        self.assertIn('<div class="grid" style="--share: calc((100% - 4 * 1.5em) / 4);">', page)
        self.assertIn("<div><strong>A.</strong> <span class=\"math\">30°</span></div>", page)
        self.assertNotIn("<table", page)

    def test_the_preview_has_no_header_or_stripes(self):
        table = next(run for run in to_runs("::: grid 1\n- a\n- b\n- c\n:::") if isinstance(run, Table))
        runs, _ = lay_out(table, 400, len)
        tags = {tag for run in runs for tag in run.tags}
        self.assertNotIn("th", tags)
        self.assertNotIn("stripe", tags)

    def test_the_preview_spreads_it_out(self):
        table = next(run for run in to_runs("::: grid\n- a\n- b\n:::") if isinstance(run, Table))
        _, stops = lay_out(table, 400, len)
        self.assertGreater(stops[2], 150)              # the second column starts far along


class BoxTest(unittest.TestCase):
    def test_quote_and_example_boxes(self):
        quote, example = parse("> [!QUOTE] Euclid\n> No royal road.\n\n> [!EXAMPLE]\n> Find x.")
        self.assertEqual((quote.alert, quote.title), ("quote", "Euclid"))
        self.assertEqual((example.alert, example.title), ("example", "Example"))

    def test_the_web_page_colours_them(self):
        self.assertIn("markdown-alert-quote", to_html("> [!QUOTE]\n> Hi"))


@unittest.skipIf(pymupdf is None, "pymupdf isn't installed")
class PdfTest(unittest.TestCase):
    def export(self, text: str) -> "pymupdf.Document":
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "note.pdf"
        EXPORTERS["pdf"].export("Note", text, folder.name, path)
        return pymupdf.open(stream=Path(path).read_bytes())

    def test_a_badge_shows_its_words_only(self):
        note = "Example [HARD]{.red}\n\n> [!EXAMPLE] Example 4 [EASY]{.green}\n> Go."
        text = self.export(note)[0].get_text()
        self.assertIn("HARD", text)
        self.assertIn("EASY", text)
        self.assertNotIn("{", text)

    def test_grid_answers_share_a_line(self):
        page = self.export(ANSWERS)[0]
        tops = {round(word[1]) for word in page.get_text("words") if word[4] in ("A.", "B.", "C.", "D.")}
        self.assertEqual(len(tops), 1)

    def test_a_heading_in_the_middle(self):
        page = self.export("## Answer {.center}\n\nWords.")[0]
        word = next(word for word in page.get_text("words") if word[4] == "Answer")
        self.assertAlmostEqual((word[0] + word[2]) / 2, page.rect.width / 2, delta=3)

    def test_a_band_is_dark_with_white_words(self):
        page = self.export("## Lesson 1 {.band}")[0]
        word = next(word for word in page.get_text("words") if word[4] == "Lesson")
        picture = page.get_pixmap(clip=pymupdf.Rect(word[0] - 6, word[1], word[0] - 2, word[3]))
        self.assertLess(sum(picture.pixel(1, picture.height // 2)), 200)   # dark, just before it


if __name__ == "__main__":
    unittest.main()
