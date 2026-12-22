"""An index (index.py): \\index{} marks, and \\printindex at the note's end, in every output."""
import tempfile
import unittest
import warnings
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.markup.latex.index import rows, shown, with_index
from marklatex.markup.parser import parse, parse_inline
from marklatex.markup.rich_text import Run, to_runs

NOTE = r"""# Waves\index{wave}

Light is a wave\index{wave}, and so is sound\index{wave!sound}. Planck\index{Planck@\textit{Planck}}.

## Light

Light\index{light|see{wave}} again\index{wave}. `\index{code}` is code.

\newpage

## Sound

Sound\index{wave!sound} needs air\index{air}.

\printindex
"""


class ReadingTest(unittest.TestCase):

    def test_marks_show_nothing(self):
        body, entries = with_index("A wave\\index{wave} here. `\\index{x}`\n")
        self.assertEqual(entries.raw, ["wave"])
        self.assertFalse(entries.wanted)                     # no \printindex: no index
        self.assertEqual("".join(span.text for span in parse_inline(body.strip())), "A wave here. \\index{x}")

    def test_the_index_is_in_order_with_words_under_words(self):
        index = parse(NOTE)[-1]
        self.assertEqual(index.kind, "index")
        self.assertEqual(index.rows, [["0", "air", "", "7"], ["0", "light", "see wave", ""],
                                      ["0", "*Planck*", "", "3"], ["0", "wave", "", "0 1 5"],
                                      ["1", "sound", "", "2 6"]])
        self.assertEqual(index.items, ["Waves"] * 4 + ["Light"] * 2 + ["Sound"] * 2)
        self.assertEqual(index.text.split("\n")[3], r"Planck@\textit{Planck}")   # as written (LaTeX)

    def test_makeindex_forms(self):
        self.assertEqual(shown(r"Planck@\textbf{Planck}"), ("planck", "**Planck**"))
        found = rows(["b!c", "a|seealso{b}", "B"])
        self.assertEqual([(row.level, row.words, row.see) for row in found],
                         [(0, "a", "see also b"), (0, "B", ""), (0, "b", ""), (1, "c", "")])

    def test_no_printindex_no_index(self):
        self.assertNotIn("index", [block.kind for block in parse("A\\index{a}.\n")])

    def test_heading_ids_leave_marks_out(self):
        page_html = parse("## Waves\\index{wave}\n")[0].text
        from marklatex.markup.latex.references import heading_id
        self.assertEqual(heading_id(page_html), "waves")


class OutputsTest(unittest.TestCase):

    def test_every_output(self):
        shown_runs = "".join(item.text for item in to_runs(NOTE) if isinstance(item, Run))
        self.assertIn("wave,  Waves, Light\n", shown_runs)          # the preview: the sections
        self.assertNotIn("\ue003", shown_runs)
        with tempfile.TemporaryDirectory() as folder, warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for kind in ("html", "tex", "pdf"):
                EXPORTERS[kind].export("Waves", NOTE, folder, Path(folder) / f"waves.{kind}")
            page = (Path(folder) / "waves.html").read_text(encoding="utf-8")
            tex = (Path(folder) / "waves.tex").read_text(encoding="utf-8")
            import pymupdf
            pdf = pymupdf.open(stream=(Path(folder) / "waves.pdf").read_bytes())
            last = pdf[-1].get_text()
            first = pdf[0].get_text()
        self.assertIn('<p class="index-1">sound, <a href="#idx-2">Waves</a>, '
                      '<a href="#idx-6">Sound</a></p>', page)
        self.assertIn('wave<span id="idx-1"></span>', page)
        self.assertIn(r"\usepackage{imakeidx}", tex)
        self.assertIn(r"Planck\index{Planck@\textit{Planck}}", tex)
        self.assertIn("\\printindex\n", tex)
        self.assertIn("sound, 1, 2", last)                         # the PDF: page numbers
        self.assertIn("air, 2", last)
        self.assertNotIn("\ue003", first)


if __name__ == "__main__":
    unittest.main()
