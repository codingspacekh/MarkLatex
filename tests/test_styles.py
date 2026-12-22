"""A note's own styles (style: school): the style file, its mistakes, and how headings, blocks
and words look with them in the PDF, on the web page, in LaTeX and in the preview."""
import tempfile
import unittest
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.markup.alerts import word_color
from marklatex.markup.completion import where
from marklatex.markup.font_finder import missing_fonts
from marklatex.markup.highlighter import find_spans
from marklatex.markup.note import read_note
from marklatex.markup.parser import every_block, parse, parse_inline, plain_words
from marklatex.markup.rich_text import BLOCK_LOOK, LOOK, block_runs, problem_runs
from marklatex.markup.styles import Look, look_of, paint, read_look, read_sheet
from tests.screen import ROOT

if ROOT is not None:
    from marklatex.views.preview import Preview, is_dark
try:
    import pymupdf
except ImportError:
    pymupdf = None

SCHOOL = """/* The school's look */
page     { paper: a5; margin: 1.5cm }
h1       { color: white; background: #1d4e89; align: center }
h2       { color: blue; font: Moul; size: 14; border-bottom: 1.5 solid blue; space-above: 6mm }
.theorem { background: #fff8e1; border-left: 3 solid orange; padding: 4mm; title: "Theorem {number}" }
.key     { color: red; bold: yes }
"""


def noted(style, body, settings=""):
    return f"---\n{settings}\n---\n```style\n{style}\n```\n{body}"


class Folder(unittest.TestCase):
    """A notes folder, with school.style in it."""
    def setUp(self):
        made = tempfile.TemporaryDirectory()
        self.addCleanup(made.cleanup)
        self.folder = Path(made.name)
        (self.folder / "school.style").write_text(SCHOOL, encoding="utf-8")

    def exported(self, kind, text):
        """A web page's or LaTeX file's text, or a PDF (open)."""
        path = self.folder / f"out.{kind}"
        EXPORTERS[kind].export("out", text, self.folder, path)
        if kind != "pdf":
            return path.read_text(encoding="utf-8")
        pdf = pymupdf.open(path)
        self.addCleanup(pdf.close)
        return pdf


def letters(page):
    """Every piece of a page's words: (words, colour, size, font, left, top)."""
    return [(span["text"], f"#{span['color']:06x}", round(span["size"], 1), span["font"], *span["bbox"][:2])
            for block in page.get_text("dict")["blocks"] for line in block.get("lines", ())
            for span in line["spans"]]


def filled(page):
    """The coloured shapes on a page: (colour, rectangle)."""
    return [("#" + "".join(f"{round(part * 255):02x}" for part in shape["fill"]), shape["rect"])
            for shape in page.get_drawings() if shape.get("fill")]


def lined(page):
    """The lines on a page: (colour, width, rectangle)."""
    return [("#" + "".join(f"{round(part * 255):02x}" for part in shape["color"]), shape["width"],
             shape["rect"]) for shape in page.get_drawings() if shape.get("color")]


