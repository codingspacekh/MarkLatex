"""Citations and the list of references (citations.py), and how each output shows them."""
import tempfile
import unittest
import warnings
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.markup.latex.citations import bracket, read_bibtex, with_citations, written_entry
from marklatex.markup.note import read_note
from marklatex.markup.rich_text import Run, to_runs

BIBTEX = r"""@string{pr = "Physical Review"}
@book{young, author = {Young, Thomas}, title = {A Course of Lectures}, publisher = {J. Johnson},
  address = {London}, year = 1807}
@article{epr, author = {Einstein, Albert and Podolsky, B. and Rosen, N.}, title = {Can It Be Complete?},
  journal = pr, volume = 47, number = {10}, pages = {777--780}, year = 1935, month = may}
@phdthesis{curie, author = {Marie Sk{\l}odowska-Curie}, title = {Recherches}, school = {Facult\'e de Paris},
  year = {1903}}
@misc{web, title = {A page}, url = {https://example.org}}
"""

NOTE = f"""# Light

Light is a wave \\cite{{young}}, see \\cite[p.~5]{{epr}} and [@young; @fresnel, ch. 2].
\\citet{{epr}} wrote it; @fresnel agreed. Mail me@home.org, [@everyone]. `\\cite{{young}}` is code.

[@fresnel]: A. Fresnel, *Mémoire sur la diffraction*, 1819.

```bibtex
{BIBTEX}```
"""


def blocks(text, folder=None):
    return [(block.kind, block.text or block.items) for block in read_note(text, "Light", folder).blocks]


class CitationsTest(unittest.TestCase):

    def test_citations_are_numbered_in_the_order_they_come(self):
        found = blocks(NOTE)
        self.assertEqual(found[1], ("paragraph",
                                    "Light is a wave [1], see [2, p.\u00a05] and [1, 3, ch. 2].\n"
                                    "Einstein et al. [2] wrote it; Fresnel [3] agreed. Mail me@home.org, "
                                    "[@everyone]. `\\cite{young}` is code."))
        self.assertEqual(found[2], ("heading", "References"))
        kind, items = found[3]
        self.assertEqual(kind, "bibliography")
        self.assertEqual(items, ["T. Young. *A Course of Lectures*. J. Johnson, London, 1807.",
                                 "A. Einstein, B. Podolsky and N. Rosen. Can It Be Complete? "
                                 "*Physical Review*, 47(10):777–780, May 1935.",
                                 "A. Fresnel, *Mémoire sur la diffraction*, 1819."])
        self.assertEqual(len(found), 4)                      # the ```bibtex block is not shown

    def test_brackets_sort_and_join_runs(self):
        self.assertEqual(bracket([3, 1, 2, 7], "", ""), "[1–3, 7]")
        self.assertEqual(bracket([2, 1], "see", "p.~4"), "[see 1, 2, p.\u00a04]")
        self.assertEqual(bracket([None], "", ""), "[?]")

    def test_latex_forms(self):
        text = (r"\citeauthor{epr} (\citeyear{epr}); \cite{nobody}; \parencite{curie}\nocite{web}"
                "\n\n" + "```bib\n" + BIBTEX + "```\n")
        found = with_citations(text)
        self.assertTrue(found.body.startswith("Einstein et al. (1935); [?]; [1]\n"))
        self.assertEqual([item.split(".")[0] for item in found.references], ["M", "A page"])

    def test_nocite_star_lists_every_one(self):
        found = with_citations("Nothing cited.\\nocite{*}\n\n```bibtex\n" + BIBTEX + "```\n")
        self.assertEqual(len(found.references), 4)

    def test_nothing_cited_nothing_listed(self):
        text = "An e-mail: me@home.org and [@everyone].\n\n[REFERENCES]\n"
        self.assertEqual(blocks(text), [("paragraph", "An e-mail: me@home.org and [@everyone].")])

    def test_where_the_list_goes(self):
        text = ("A \\cite{a}.\n\n\\printbibliography[title=Sources]\n\n## After\n\n"
                "[@a]: A. Writer, *B*, 2001.\n")
        self.assertEqual(blocks(text), [("paragraph", "A [1]."), ("heading", "Sources"),
                                        ("bibliography", ["A. Writer, *B*, 2001."]), ("heading", "After")])

    def test_thebibliography(self):
        text = ("See \\cite{b} and \\cite{a}.\n\n\\begin{thebibliography}{9}\n\\bibitem{a} A. Author, "
                "\\emph{Book}, 2001.\n\\bibitem[X]{b} B. Writer. Paper. 2002.\n\\end{thebibliography}\n")
        self.assertEqual(blocks(text), [("paragraph", "See [1] and [2]."), ("heading", "References"),
                                        ("bibliography", ["B. Writer. Paper. 2002.",
                                                          "A. Author, *Book*, 2001."])])

    def test_a_bib_file_in_the_notes_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "physics.bib").write_text(BIBTEX, encoding="utf-8")
            for text in ("---\nbibliography: physics.bib\n---\nSee [@curie].\n",
                         "See [@curie].\n\n\\bibliography{physics}\n"):
                found = blocks(text, Path(folder))
                self.assertEqual(found[-1], ("bibliography", ["M. Skłodowska-Curie. *Recherches*. "
                                                              "PhD thesis, Faculté de Paris, 1903."]))
            outside = blocks("---\nbibliography: ../secret.bib\n---\nSee \\cite{x}.\n", Path(folder))
            self.assertEqual(outside, [("paragraph", "See [?].")])

    def test_bibtex(self):
        entries = read_bibtex(BIBTEX)
        self.assertEqual(entries["epr"].names, ["Einstein", "Podolsky", "Rosen"])
        self.assertEqual(entries["web"].text, "A page. [https://example.org](https://example.org)")
        dutch = read_bibtex(r'@article{k, author = "van der Waals, J. D.", title = "{\"U}ber"}')["k"]
        self.assertEqual(dutch.text, "J. D. van der Waals. Über.")

    def test_written_references_give_names_and_years(self):
        entry = written_entry("T. Young and A. Fresnel. Waves. 1820.")
        self.assertEqual((entry.names, entry.year), (["Young", "Fresnel"], "1820"))


