"""Opening, editing and saving Markdown files from outside the notes folder,
and saving a note as a .md file somewhere else."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from marklatex.config import short_path
from marklatex.exporters import EXPORTERS
from marklatex.markup.parser import parse, spans_of
from marklatex.models.history import VersionHistory
from marklatex.models.note_store import NoteStore, write_text_file
from marklatex.models.settings import Settings
from marklatex.models.workspace import Workspace
from marklatex.presenters.editor_presenter import EditorPresenter
from marklatex.presenters.export_presenter import ExportPresenter
from marklatex.presenters.file_presenter import FilePresenter
from marklatex.presenters.history_presenter import HistoryPresenter
from marklatex.presenters.notes_presenter import NotesPresenter
from marklatex.presenters.preview_presenter import PreviewPresenter
from tests.fakes import FakeEditor, FakePreview, FakeSidebar, FakeTabs, FakeWindow


class FilesTest(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.store = NoteStore(self.home / "notes")
        self.store.write("Welcome", "# Welcome\n")
        self.outside = self.home / "Desktop"
        self.outside.mkdir()
        self.plan = self.outside / "plan.md"
        self.plan.write_text("# Plan\n\n![map](pics/map.png)\n", encoding="utf-8")

        self.settings = Settings.load(self.home / "settings.json")
        self.settings.autosave = False
        self.workspace = Workspace()
        self.sidebar, self.window, self.tabs = FakeSidebar(), FakeWindow(), FakeTabs()
        self.history = VersionHistory(self.store)
        self.editor = EditorPresenter(self.workspace, self.store, self.history, self.settings,
                                      self.tabs, FakeEditor(), self.window)
        self.notes = NotesPresenter(self.store, self.history, self.settings, self.workspace,
                                    self.sidebar, self.editor)
        self.files = FilePresenter(self.store, self.workspace, self.notes, self.window)

    def open_plan(self):
        self.window.file_to_open = str(self.plan)
        self.files.open_file()
        return self.workspace.active

    # ---------- opening ----------
    def test_open_a_file_from_anywhere(self):
        document = self.open_plan()
        self.assertEqual(document.text, "# Plan\n\n![map](pics/map.png)\n")
        self.assertEqual(document.title, "plan.md")
        self.assertEqual(self.tabs.labels[document.name], "plan.md")      # not the whole path
        self.assertIn(short_path(self.outside), self.window.title)         # the window says where

    def test_cancel_opens_nothing(self):
        self.files.open_file()                                  # file_to_open is None
        self.assertIsNone(self.workspace.active)

    def test_open_twice_gives_one_tab(self):
        self.open_plan()
        self.workspace.edit("changed, not saved")
        self.open_plan()
        self.assertEqual(len(self.workspace.documents), 1)
        self.assertEqual(self.workspace.active.text, "changed, not saved")   # kept

    def test_a_file_in_the_notes_folder_opens_as_the_note(self):
        self.window.file_to_open = str(self.store.path_for("Welcome"))
        self.files.open_file()
        self.assertEqual(self.workspace.active.name, "Welcome")
        self.assertFalse(self.workspace.active.is_file)

    def test_a_file_and_a_note_with_the_same_name(self):
        (self.outside / "Welcome.md").write_text("from the desktop", encoding="utf-8")
        self.notes.open("Welcome")
        self.files.open_path(self.outside / "Welcome.md")
        self.assertEqual([doc.text for doc in self.workspace.documents],
                         ["# Welcome\n", "from the desktop"])

    def test_a_file_that_isnt_utf8(self):
        self.plan.write_bytes("café".encode("latin-1"))
        self.open_plan()
        self.assertIn("UTF-8", self.window.errors[0])
        self.assertIsNone(self.workspace.active)

    # ---------- editing and saving ----------
    def test_save_writes_back_to_the_file(self):
        self.open_plan()
        self.workspace.edit("# Better plan\n")
        self.editor.save()
        self.assertEqual(self.plan.read_text(encoding="utf-8"), "# Better plan\n")
        self.assertFalse(self.workspace.active.dirty)
        self.assertIn("Saved plan.md", self.window.status)
        self.assertEqual(self.store.list_notes()[0].name, "Welcome")      # no new note
        self.assertFalse((self.store.folder / ".history").exists())     # no history for files

    def test_autosave_saves_files_too(self):
        self.settings.autosave = True
        self.open_plan()
        self.workspace.edit("typed")
        self.window.run_jobs()
        self.assertEqual(self.plan.read_text(encoding="utf-8"), "typed")

    @unittest.skipIf(sys.platform == "win32", "Windows has no file modes like these")
    def test_saving_keeps_the_files_permissions(self):
        os.chmod(self.plan, 0o640)
        write_text_file(self.plan, "new")
        self.assertEqual(self.plan.stat().st_mode & 0o777, 0o640)

    def test_notes_only_actions_explain_themselves(self):
        self.open_plan()
        for action in (self.notes.rename_note, self.notes.delete_note, self.notes.toggle_pin):
            action()
        self.assertEqual(len(self.sidebar.errors), 3)
        self.assertIn("outside your notes folder", self.sidebar.errors[0])
        self.assertTrue(self.plan.exists())

    def test_history_is_for_notes_only(self):
        self.open_plan()
        HistoryPresenter(self.history, self.workspace, self.editor, self.window).show()
        self.assertEqual(self.window.info, "No older versions for files")

    def test_preview_finds_pictures_next_to_the_file(self):
        preview = FakePreview()
        presenter = PreviewPresenter(self.workspace, self.store, self.settings, preview, self.window,
                                     self.notes)
        self.open_plan()
        presenter.toggle()                                       # the Preview button
        picture = next(run for run in preview.runs if "image" in run.tags)
        self.assertEqual(Path(picture.target), self.outside / "pics" / "map.png")

    # ---------- saving a note as a .md file ----------
    def test_save_a_note_as_a_markdown_file_with_its_pictures(self):
        (self.store.folder / "images").mkdir()
        Image.new("RGB", (4, 4)).save(self.store.folder / "images" / "cat.png")
        self.store.write("Pets", "# Pets\n\n![cat](images/cat.png)\n")
        self.notes.open("Pets")
        target = self.home / "Shared" / "pets.md"
        target.parent.mkdir()
        self.window.export_path = str(target)
        ExportPresenter(self.workspace, self.store, self.window).export("md")
        self.assertEqual(target.read_text(encoding="utf-8"), "# Pets\n\n![cat](images/cat.png)\n")
        self.assertTrue((target.parent / "images" / "cat.png").is_file())   # the picture came too

    def test_exporting_a_file_uses_its_own_folder_for_pictures(self):
        (self.outside / "pics").mkdir()
        Image.new("RGB", (4, 4)).save(self.outside / "pics" / "map.png")
        self.open_plan()
        target = self.home / "copy.md"
        self.window.export_path = str(target)
        ExportPresenter(self.workspace, self.store, self.window).export("md")
        self.assertTrue((self.home / "pics" / "map.png").is_file())


class ImageSourcesTest(unittest.TestCase):

    def test_finds_pictures_but_not_in_code(self):
        text = "# ![a](a.png)\n\n- ![b](b.png)\n\n```\n![c](c.png)\n```\n\nSee ![d](http://x/d.png)"
        self.assertEqual([span.target for span in spans_of(parse(text), "image")],
                         ["a.png", "b.png", "http://x/d.png"])

    def test_markdown_exporter_is_registered(self):
        self.assertEqual(EXPORTERS["md"].extension, ".md")


if __name__ == "__main__":
    unittest.main()
