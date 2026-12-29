"""Suggestions while typing (markup/completion.py): plain strings in, a list out."""
import re
import tempfile
import unittest
from pathlib import Path

from marklatex.markup import completion_lists as lists
from marklatex.markup.completion import CURSOR, accept, asks_for_more, stops, suggest, where
from marklatex.markup.note import read_note
from marklatex.markup.note_words import Nearby, files_near, open_environment
from marklatex.markup.note_words import labels as labels_in
from marklatex.markup.parser import every_block


def labels(text: str, forced: bool = False) -> list[str] | None:
    found = suggest(text, len(text), forced)
    return None if found is None else [item.label for item in found.items]


def after(text: str, label: str) -> tuple[str, int]:
    """The text once the suggestion called label is put in, and where the cursor is."""
    found = suggest(text, len(text))
    assert found is not None
    item = next(item for item in found.items if item.label == label)
    change = accept(found, item)
    return text[:change.start] + change.new_text + text[change.end:], change.select[0]


class WhereTest(unittest.TestCase):

    def test_places(self):
        self.assertEqual(where("---\ntitle: A", 12)[0], "settings")
        self.assertEqual(where("---\ntitle: A\n---\nWords", 20)[0], "text")
        self.assertEqual(where("```plot\ncurve", 13)[0], "plot")
        self.assertEqual(where("```plot\na\n```\nWords", 20)[0], "text")
        self.assertEqual(where("```variation\nx", 14)[0], "variation")
        self.assertEqual(where("```python\nx", 11)[0], "code")
        self.assertEqual(where("so $x + ", 8)[0], "math")
        self.assertEqual(where("so $x$ and ", 11)[0], "text")
        self.assertEqual(where("$$\nx = ", 7)[0], "math")
        self.assertEqual(where("$$x$$\nwords", 11)[0], "text")          # opened and closed on one line


class SuggestTest(unittest.TestCase):

    def test_latex(self):
        self.assertEqual(labels("so $\\fr"), ["\\frac"])
        self.assertIn("\\alpha", labels("$$\nx = \\al"))
        self.assertEqual(after("$\\fr", "\\frac"), ("$\\frac{}{}", 7))     # the cursor in the first { }
        self.assertEqual(after("$\\begin{ca", "\\begin{cases}")[0], "$\\begin{cases}  \\\\ \\end{cases}")

    def test_a_lone_backslash_waits(self):
        self.assertIsNone(labels("a line that breaks \\"))                # (a line break, not a command)
        self.assertTrue(labels("a line \\", forced=True))                  # unless Ctrl+Space

    def test_words_outside_formulas(self):
        self.assertIn("\\newpage", labels("\\new"))

    def test_settings(self):
        self.assertEqual(labels("---\nform"), ["formulas"])
        self.assertEqual(after("---\nform", "formulas"), ("---\nformulas: ", 14))
        self.assertIsNone(labels("---\nformulas: "))
        self.assertEqual(labels("---\nformulas: ", forced=True), ["left"])
        self.assertEqual(labels("---\nheader-rule: do"), ["double"])

    def test_plot(self):
        self.assertEqual(labels("```plot\ncur"), ["curve"])
        self.assertEqual(after("```plot\ncur", "curve")[0], "```plot\ncurve: y =  for x from -3 to 3")
        self.assertEqual(labels("```plot\nline: (0, 0) (1, 1), da"), ["dashed"])
        self.assertIn("pale blue", labels("```plot\nline: (0, 0) (1, 1), pa"))
        self.assertIsNone(labels('```plot\ntext: (0, 0) "da'))             # inside "words"
        self.assertIsNone(labels("```plot\nA = (1, 2"))                    # a named point
        self.assertEqual(labels("```plot\naxes: x, y, x fr"), ["x from"])

    def test_every_plot_line_has_a_start(self):
        from marklatex.markup.completion import PLOT_LINES
        from marklatex.markup.plot.parts import KINDS
        self.assertEqual(set(KINDS), set(PLOT_LINES))
        for kind, start in PLOT_LINES.items():
            with self.subTest(kind):
                self.assertTrue(start.startswith("frame" if kind == "frame" else kind + ":"))

    def test_variation(self):
        self.assertEqual(labels("```variation\nfr"), ["frame"])
        self.assertIsNone(labels("```variation\nx: 1, 2"))

    def test_markdown(self):
        self.assertEqual(labels("```pl"), ["plot"])
        self.assertEqual(after("```pl", "plot"), ("```plot\n\n```", 8))
        self.assertEqual(labels(":::fr"), ["frame"])
        self.assertEqual(labels("::: frame r"), ["red"])
        self.assertEqual(labels("> [!W"), ["WARNING"])
        self.assertEqual(labels("## Answer {.center .ba"), ["band"])
        self.assertIsNone(labels("Just some words"))
        self.assertIsNone(labels("```python\n\\fr"))                       # not in code

    def test_nothing_new(self):
        self.assertIsNone(labels("$\\infty"))                              # already all typed
        self.assertNotIn(CURSOR, after("$\\inf", "\\infty")[0])


