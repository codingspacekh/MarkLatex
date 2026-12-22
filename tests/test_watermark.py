"""A watermark on every page (markup/watermark.py), and the app's Khmer fonts for each part of a note."""
import math
import unittest

from PIL import Image

from marklatex.about import OWN_FILES
from marklatex.assets import ASSETS, FONT_FILES, KHMER_TEXT, KHMER_TITLES, NO_LATIN
from marklatex.markup.completion import suggest
from marklatex.markup.font_finder import APP_FONTS, find_font, writes_khmer
from marklatex.markup.note import read_note
from marklatex.markup.rich_text import BLOCK_LOOK, block_runs
from marklatex.markup.styles import look_of, read_sheet
from marklatex.markup.watermark import watermark
from tests.test_styles import Folder, letters, noted, pymupdf

needs_pdf = unittest.skipIf(pymupdf is None, "needs PyMuPDF")
KHMER = "វិញ្ញាសា"


def mark(**said):
    settings = {"watermark": said.pop("words", "DRAFT")}
    return watermark(settings | {f"watermark-{name}": value for name, value in said.items()},
                     {"title": "Exam"})


class ReadTest(unittest.TestCase):
    def test_usual(self):
        self.assertIsNone(watermark({}, {}))
        self.assertIsNone(mark(words="none"))
        usual = mark()
        self.assertEqual((usual.words, usual.picture, usual.angle, usual.opacity, usual.over),
                         ("DRAFT", "", 45, 0.12, False))
        logo = mark(words="images/logo.png")
        self.assertEqual((logo.words, logo.picture, logo.angle), ("", "images/logo.png", 0))

    def test_what_it_says(self):
        said = mark(words="{title} copy", color="red", opacity="20%", angle="-30", size="50%", layer="over")
        self.assertEqual((said.words, said.colour, said.opacity, said.angle, said.share, said.over),
                         ("Exam copy", "#d1242f", 0.2, -30, 0.5, True))
        self.assertEqual((mark(size="90").points, mark(opacity="0.3").opacity), (90, 0.3))
        self.assertEqual((mark(opacity="lots").opacity, mark(size="big").points), (0.12, 0))

    def test_it_stays_on_the_page(self):
        for angle in (0, 30, 45, 90):
            wide = mark(angle=str(angle), size="150%").width(210, 297)
            self.assertLessEqual(wide * abs(math.cos(math.radians(angle))), 210)

    def test_as_a_style(self):
        sheet = read_sheet('watermark { words: "DRAFT"; color: red; opacity: 10%; angle: 30; layer: over }')
        self.assertEqual(sheet.problems, [])
        self.assertEqual(sheet.settings, {
            "watermark": "DRAFT", "watermark-color": "red", "watermark-layer": "over",
            "watermark-opacity": "10%", "watermark-angle": "30"})
        for wrong in ("opacity: 300%", "angle: steep", "size: 0", "layer: under"):
            self.assertEqual(len(read_sheet(f"watermark {{ {wrong} }}").problems), 1, wrong)


class WatermarkTest(Folder):
    TWO = "One\n\n\\newpage\n\nTwo"

    @needs_pdf
    def test_on_every_page_of_a_pdf(self):
        pdf = self.exported("pdf", f"---\nwatermark: DRAFT\n---\n{self.TWO}")
        self.assertEqual(len(pdf), 2)
        for page in pdf:
            big = [span for span in letters(page) if span[2] > 60]
            self.assertEqual("".join(span[0] for span in big).replace(" ", ""), "DRAFT")
        usual = [span[1:3] for span in letters(pdf[1]) if span[0].strip() == "Two"]
        plain = self.exported("pdf", self.TWO)
        self.assertEqual(usual, [span[1:3] for span in letters(plain[1]) if span[0].strip() == "Two"])

    @needs_pdf
    def test_behind_or_over(self):
        def order(layer):
            text = self.exported("pdf", f"---\nwatermark: DRAFT\nwatermark-layer: {layer}\n---\nwords")[0]
            sizes = [span["size"] for span in text.get_texttrace()]
            return sizes.index(max(sizes))
        self.assertEqual(order("behind"), 0)
        self.assertGreater(order("over"), 0)

    @needs_pdf
    def test_picture(self):
        Image.new("RGB", (40, 20), "red").save(self.folder / "logo.png")
        def pale(name):
            """Where the page is pale red: left, top, right, bottom."""
            page = self.exported("pdf", f"---\nwatermark: {name}\n---\nHi")[0].get_pixmap()
            seen = [(x, y) for x in range(page.width) for y in range(page.height)
                    if page.pixel(x, y) == (255, 217, 217)]
            across, down = zip(*seen, strict=True) if seen else ((), ())
            return page, (min(across), min(down), max(across), max(down)) if seen else ()
        page, (left, top, right, bottom) = pale("logo.png")
        self.assertAlmostEqual((left + right) / 2, page.width / 2, delta=1.5)
        self.assertAlmostEqual((top + bottom) / 2, page.height / 2, delta=1.5)
        self.assertAlmostEqual((right - left) / page.width, 0.5, delta=0.01)
        self.assertEqual(pale("gone.png")[1], ())

    def test_web_page(self):
        page = self.exported("html", "---\nwatermark: A <b> & c\nwatermark-color: red\n---\nHi")
        self.assertIn('<div class="watermark" aria-hidden="true"', page)
        self.assertIn("color: #d1242f", page)
        self.assertNotIn("<b> &", page)
        self.assertNotIn("watermark", self.exported("html", "Hi"))
        Image.new("RGB", (4, 4), "red").save(self.folder / "logo.png")
        self.assertIn('src="data:image/png', self.exported("html", "---\nwatermark: logo.png\n---\nHi"))

    def test_latex(self):
        page = self.exported("tex", "---\nwatermark: 100% DRAFT\nwatermark-layer: over\n---\nHi")
        self.assertIn(r"\AddToShipoutPictureFG{\AtPageCenter", page)
        self.assertIn(r"\usepackage{eso-pic}", page)
        self.assertIn(r"100\% DRAFT", page)
        self.assertNotIn("eso-pic", self.exported("tex", "Hi"))