class ReadTest(unittest.TestCase):
    def test_a_style_file(self):
        sheet = read_sheet(SCHOOL)
        self.assertEqual(sheet.problems, [])
        self.assertEqual(sheet.settings, {"paper": "a5", "margin": "1.5cm"})
        self.assertEqual(sheet.names(), ["theorem", "key"])
        look = sheet.named("theorem")
        self.assertEqual(look.get("border-left"), "3pt solid orange")
        self.assertEqual([look.get(f"padding-{side}") for side in ("top", "left")], ["4mm", "4mm"])
        self.assertEqual(look.get("title"), "Theorem {number}")

    def test_a_line_may_end_without_a_semicolon(self):
        self.assertEqual(read_look("color: red\nbold: yes")[0], look_of("color: red; bold: yes"))

    def test_css_names(self):
        look, problems = read_look("font-size: 120%; font-weight: bold; text-align: center;"
                                   " border-radius: 2mm; margin-top: 1em; font-family: Moul, serif;"
                                   " background-color: #fff")
        self.assertEqual(problems, [])
        self.assertEqual(look.values, {"size": "1.2em", "bold": "yes", "align": "center",
                                       "radius": "2mm", "space-above": "1em", "font": "Moul",
                                       "background": "#fff"})

    def test_a_look_is_written_and_read_again(self):
        look = read_look('title: "A; b"; border: 2 dashed pale red; padding: 1mm 2mm 3mm')[0]
        self.assertEqual(look_of(look.written()), look)
        self.assertEqual(look.get("border-top"), "2pt dashed pale red")
        self.assertEqual(look.get("padding-left"), "2mm")

    def test_mistakes_are_told_with_their_lines(self):
        problems = read_sheet("h2 { colr: red }\n\nh9 { bold: yes }\nbox\n.a { size: big;\nfloat: left }\n"
                              "h1 { color: red", "x.style").problems
        self.assertEqual([problem.split(":")[0] for problem in problems],
                         [f"x.style, line {line}" for line in (1, 3, 4, 5, 6, 7)])
        self.assertIn('did you mean "color"?', problems[0])
        self.assertIn("16 (points) or 1.2em", " ".join(problems))
        self.assertIn('can\'t have "float"', " ".join(problems))
        self.assertIn("no }", problems[-1])

    def test_later_ones_win(self):
        sheet = read_sheet("h2, h3 { color: red; bold: no }\nh2 { color: blue }")
        self.assertEqual(sheet.heading(2, []).values, {"color": "blue", "bold": "no"})
        self.assertEqual(sheet.heading(3, []).get("color"), "red")
        self.assertIsNone(sheet.heading(1, []))
        self.assertEqual(sheet.heading(2, ["green", "center"]).get("color"), "green")   # its own class

    def test_colours(self):
        self.assertEqual(paint("pale blue"), "#ddf4ff")
        self.assertEqual(Look((("background", "#112233"),)).colour(), "#ffffff")   # white on dark
        self.assertNotEqual(paint("#fff8e1", dark=True, behind=True), "#fff8e1")    # dark in a dark preview


class LongFenceTest(unittest.TestCase):
    """```` holds a ``` code block as it is written."""
    TEXT = "````markdown\n```python\n# no heading\n```\n[^1]: no note\n````\n\n# Yes"

    def test_blocks(self):
        code, heading = parse(self.TEXT)
        self.assertEqual((code.kind, code.language, code.text),
                         ("code", "markdown", "```python\n# no heading\n```\n[^1]: no note"))
        self.assertEqual(heading.text, "Yes")

    def test_a_shorter_or_a_named_fence_does_not_end_it(self):
        self.assertEqual(parse("```\na\n```python\nb\n````\nc")[0].text, "a\n```python\nb")

    def test_highlighted_and_suggested(self):
        self.assertIn(("codeblock", 0, self.TEXT.index("\n\n")), find_spans(self.TEXT))
        self.assertEqual(where("````\n```plot\n```\n$x", 18)[0], "code")
        self.assertEqual(where("````\n```\n````\n$x", 16)[0], "math")


class HighlightTest(unittest.TestCase):
    def test_styled_words_have_the_colour_of_links(self):
        for words in ("[a b]{.key}", "[a]{.ទ្រឹស្តី}", '[a]{style="color: red"}'):
            self.assertIn(("link", 2, 2 + len(words)), find_spans(f"x {words} y"))


