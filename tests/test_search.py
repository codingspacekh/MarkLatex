import tempfile
import unittest

from markdown_notes.models.note_store import NoteStore
from markdown_notes.models.search import Match, SearchError, search, snippet
from markdown_notes.models.workspace import Workspace
from markdown_notes.presenters.search_presenter import SearchPresenter
from tests.fakes import FakeWindow

NOTES = [("Pets", "I have a Cat.\nThe cat is black."), ("Food", "rice\ncatfish curry")]


class SearchTest(unittest.TestCase):

    def test_plain_words_ignore_case(self):
        self.assertEqual(search(NOTES, "cat"), [
            Match("Pets", 1, "I have a Cat.", 9, 12),
            Match("Pets", 2, "The cat is black.", 4, 7),
            Match("Food", 2, "catfish curry", 0, 3),
        ])

    def test_dot_is_just_a_dot_without_regex(self):
        self.assertEqual([m.line_number for m in search(NOTES, "t.")], [1])

    def test_regex(self):
        found = search(NOTES, r"\bcat\b", use_regex=True)   # whole word: not catfish
        self.assertEqual([m.note for m in found], ["Pets", "Pets"])

    def test_bad_regex(self):
        with self.assertRaises(SearchError):
            search(NOTES, "(cat", use_regex=True)

    def test_empty_query(self):
        self.assertEqual(search(NOTES, "   "), [])
    def test_snippet_always_shows_the_match(self):
        line = "x" * 80 + "needle" + "y" * 10
        self.assertIn("needle", snippet(Match("n", 1, line, 80, 86)))
        line = "a long line where the word needle is far along"
        self.assertEqual(snippet(Match("n", 1, line, 27, 33)), "…the word needle is far along")
        self.assertEqual(snippet(Match("n", 1, "  short one", 2, 7)), "short one")



class FakeSearchPanel:
    def __init__(self):
        self.query, self.use_regex = "", False
        self.results, self.message = None, ""

    def get_query(self):
        return self.query, self.use_regex

    def show_results(self, matches):
        self.results = matches

    def show_message(self, text):
        self.message = text


class FakeNotesPresenter:
    def __init__(self, workspace):
        self.workspace = workspace

    def open(self, name):
        self.workspace.open(name, "")


class FakeEditorView:
    def show_match(self, line_number, start, end):
        self.match = (line_number, start, end)


class SearchPresenterTest(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = NoteStore(folder.name)
        for name, text in NOTES:
            self.store.write(name, text)
        self.workspace = Workspace()
        self.panel, self.window, self.editor = FakeSearchPanel(), FakeWindow(), FakeEditorView()
        self.presenter = SearchPresenter(self.store, self.workspace, self.panel,
                                         FakeNotesPresenter(self.workspace), self.editor,
                                         self.window)

    def type_query(self, query, use_regex=False):
        self.panel.query, self.panel.use_regex = query, use_regex
        self.presenter.query_changed()
        self.window.run_jobs()

    def test_results_and_count(self):
        self.type_query("curry")
        self.assertEqual(len(self.panel.results), 1)
        self.assertEqual(self.panel.message, "1 match")

    def test_searches_unsaved_text_in_tabs(self):
        self.workspace.open("Food", "rice\ncatfish curry")
        self.workspace.edit("rice\nmango")                     # not saved yet
        self.type_query("mango")
        self.assertEqual(self.panel.message, "1 match")

    def test_bad_regex_shows_a_message(self):
        self.type_query("curry")
        self.type_query("[oops", use_regex=True)
        self.assertIn("mistake", self.panel.message)
        self.assertEqual(self.panel.results, [])              # the old results are gone

    def test_clicking_a_result_opens_and_selects(self):
        self.type_query("black")
        self.presenter.result_clicked(self.panel.results[0])
        self.assertEqual(self.workspace.active.name, "Pets")
        self.assertEqual(self.editor.match, (2, 11, 16))


if __name__ == "__main__":
    unittest.main()
