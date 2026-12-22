"""Icons by name (:book:), emoji in colour, and icon: in a style (markup/icons.py)."""
import unittest

from fontTools.ttLib import TTFont

from marklatex.about import OWN_FILES
from marklatex.assets import ASSETS, EMOJI_FONT, ICON_FONT
from marklatex.markup.completion import suggest
from marklatex.markup.highlighter import RULES
from marklatex.markup.icons import EMOJI, LETTERS, OTHER_NAMES, icon, read_icon, with_icons
from marklatex.markup.note import read_note
from marklatex.markup.parser import parse_inline, plain_words
from marklatex.markup.styles import read_sheet
from marklatex.models.starter_notes import guides
from tests.test_styles import Folder, letters, noted, pymupdf

needs_pdf = unittest.skipIf(pymupdf is None, "needs PyMuPDF")
BOOK, PENCIL = LETTERS["book"], LETTERS["pencil"]


class NamesTest(unittest.TestCase):
    def test_the_font_has_each(self):
        with TTFont(ICON_FONT) as font:
            letters, shapes = font.getBestCmap(), font["glyf"]
            self.assertIn(ord(" "), letters)               # (XeLaTeX measures a space in each font)
            for name, letter in LETTERS.items():
                self.assertGreater(shapes[letters[ord(letter)]].numberOfContours, 0, name)

    def test_other_names(self):
        self.assertEqual((icon("idea"), icon(":Book:"), icon("nothing")), (LETTERS["lightbulb"], BOOK, ""))
        for other, name in OTHER_NAMES.items():
            self.assertNotIn(other, LETTERS)
            self.assertIn(name, LETTERS)

    def test_where_they_are(self):
        self.assertEqual(with_icons("A :book: **:book:** (:book:)"), f"A {BOOK} **{BOOK}** ({BOOK})")
        for text in ("`:book:`", r"\:book:", "10:30:45", ":nothing:", "$a:book:b$", "[a](x:book:)",
                     "https://a.b/:book:", "a:book:b", "::: book :::", "[a]{.x :book:}"):
            self.assertEqual(with_icons(text), text)

    def test_the_words_themselves(self):
        note = read_note(r"Write \:book: here", "t")
        words = "".join(span.text for span in parse_inline(note.blocks[0].text))
        self.assertEqual(words, "Write :book: here")
        self.assertEqual(plain_words(":book: Chapter 1"), "Chapter 1")

    def test_the_guide_shows_each(self):
        guide = guides()["Cheat sheet - Icons and symbols"]
        for name in LETTERS:
            self.assertIn(f":{name}: `:{name}:`", guide)
        for other in OTHER_NAMES:
            self.assertIn(f"`:{other}:`", guide)

    def test_licences(self):
        files = {file for _, file in OWN_FILES}
        for file in ("icons/Phosphor-LICENSE.txt", "icons/Twemoji-LICENSE.md"):
            self.assertIn(file, files)
            self.assertTrue((ASSETS / file).is_file())


class EmojiTest(unittest.TestCase):
    def test_what_is_one(self):
        for emoji in "😀 📚 ⚡ ⚠️ ✏️ 🇰🇭 👩‍🏫 👍🏽 1️⃣ ❤️ 👨‍👩‍👧 🏴‍☠️".split():
            self.assertIsNotNone(EMOJI.fullmatch(emoji), emoji)
        for sign in "★ ✓ ⚠ ☀ ✏ → ▶ © 1 # é ក ①".split():
            self.assertIsNone(EMOJI.search(sign), sign)

    def test_the_font_has_them(self):
        with TTFont(EMOJI_FONT) as font:
            letters = font.getBestCmap()
        for emoji in "😀📚✅❌💡📝🎯🔬⏰🏆👍🇰🇭":
            self.assertIn(ord(emoji), letters)


class SuggestTest(unittest.TestCase):
    def found(self, text, asked=False):
        found = suggest(text, len(text), asked)
        return [item.label for item in found.items] if found else []

    def test_after_a_colon(self):
        self.assertEqual(self.found("See :boo")[0], ":book:")
        self.assertIn(":lightbulb:", self.found("- :li"))
        for text in ("Time 10:3", "Note:", "::", "http:"):
            self.assertNotIn(":book:", self.found(text))

    def test_in_a_style(self):
        self.assertIn("pencil", self.found("```style\n.task { icon: pen", True))

    def test_in_the_editor(self):
        found = [name for name, rule in RULES for part in rule.finditer("a :book: b") if part[0] == ":book:"]
        self.assertEqual(found, ["link"])
        others = [part[0] for _, rule in RULES for part in rule.finditer("a :nothing:")]
        self.assertNotIn(":nothing:", others)


