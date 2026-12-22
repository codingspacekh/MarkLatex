"""A note's own styles (style: school): the style file, its mistakes, and how headings, blocks
and words look with them in the PDF, on the web page, in LaTeX and in the preview."""
import tempfile
import unittest
from pathlib import Path

from marklatex.assets import STYLES
from marklatex.exporters import EXPORTERS
from marklatex.markup.alerts import word_color
from marklatex.markup.completion import suggest, where
from marklatex.markup.font_finder import missing_fonts
from marklatex.markup.front_matter import margin_look
from marklatex.markup.highlighter import find_spans
from marklatex.markup.note import known_styles, read_note
from marklatex.markup.parser import every_block, parse, parse_inline, plain_words
from marklatex.markup.rich_text import BLOCK_LOOK, LOOK, block_runs, problem_runs
from marklatex.markup.style_suggestions import values
from marklatex.markup.styles import (
    SELECTORS,
    Known,
    Look,
    lightness,
    look_of,
    paint,
    read_look,
    read_sheet,
)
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
        self.assertGreater(lightness(paint("#1d4e89", dark=True)), 0.6)             # ... and dark words light
        self.assertEqual(paint("#1d4e89"), "#1d4e89")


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


LISTS = """list 1    { marker: square pink; indent: 1cm; gap: 2mm }
list 2    { marker: diamond yellow }
bullets   { marker: star teal }
bullets 2 { marker: – red; indent: 2cm }
"""
LIST = "1. one\n   a. inner\n2. two\n\ntext\n\n- dot\n    - dash\n- dot\n"
TABLE = "| A | B |\n|---|---|\n| c | d |\n| e | f |\n| g | h |\n"


class ListTest(Folder):
    def test_markers_by_level_and_kind(self):
        numbers, _, bullets = read_note(noted(LISTS, LIST), "n").blocks
        self.assertIn(".square .pink", numbers.mark)
        self.assertIn(".diamond .yellow", numbers.nested[0][0].mark)
        self.assertEqual(bullets.mark, "[★]{color=teal}")
        self.assertEqual(bullets.nested[0][0].mark, "[–]{color=red}")
        self.assertEqual(numbers.look.values, {"indent": "10mm", "gap": "2mm"})
        self.assertEqual(bullets.nested[0][0].look.values, {"indent": "20mm"})
        self.assertIsNone(numbers.nested[0][0].look)

    def test_what_a_marker_can_be(self):
        for said in ("I pink square, ក yellow diamond", "bold", "→ blue", "check", "#aa3300"):
            self.assertEqual(read_look(f"marker: {said}", "list")[1], [], said)
        for said in ("sqare", "1x blue", ""):
            self.assertEqual(len(read_look(f"marker: {said}", "list")[1]), 1, said)
        note = read_note(noted("bullets { marker: red }", "- a\n    - b"), "n")     # the usual signs
        self.assertEqual((note.blocks[0].mark, note.blocks[0].nested[0][0].mark),
                         ("[•]{color=red}", "[◦]{color=red}"))

    def test_the_note_s_own_words_win(self):
        note = read_note(noted(LISTS, LIST + "\n::: list green circle\n1. x\n:::\n",
                               "list-numbers: blue circle\nlist-indent: 3em"), "n")
        self.assertIn(".circle .blue", note.blocks[0].mark)
        self.assertEqual(note.blocks[0].look.values, {"gap": "2mm"})
        self.assertIn(".green", note.blocks[-1].mark)

    def test_a_grid_s_answers(self):
        note = read_note(noted("numbers { marker: circle blue }", "::: grid 2\nA. x\nB. y\n:::\n"), "n")
        self.assertIn("[A]{.circle .blue} x", note.blocks[0].rows[0])

    @unittest.skipIf(pymupdf is None, "needs PyMuPDF")
    def test_pdf_places(self):
        def places(style):
            page = self.exported("pdf", noted(style, LIST))[0]
            return {word[4]: (word[0], word[1]) for word in page.get_text("words")}
        said, usual = places(LISTS), places("list { marker: square pink }\nbullets { marker: star }")
        mm = 72 / 25.4
        self.assertAlmostEqual(said["one"][0] - said["text"][0], 10 * mm, delta=0.5)
        self.assertAlmostEqual(said["dash"][0] - said["dot"][0], 20 * mm, delta=0.5)
        gap = (said["two"][1] - said["one"][1]) - (usual["two"][1] - usual["one"][1])
        self.assertAlmostEqual(gap, 2 * mm, delta=0.5)

    def test_web_and_latex(self):
        page = self.exported("html", noted(LISTS, LIST))
        self.assertIn('<ol class="marked" style="padding-left: 10mm">', page)
        self.assertEqual(page.count('style="margin-top: 2mm"'), 2)
        tex = self.exported("tex", noted(LISTS, LIST))
        self.assertIn("leftmargin=10mm, itemsep=2mm]", tex)
        self.assertIn(r"\begin{itemize}[leftmargin=20mm]", tex)

    @unittest.skipIf(ROOT is None, "needs a screen")
    def test_preview_places(self):
        preview = Preview(ROOT)
        self.addCleanup(preview.destroy)
        preview.show_runs(block_runs(read_note(noted("list { indent: 3cm; gap: 5mm }", "- one\n- two"),
                                               "n").blocks))
        preview.finish()
        tags = preview.text.tag_names("2.0")
        margin = max(int(preview.text.tag_cget(tag, "lmargin2") or 0) for tag in tags)
        self.assertEqual(margin, preview.pixels("3cm"))
        self.assertGreaterEqual(int(preview.text.tag_cget("gap:5mm", "spacing1")), preview.pixels("5mm"))
        self.assertNotIn("gap:5mm", preview.text.tag_names("1.0"))