class PictureWidthTest(unittest.TestCase):
    def test_width_after_a_picture(self):
        line = "![cat](cat.png){"
        [only] = suggest(line, len(line)).items
        self.assertEqual((only.label, only.text), ("width", f"width={CURSOR}%}}"))


NEAR = Nearby(notes=("Forces", "Heat"), pictures=("images/cart.png", "my cat.png"), sources=("refs.bib",),
              tags=("exam", "school"),
              read={"refs.bib": "@book{knuth, author = {Knuth, D.}, title = {TeX}}"}.get)


def near(text: str, forced: bool = False, after: str = "") -> list[str]:
    found = suggest(text + after, len(text), forced, nearby=lambda: NEAR)
    return [item.label for item in found.items] if found else []


def taken(text: str, label: str, after: str = "") -> str:
    """The text once label is put in, with ▮ where the cursor is."""
    found = suggest(text + after, len(text), nearby=lambda: NEAR)
    change = accept(found, next(item for item in found.items if item.label == label))
    whole = (text + after)[:change.start] + change.new_text + (text + after)[change.end:]
    return whole[:change.select[0]] + "▮" + whole[change.select[0]:]


class OwnNamesTest(unittest.TestCase):
    """What the note itself has, and what is near it."""
    NOTE = ("## Newton's laws {#laws}\n\n![](a.png)\nFigure: A cart {#fig:cart}\n\n"
            "$$\nE = mc^2 \\label{energy}\n$$\n\n```text\n## No {#code}\n```\n\n")

    def test_labels(self):
        self.assertEqual(labels_in(self.NOTE), {"laws": "Newton's laws", "fig:cart": "Figure: A cart",
                                                "energy": "E = mc^2"})
        self.assertEqual(near(self.NOTE + "See \\ref{"), ["laws", "fig:cart", "energy"])
        self.assertEqual(near(self.NOTE + "See \\cref{laws, fi"), ["fig:cart"])
        self.assertEqual(taken(self.NOTE + "\\ref{la", "laws", "} says")[-16:], "\\ref{laws}▮ says")

    def test_not_a_label(self):
        self.assertEqual(labels_in("\\newcommand{\\key}[1]{ {#1} }\n[x]{color=#ff0000}"), {})

    def test_sources(self):
        note = "---\nbibliography: refs\n---\n[@young]: T. Young, *Light*, 1807.\n\n"
        self.assertEqual(near(note + "\\cite{"), ["young", "knuth"])
        self.assertEqual(near(note + "\\cite[p.~5]{kn"), ["knuth"])
        self.assertEqual(near(note + "as [@you"), ["young"])
        self.assertEqual(near(note + "me@kn"), [])                       # an e-mail

    def test_notes_and_pictures(self):
        self.assertEqual(near("See [["), ["Forces", "Heat"])
        self.assertEqual(taken("See [[he", "Heat", "]]"), "See [[Heat]]▮")
        self.assertEqual(near("\\input{F"), ["Forces"])
        self.assertEqual(near("![a cart]("), ["images/cart.png"])           # (not one with a space)
        self.assertEqual(taken("![](ca", "images/cart.png"), "![](images/cart.png)▮")
        self.assertEqual(near("---\nlogo: im"), ["images/cart.png"])
        self.assertEqual(near("---\nbibliography: r"), ["refs.bib"])

    def test_tags_and_footnotes(self):
        self.assertEqual(near("Read #ex"), ["exam"])
        self.assertEqual(near("one[^1] two[^"), ["2"])
        self.assertEqual(near("one[^1]\n\n[^"), ["1"])                    # its words are to be written
        self.assertEqual(taken("one[^1]\n\n[^", "1"), "one[^1]\n\n[^1]: ▮")

    def test_own_commands(self):
        note = "\\newcommand{\\pair}[2]{(#1, #2)}\n\\newtheorem{rule}{Rule}\n\n"
        self.assertEqual(taken(note + "$\\pai", "\\pair")[-10:], "\\pair{▮}{}")
        self.assertIn("\\begin{rule}", near(note + "\\begin{ru"))
        self.assertEqual(near("\\newcommand{\\al"), [])                 # a name being made up

    def test_the_end_of_an_environment(self):
        self.assertEqual(near("\\begin{center}\nwords\n\\en")[0], "\\end{center}")
        self.assertEqual(open_environment("\\begin{a}\n\n\\end{a}", 10), "")

    def test_files(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "images").mkdir()
            for name in ("images/b.png", "a.JPG", "refs.bib", "note.md"):
                (Path(folder) / name).write_text("")
            self.assertEqual(files_near(Path(folder)), (("a.JPG", "images/b.png"), ("refs.bib",)))
        self.assertEqual(files_near(Path(folder)), ((), ()))              # (it is gone)


