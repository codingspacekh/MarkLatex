import tempfile
import unittest
from datetime import datetime

from marklatex.models.note_store import NoteInfo, NoteStore
from marklatex.models.search import edited, find_notes
from marklatex.presenters.search_presenter import SearchPresenter
from tests.fakes import FakeNotesPresenter, FakeSearchPanel, FakeWindow

WHEN = datetime(2026, 12, 21, 9, 30)
NOTES = [NoteInfo(name, WHEN) for name in
         ("Khmer physics cheat sheet", "Cheat sheet - Math", "Physics paper", "Bac II maths paper 10")]


def names(query: str) -> list[str]:
    return [note.name for note in find_notes(NOTES, query)]


class FindNotesTest(unittest.TestCase):

    def test_words_in_any_order_any_case(self):
        self.assertEqual(names("PHYS khmer"), ["Khmer physics cheat sheet"])

    def test_part_of_a_word(self):
        self.assertEqual(names("mat"), ["Bac II maths paper 10", "Cheat sheet - Math"])

    def test_names_that_start_with_it_come_first(self):
        self.assertEqual(names("phys"), ["Physics paper", "Khmer physics cheat sheet"])
        self.assertEqual(names("paper"), ["Bac II maths paper 10", "Physics paper"])   # both: a word
        self.assertEqual(names("eet"), ["Cheat sheet - Math", "Khmer physics cheat sheet"])

    def test_nothing_typed_finds_nothing(self):
        self.assertEqual(names("   "), [])
        self.assertEqual(names("chemistry"), [])

    def test_symbols_are_just_letters(self):
        self.assertEqual(names("- math"), ["Cheat sheet - Math"])
        self.assertEqual(names("(x"), [])

    def test_khmer_names(self):
        khmer = [NoteInfo("មេរៀន រូបវិទ្យា", WHEN), NoteInfo("Lesson", WHEN)]
        self.assertEqual([note.name for note in find_notes(khmer, "រូបវិទ្យា")], ["មេរៀន រូបវិទ្យា"])

    def test_edited(self):
        self.assertEqual(edited(WHEN, datetime(2026, 12, 21, 18, 0)), "today, 09:30")
        self.assertEqual(edited(WHEN, datetime(2026, 12, 22, 8, 0)), "yesterday")
        self.assertEqual(edited(WHEN, datetime(2026, 12, 30)), "21 Dec")
        self.assertEqual(edited(WHEN, datetime(2027, 2, 1)), "21 Dec 2026")


class SearchPresenterTest(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = NoteStore(folder.name)
        for name in ("Pets", "Food", "Pet shop"):
            self.store.write(name, "cat")
        self.panel, self.window = FakeSearchPanel(), FakeWindow()
        self.notes = FakeNotesPresenter()
        self.opened = []
        self.notes.open = self.opened.append
        self.presenter = SearchPresenter(self.store, self.panel, self.notes, self.window)

    def type_query(self, query):
        self.panel.query = query
        self.presenter.query_changed()
        self.window.run_jobs()

    def test_results_and_count(self):
        self.type_query("pet")
        self.assertEqual([name for name, _ in self.panel.results], ["Pet shop", "Pets"])
        self.assertTrue(all(when.startswith("edited today") for _, when in self.panel.results))
        self.assertEqual(self.panel.message, "2 notes")

    def test_no_note_has_that_name(self):
        self.type_query("cat")                               # in their text, not their names
        self.assertEqual(self.panel.results, [])
        self.assertEqual(self.panel.message, "No note has that name")

    def test_clicking_a_result_opens_it(self):
        self.type_query("food")
        self.presenter.result_clicked(self.panel.results[0][0])
        self.assertEqual(self.opened, ["Food"])

    def test_enter_opens_the_first_even_before_the_pause(self):
        self.panel.query = "pets"
        self.presenter.query_changed()                       # (the search hasn't run yet)
        self.presenter.open_first()
        self.assertEqual(self.opened, ["Pets"])

    def test_enter_with_nothing_found_opens_nothing(self):
        self.panel.query = "zebra"
        self.presenter.open_first()
        self.assertEqual(self.opened, [])


if __name__ == "__main__":
    unittest.main()