class TableTest(Folder):
    STYLE = ("table { lines: %s; header-background: #1d4e89; header-color: #ffff00; stripe: #ddeeff;"
             " line-color: #aa3300; padding: 2mm 4mm; align: center }")

    @unittest.skipIf(pymupdf is None, "needs PyMuPDF")
    def test_pdf(self):
        page = self.exported("pdf", noted(self.STYLE % "rows", TABLE))[0]
        found = {span[0].strip(): span for span in letters(page)}
        self.assertEqual((found["A"][1], found["c"][1]), ("#ffff00", "#1f2328"))
        (_, head), = [shape for shape in filled(page) if shape[0] == "#1d4e89"]
        stripes = [where for colour, where in filled(page) if colour == "#ddeeff"]
        self.assertEqual(len(stripes), 1)                                   # e f, not c d and g h
        self.assertTrue(stripes[0].y0 < found["e"][5] < stripes[0].y1)
        self.assertAlmostEqual((head.x0 + head.x1) / 2, page.rect.width / 2, delta=1)
        self.assertAlmostEqual(found["A"][4] - head.x0, 4 / 25.4 * 72, delta=0.5)
        self.assertEqual(len([line for line in lined(page) if line[0] == "#aa3300"]), 4)

    @unittest.skipIf(pymupdf is None, "needs PyMuPDF")
    def test_pdf_lines(self):
        def lines(kind):
            return len(lined(self.exported("pdf", noted(f"table {{ lines: {kind} }}", TABLE))[0]))
        none, outside, rows, box, every = map(lines, ("none", "outside", "rows", "box", "all"))
        self.assertEqual((none, outside), (0, 1))
        self.assertTrue(outside < rows < box < every)

    @unittest.skipIf(pymupdf is None, "needs PyMuPDF")
    def test_pdf_letters(self):
        style = "table { size: 14; color: red; background: #eeffee }"
        page = self.exported("pdf", noted(style, "usual\n\n" + TABLE))[0]
        found = {span[0].strip(): span for span in letters(page)}
        self.assertEqual((found["c"][1:3], found["usual"][2]), (("#d1242f", 14.0), 11.5))
        self.assertEqual(len([1 for colour, _ in filled(page) if colour == "#eeffee"]), 3)

    def test_a_table_s_own_lines_win(self):
        note = read_note(noted("table { lines: none }", "::: table box\n" + TABLE + ":::\n\n" + TABLE), "n")
        self.assertEqual([block.style for block in note.blocks], ["box", "no-lines"])

    def test_web_and_latex(self):
        page = self.exported("html", noted(self.STYLE % "rows", TABLE))
        self.assertIn('<table class="row-lines own" style="--line: #aa3300; --head: #1d4e89;', page)
        self.assertIn("--stripe: #ddeeff; --pad: 2mm 4mm 2mm 4mm; margin-left: auto; margin-right: auto",
                      page)
        tex = self.exported("tex", noted(self.STYLE % "rows", TABLE))
        self.assertIn(r"\usepackage{colortbl}", tex)
        self.assertIn(r"\begin{tabular}{ll}", tex)
        self.assertEqual(tex.count(r"\rowcolor"), 2)
        self.assertIn(r"\setlength{\tabcolsep}{4mm}", tex)
        plain = self.exported("tex", noted("table { lines: none }", TABLE))
        self.assertNotIn(r"\hline", plain)

    @unittest.skipIf(ROOT is None, "needs a screen")
    def test_preview(self):
        preview = Preview(ROOT)
        self.addCleanup(preview.destroy)
        preview.show_runs(block_runs(read_note(noted(self.STYLE % "rows", TABLE), "n").blocks))
        preview.finish()

        def back(line):
            return [preview.text.tag_cget(tag, "background") for tag in preview.text.tag_names(f"{line}.1")
                    if tag.startswith("styled_")]
        self.assertEqual((back(1), back(2), back(3)),
                         (["#1d4e89"], [], [paint("#ddeeff", is_dark(), behind=True)]))