class NoteTest(Folder):
    def test_the_note_s_own_settings_win(self):
        note = read_note("---\nstyle: school\npaper: a4\nmargin-left: 3cm\n---\nHi", "n", self.folder)
        self.assertEqual((note.settings["paper"], note.settings["margin"]), ("a4", "1.5cm"))
        note = read_note(noted("page { margin-left: 5cm }\ntext { size: 9 }", "Hi", "margin: 2cm"), "n")
        self.assertNotIn("margin-left", note.settings)
        self.assertEqual(note.settings["font-size"], "9")

    def test_where_a_style_is_found(self):
        (self.folder / "styles").mkdir()
        (self.folder / "styles" / "exam.style").write_text(".q { bold: yes }", encoding="utf-8")
        ours = "Our look:\n```style\n.r { color: red }\n```\n"
        (self.folder / "ours.md").write_text(ours, encoding="utf-8")
        note = read_note("---\nstyle: school, exam, ours\n---\n[a]{.q} [b]{.r} [c]{.key}", "n", self.folder)
        self.assertEqual(note.problems, ())
        self.assertEqual(note.blocks[0].text.count("{style="), 3)
        missing = read_note("---\nstyle: no\n---\n", "n", self.folder)
        self.assertIn('no style called "no"', missing.problems[0])
        outside = read_note("---\nstyle: ../school\n---\n", "n", self.folder / "styles")
        self.assertEqual(len(outside.problems), 1)

    def test_the_note_s_own_block_is_not_shown(self):
        note = read_note(noted(".key { color: red }", "Hi"), "n")
        self.assertEqual([block.kind for block in note.blocks], ["paragraph"])

    def test_an_example_of_a_style_block_is_only_shown(self):
        example = "````\n```style\nh1 { color: red }\n```\n````"
        for body in (example, "1. so:\n\n   " + example.replace("\n", "\n   "),
                     "1. so:\n\n   ```style\n   h1 { color: red }\n   ```"):
            note = read_note("# One\n\n" + body, "n")
            self.assertIsNone(note.blocks[0].look)
            code = next(block for block in every_block(note.blocks) if block.kind == "code")
            self.assertIn("h1 { color: red }", code.text)

    def test_words(self):
        note = read_note(noted(SCHOOL, "**so [it $x$]{.key}** and `[no]{.key}` [E]{.green}"), "n")
        bold, styled, _, code, _, badge = parse_inline(note.blocks[0].text)
        self.assertEqual((bold.kind, styled.kind, code.text, badge.kind),
                         ("bold", "styled", "[no]{.key}", "badge"))
        self.assertEqual(look_of(styled.target).values, {"color": "red", "bold": "yes"})
        self.assertEqual(plain_words(note.blocks[0].text), "so it x and [no]{.key} E")

    def test_words_with_a_look_of_their_own(self):
        note = read_note('[a]{style="color: red; pading: 1mm"} [b]{style="padding: 1mm"}', "n")
        self.assertEqual(look_of(parse_inline(note.blocks[0].text)[0].target).values, {"color": "red"})
        self.assertEqual(len(note.problems), 2)

    def test_blocks(self):
        note = read_note(noted(SCHOOL, "::: theorem Viète\nOne\n:::\n> ::: {.theorem}\n> Two\n> :::\n"), "n")
        first, quote = note.blocks
        self.assertEqual((first.kind, first.title), ("styled", "Theorem 1 (Viète)"))
        self.assertEqual(quote.blocks[0].title, "Theorem 2")

    def test_a_khmer_title_makes_it_a_khmer_note(self):
        style = '.t { title: "ទ្រឹស្តីបទ {number}" }'
        self.assertTrue(read_note(noted(style, "- a\n\n  ::: t\n  x\n  :::\n"), "n").khmer)
        self.assertFalse(read_note(noted(style, "x"), "n").khmer)

    def test_a_name_with_letters_of_any_kind(self):
        note = read_note(noted(".ទ្រឹស្តីបទ { bold: yes }\n.my-box { bold: yes }",
                               "::: ទ្រឹស្តីបទ\nមួយ\n:::\n::: my-box\nx\n:::\n[ក]{.ទ្រឹស្តីបទ}"), "n")
        self.assertEqual([block.kind for block in note.blocks], ["styled", "styled", "paragraph"])
        self.assertIn("{style=", note.blocks[2].text)

    def test_unknown_names_are_told_only_if_there_is_a_style(self):
        body = "::: theorm\nx\n:::\n[a]{.kye}"
        self.assertEqual(len(read_note(noted(SCHOOL, body), "n").problems), 2)
        self.assertEqual(read_note(body, "n").problems, ())

    def test_missing_fonts(self):
        text = noted("h2 { font: Nofont }\n.a { title-font: Nor this }", "## x\n::: a\ny\n:::")
        self.assertEqual(missing_fonts(text, self.folder), ["Nofont", "Nor this"])