class LookingInsideTest(unittest.TestCase):

    def test_by_what_it_is(self):
        self.assertIn("\\int", labels("$\\integral"))
        self.assertIn("\\begin{pmatrix}", labels("$\\matrix"))
        self.assertIn("header-color", labels("---\ncolor"))
        self.assertEqual(labels("$\\fr"), ["\\frac"])                     # not \dfrac: one starts with it
        self.assertIsNone(labels("$\\xq"))                               # two letters: too few

    def test_formulas_in_plain_words(self):
        self.assertEqual(taken("so \\alph", "\\alpha"), "so $\\alpha$▮")
        self.assertEqual(taken("so \\fr", "\\frac"), "so $\\frac{▮}{}$")
        self.assertEqual(taken("a \\textb", "\\textbf"), "a \\textbf{▮}")     # not a formula's

    def test_used_ones_first(self):
        self.assertEqual(labels("$\\sigma + \\sigma + \\si")[0], "\\sigma")
        self.assertEqual(labels("$\\int \\int \\in")[0], "\\in")          # but all typed: that one

    def test_units(self):
        self.assertEqual(labels("\\SI{9.8}{\\metre\\per\\sec"), ["\\second"])

    def test_not_in_code(self):
        self.assertIsNone(labels("so `\\fr"))
        self.assertEqual(labels("so `a` $\\fr"), ["\\frac"])
        self.assertEqual(where("it is `$` or", 12)[0], "text")

    def test_settings(self):
        self.assertNotIn("title", labels("---\ntitle: A\ntit") or [])      # it is set already
        self.assertEqual(labels("---\nfooter: Page {pa"), ["{page}", "{pages}"])
        self.assertEqual(labels("---"), ["---"])
        self.assertIsNone(labels("words\n\n---"))                        # a line across

    def test_colours_and_looks(self):
        self.assertEqual(labels("[words]{co"), ["color"])
        self.assertEqual(taken("[words]{color=bl", "blue"), "[words]{color=blue}▮")
        self.assertIsNone(labels("$\\sqrt[3]{"))
        self.assertIn(".band", labels("## Title {"))

    def test_a_word_again(self):
        self.assertEqual(labels("photosynthesis is ... phot", forced=True), ["photosynthesis"])
        self.assertIsNone(labels("photosynthesis is ... phot"))          # only when asked