class BoxedBlocksTest(Folder):
    """Formulas, code, quotes, alerts and frames: each in its style's box."""
    STYLE = """formula { color: #1d4e89; background: #ddeeff; size: 16; align: left }
code    { background: #223344; color: #ffeedd; size: 9; padding: 3mm }
quote   { border-left: 3 solid purple }
alerts  { radius: 2mm }
note    { title: "ចំណាំ {number}"; title-background: blue }
frame   { background: #fffbea }
"""
    BODY = ("\\begin{equation}x^2 \\label{a}\\end{equation}\n\n```python\nif a:\n    b\n```\n\n"
            "> quoted\n\n> [!NOTE]\n> noted\n\n> [!NOTE] Own\n> again\n\n> [!TIP]\n> tipped\n\n"
            "::: frame blue\nframed\n:::\n\nsee \\ref{a}\n")

    def test_blocks(self):
        note = read_note(noted(self.STYLE, self.BODY), "n")
        self.assertEqual([(block.kind, block.style, block.title) for block in note.blocks[:-1]],
                         [("styled", "formula", ""), ("styled", "code", ""), ("styled", "quote", ""),
                          ("styled", "note", "ចំណាំ 1"), ("styled", "note", "Own"), ("styled", "tip", "Tip"),
                          ("styled", "frame", "")])
        self.assertEqual(note.settings["formulas"], "left")
        self.assertEqual(note.blocks[-1].text, "see 1")
        self.assertEqual(note.blocks[2].look.get("italic"), "yes")          # as quotes are
        self.assertEqual(note.blocks[5].look.get("background"), "pale green")
        self.assertEqual(note.blocks[6].look.get("border-top"), "0.7pt solid blue")
        self.assertTrue(note.khmer)

    def test_only_what_the_style_says(self):
        note = read_note(noted("h2 { color: red }", self.BODY), "n")
        self.assertEqual([block.kind for block in note.blocks],
                         ["math", "code", "quote", "quote", "quote", "quote", "frame", "paragraph"])
        body = "```mermaid\ngraph TD\n```\n\n```plot\ncurve: x\n```\n"
        note = read_note(noted(self.STYLE, body), "n")
        self.assertEqual([block.kind for block in note.blocks], ["code", "code"])        # drawings

    @unittest.skipIf(pymupdf is None, "needs PyMuPDF")
    def test_pdf(self):
        page = self.exported("pdf", noted(self.STYLE, self.BODY))[0]
        found = {span[0].strip(): span for span in letters(page)}
        shapes = dict(filled(page))
        self.assertEqual(found["if a:"][1:3], ("#ffeedd", 9.0))
        self.assertAlmostEqual(found["if a:"][4] - shapes["#223344"].x0, 3 / 25.4 * 72, delta=0.5)
        self.assertIn("#ddeeff", shapes)
        self.assertTrue(shapes["#fffbea"].y0 < found["framed"][5] < shapes["#fffbea"].y1)
        self.assertNotIn("#eaeef2", shapes)                                 # no usual box in the box

    @unittest.skipIf(pymupdf is None, "needs PyMuPDF")
    def test_a_coloured_formula_takes_as_much_room_as_a_plain_one(self):
        body = "a\n\n$$x$$\n\nb\n\n1. $$y$$\n2. c\n"
        plain, red = (self.exported("pdf", noted(style, body))[0].get_text("words")
                      for style in ("h1 { bold: yes }", "formula { color: red }"))
        self.assertEqual([[round(at) for at in word[:4]] for word in plain],
                         [[round(at) for at in word[:4]] for word in red])

    def test_web_and_latex(self):
        page = self.exported("html", noted(self.STYLE, self.BODY))
        self.assertIn('<pre class="bare sized"><code class="language-python">', page)
        self.assertEqual(page.count('<div class="math display left">'), 1)
        self.assertNotIn("<blockquote", page)
        tex = self.exported("tex", noted(self.STYLE, self.BODY))
        self.assertEqual(tex.count(r"\begin{tcolorbox}"), 7)
        self.assertEqual(tex.count(r"\end{tcolorbox}"), 7)
        self.assertIn("fleqn", tex)

    @unittest.skipIf(ROOT is None, "needs a screen")
    def test_preview(self):
        preview = Preview(ROOT)
        self.addCleanup(preview.destroy)
        preview.show_runs(block_runs(read_note(noted(self.STYLE, "$$x$$ \n\n$$y \\tag{2}$$"), "n").blocks))
        preview.finish()
        back = paint("#ddeeff", is_dark(), behind=True)
        for line in (1, 3):                                                # the numbered one too
            backs = [preview.text.tag_cget(tag, "background") for tag in preview.text.tag_names(f"{line}.0")]
            self.assertIn(back, backs)