@unittest.skipIf(pymupdf is None, "needs PyMuPDF")
class PdfTest(Folder):
    def test_headings(self):
        page = self.exported("pdf", "---\nstyle: school\n---\n# One\n\nwords\n\n## Two\n\nmore")[0]
        self.assertAlmostEqual(page.rect.width, 148 / 25.4 * 72, delta=1)             # a5
        found = {span[0].strip(): span for span in letters(page)}
        self.assertEqual(found["One"][1], "#ffffff")
        self.assertEqual(found["Two"][1:3], ("#0969da", 14.0))
        self.assertIn("Moul", found["Two"][3])
        band = next(where for colour, where in filled(page) if colour == "#1d4e89")
        margin = 15 / 25.4 * 72
        self.assertAlmostEqual(band.x0, margin, delta=1)
        self.assertAlmostEqual(band.x1, page.rect.width - margin, delta=1)
        self.assertGreater(found["One"][4], page.rect.width / 2 - 40)                  # in the middle
        line = next(line for line in lined(page) if line[0] == "#0969da")
        self.assertAlmostEqual(line[1], 1.5, delta=0.05)

    def test_points_are_points_when_the_page_is_shrunk(self):
        page = self.exported("pdf", noted("h2 { size: 14 }\n.b { size: 8 }", "## Two\n\n[small]{.b} usual",
                                          "font-size: 9"))[0]
        sizes = {span[0].strip(): span[2] for span in letters(page)}
        self.assertEqual((sizes["Two"], sizes["small"], sizes["usual"]), (14.0, 8.0, 9.0))

    def test_a_block(self):
        page = self.exported("pdf", noted(SCHOOL, "Before\n\n::: theorem\nInside it\n:::\n\nAfter"))[0]
        found = {span[0].strip(): span for span in letters(page)}
        box = next(where for colour, where in filled(page) if colour == "#fff8e1")
        self.assertIn("Theorem 1", " ".join(found))
        for words in ("Theorem 1", "Inside it"):
            piece = next(span for name, span in found.items() if words.split()[0] in name)
            self.assertAlmostEqual(piece[4] - box.x0, 4 / 25.4 * 72 + 3, delta=1)     # padding, border
            self.assertTrue(box.y0 < piece[5] < box.y1)
        self.assertLess(found["Before"][5], box.y0)
        self.assertGreater(found["After"][5], box.y1)
        side = next(line for line in lined(page) if line[0] == "#bc4c00")
        self.assertAlmostEqual(side[1], 3, delta=0.05)

    def test_a_heading_stays_with_the_box_under_it(self):
        style = ".b { border: 1 solid red; padding: 9mm; space-above: 8mm; title: T; title-background: red }"
        for lines in range(30, 42):
            text = noted(style, "Line.\n\n" * lines + "## Head\n\n::: b\nInside.\n:::\n", "paragraph-gap: 0")
            pages = [page.get_text() for page in self.exported("pdf", text)]
            self.assertEqual(["Head" in page for page in pages], ["Inside" in page for page in pages], lines)

    def test_a_block_over_two_pages(self):
        style = ".b { border: 1 solid red; background: #eeffee; radius: 2mm }"
        pdf = self.exported("pdf", noted(style, "::: b\n" + "Words and words.\n\n" * 60 + ":::\n\nAfter"))
        self.assertGreater(pdf.page_count, 1)
        for page in pdf:
            self.assertEqual(sum(colour == "#eeffee" for colour, _ in filled(page)), 1)
        self.assertEqual(letters(pdf[-1])[-1][1], "#1f2328")

    def test_a_block_over_two_columns_keeps_the_margins(self):
        for block in ("::: frame", "::: b"):
            text = noted(".b { border: 1 solid red }", block + "\n" + "Words.\n\n" * 45 + ":::\n\n"
                         + "Many words that fill all of the line of this column. " * 9,
                         "columns: 2\nalign: justify")
            page = self.exported("pdf", text)[0]
            right = max(word[2] for word in page.get_text("words"))
            self.assertAlmostEqual(right, page.rect.width - 10 / 25.4 * 72, delta=2, msg=block)

    def test_words(self):
        style = ".key { color: red; bold: yes }\n.big { size: 2em; background: #ffee00 }"
        page = self.exported("pdf", noted(style, "usual [red $x$]{.key} [large]{.big}"))[0]
        found = {span[0].strip(): span for span in letters(page)}
        self.assertEqual(found["red"][1], "#d1242f")
        self.assertIn("Bold", found["red"][3])
        self.assertEqual(found["large"][2], 23.0)
        self.assertIn("#ffee00", [colour for colour, _ in filled(page)])

    def test_the_text_s_colour(self):
        page = self.exported("pdf", noted("text { color: #112233 }", "Some words\n\n| a |\n|---|\n| b |"))[0]
        self.assertEqual({span[1] for span in letters(page) if span[0].strip()}, {"#112233"})

    def test_a_note_without_a_style_is_as_it_was(self):
        text = "# One {.band .blue}\n\n[E]{.green} words\n\n::: frame\nin\n:::\n"
        plain, styled = (self.exported("pdf", start + text)[0] for start in ("", "---\nstyle: none\n---\n"))
        self.assertEqual(letters(plain), letters(styled))


