"""When the disk doesn't do what we expect.

Notes are ordinary files, so other programs (and people) can change them while the
app is open: delete them, lock them, save them in another encoding. Each test sets up
one of those problems and checks that the app says what happened, keeps working,
and never loses what you typed.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

from marklatex.models.history import VersionHistory
from marklatex.models.note_index import current_texts
from marklatex.models.note_store import NoteError, NoteStore
from marklatex.models.search import find_notes
from marklatex.models.settings import Settings
from marklatex.models.workspace import Workspace
from marklatex.presenters.editor_presenter import EditorPresenter
from marklatex.presenters.history_presenter import HistoryPresenter
from marklatex.presenters.notes_presenter import NotesPresenter
from tests.fakes import FakeEditor, FakeSidebar, FakeTabs, FakeWindow

# Making a folder read-only doesn't stop Windows, or a user who is root, from writing.
CAN_LOCK_FOLDERS = sys.platform != "win32" and os.geteuid() != 0


class DiskProblemsTest(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.notes_folder = self.home / "notes"
        self.store = NoteStore(self.notes_folder)
        self.store.write("Apple", "# Apple\n")
        self.settings = Settings.load(self.home / "settings.json")
        self.settings.autosave = False
        self.workspace = Workspace()
        self.sidebar, self.window = FakeSidebar(), FakeWindow()
        self.history = VersionHistory(self.store)
        self.editor = EditorPresenter(self.workspace, self.store, self.history, self.settings,
                                      FakeTabs(), FakeEditor(), self.window)
        self.notes = NotesPresenter(self.store, self.history, self.settings, self.workspace,
                                    self.sidebar, self.editor)

    def lock(self, path):
        """Make a file or folder read-only until the end of the test."""
        os.chmod(path, 0o555)
        self.addCleanup(os.chmod, path, 0o755)

    # ---------- reading ----------
    def test_a_note_that_isnt_utf8_doesnt_stop_the_app(self):
        (self.notes_folder / "Old.md").write_bytes("café".encode("latin-1"))
        self.notes.start()                                   # used to crash right here
        self.assertEqual(self.sidebar.notes, ["Apple", "Old"])
        self.notes.open("Old")
        self.assertIn("UTF-8", self.sidebar.errors[0])
        self.assertIsNone(self.workspace.active)            # not opened, so not saved over
        self.assertEqual([name for name, _ in current_texts(self.store, self.workspace)],
                         ["Apple"])                          # reading every note skips it
        self.assertEqual([note.name for note in find_notes(self.store.list_notes(), "old")],
                         ["Old"])                            # (its name is found: not read)

    def test_a_folder_called_like_a_note_is_not_a_note(self):
        (self.notes_folder / "Folder.md").mkdir()
        self.notes.start()
        self.assertEqual(self.sidebar.notes, ["Apple"])

    def test_a_note_deleted_before_it_is_opened(self):
        self.notes.start()
        (self.notes_folder / "Apple.md").unlink()
        self.notes.open("Apple")
        self.assertEqual(len(self.sidebar.errors), 1)
        self.assertEqual(self.sidebar.notes, [])            # the list was refreshed

    @unittest.skipUnless(CAN_LOCK_FOLDERS, "can't lock files on this system")
    def test_a_note_we_may_not_read(self):
        os.chmod(self.notes_folder / "Apple.md", 0o000)
        self.addCleanup(os.chmod, self.notes_folder / "Apple.md", 0o644)
        with self.assertRaises(NoteError):
            self.store.read("Apple")
        self.notes.start()                                   # the sidebar still works

    # ---------- saving ----------
    @unittest.skipUnless(CAN_LOCK_FOLDERS, "can't lock folders on this system")
    def test_save_to_a_read_only_folder_keeps_the_text(self):
        self.notes.open("Apple")
        self.workspace.edit("# Apple pie\n")
        self.lock(self.notes_folder)
        self.editor.save()
        self.assertIn("Couldn't save", self.window.errors[0])
        self.assertTrue(self.workspace.active.dirty)         # still marked as not saved
        self.assertEqual(self.workspace.active.text, "# Apple pie\n")

    @unittest.skipUnless(CAN_LOCK_FOLDERS, "can't lock folders on this system")
    def test_closing_when_saving_fails_keeps_the_tab(self):
        self.settings.autosave = True                        # closing saves without asking
        self.notes.open("Apple")
        self.workspace.edit("# Apple pie\n")
        self.lock(self.notes_folder)
        self.editor.quit()
        self.assertFalse(self.window.closed)                 # didn't close and lose it

    def test_broken_history_doesnt_stop_saving(self):
        (self.notes_folder / ".history").write_text("a file where a folder should be", encoding="utf-8")
        self.notes.open("Apple")
        self.workspace.edit("# Apple pie\n")
        self.editor.save()
        self.assertEqual(self.store.read("Apple"), "# Apple pie\n")
        self.assertEqual(self.window.errors, [])
        self.assertIn("couldn't keep the older version", self.window.status)

    @unittest.skipUnless(CAN_LOCK_FOLDERS, "can't lock files on this system")
    def test_settings_that_cant_be_saved_still_work(self):
        self.settings.save()
        self.lock(self.settings.path)
        self.notes.start()
        self.notes.open("Apple")
        self.notes.toggle_pin()                              # used to crash
        self.assertEqual(self.settings.pins_of(self.store.folder), ["Apple"])
        self.assertFalse(self.settings.save())

    # ---------- history ----------
    def test_a_version_deleted_while_the_window_is_open(self):
        self.history.keep("Apple", "old apple")
        self.notes.open("Apple")
        presenter = HistoryPresenter(self.history, self.workspace, self.editor, self.window)
        presenter.show()
        version = self.window.history_shown[0]
        version.path.unlink()
        self.assertIn("can't be read", presenter.text_of(version))
        presenter.restore(version)
        self.assertEqual(len(self.window.errors), 1)
        self.assertEqual(self.workspace.active.text, "# Apple\n")    # nothing changed


if __name__ == "__main__":
    unittest.main()
