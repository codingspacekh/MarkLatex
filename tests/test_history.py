import tempfile
import unittest
from datetime import datetime, timedelta

from markdown_notes.models.history import KEEP, VersionHistory
from markdown_notes.models.note_store import NoteStore
from markdown_notes.models.settings import Settings
from markdown_notes.models.workspace import Workspace
from markdown_notes.presenters.history_presenter import HistoryPresenter
from markdown_notes.presenters.settings_presenter import SettingsPresenter
from tests.fakes import FakeWindow

START = datetime(2026, 12, 19, 9, 0)


class HistoryTest(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = NoteStore(folder.name)
        self.history = VersionHistory(self.store)

    def test_keeps_only_the_newest(self):
        for minute in range(0, 60, 10):                       # 6 saves, 10 minutes apart
            self.history.keep("A", f"version {minute}", now=START + timedelta(minutes=minute))
        versions = self.history.versions("A")
        self.assertEqual(len(versions), KEEP)
        self.assertEqual(self.history.read(versions[0]), "version 50")   # newest first
        self.assertEqual(self.history.read(versions[-1]), "version 10")  # 0 was thrown away

    def test_not_every_autosave(self):
        self.assertTrue(self.history.keep("A", "one", now=START))
        self.assertFalse(self.history.keep("A", "two", now=START + timedelta(minutes=1)))

    def test_same_text_is_not_kept_twice(self):
        self.history.keep("A", "same", now=START)
        self.assertFalse(self.history.keep("A", "same", now=START + timedelta(hours=1)))

    def test_history_is_not_a_note(self):
        self.history.keep("A", "hidden", now=START)
        self.assertEqual(self.store.list_notes(), [])
    def test_rename_over_a_left_over_folder(self):
        self.history.keep("A", "a", now=START)
        self.history.keep("B", "old b", now=START)       # B's note was deleted outside the app
        self.history.rename("A", "B")
        self.assertEqual([self.history.read(v) for v in self.history.versions("B")], ["a"])



class FakeEditorPresenter:
    def replace_text(self, text):
        self.text = text


class HistoryPresenterTest(unittest.TestCase):

    def test_show_and_restore(self):
        with tempfile.TemporaryDirectory() as folder:
            history = VersionHistory(NoteStore(folder))
            workspace, window, editor = Workspace(), FakeWindow(), FakeEditorPresenter()
            presenter = HistoryPresenter(history, workspace, editor, window)
            workspace.open("A", "now")
            presenter.show()
            self.assertEqual(window.info, "No older versions yet")
            history.keep("A", "before", now=START)
            presenter.show()
            presenter.restore(window.history_shown[0])
            self.assertEqual(editor.text, "before")
    def test_restore_goes_to_its_own_note(self):
        with tempfile.TemporaryDirectory() as folder:
            history = VersionHistory(NoteStore(folder))
            workspace, window, editor = Workspace(), FakeWindow(), FakeEditorPresenter()
            presenter = HistoryPresenter(history, workspace, editor, window)
            history.keep("A", "old A", now=START)
            workspace.open("A", "A now")
            presenter.show()
            workspace.open("B", "B now")                  # another tab while the window is open
            presenter.restore(window.history_shown[0])
            self.assertEqual(workspace.active.name, "A")
            self.assertEqual(editor.text, "old A")
            workspace.close("A")
            editor.text = None
            presenter.restore(window.history_shown[0])    # A is closed now
            self.assertIsNone(editor.text)
            self.assertEqual(len(window.errors), 1)



class SettingsPresenterTest(unittest.TestCase):

    def test_changes_are_used_and_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            settings = Settings.load(f"{folder}/settings.json")
            window = FakeWindow()
            presenter = SettingsPresenter(settings, window)
            presenter.change("appearance", "Light")
            presenter.change("font_size", 19.6)               # a slider gives floats
            presenter.change("autosave", 0)
            presenter.change("preview_font", "Georgia")
            self.assertEqual((window.appearance, window.font_size, window.preview_font),
                             ("Light", 19, "Georgia"))
            saved = Settings.load(f"{folder}/settings.json")
            self.assertEqual((saved.appearance, saved.font_size, saved.autosave, saved.preview_font),
                             ("Light", 19, False, "Georgia"))

    def test_editor_helpers(self):
        with tempfile.TemporaryDirectory() as folder:
            settings = Settings.load(f"{folder}/settings.json")
            window = FakeWindow()
            presenter = SettingsPresenter(settings, window)
            presenter.start()
            self.assertEqual(window.editor_helpers, (True, True))        # both on at first
            presenter.change("line_numbers", 0)
            presenter.change("suggestions", 0)
            self.assertEqual(window.editor_helpers, (False, False))
            saved = Settings.load(f"{folder}/settings.json")
            self.assertEqual((saved.line_numbers, saved.suggestions), (False, False))

    def test_the_panel_opens_and_closes(self):
        with tempfile.TemporaryDirectory() as folder:
            window = FakeWindow()
            presenter = SettingsPresenter(Settings.load(f"{folder}/settings.json"), window)
            presenter.toggle()
            self.assertTrue(window.settings_shown)
            presenter.toggle()                                       # the same key again
            self.assertFalse(window.settings_shown)
            presenter.toggle()
            presenter.hide()                                         # ✕ or Escape
            self.assertFalse(window.settings_shown)
            presenter.toggle()                                       # opens, not closes
            self.assertTrue(window.settings_shown)


if __name__ == "__main__":
    unittest.main()