class OtherOutputsTest(Folder):
    TEXT = "---\nstyle: school\n---\n## Two\n\nsee [it]{.key}\n\n::: theorem\nx\n:::\n"

    def test_web_page(self):
        page = self.exported("html", self.TEXT)
        self.assertIn('<span style="color: #d1242f; font-weight: 700">it</span>', page)
        self.assertIn("border-left: 3pt solid #bc4c00", page)
        self.assertIn('<p class="styled-title" style="">Theorem 1</p>', page)
        heading = page[page.index("<h2"):page.index("</h2>")]
        self.assertIn("font-size: calc(var(--text) * 1.217)", heading)
        self.assertIn("Moul", heading)

    def test_latex(self):
        tex = self.exported("tex", self.TEXT)
        self.assertIn(r"\tcbuselibrary{skins,breakable}", tex)
        self.assertIn("borderline west={3pt}{0pt}", tex)
        self.assertIn(r"\bfseries \color{", tex)
        self.assertIn("a5paper", tex)
        self.assertEqual(tex.count(r"\begin{tcolorbox}"), tex.count(r"\end{tcolorbox}"))

    def test_preview_runs(self):
        note = read_note(self.TEXT + "[a]{.kye}", "n", self.folder)
        runs = block_runs(note.blocks)
        self.assertTrue(any(tag.startswith(BLOCK_LOOK + "color: blue") for tag in runs[0].tags))
        self.assertTrue(any(LOOK + "color: red; bold: yes" in run.tags for run in runs))
        self.assertIn("kye", problem_runs(note.problems)[0].text)

    @unittest.skipIf(ROOT is None, "needs a screen")
    def test_preview(self):
        preview = Preview(ROOT)
        self.addCleanup(preview.destroy)
        body = "usual\n\n::: theorem\nin it, [it]{.key}\n:::\n\n[it]{.key}\n"
        preview.show_runs(block_runs(read_note(noted(SCHOOL, body), "n").blocks))
        preview.finish()
        text = preview.text

        def styled(words):
            at = text.search(words, "1.0")
            return next(tag for tag in text.tag_names(at) if tag.startswith("styled_"))
        box, word = styled("in it"), next(tag for tag in text.tag_names("3.7") if tag.startswith("styled_"))
        back = paint("#fff8e1", is_dark(), behind=True)
        self.assertEqual(text.tag_cget(box, "background"), back)
        self.assertEqual(text.tag_cget(word, "foreground"), word_color("red", is_dark()))
        self.assertEqual(text.tag_cget(word, "lmargincolor"), back)
        size = [int(preview.tk.splitlist(text.tag_cget(tag, "font"))[1]) for tag in (box, word)]
        self.assertEqual(size, [-preview.size] * 2)


if __name__ == "__main__":
    unittest.main()
