"""Settings at the top of a note, page breaks, headers and footers, and lines kept
together across pages (widows and orphans)."""
import tempfile
import unittest
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.exporters.html_exporter import css_content
from marklatex.exporters.pdf.blocks import beside_side, bold_words, flows_beside
from marklatex.exporters.pdf.page import NotesPDF, behind, page_breaks
from marklatex.markup.front_matter import (
    fill_in,
    margin_text,
    page_number,
    split_front_matter,
    three_parts,
)
from marklatex.markup.highlighter import find_spans
from marklatex.markup.parser import parse
from marklatex.markup.rich_text import to_runs

SETTINGS = "---\ntitle: \"Maths: week 1\"\nheader: Left | | Right\nfooter: Page {page} of {pages}\n---\n"

try:
    import pymupdf
except ImportError:                                    # only needed to read the PDF's text back
    pymupdf = None


class FrontMatterTest(unittest.TestCase):

    def test_settings_are_read_and_taken_out(self):
        settings, body = split_front_matter(SETTINGS + "# Hello")
        self.assertEqual(settings, {"title": "Maths: week 1", "header": "Left | | Right",
                                    "footer": "Page {page} of {pages}"})
        self.assertEqual(body, "# Hello")

    def test_a_note_without_settings_is_left_alone(self):
        for text in ("# Hello", "---\n\nText under a rule", "---\nJust words\n---\n"):
            self.assertEqual(split_front_matter(text), ({}, text))

    def test_the_preview_and_the_blocks_leave_the_settings_out(self):
        self.assertEqual([b.kind for b in parse(SETTINGS + "# Hello")], ["heading"])
        self.assertNotIn("header", "".join(run.text for run in to_runs(SETTINGS + "Hi")))

    def test_the_editor_greys_the_settings_and_page_breaks(self):
        text = SETTINGS + "Hi\n\n\\newpage\n"
        comments = [text[start:end] for tag, start, end in find_spans(text) if tag == "comment"]
        self.assertEqual(comments, [SETTINGS, "\\newpage"])

    def test_fill_in_and_three_parts(self):
        self.assertEqual(fill_in("Page {page} of {pages} {nope}", {"page": "2", "pages": "5"}),
                         "Page 2 of 5 {nope}")
        self.assertEqual(three_parts("Centre"), ("", "Centre", ""))
        self.assertEqual(three_parts("L | R"), ("L", "", "R"))
        self.assertEqual(three_parts("L | C | R"), ("L", "C", "R"))

    def test_the_web_page_counts_pages_itself(self):
        self.assertEqual(css_content('Page {page} of {pages}, "{title}"', {"title": "T"}),
                         '"Page " counter(page) " of " counter(pages) ", \\"T\\""')


class PageBreakTest(unittest.TestCase):

    def test_newpage_is_a_block(self):
        self.assertEqual([b.kind for b in parse("One\n\\newpage\nTwo")],
                         ["paragraph", "pagebreak", "paragraph"])
        self.assertEqual(to_runs("\\pagebreak")[0].tags, ("rule",))      # the preview shows a line


class WidowsAndOrphansTest(unittest.TestCase):

    def lines_left(self, room: int) -> NotesPDF:
        """A page with room for that many 5 mm lines."""
        pdf = NotesPDF()
        pdf.add_page()
        pdf.set_y(pdf.page_break_trigger - room * 5 - 0.1)
        return pdf

    def test_everything_fits(self):
        self.assertEqual(page_breaks(self.lines_left(5), [5] * 5), set())

    def test_the_first_line_is_never_alone_at_the_bottom(self):
        self.assertEqual(page_breaks(self.lines_left(1), [5] * 5), {0})

    def test_the_last_line_is_never_alone_at_the_top(self):
        self.assertEqual(page_breaks(self.lines_left(4), [5] * 5), {3})

    def test_two_lines_go_over_together(self):
        self.assertEqual(page_breaks(self.lines_left(2), [5] * 3), {0})

    def test_an_ordinary_break(self):
        self.assertEqual(page_breaks(self.lines_left(3), [5] * 6), {3})