class HeaderTest(Folder):
    STYLE = ('page { digits: khmer }\nheadings { numbers: yes }\n'
             'header { words: "Grade 12 | | {date}"; color: white; background: #1d4e89; line: thick }\n'
             'footer { words: "| {page} |"; first-words: "start | |"; background: pale teal }')

    def test_said_as_settings(self):
        settings = read_note(noted(self.STYLE, "Hi"), "n").settings
        self.assertEqual({name: value for name, value in settings.items() if name}, {
            "page-digits": "khmer", "section-numbers": "yes", "header": "Grade 12 | | {date}",
            "header-color": "white", "header-band": "#1d4e89", "header-rule": "thick", "footer": "| {page} |",
            "first-footer": "start | |", "footer-band": "teal"})
        self.assertEqual(read_sheet("header { background: blue }").settings, {"header-band": "solid blue"})
        self.assertIn('"line: wavy" isn\'t understood', read_sheet("header { line: wavy }").problems[0])

    def test_the_note_s_own_header_is_for_every_page(self):
        settings = read_note(noted(self.STYLE, "Hi", "footer: mine"), "n").settings
        self.assertEqual((settings["footer"], "first-footer" in settings), ("mine", False))
        self.assertEqual(settings["header"], "Grade 12 | | {date}")

    def test_colours(self):
        def look(**said):
            return margin_look({f"header-{name}": value for name, value in said.items()}, "header")
        red, blue = look(band="red"), look(band="solid blue")
        self.assertEqual((red.ink(), red.back()), ("#d1242f", "#ffebe9"))
        self.assertEqual((look(color="red").ink(), look(color="red").back()), ("#d1242f", ""))
        self.assertEqual((blue.ink(), blue.back()), ("#ffffff", "#0969da"))
        dark = look(color="white", band="#1d4e89")
        self.assertEqual((dark.ink(), dark.line(), dark.ink_alone()), ("#ffffff", "#1d4e89", "#1d4e89"))
        self.assertEqual((look().ink(), look().back(), look(band="none").back()), ("", "", ""))

    @unittest.skipIf(pymupdf is None, "needs PyMuPDF")
    def test_pdf(self):
        page = self.exported("pdf", noted(self.STYLE, "## One\n\nHi"))[0]
        found = {span[0].strip(): span for span in letters(page)}
        self.assertEqual(next(span[1] for name, span in found.items() if "Grade" in name), "#ffffff")
        self.assertIn("#1d4e89", dict(filled(page)))
        self.assertIn("start", found)
        self.assertIn("1 One", page.get_text())

    def test_no_white_words_where_there_is_no_band(self):
        self.assertIn("color: #1d4e89;", self.exported("html", noted(self.STYLE, "Hi")))
        self.assertIn("1D4E89", self.exported("tex", noted(self.STYLE, "Hi")).upper())