class KhmerFontsTest(unittest.TestCase):
    def test_each_is_there_with_its_licence(self):
        licences = {file for _, file in OWN_FILES}
        for name in (*KHMER_TEXT, *KHMER_TITLES):
            for style, file in FONT_FILES[name].items():
                self.assertEqual(find_font(name).file(style), APP_FONTS / file)
            self.assertTrue(writes_khmer(name), name)
            licence = f"fonts/{name.replace(' ', '')}-OFL.txt"
            self.assertIn(licence, licences)
            self.assertIn("Open Font License", (ASSETS / licence).read_text(encoding="utf-8"))
        self.assertFalse(writes_khmer("Sora"))

    def test_suggested_first(self):
        text = "---\nkhmer-font: "
        found = suggest(text, len(text), True, ("Arial", "Moul", "Siemreap"))
        self.assertEqual([(item.label, item.detail) for item in found.items],
                         [("Siemreap", "Khmer, for text"), ("Moul", "Khmer, for titles"), ("Arial", "")])


class PartsTest(Folder):
    """h2 { khmer-font: Moul }, list 1 { font: Hanuman } ..."""
    STYLE = ("text { khmer-font: Battambang }\nh2 { khmer-font: Koulen }\n"
             "list 1 { khmer-font: Siemreap; color: red }\n"
             "list 2 { font: Hanuman }\ntable { khmer-font: Nokora }\n.key { khmer-font: Moul }")
    BODY = (f"## {KHMER} head\n\n{KHMER} [{KHMER} key]{{.key}}\n\n1. {KHMER} item\n    1. {KHMER} inner\n\n"
            f"| {KHMER} | b |\n|---|---|\n| {KHMER} | d |\n")

    @needs_pdf
    def test_pdf(self):
        header = f"header: {KHMER}\nheader-font: Bokor"
        page = self.exported("pdf", noted(self.STYLE, self.BODY, header))[0]
        used = {span[3].split("+")[-1].split("-")[0] for span in letters(page)}
        for font in ("Koulen", "Battambang", "Moul", "Siemreap", "Hanuman", "Nokora", "Bokor"):
            self.assertTrue(any(font in name for name in used), (font, used))
        found = {span[0].strip(): span for span in letters(page)}
        inner = next(span for words, span in found.items() if "inner" in words)
        self.assertNotIn("Koulen", found["head"][3])              # khmer-font: not the Latin letters
        self.assertIn("Hanuman", inner[3])
        self.assertEqual((found["item"][1], inner[1]), ("#d1242f", "#d1242f"))

    @needs_pdf
    def test_a_font_without_latin_letters(self):
        for setting in ("font", "khmer-font"):
            page = self.exported("pdf", f"---\n{setting}: Siemreap\n---\n{KHMER} abc")[0]
            found = {span[0].strip(): span[3] for span in letters(page)}
            self.assertNotIn("Siemreap", found["abc"])
            self.assertTrue(any("Siemreap" in font for font in found.values()))
        self.assertEqual(NO_LATIN, ("Siemreap",))

    def test_web_page(self):
        page = self.exported("html", noted(self.STYLE, self.BODY))
        self.assertIn("unicode-range: U+1780-17FF", page)
        self.assertIn("@fontsource/koulen@5/files/koulen-khmer-400-normal.woff2", page)
        self.assertRegex(page, r'<ol[^>]*style="[^"]*Siemreap km')

    def test_latex(self):
        page = self.exported("tex", noted(self.STYLE, self.BODY))
        self.assertIn("Koulen-Regular.ttf", page)
        self.assertIn(r"\let\khmerfont\notefont", page)

    def test_preview(self):
        note = read_note(noted(self.STYLE, self.BODY), "n")
        runs = [run for run in block_runs(note.blocks) if hasattr(run, "tags")]
        inner = next(run for run in runs if "inner" in run.text)
        looks = [look_of(tag[len(BLOCK_LOOK):]) for tag in inner.tags if tag.startswith(BLOCK_LOOK)]
        self.assertIn("Hanuman", [look.get("font") for look in looks])
        self.assertIn("Siemreap", [look.get("khmer-font") for look in looks])

    def test_a_font_inside_is_for_its_khmer_letters_too(self):
        outer, inner = look_of("khmer-font: Moul; color: red"), look_of("font: Hanuman")
        self.assertEqual(outer.around(inner).values, {"color": "red", "font": "Hanuman"})


if __name__ == "__main__":
    unittest.main()
