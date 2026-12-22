"""The cheat sheets that come with the app: each formula and drawing in them must
draw, and putting them in a folder never writes over a note."""
import tempfile
import unittest
from pathlib import Path

from marklatex.markup import plot
from marklatex.markup.formulas import formula
from marklatex.markup.note import read_note
from marklatex.markup.rich_text import Table, block_runs
from marklatex.models.note_store import NoteStore
from marklatex.models.starter_notes import (
    FIRST_GUIDE,
    STARTER_NOTES,
    add_guides,
    guides,
    sample_text,
    samples,
)


def every_run(runs):
    """The runs, and the runs in each table's cells."""
    for run in runs:
        if isinstance(run, Table):
            for row in run.rows:
                for cell in row:
                    yield from every_run(cell)
        else:
            yield run


def check_draws(test, name, text):
    """Every formula and drawing in a note draws, without problems."""
    for run in every_run(block_runs(read_note(text, name).blocks)):
        if run.text == "\n":
            continue
        if "plot" in run.tags:
            drawn = plot.draw(run.text, 40, False, "#ffffff")
            with test.subTest(note=name, drawing=run.text[:40]):
                test.assertIsNotNone(drawn)
                test.assertEqual(drawn.problems, [])
        elif "math" in run.tags or "math_block" in run.tags:
            with test.subTest(note=name, formula=run.text):
                test.assertIsNotNone(formula.draw(run.text, 12, "#000000",
                                                  display="math_block" in run.tags))


class GuidesTest(unittest.TestCase):
    def setUp(self):
        formula.use_cache_folder(None)

    def test_there_are_cheat_sheets(self):
        names = guides()
        self.assertIn(FIRST_GUIDE, names)
        self.assertGreaterEqual(len(names), 4)

    def test_every_formula_and_drawing_draws(self):
        for name, text in guides().items():
            check_draws(self, name, text)

    def test_their_links_go_to_notes_that_come_with_them(self):
        names = set(guides()) | set(STARTER_NOTES)
        for name, text in guides().items():
            for run in every_run(block_runs(read_note(text, name).blocks)):
                if run.target.startswith("note:"):
                    with self.subTest(note=name, link=run.target):
                        self.assertIn(run.target.removeprefix("note:"), names)


class SamplesTest(unittest.TestCase):
    """The documents in the Samples tab."""
    def setUp(self):
        formula.use_cache_folder(None)

    def test_each_has_a_title(self):
        found = samples()
        self.assertGreaterEqual(len(found), 9)
        for sample in found:
            with self.subTest(sample=sample.name):
                self.assertTrue(sample.title)

    def test_every_formula_and_drawing_draws(self):
        for sample in samples():
            check_draws(self, sample.name, sample_text(sample.name))


class AddGuidesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = NoteStore(Path(folder.name))

    def test_adds_the_missing_ones_and_keeps_the_users(self):
        self.store.write(FIRST_GUIDE, "my own changes")
        added = add_guides(self.store)
        self.assertNotIn(FIRST_GUIDE, added)
        self.assertEqual(self.store.read(FIRST_GUIDE), "my own changes")
        self.assertEqual(len(added), len(guides()) - 1)
        self.assertEqual(add_guides(self.store), [])            # all there now


if __name__ == "__main__":
    unittest.main()
