"""A border around the pages of a note (markup/page_border.py), in each output."""
import unittest

from marklatex.markup.completion import suggest
from marklatex.markup.page_border import page_border, read_page_border
from marklatex.markup.styles import read_sheet
from tests.test_styles import Folder, letters, pymupdf

needs_pdf = unittest.skipIf(pymupdf is None, "needs PyMuPDF")
POINT = 72 / 25.4
MARGINS = {"top": 10.0, "right": 10.0, "bottom": 10.0, "left": 10.0}
LONG = "\n\n".join(f"Paragraph {number}, with a few words in it that go on to the end of its line and "
                   "past it, down to the next one." for number in range(60))


def border(said="solid", **more):
    return page_border({"page-border": said} | {f"page-border-{name}": value for name, value in more.items()})


class ReadTest(unittest.TestCase):
    def test_none(self):
        self.assertIsNone(page_border({}))
        self.assertIsNone(border("none"))

    def test_what_it_says(self):
        usual = border("double blue")
        self.assertEqual((len(usual.lines), usual.gap, usual.pages, usual.corners, usual.around_text),
                         (2, 10, "all", "square", False))
        self.assertEqual(border("double blue"), border("blue double"))
        said = border("2 dashed #1d4e89", gap="5mm", pages="not first", corners="fancy", around="text")
        self.assertAlmostEqual(said.lines[0][1] * POINT, 2)
        self.assertEqual((said.colour, said.gap, said.pages, said.corners, said.around_text),
                         ("#1d4e89", 5, "not-first", "fancy", True))
        self.assertGreater(border("thick").thick, border("thin").thick)
        outside, inside = border("thick-thin").lines
        self.assertGreater(outside[1], inside[1])

    def test_which_pages(self):
        self.assertEqual([[border(pages=pages).on(page) for page in (1, 2, 3)]
                          for pages in ("all", "first", "not-first")],
                         [[True, True, True], [True, False, False], [False, True, True]])

    def test_as_a_style(self):
        sheet = read_sheet("page { border: double blue; border-gap: 8mm; border-corners: fancy; "
                           "border-pages: first; border-around: text }")
        self.assertEqual(sheet.problems, [])
        self.assertEqual(sheet.settings, {"page-border": "double blue", "page-border-gap": "8mm",
                                          "page-border-corners": "fancy", "page-border-pages": "first",
                                          "page-border-around": "text"})
        self.assertIsNone(read_page_border("wobbly"))
        self.assertIn("double blue", read_sheet("page { border: wobbly }").problems[0])
        self.assertEqual(read_sheet("h1 { border: 1 solid red }").problems, [])    # (a box's own: as it was)

    def test_suggested(self):
        for text in ("---\npage-border: do", "```style\npage { border: do"):
            self.assertIn("double", [item.label for item in suggest(text, len(text), True).items])


class ShapeTest(unittest.TestCase):
    def test_it_stays_where_it_should(self):
        for corners in ("square", "rounded", "fancy"):
            for around in ("page", "text"):
                one = border("thick-thin", corners=corners, around=around)
                sides = one.margins(MARGINS, True, True)
                points = [point for stroke in one.strokes(210, 297, sides) for _, numbers in stroke.path
                          for point in zip(numbers[::2], numbers[1::2], strict=True)]
                across, down = [x for x, _ in points], [y for _, y in points]
                self.assertGreater(min(across + down), 3)
                self.assertLess(max(across), 207)
                self.assertLess(max(down), 294)
                self.assertAlmostEqual(min(across), 210 - max(across), 3)      # (the same on both sides)

    def test_the_words_keep_clear(self):
        one = border("thick", gap="15mm")
        self.assertGreater(one.margins(MARGINS, False, False)["left"], 15 + one.thick)
        wide = {side: 40.0 for side in MARGINS}
        self.assertEqual(one.margins(wide, True, True), wide)


class ExportTest(Folder):
    def lines(self, page, colour="#1d4e89"):
        """The boxes round the border's lines on a page."""
        want = tuple(int(colour[at:at + 2], 16) / 255 for at in (1, 3, 5))
        return [shape["rect"] for shape in page.get_drawings() if shape.get("color")
                and all(abs(a - b) < 0.01 for a, b in zip(shape["color"], want, strict=True))]

    def note(self, more="", body=LONG):
        return (f"---\nheader: Left | | Right\nfooter: | {{page}} |\npage-border: double #1d4e89\n{more}---\n"
                f"{body}")

    @needs_pdf
    def test_pdf_has_everything_inside(self):
        for more in ("", "font-size: 8\n", "paper: a5 landscape\n", "columns: 2\n"):
            pdf = self.exported("pdf", self.note(more))
            for page in pdf:
                outer, inner = self.lines(page)
                self.assertAlmostEqual(outer.x0, 10 * POINT, delta=1)
                self.assertAlmostEqual(page.rect.height - outer.y1, 10 * POINT, delta=1)
                for text, _, _, _, left, top in letters(page):
                    self.assertTrue(inner.x0 < left < inner.x1 and inner.y0 < top < inner.y1, text)

    @needs_pdf
    def test_pdf_with_the_header_outside(self):
        page = self.exported("pdf", self.note("page-border-around: text\n"))[0]
        outer, inner = self.lines(page)
        tops = {text.strip(): (left, top) for text, _, _, _, left, top in letters(page)}
        self.assertLess(tops["Left"][1], outer.y0 - 5)
        self.assertGreater(tops["1"][1], outer.y1)
        self.assertGreater(min(top for text, (_, top) in tops.items() if text.startswith("Para")), inner.y0)

    @needs_pdf
    def test_pdf_pages(self):
        for pages, wanted in (("first", [True, False]), ("not-first", [False, True])):
            pdf = self.exported("pdf", self.note(f"page-border-pages: {pages}\n"))
            self.assertEqual([bool(self.lines(page)) for page in pdf][:2], wanted)

    @needs_pdf
    def test_pdf_facing_pages(self):
        book = "page-border-around: text\nmargin-inside: 3cm\nmargin-outside: 1.5cm\n"
        pdf = self.exported("pdf", self.note(book))
        first, second = (self.lines(page)[0] for page in list(pdf)[:2])
        self.assertAlmostEqual(first.x0, pdf[0].rect.width - second.x1, delta=1)
        self.assertGreater(first.x0, second.x0 + 20)

    def test_web(self):
        page = self.exported("html", self.note("page-border-pages: first\n"))
        self.assertIn("@page { size: 210mm 297mm; }", page)
        self.assertIn("@top-left-corner { content: none;", page)
        self.assertEqual(page.count("@page :first { margin:"), 1)
        self.assertEqual(page.count("data:image/svg+xml"), 1)
        self.assertNotIn("@top-left-corner", self.exported("html", "No border"))

    def test_latex(self):
        page = self.exported("tex", self.note("page-border-pages: not-first\n"))
        self.assertIn(r"\AddToShipoutPictureBG{\ifnum\value{page}=1 \else", page)
        self.assertEqual(page.count(r"\draw[colour1, line width="), 2)
        self.assertIn(r"\usepackage{tikz}", page)
        self.assertEqual(page.count("{"), page.count("}"))
        self.assertNotIn("tikz", self.exported("tex", "No border"))


if __name__ == "__main__":
    unittest.main()