class OutputsTest(unittest.TestCase):

    def test_preview_web_page_and_latex(self):
        shown = "".join(item.text for item in to_runs(NOTE) if isinstance(item, Run))
        self.assertIn("[1]  T. Young.", shown)
        with tempfile.TemporaryDirectory() as folder, warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for kind in ("html", "tex", "pdf"):
                EXPORTERS[kind].export("Light", NOTE, folder, Path(folder) / f"light.{kind}")
            page = (Path(folder) / "light.html").read_text(encoding="utf-8")
            tex = (Path(folder) / "light.tex").read_text(encoding="utf-8")
            import pymupdf
            words = pymupdf.open(stream=(Path(folder) / "light.pdf").read_bytes())[0].get_text()
        self.assertIn('<li id="ref-1"><span class="ref-label">[1]</span> T. Young.', page)
        self.assertIn(r"\item[{[2]}] A. Einstein, B. Podolsky and N. Rosen.", tex)
        self.assertIn(r"\begin{list}{}", tex)
        self.assertIn("[3] A. Fresnel", words)
        self.assertNotIn("@book", words)


class AuthorYearTest(unittest.TestCase):
    def note(self, words: str) -> list[str]:
        same = "@book{y2, author = {Young, Thomas}, title = {Another}, year = 1807}\n"
        note = f"---\ncitation-style: author-year\n---\n{words}\n\n```bibtex\n{BIBTEX}{same}```\n"
        blocks = read_note(note, "n").blocks
        return [blocks[0].text, *blocks[-1].items]

    def test_names_and_years(self):
        said, *listed = self.note(r"\citep[see][p.~5]{young}; \citet{epr}; [@curie; @epr, ch. 2]; @young; "
                                  r"\citeyear{curie}; \citep{web}; \citep{nobody}")
        self.assertEqual(said.replace("\u00a0", " "),
                         "(see Young, 1807, p. 5); Einstein et al. (1935); (Skłodowska-Curie, 1903; "
                         "Einstein et al., 1935, ch. 2); Young (1807); 1903; (web, n.d.); (nobody, ?)")
        self.assertEqual([words.split(".")[0][0] for words in listed][-1:], ["T"])       # by the names
        self.assertEqual(len(listed), 4)

    def test_two_in_one_year(self):
        said, *listed = self.note(r"\citet{y2} and \citet{young}")
        self.assertEqual(sorted(said.split(" and ")), ["Young (1807a)", "Young (1807b)"])
        for year in ("1807a", "1807b"):
            self.assertIn(year, " ".join(listed))


if __name__ == "__main__":
    unittest.main()