@unittest.skipIf(pymupdf is None, "pymupdf reads the PDF's text back")
class PagesInThePdfTest(unittest.TestCase):

    def export(self, text: str) -> list[str]:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "note.pdf"
        EXPORTERS["pdf"].export("Note", text, folder.name, path)
        document = pymupdf.open(stream=Path(path).read_bytes())
        self.title = document.metadata["title"]
        return [page.get_text() for page in document]

    def test_header_footer_title_and_a_page_break(self):
        pages = self.export(SETTINGS + "One\n\n\\newpage\n\nTwo")
        self.assertEqual(len(pages), 2)
        self.assertIn("Two", pages[1])
        self.assertNotIn("Two", pages[0])
        for number, text in enumerate(pages, start=1):
            self.assertIn("Left", text)
            self.assertIn(f"Page {number} of 2", text)
        self.assertEqual(self.title, "Maths: week 1")

    def test_first_page_page_start_and_khmer_digits(self):
        settings = ("---\nfirst-header: **Front page**\nheader: Inside\nfooter: Page {page} of {pages}\n"
                    "page-start: 2\nheader-band: red\nheader-rule: double\n---\n")
        pages = self.export(settings + "One\n\n\\newpage\n\nTwo")
        self.assertIn("Front page", pages[0])
        self.assertNotIn("**", pages[0])                   # bold, not its stars
        self.assertNotIn("Inside", pages[0])
        self.assertIn("Inside", pages[1])
        self.assertIn("Page 3 of 3", pages[1])
        khmer = self.export(settings.replace("page-start: 2", "page-digits: khmer") + "One")
        self.assertRegex(khmer[0], r"Page ១\s*of ១")       # (a reader may not see the gap after ១)

    def test_the_last_page_has_its_own_footer(self):
        pages = self.export("---\nfooter: Page {page} | Turn over\nlast-footer: Page {page} | The end\n---\n"
                            "One\n\n\\newpage\n\nTwo\n\n\\newpage\n\nThree")
        self.assertIn("Turn over", pages[0])
        self.assertIn("Turn over", pages[1])
        self.assertNotIn("Turn over", pages[2])
        self.assertIn("The end", pages[2])

    def test_a_small_note(self):
        pages = self.export("Words\n\n::: small\nA note under it\n:::")
        self.assertIn("A note under it", pages[0])

    def test_a_long_table_repeats_its_header(self):
        table = "| Name | Score |\n|---|---|\n" + "".join(f"| row{n} | {n} |\n" for n in range(90))
        pages = self.export(table)
        self.assertGreater(len(pages), 1)
        for text in pages:
            self.assertIn("Name", text)

    def test_a_heading_stays_with_its_text(self):
        filler = "\n\n".join(f"Line {n}" for n in range(37))
        pages = self.export(filler + "\n\n## Last heading\n\nIts text, and more of it")
        for text in pages:
            if "Last heading" in text:
                self.assertIn("Its text", text)

    def test_a_tips_box_title_stays_with_its_first_tip(self):
        tall = "\\begin{pmatrix} a \\\\ b \\\\ c \\\\ d \\\\ e \\end{pmatrix}"   # a tall first line
        box = f"> [!TIP] Box title\n> - First tip ${tall}$ here"
        for lines in range(18, 30):                        # the box a little lower each time
            filler = "\n\n".join(f"Line {n}" for n in range(lines))
            for text in self.export(filler + "\n\n" + box):
                if "Box title" in text:
                    self.assertIn("First tip", text, f"after {lines} lines")


