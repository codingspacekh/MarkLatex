"""Numbered sections, figures and tables, and \\ref to them (captions.py)."""
import tempfile
import unittest
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.exporters.html_renderer import to_html
from marklatex.markup.parser import parse
from marklatex.markup.rich_text import block_runs

NOTE = """---
section-numbers: yes
---

# Forces

## Newton's laws {#laws}

### The first law \\label{first}

![A cart](cart.png)
Figure: A cart on a slope {#fig:cart}

### The second law

Table: Forces {#tbl:forces}

| F | m |
|---|---|
| 2 | 1 |

## Exercises {-}

See section \\ref{first} of \\ref{laws}, Figure \\ref{fig:cart}, Table \\ref{tbl:forces} and \\ref{none}.
"""


def kinds(note: str, *wanted: str) -> list[str]:
    return [block.text for block in parse(note) if block.kind in wanted]


class SectionsTest(unittest.TestCase):

    def test_numbered_under_the_title(self):
        self.assertEqual(kinds(NOTE, "heading"), ["Forces", "1 Newton's laws", "1.1 The first law",
                                                  "1.2 The second law", "Exercises"])

    def test_none_without_the_setting(self):
        plain = NOTE.replace("section-numbers: yes", "title: x")
        self.assertEqual(kinds(plain, "heading")[1], "Newton's laws")

    def test_a_chapter_number(self):
        headings = kinds(NOTE.replace("yes", "3"), "heading")
        self.assertEqual(headings[1:3], ["3.1 Newton's laws", "3.1.1 The first law"])
        self.assertIn("Figure 3.1: A cart on a slope", kinds(NOTE.replace("yes", "3"), "caption"))

    def test_several_top_headings_are_all_numbered(self):
        self.assertEqual(kinds("---\nsection-numbers: yes\n---\n# One\n\n# Two\n\n## Half", "heading"),
                         ["1 One", "2 Two", "2.1 Half"])

    def test_classes_and_name_together(self):
        heading, = [block for block in parse("## Lesson {#start .band .blue}") if block.kind == "heading"]
        self.assertEqual((heading.text, heading.style, heading.label), ("Lesson", "band blue", "start"))


class CaptionsTest(unittest.TestCase):

    def test_figures_and_tables_counted_apart(self):
        self.assertEqual(kinds(NOTE, "caption"), ["Figure 1: A cart on a slope", "Table 1: Forces"])

    def test_a_caption_line_ends_the_picture_paragraph(self):
        self.assertIn("![A cart](cart.png)", kinds(NOTE, "paragraph"))

    def test_references(self):
        self.assertEqual(kinds(NOTE, "paragraph")[-1],
                         "See section 1.1 of 1, Figure 1, Table 1 and ??.")

    def test_unnumbered_heading_gives_its_words(self):
        note = "## Answers {#answers}\n\nSee \\ref{answers}."
        self.assertEqual(kinds(note, "paragraph"), ["See Answers."])

    def test_a_paragraph_that_only_starts_with_the_word_is_not_a_caption(self):
        self.assertEqual(kinds("Figures: none here.\n\nTable of results", "caption"), [])

    def test_every_output(self):
        self.assertIn('<p class="caption">Figure 1: A cart on a slope</p>', to_html(NOTE))
        runs = [run for run in block_runs(parse(NOTE)) if "figure_caption" in getattr(run, "tags", ())]
        self.assertIn("Table 1: Forces", "".join(run.text for run in runs))
        with tempfile.TemporaryDirectory() as folder:
            for kind, name in (("tex", "note.tex"), ("pdf", "note.pdf")):
                EXPORTERS[kind].export("Note", NOTE, folder, Path(folder) / name)
            latex = (Path(folder) / "note.tex").read_text(encoding="utf-8")
            self.assertGreater((Path(folder) / "note.pdf").stat().st_size, 1000)
        self.assertIn("\\subsection*{1 Newton's laws}", latex)
        self.assertIn("\\begin{center}\\small Table 1: Forces", latex)


if __name__ == "__main__":
    unittest.main()
