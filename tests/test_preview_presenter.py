import tempfile
import unittest
from pathlib import Path

from marklatex.models.note_store import NoteStore
from marklatex.models.settings import Settings
from marklatex.models.workspace import Workspace
from marklatex.presenters.preview_presenter import PreviewPresenter
from tests.fakes import FakeNotesPresenter, FakePreview, FakeWindow


class PreviewPresenterTest(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.settings = Settings.load(Path(folder.name) / "settings.json")
        self.store = NoteStore(Path(folder.name) / "notes")
        self.workspace = Workspace()
        self.preview, self.window = FakePreview(), FakeWindow()
        self.notes = FakeNotesPresenter()
        self.presenter = PreviewPresenter(self.workspace, self.store, self.settings,
                                          self.preview, self.window, self.notes)
        self.presenter.start()
        self.workspace.open("A", "# Hello")
        self.presenter.toggle()                                  # the Preview button

    def open(self, name, text):
        """Open another tab and show its preview."""
        self.workspace.open(name, text)
        self.presenter.toggle()

    def texts(self):
        return [run.text for run in self.preview.runs]

    def test_the_bar_between_editor_and_preview_is_remembered(self):
        self.assertEqual(self.window.split, 0.5)                 # the default: half each
        self.presenter.split_changed(0.65)
        self.assertEqual(self.window.split, 0.65)
        self.assertEqual(Settings.load(self.settings.path).split, 0.65)
        self.presenter.split_changed(0.05)                       # dragged nearly to the edge
        self.assertEqual(self.window.split, 0.2)                 # the editor stays usable

    def test_the_button_shows_it_at_once(self):
        self.assertTrue(self.window.preview_visible)
        self.assertEqual(self.texts(), ["Hello\n"])

    # ---------- as in VS Code: a tab opens with its Markdown only ----------
    def test_a_note_opens_without_its_preview(self):
        self.workspace.open("B", "# Big, with many formulas")
        self.assertFalse(self.window.preview_visible)
        self.assertEqual(self.texts(), ["Hello\n"])             # B's is never drawn

    def test_typing_without_the_preview_draws_nothing(self):
        self.workspace.open("B", "# One")
        self.workspace.edit("# Two")
        self.assertFalse(self.window.jobs)
        self.assertEqual(self.texts(), ["Hello\n"])

    def test_each_tab_remembers_its_preview(self):
        self.workspace.open("B", "# Bee")                        # opens without
        self.workspace.activate("A")
        self.assertTrue(self.window.preview_visible)             # A's is still on
        self.assertEqual(self.texts(), ["Hello\n"])
        self.workspace.activate("B")
        self.assertFalse(self.window.preview_visible)

    def test_a_tab_opened_again_starts_without_it(self):
        self.workspace.close("A")
        self.workspace.open("A", "# Hello")
        self.assertFalse(self.window.preview_visible)

    def test_the_button_does_nothing_with_no_tab(self):
        self.workspace.close("A")
        self.presenter.toggle()
        self.assertFalse(self.window.preview_visible)

    def test_typing_waits_for_a_pause(self):
        self.workspace.edit("# Hello!")
        self.workspace.edit("# Hello!!")
        self.assertEqual(self.texts(), ["Hello\n"])           # not yet
        self.assertEqual(len(self.window.jobs), 1)
        self.window.run_jobs()
        self.assertEqual(self.texts(), ["Hello!!\n"])

    def test_closing_the_last_tab_clears_it(self):
        self.workspace.close("A")
        self.assertIsNone(self.preview.runs)

    def test_toggle_hides_it_and_shows_it_again(self):
        self.presenter.toggle()
        self.assertFalse(self.window.preview_visible)
        self.workspace.edit("# Changed while hidden")
        self.presenter.toggle()
        self.assertTrue(self.window.preview_visible)
        self.assertEqual(self.texts(), ["Changed while hidden\n"])

    def test_web_links_open_in_the_browser(self):
        self.presenter.link_clicked("https://www.python.org")
        self.assertEqual(self.preview.opened, ["https://www.python.org"])
        self.presenter.link_clicked("ftp://old")
        self.assertEqual(len(self.window.errors), 1)

    # ---------- Day 58 ----------
    def test_pictures_get_a_full_path(self):
        self.open("B", "![cat](images/cat.png)")
        run = self.preview.runs[0]
        self.assertEqual(run.tags, ("p", "image"))
        self.assertEqual(Path(run.target), self.store.folder / "images" / "cat.png")


    # ---------- Day 60 ----------
    def test_note_links_go_to_the_notes_presenter(self):
        self.presenter.link_clicked("note:Science homework")
        self.assertEqual(self.notes.links, ["Science homework"])

    def test_linked_from_line(self):
        self.store.write("Hub", "See [[Target]]")
        self.store.write("Target", "# Target")
        self.open("Target", "# Target")
        texts = [run.text for run in self.preview.runs]
        self.assertEqual(texts[-3:], ["Linked from:  ", "Hub", "\n"])


if __name__ == "__main__":
    unittest.main()