class ReadyMadeTest(Folder):
    BODY = {"exam": "[3 marks]{.marks}\n\n::: answer\nx\n:::\n\n::: ដំណោះស្រាយ\nx\n:::\n",
            "textbook": "[side]{.term}\n\n::: theorem Pythagoras\nx\n:::\n\n::: ឧទាហរណ៍\nx\n:::\n",
            "cheat-sheet": "[side]{.key}\n\n::: box\nx\n:::\n\n::: warn\nx\n:::\n"}

    def test_each_is_read_without_a_problem(self):
        self.assertEqual({path.stem for path in STYLES.glob("*.style")}, set(self.BODY))
        for name, body in self.BODY.items():
            note = read_note(f"---\nstyle: {name}\n---\n# T\n\n{body}", "n", self.folder)
            self.assertEqual(note.problems, (), name)
            self.assertEqual([block.kind for block in note.blocks],
                             ["heading", "paragraph", "styled", "styled"], name)

    def test_every_output(self):
        for name, body in self.BODY.items():
            for kind in ("html", "tex", *(["pdf"] if pymupdf else [])):
                self.assertTrue(self.exported(kind, f"---\nstyle: {name}\n---\n# T\n\n{body}"))

    def test_your_own_goes_over_it(self):
        (self.folder / "mine.style").write_text(".term { color: red }", encoding="utf-8")
        note = read_note("---\nstyle: textbook, mine\n---\n[a]{.term}", "n", self.folder)
        self.assertIn("color: red", note.blocks[0].text)
        self.assertIn("bold: yes", note.blocks[0].text)
        (self.folder / "exam.style").write_text("h1 { color: pink }", encoding="utf-8")    # a name of its own
        note = read_note("---\nstyle: exam\n---\n# T", "n", self.folder)
        self.assertNotIn("footer", note.settings)


class SuggestTest(Folder):
    KNOWN = Known(("school", "exam"), ("theorem", "key", "ទ្រឹស្តី"))

    def labels(self, text, forced=False):
        found = suggest(text, len(text), forced, ("Moul", "Georgia"), lambda: self.KNOWN)
        return [item.label for item in found.items] if found else []

    def test_what_a_note_can_ask_for(self):
        self.assertEqual(self.labels("---\nstyle: sc"), ["school"])
        self.assertEqual(self.labels("---\nstyle: school, ", True), ["school", "exam"])

    def test_its_own_names(self):
        self.assertEqual(self.labels("::: th"), ["theorem"])
        self.assertEqual(self.labels("::: ទ្រ"), ["ទ្រឹស្តី"])
        self.assertEqual(self.labels("a [word]{.k"), ["key"])
        self.assertEqual(self.labels("## Title {.k"), ["key"])
        self.assertEqual(self.labels("::: fr"), ["frame"])

    def test_in_a_style(self):
        def said(text, forced=False):
            return self.labels(f"```style\n{text}", forced)
        self.assertEqual(said("he"), ["header", "headings"])
        self.assertEqual(said("h2, tab"), ["table"])
        self.assertEqual(said("h2 { color: red }\nfo"), ["footer", "formula"])
        self.assertEqual(said("h2 { bord")[:2], ["border", "border-top"])
        self.assertEqual(said('.a { title: "{number}"; col'), ["color"])
        self.assertEqual(said("table {\n  lines: r"), ["rows"])
        self.assertEqual(said("table { stripe: pale b"), ["pale blue"])
        self.assertEqual(said("h2 { bold: "), [])
        self.assertEqual(said("h2 { bold: ", True), ["yes", "no"])
        self.assertEqual(said("h2 { font: Mo"), ["Moul"])
        self.assertEqual(said("list 1 { marker: squ"), ["square"])
        self.assertEqual(self.labels('[a]{style="col'), ["color"])
        self.assertEqual(self.labels('[a]{style="bold: y'), ["yes"])

    def test_what_is_suggested_can_be_read(self):
        for selector, allowed in SELECTORS.items():
            for name, kind in allowed.items():
                for value in values(kind, name, ("Moul",)):
                    self.assertEqual(read_look(f"{name}: {value}", selector)[1], [], f"{selector} {name}")

    def test_the_styles_there_are(self):
        known = known_styles("---\nstyle: school\n---\n```style\n.mine { bold: yes }\n```", self.folder)
        self.assertEqual(known.files, ("school", "cheat-sheet", "exam", "textbook"))
        self.assertEqual(known.names, ("theorem", "key", "mine"))
        self.assertEqual(known_styles("", None).names, ())


if __name__ == "__main__":
    unittest.main()