class PagesOnTheWebPageTest(unittest.TestCase):

    def test_the_web_page_has_the_settings(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "note.html"
        EXPORTERS["html"].export("Note", SETTINGS + "One\n\n\\newpage\n\nTwo", folder.name, path)
        page = path.read_text(encoding="utf-8")
        self.assertIn("<title>Maths: week 1</title>", page)
        self.assertIn('@bottom-center { content: "Page " counter(page) " of " counter(pages);', page)
        self.assertIn('<div class="page-break"></div>', page)
        self.assertNotIn("header:", page)

    def test_first_page_colours_and_khmer_digits(self):
        from marklatex.exporters.html_exporter import page_css
        css = page_css({"header": "**Inside**", "first-header": "", "footer": "{page}",
                        "page-digits": "khmer", "footer-color": "red"}, {})
        self.assertIn('@top-center { content: "Inside";', css)          # without its stars
        self.assertIn("@top-center { content: none;", css.split("@page :first")[1])
        self.assertIn("counter(page, khmer)", css)
        self.assertIn("color: #d1242f", css)


class MarginSettingsTest(unittest.TestCase):

    def test_page_numbers(self):
        self.assertEqual(page_number({}, 3), "3")
        self.assertEqual(page_number({"page-start": "2"}, 3), "4")
        self.assertEqual(page_number({"page-digits": "khmer", "page-start": "10"}, 3), "១២")

    def test_the_first_page_has_its_own(self):
        settings = {"header": "Inside {page}", "first-header": ""}
        self.assertEqual(margin_text(settings, "header", 1, 2, {}), "")
        self.assertEqual(margin_text(settings, "header", 2, 2, {}), "Inside 2")
        self.assertEqual(margin_text({"header": "A"}, "header", 1, 1, {}), "A")

    def test_the_last_page_has_its_own(self):
        settings = {"footer": "Turn over", "first-footer": "Front", "last-footer": "End"}
        self.assertEqual([margin_text(settings, "footer", page, 3, {}) for page in (1, 2, 3)],
                         ["Front", "Turn over", "End"])
        self.assertEqual(margin_text(settings, "footer", 1, 1, {}), "Front")   # one page: page 1's


if __name__ == "__main__":
    unittest.main()


class BesideTest(unittest.TestCase):
    """place: right in a plot block: the words after it go beside it."""

    def test_bold_around_formulas(self):
        self.assertEqual(bold_words("Result 2: $a^2$ always"), "**Result 2:** $a^2$ **always**")
        self.assertEqual(bold_words("Tip"), "**Tip**")

    def test_what_goes_beside(self):
        drawing, words, heading = parse("```plot\nplace: right\nline: (0, 0) (1, 1)\n```\n\nWords\n\n## Next")
        self.assertEqual(beside_side(drawing, NotesPDF()), "right")
        self.assertEqual(beside_side(drawing, NotesPDF(columns=2)), "")      # no room in a column
        self.assertTrue(flows_beside(words))
        self.assertFalse(flows_beside(heading))

    def test_room_is_made_then_given_back(self):
        pdf = NotesPDF()
        pdf.add_page()
        width, top = pdf.epw, pdf.get_y()
        pdf.make_room("right", 60, top + 50)
        self.assertAlmostEqual(pdf.epw, width - 60 - NotesPDF.GAP / 2)
        pdf.set_y(top + 20)
        pdf.past_beside()                                   # still beside it
        self.assertLess(pdf.epw, width)
        pdf.end_beside()                                    # a heading: under the drawing
        self.assertAlmostEqual(pdf.epw, width)
        self.assertAlmostEqual(pdf.get_y(), top + 50)
        pdf.make_room("left", 60, top + 100)
        pdf.add_page()                                      # a new page: the full width
        self.assertAlmostEqual(pdf.epw, width)
        self.assertIsNone(pdf.beside)

    @unittest.skipIf(pymupdf is None, "pymupdf reads the PDF back")
    def test_a_formula_too_wide_for_beside_goes_under_the_drawing(self):
        wide = "+".join(f"x_{{{n}}}^{{{n}}}" for n in range(1, 16))
        text = ("```plot\nplace: right 45%\ncircle: (0, 0) radius 1\n```\n\n"
                f"Before ${wide}$ after.")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "wide.pdf"
            EXPORTERS["pdf"].export("Wide", text, folder, path)
            page = pymupdf.open(stream=Path(path).read_bytes())[0]
            drawing = page.get_image_info()[0]["bbox"]
            after = page.search_for("after.")[0]
        self.assertGreater(after.y0, drawing[3])            # under the drawing, not over it

    def test_a_pdf_with_words_beside_a_drawing(self):
        text = ("```plot\nplace: right\ncircle: (0, 0) radius 1\n```\n\n"
                + "Words beside it. " * 40 + "\n\n## Next")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "beside.pdf"
            EXPORTERS["pdf"].export("Beside", text, folder, path)
            self.assertGreater(path.stat().st_size, 1000)


class WebArcTest(unittest.TestCase):

    def test_katex_knows_the_wide_arc(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "arc.html"
            EXPORTERS["html"].export("Arc", "$\\arc{AB}$", folder, path)
            page = path.read_text(encoding="utf-8")
        self.assertIn('"\\\\arc": "\\\\overgroup{#1}"', page)     # \\arc in the page: \arc in JavaScript


@unittest.skipIf(pymupdf is None, "pymupdf isn't installed")
class KeepTogetherTest(unittest.TestCase):
    """A question's heading, its words, its drawing and its answers stay on one page,
    wherever the page ends."""
    QUESTION = ("#### Question 7\n\nIn the figure, the circle has radius 1. Find the area of the "
                "shaded part of it.\n\n```plot\ncircle: (0, 0) radius 1\n```\n\n"
                "::: grid\n- **A.** 1\n- **B.** 2\n- **C.** 3\n:::\n")

    def pages(self, text: str) -> "pymupdf.Document":
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "keep.pdf"
        EXPORTERS["pdf"].export("Keep", text, folder.name, path)
        return pymupdf.open(stream=Path(path).read_bytes())

    def test_wherever_the_page_ends(self):
        for filler in range(14, 30):                      # the question starts lower each time
            with self.subTest(filler=filler):
                document = self.pages("\n\n".join(["A line of words."] * filler) + "\n\n" + self.QUESTION)
                drawing = next(page.number for page in document if page.get_images())
                for words in ("Question 7", "shaded part", "A."):
                    found = next(page.number for page in document if words in page.get_text())
                    self.assertEqual(found, drawing)

    def test_a_short_paragraph_stays_with_its_heading(self):
        three_lines = "Words that fill a line. " * 14
        for filler in range(22, 30):
            with self.subTest(filler=filler):
                document = self.pages("\n\n".join(["A line of words."] * filler)
                                      + f"\n\n#### Heading\n\n{three_lines}")
                heading = next(page.number for page in document if "Heading" in page.get_text())
                words = next(page.number for page in document if "fill a line" in page.get_text())
                self.assertEqual(heading, words)

    def test_two_headings_stay_with_their_formula(self):
        for filler in range(20, 32):
            with self.subTest(filler=filler):
                document = self.pages("\n\n".join(["A line of words."] * filler)
                                      + "\n\n### Formulas\n\n#### Capacitors\n\n$$C = \\frac{Q}{U}$$\n")
                big = next(page.number for page in document if "Formulas" in page.get_text())
                small = next(page.number for page in document if "Capacitors" in page.get_text())
                self.assertEqual(big, small)
                self.assertEqual(small, next(page.number for page in document if page.get_images()))

    def test_a_heading_stays_with_a_table_of_any_size(self):
        for rows in range(8, 13):                         # 10: the biggest that isn't split
            with self.subTest(rows=rows):
                table = "| Row | Words |\n|:--|:--|\n" + "| cell | words |\n" * rows
                document = self.pages("\n\n".join(["A line of words."] * 19)
                                      + f"\n\n## Heading\n\n{table}")
                heading = next(page.number for page in document if "Heading" in page.get_text())
                self.assertEqual(heading, next(page.number for page in document if "cell" in page.get_text()))

    def test_a_lead_in_line_stays_with_its_box(self):
        for filler in range(24, 34):
            with self.subTest(filler=filler):
                box = "> [!NOTE] The answer\n> $x = 2$ and $y = 3$, the only pair.\n"
                document = self.pages("\n\n".join(["A line of words."] * filler) + "\n\nSo:\n\n" + box)
                lead = next(page.number for page in document if "So:" in page.get_text())
                box = next(page.number for page in document if "The answer" in page.get_text())
                self.assertEqual(lead, box)

    def test_a_small_table_is_not_split(self):
        table = "| x | y |\n|---|---|\n" + "".join(f"| {n} | {n * n} |\n" for n in range(1, 7))
        for filler in range(24, 34):
            with self.subTest(filler=filler):
                document = self.pages("\n\n".join(["A line of words."] * filler) + "\n\n" + table)
                pages = [page.number for page in document for word in page.get_text("words")
                         if word[4] in ("x", "1", "36")]
                self.assertEqual(len(set(pages)), 1)                  # its header, first and last row



@unittest.skipIf(pymupdf is None, "pymupdf isn't installed")
class CodeBoxTest(unittest.TestCase):
    """A code block's grey box, across pages and columns."""

    def pages(self, text: str) -> "pymupdf.Document":
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "code.pdf"
        EXPORTERS["pdf"].export("Code", text, folder.name, path)
        return pymupdf.open(stream=Path(path).read_bytes())

    def test_a_box_moved_behind_says_its_colour(self):
        """fpdf leaves out a colour that is already the current one; moved to the top of
        another page, the box would then be black."""
        pdf = NotesPDF()
        pdf.add_page()
        pdf.set_fill_color(230, 230, 230)                 # already the box's colour
        pdf.add_page()

        def box() -> None:
            pdf.set_fill_color(230, 230, 230)
            pdf.rect(10, 10, 50, 20, style="F")
        behind(pdf, 1, 0, box)
        moved = bytes(pdf.pages[1].contents).split(b"Q\n")[0]
        self.assertIn(b" rg", moved)

    def test_the_line_before_it_and_its_first_lines_stay_together(self):
        code = "\n".join(f"line {n}" for n in range(12))
        for filler in range(30, 42):                       # the block starts lower each time
            with self.subTest(filler=filler):
                document = self.pages("\n\n".join(["A line of words."] * filler)
                                      + f"\n\nThen:\n\n```text\n{code}\n```\n")
                lead = next(page.number for page in document if "Then:" in page.get_text())
                first = next(page.number for page in document if "line 0" in page.get_text())
                second = next(page.number for page in document if "line 1" in page.get_text())
                self.assertEqual((lead, first), (first, second))

    def test_a_letter_the_code_font_lacks_is_still_written(self):
        text = self.pages("```text\naxes: x \"t / s\", y \"v / m s⁻¹\"\n```\n")[0].get_text()
        self.assertIn("s⁻¹", text)