class StyleTest(unittest.TestCase):
    def blocks(self, style, body):
        note = read_note(noted(style, body), "t")
        self.assertEqual(note.problems, ())
        return note.blocks

    def test_what_it_can_be(self):
        self.assertEqual([read_icon(said) for said in ("pencil", ":idea:", "★", "⚠️", "pencl", "two words")],
                         ["pencil", "idea", "★", "⚠️", None, None])
        self.assertIn("icon: pencl", read_sheet(".a { icon: pencl }").problems[0])

    def test_before_a_heading_or_a_title(self):
        self.assertEqual(self.blocks("h2 { icon: pencil }", "## One")[0].text, f"{PENCIL} One")
        style = '.task { icon: pencil; title: "Task {number}" }'
        self.assertEqual(self.blocks(style, "::: task\nSolve.\n:::")[0].title, f"{PENCIL} Task 1")

    def test_before_the_first_words(self):
        block = self.blocks(".hint { icon: pencil; icon-color: red }", "::: hint\nThink.\n:::")[0]
        self.assertEqual(block.title, "")
        self.assertEqual(block.blocks[0].text, f'[{PENCIL}]{{style="color: red"}} Think.')

    def test_a_list_and_words(self):
        note = read_note("---\nbullets: :check: green\n---\n- one", "t")
        self.assertEqual(note.problems, ())
        text = self.blocks(".key { icon: key }", "a [word]{.key}")[0].text
        self.assertEqual(plain_words(text), "a word")
        self.assertIn(LETTERS["key"], "".join(span.text for span in parse_inline(text)))


class ExportTest(Folder):
    TEXT = ('---\nheader: :book: Grade 12 | 📚 |\n---\n# :star: One\n\n'
            'A [:heart:]{color="red"} and 🇰🇭 👩‍🏫.\n\n'
            "```\n:book: 📚\n```")

    @needs_pdf
    def test_pdf(self):
        pdf = self.exported("pdf", self.TEXT)
        found = letters(pdf[0])
        fonts = {text.strip(): font for text, _, _, font, *_ in found}
        self.assertIn("MarkLatexIcons", fonts[LETTERS["star"]])
        heart = next(span for span in found if LETTERS["heart"] in span[0])
        self.assertEqual(heart[1], "#d1242f")
        self.assertEqual(pdf.get_toc()[0][1], "One")

    @needs_pdf
    def test_an_emoji_is_in_colour_and_one_wide(self):
        page = self.exported("pdf", "x🇰🇭x\n\nx👩‍🏫x\n\nx📚x")[0]
        rows = {}
        for block in page.get_text("rawdict")["blocks"]:
            for line in block.get("lines", ()):
                places = [letter["bbox"][0] for span in line["spans"] for letter in span["chars"]
                          if letter["c"] == "x"]
                rows.setdefault(round(line["bbox"][3]), []).extend(places)
        widths = [max(places) - min(places) for places in rows.values()]
        self.assertEqual(len(widths), 3)
        for width in widths:
            self.assertAlmostEqual(width, widths[0], delta=0.2)
        picture = page.get_pixmap(dpi=100)
        self.assertTrue(any(max(picture.pixel(x, y)) - min(picture.pixel(x, y)) > 100
                            for x in range(0, picture.width, 2) for y in range(0, picture.height, 2)))

    @needs_pdf
    def test_a_title_with_a_coloured_icon_is_bold(self):
        style = '.task { icon: pencil; icon-color: red; title: "Task {number}" }'
        found = letters(self.exported("pdf", noted(style, "::: task\nSolve.\n:::"))[0])
        fonts = {text.strip(): (colour, font) for text, colour, _, font, *_ in found}
        self.assertIn("Bold", fonts["Task 1"][1])
        self.assertEqual(fonts[PENCIL][0], "#d1242f")

    def test_web(self):
        page = self.exported("html", self.TEXT)
        self.assertIn(f'<span class="icon" role="img" aria-label="star">{LETTERS["star"]}</span>', page)
        self.assertEqual(page.count("src: url(data:font/ttf"), 1)
        self.assertIn("🇰🇭", page)
        self.assertIn(":book: 📚", page)                    # (the code block, as it is)
        self.assertNotIn("MarkLatex Icons'; src", self.exported("html", "No icons: 📚"))

    def test_latex(self):
        page = self.exported("tex", self.TEXT)
        self.assertIn(rf"\icon{{{ord(LETTERS['star'])}}} One", page)
        self.assertIn(r"\emoji{1f1f0-1f1ed}", page)
        self.assertIn(":book: \\emoji{1f4da}", page)
        files = self.folder / "out-files"
        self.assertTrue((files / "fonts" / ICON_FONT.name).is_file())
        self.assertTrue((files / "emoji" / "1f469-200d-1f3eb.pdf").read_bytes().startswith(b"%PDF"))
        self.assertNotIn("iconface", self.exported("tex", "No icons"))


if __name__ == "__main__":
    unittest.main()
