import tempfile
import unittest
from pathlib import Path

from markdown_notes.models.note_store import NoteStore
from markdown_notes.models.settings import Settings
from markdown_notes.models.workspace import Workspace
from markdown_notes.presenters.preview_presenter import PreviewPresenter
from tests.fakes import FakePreview, FakeWindow


class FakeNotesPresenter:
    def __init__(self):
        self.links = []

    def open_link(self, name):
        self.links.append(name)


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

    def texts(self):
        return [run.text for run in self.preview.runs]

    def test_the_bar_between_editor_and_preview_is_remembered(self):
        self.assertEqual(self.window.split, 0.5)                 # the default: half each
        self.presenter.split_changed(0.65)
        self.assertEqual(self.window.split, 0.65)
        self.assertEqual(Settings.load(self.settings.path).split, 0.65)
        self.presenter.split_changed(0.05)                       # dragged nearly to the edge
        self.assertEqual(self.window.split, 0.2)                 # the editor stays usable

    def test_opening_shows_it_at_once(self):
        self.assertEqual(self.texts(), ["Hello\n"])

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

    def test_toggle_hides_and_remembers(self):
        self.presenter.toggle()
        self.assertFalse(self.window.preview_visible)
        self.assertFalse(Settings.load(self.settings.path).show_preview)

    def test_web_links_open_in_the_browser(self):
        self.presenter.link_clicked("https://www.python.org")
        self.assertEqual(self.preview.opened, ["https://www.python.org"])
        self.presenter.link_clicked("ftp://old")
        self.assertEqual(len(self.window.errors), 1)

    # ---------- Day 58 ----------
    def test_pictures_get_a_full_path(self):
        self.workspace.open("B", "![cat](images/cat.png)")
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
        self.workspace.open("Target", "# Target")
        texts = [run.text for run in self.preview.runs]
        self.assertEqual(texts[-3:], ["Linked from:  ", "Hub", "\n"])


if __name__ == "__main__":
    unittest.main()