class StopsTest(unittest.TestCase):
    """Where Tab goes once a suggestion is in."""

    def places(self, text: str, label: str) -> str:
        found = suggest(text, len(text))
        item = next(item for item in found.items if item.label == label)
        whole = text[:found.start] + item.text.replace(CURSOR, "") + text[found.end:]
        for place in reversed(stops(found, item)):
            whole = whole[:place] + "▮" + whole[place:]
        return whole

    def test_places(self):
        self.assertEqual(self.places("$\\fr", "\\frac"), "$\\frac{}{▮}▮")
        self.assertEqual(self.places("$\\alph", "\\alpha"), "$\\alpha")
        self.assertEqual(self.places("/choi", "/choices"),
                         "::: grid 4\nA. \nB. ▮\nC. ▮\nD. ▮\n:::\n▮")

    def test_what_opens_the_list_again(self):
        items = {item.label: item for item in lists.TEXT_COMMANDS + lists.DIVS + lists.MATH_COMMANDS}
        self.assertTrue(asks_for_more(items["\\ref"]))
        self.assertTrue(asks_for_more(items["frame"]))
        self.assertFalse(asks_for_more(items["list"]))                   # words to change are there
        self.assertFalse(asks_for_more(items["\\in"]))


class SnippetTest(unittest.TestCase):

    def test_the_menu(self):
        self.assertEqual(len(labels("/")), len(lists.SNIPPETS))
        self.assertIsNone(labels("and/or 1/2 a/"))
        self.assertEqual(taken("  /form", "/formula"), "  $$\n  ▮\n  $$\n  ")

    def test_each_can_be_read(self):
        """Every snippet and environment makes the block it says."""
        kinds = {"/table": "table", "/formula": "math", "/system": "math", "/graph": "code", "/note": "quote",
                 "/choices": "table", "/tasks": "list", "/contents": "toc", "/newpage": "pagebreak",
                 "\\begin{align}": "math", "\\begin{gather}": "math", "\\begin{multline}": "math",
                 "\\begin{itemize}": "list", "\\begin{tabular}": "table", "\\begin{theorem}": "quote"}
        for item in lists.SNIPPETS + lists.TEXT_ENVIRONMENTS:
            words = re.sub(CURSOR + r"(?!\w|-)", "x", item.text).replace(CURSOR, "")
            with self.subTest(item.label):
                blocks = read_note(words, "T").blocks
                self.assertNotIn("\\begin{" + item.label[7:-1], "".join(
                    block.text for block in blocks if block.kind == "paragraph"))
                if item.label in kinds:
                    self.assertEqual(blocks[0].kind, kinds[item.label])

    def test_each_drawing_can_be_drawn(self):
        from marklatex.markup.plot import read
        for item in lists.SNIPPETS:
            if "```plot" in item.text:
                inside = item.text.replace(CURSOR, "").split("```plot\n")[1].split("```")[0]
                with self.subTest(item.label):
                    self.assertEqual(read(inside)[1], [])


class FormulaCommandsTest(unittest.TestCase):

    def test_each_can_be_drawn(self):
        """Only what the app can draw is suggested."""
        from marklatex.markup.formulas import formula
        filled = {"\\textcolor": "\\textcolor{red}{x}"}
        self.assertIsNone(formula.draw(r"\nosuchcommand", 15, "#000000"))
        for item in lists.MATH_COMMANDS + lists.MATH_ENVIRONMENTS:
            words = filled.get(item.label) or item.text.replace(CURSOR, "x").replace("{}", "{x}")
            with self.subTest(item.label):
                [block] = [block for block in every_block(read_note(f"$$\n{words}\n$$", "T").blocks)
                           if block.kind == "math"]
                self.assertIsNotNone(formula.draw(block.text, 15, "#000000", 72, True))

    def test_none_twice(self):
        for items in (lists.MATH_COMMANDS + lists.MATH_ENVIRONMENTS, lists.TEXT_COMMANDS, lists.SNIPPETS):
            names = [item.label for item in items]
            self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()
