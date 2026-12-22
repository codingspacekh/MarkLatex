"""The app's English fonts (assets.ENGLISH), and how they go with Khmer letters."""
import unittest

from marklatex.about import OWN_FILES
from marklatex.assets import ASSETS, ENGLISH, FONT_FILES, FONTS, GUIDES
from marklatex.markup.completion import suggest
from marklatex.markup.font_finder import APP_FONTS, find_font, writes_khmer
from tests.test_styles import Folder, letters, noted, pymupdf

NAMES = [name for names in ENGLISH.values() for name in names]
needs_pdf = unittest.skipIf(pymupdf is None, "needs PyMuPDF")
KHMER = "វិញ្ញាសា"


class FilesTest(unittest.TestCase):
    def test_every_file_is_listed_and_found_by_its_name(self):
        listed = {file for files in FONT_FILES.values() for file in files.values()}
        self.assertEqual(listed, {path.name for path in FONTS.glob("*.ttf")})
        for name in NAMES:
            for style, file in FONT_FILES[name].items():
                self.assertEqual(find_font(name).file(style), APP_FONTS / file)
            self.assertFalse(writes_khmer(name), name)

    def test_licences(self):
        licences = {file for _, file in OWN_FILES}
        for name in NAMES:
            licence = f"fonts/{name.replace(' ', '')}-OFL.txt"
            self.assertIn(licence, licences)
            self.assertIn("Open Font License", (ASSETS / licence).read_text(encoding="utf-8"))

    def test_the_guide_shows_each(self):
        guide = (GUIDES / "Cheat sheet - English fonts.md").read_text(encoding="utf-8")
        for name in NAMES:
            self.assertIn(f'{{font="{name}"}}', guide)


class SuggestTest(unittest.TestCase):
    FONTS = ("Anton", "Arial", "Lora", "Moul")

    def found(self, text):
        return [(item.label, item.detail) for item in suggest(text, len(text), True, self.FONTS).items]

    def test_what_each_is_good_for(self):
        usual = [("Lora", "textbook"), ("Anton", "punchy"), ("Moul", "Khmer, for titles"), ("Arial", "")]
        self.assertEqual(self.found("---\nfont: "), usual)
        self.assertEqual(self.found('A [x]{font="'), usual)
        self.assertEqual(self.found("```style\nh1 { font: "), usual)


class PartsTest(Folder):
    @needs_pdf
    def test_a_style_in_the_note_is_over_heading_font(self):
        text = noted("h1 { font: Anton }", "# Big\n\n## Small", "heading-font: Lora")
        found = {span[0]: span[3] for span in letters(self.exported("pdf", text)[0])}
        self.assertIn("Anton", found["Big"])
        self.assertIn("Lora", found["Small"])
        (self.folder / "mine.style").write_text("h1 { font: Anton }", encoding="utf-8")    # (a file's isn't)
        page = self.exported("pdf", "---\nstyle: mine\nheading-font: Lora\n---\n# Big")[0]
        self.assertIn("Lora", letters(page)[0][3])

    @needs_pdf
    def test_khmer_in_a_heading_is_bold(self):
        for more in ("", "font: Lora\n", "khmer-font: Battambang\n"):
            page = self.exported("pdf", f"---\n{more}heading-font: Playfair Display\n---\n# Part {KHMER}")[0]
            fonts = [span[3] for span in letters(page)]
            self.assertTrue(all("Bold" in font for font in fonts), (more, fonts))
            self.assertEqual(len(set(fonts)), 2, fonts)

    @needs_pdf
    def test_real_italics(self):
        page = self.exported("pdf", "---\nfont: Lora\n---\na **b** *c* ***d***")[0]
        fonts = {span[0].strip(): span[3].split("+")[-1] for span in letters(page)}
        self.assertEqual(len({fonts[letter] for letter in "abcd"}), 4, fonts)

    @needs_pdf
    def test_a_heading_goes_on_with_what_leads_in_to_a_table(self):
        table = "| a |\n|---|\n" + "| b |\n" * 8
        for lines in range(24, 34):
            pdf = self.exported("pdf", "x\n\n" * lines + f"### Title\n\nLeads in:\n\n{table}")
            pages = [number for number, page in enumerate(pdf) for words in ("Title", "Leads in")
                     if words in page.get_text()]
            self.assertEqual(pages[0], pages[1], lines)

    def test_web_page(self):
        fonts = "font: Lora\nheading-font: Anton\nheader: Hi\nheader-font: Bangers"
        page = self.exported("html", f"---\n{fonts}\n---\nx")
        for file in ("lora@5/400", "lora@5/700", "lora@5/400-italic", "lora@5/700-italic", "anton@5/400"):
            self.assertIn(f"@fontsource/{file}.css", page)
        self.assertNotIn("anton@5/700", page)
        self.assertIn("body::before { content: 'Aក'; font-family: 'Bangers'", page)

    def test_latex(self):
        page = self.exported("tex", noted("h1 { font: Anton }", f"# Big\n\n## Part {KHMER}\n\n{KHMER}",
                                          "font: Lora\nheading-font: Raleway"))
        self.assertRegex(page, r"\\section\*\{\\notefont[A-Z]+face Big\}")
        self.assertRegex(page, r"\\subsection\*\{\{\\notefont[A-Z]+face Part \{\\khmerfont " + KHMER)


if __name__ == "__main__":
    unittest.main()
