import json
import tempfile
import unittest
from pathlib import Path

from marklatex.models.history import VersionHistory
from marklatex.models.note_store import NoteStore
from marklatex.models.settings import Settings
from marklatex.models.workspace import Workspace
from marklatex.presenters.editor_presenter import EditorPresenter
from marklatex.presenters.notes_presenter import NotesPresenter
from tests.fakes import FakeEditor, FakeSidebar, FakeTabs, FakeWindow


class NotesPresenterTest(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.store = NoteStore(self.home / "notes")
        self.store.write("Apple", "# Apple\n")
        self.store.write("Banana", "# Banana\n")
        self.settings = Settings.load(self.home / "settings.json")
        self.workspace = Workspace()                      # a real model: it has no tkinter
        self.sidebar, self.window = FakeSidebar(), FakeWindow()
        self.history = VersionHistory(self.store)
        editor = EditorPresenter(self.workspace, self.store, self.history, self.settings,
                                 FakeTabs(), FakeEditor(), self.window)
        self.presenter = NotesPresenter(self.store, self.history, self.settings, self.workspace,
                                        self.sidebar, editor)
        self.presenter.start()

    def test_start_lists_notes(self):
        self.assertEqual(self.sidebar.notes, ["Apple", "Banana"])
        self.assertEqual(self.sidebar.folder, "notes")

    def test_the_help_button_opens_a_cheat_sheet_from_the_app(self):
        self.presenter.open_guides()
        self.assertEqual(self.sidebar.notes, ["Apple", "Banana"])  # nothing copied into the project
        self.assertEqual(self.workspace.active.title, "Cheat sheet - Markdown")
        self.assertTrue(self.workspace.active.read_only)
        self.workspace.edit("changed")                            # can't be changed
        self.assertFalse(self.workspace.active.dirty)

    def test_a_link_to_a_cheat_sheet_opens_it(self):
        self.presenter.open_link("cheat sheet - math")
        self.assertEqual(self.workspace.active.title, "Cheat sheet - Math")
        self.assertFalse(self.store.exists("Cheat sheet - Math"))

    def test_the_samples_tab_lists_every_sample(self):
        self.assertIn("Geometry lesson", self.sidebar.samples)
        self.assertIn("Bac II maths paper 1", self.sidebar.samples)

    def test_a_sample_opens_read_only_and_can_be_copied_into_the_project(self):
        self.presenter.open_sample("Geometry lesson")
        self.assertTrue(self.workspace.active.read_only)
        self.assertEqual(self.sidebar.notes, ["Apple", "Banana"])
        self.presenter.copy_into_project()
        self.assertIn("Geometry lesson", self.sidebar.notes)
        self.assertEqual(self.workspace.active.name, "Geometry lesson")     # a note now, in its place
        self.assertFalse(self.workspace.active.read_only)
        self.assertEqual(len(self.workspace.documents), 1)

    def test_a_second_copy_gets_a_free_name(self):
        self.store.write("Geometry lesson", "my own changes")
        self.presenter.open_sample("Geometry lesson")
        self.presenter.copy_into_project()
        self.assertEqual(self.workspace.active.name, "Geometry lesson 2")
        self.assertEqual(self.store.read("Geometry lesson"), "my own changes")

    def test_with_no_project_open(self):
        self.store.close()
        self.presenter.refresh()
        self.assertEqual(self.sidebar.notes, [])
        self.assertIsNone(self.sidebar.folder)
        self.presenter.new_note()
        self.assertIn("Open a project first", self.sidebar.errors[-1])
        self.presenter.open_guides()                               # the cheat sheets still open
        self.assertTrue(self.workspace.active.read_only)

    def test_hide_and_show_the_sidebar(self):
        self.assertTrue(self.sidebar.visible)
        self.presenter.toggle_sidebar()
        self.assertFalse(self.sidebar.visible)
        self.assertFalse(Settings.load(self.home / "settings.json").show_sidebar)  # remembered
        self.presenter.toggle_sidebar()
        self.assertTrue(self.sidebar.visible)

    def test_search_brings_back_a_hidden_sidebar(self):
        self.presenter.toggle_sidebar()
        self.presenter.search()
        self.assertTrue(self.sidebar.visible)
        self.assertTrue(self.sidebar.searching)

    def test_open_puts_the_note_in_the_workspace(self):
        self.presenter.open("Banana")
        self.assertEqual(self.workspace.active.text, "# Banana\n")
        self.assertEqual(self.sidebar.selected, "Banana")

    def test_new_note_offers_a_free_name(self):
        self.sidebar.names_to_type = ["Cherry"]
        self.presenter.new_note()
        self.assertEqual(self.sidebar.offered_name, "Untitled")
        self.assertIn("Cherry", self.sidebar.notes)
        self.assertEqual(self.presenter.current, "Cherry")

    def test_new_note_cancel_does_nothing(self):
        self.presenter.new_note()                         # no names to type = Cancel
        self.assertEqual(self.sidebar.notes, ["Apple", "Banana"])

    def test_new_note_with_taken_name_shows_error(self):
        self.sidebar.names_to_type = ["apple"]
        self.presenter.new_note()
        self.assertEqual(len(self.sidebar.errors), 1)

    def test_rename(self):
        self.presenter.open("Apple")
        self.sidebar.names_to_type = ["Green apple"]
        self.presenter.rename_note()
        self.assertEqual(self.sidebar.notes, ["Banana", "Green apple"])
        self.assertEqual(self.presenter.current, "Green apple")      # the tab was renamed too

    def test_rename_needs_an_open_note(self):
        self.presenter.rename_note()
        self.assertIn("Choose a note", self.sidebar.errors[0])

    def test_delete_asks_first(self):
        self.presenter.open("Apple")
        self.sidebar.confirm_answer = False
        self.presenter.delete_note()
        self.assertTrue(self.store.exists("Apple"))
        self.assertEqual(self.sidebar.action, "Delete")             # the button says what it does
        self.sidebar.confirm_answer = True
        self.presenter.delete_note()
        self.assertFalse(self.store.exists("Apple"))
        self.assertIsNone(self.workspace.active)                     # its tab closed

    # ---------- Day 60 ----------
    def test_tag_menu_and_filter(self):
        self.store.write("Cherry", "Red. #fruit #red")
        self.store.write("Apple", "# Apple\n#fruit")
        self.presenter.refresh()
        self.assertEqual(self.sidebar.tags, [("fruit", 2), ("red", 1)])
        self.presenter.tag_chosen("red")
        self.assertEqual(self.sidebar.notes, ["Cherry"])
        self.presenter.tag_chosen(None)
        self.assertEqual(self.sidebar.notes, ["Apple", "Banana", "Cherry"])

    def test_open_link_ignores_case(self):
        self.presenter.open_link("banana")
        self.assertEqual(self.presenter.current, "Banana")

    def test_open_link_to_a_missing_note_makes_it(self):
        self.sidebar.confirm_answer = True
        self.presenter.open_link("Grape")
        self.assertTrue(self.store.exists("Grape"))
        self.assertEqual(self.presenter.current, "Grape")

    # ---------- Day 62 ----------
    def test_pinned_notes_come_first(self):
        self.presenter.open("Banana")
        self.presenter.toggle_pin()
        self.assertEqual(self.sidebar.notes, ["Banana", "Apple"])
        self.assertEqual(Settings.load(self.settings.path).pins_of(self.store.folder), ["Banana"])
        self.presenter.toggle_pin()                          # unpin
        self.assertEqual(self.sidebar.notes, ["Apple", "Banana"])

    def test_rename_keeps_pin_and_history(self):
        self.presenter.open("Apple")
        self.presenter.toggle_pin()
        self.history.keep("Apple", "old apple")
        self.sidebar.names_to_type = ["Pear"]
        self.presenter.rename_note()
        self.assertEqual(self.presenter.pinned, ["Pear"])
        self.assertEqual(len(self.history.versions("Pear")), 1)

    def test_delete_forgets_pin_and_history(self):
        self.presenter.open("Apple")
        self.presenter.toggle_pin()
        self.history.keep("Apple", "old apple")
        self.presenter.delete_note()
        self.assertEqual(self.presenter.pinned, [])
        self.assertEqual(self.history.versions("Apple"), [])
    def test_new_note_heading_uses_the_tidy_name(self):
        self.sidebar.names_to_type = ["  Big   plan "]
        self.presenter.new_note()
        self.assertEqual(self.store.read("Big plan"), "# Big plan\n\n")

    def test_delete_a_note_already_deleted_outside_the_app(self):
        self.presenter.open("Apple")
        (self.home / "notes" / "Apple.md").unlink()
        self.presenter.delete_note()                         # no crash
        self.assertIsNone(self.workspace.active)
        self.assertEqual(self.sidebar.notes, ["Banana"])


class SettingsTest(unittest.TestCase):

    def test_missing_or_broken_file_gives_defaults(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            self.assertEqual(Settings.load(path).notes_folder, "")
            path.write_text("{ not json", encoding="utf-8")
            self.assertEqual(Settings.load(path).notes_folder, "")

    def test_values_of_the_wrong_kind_give_defaults(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            path.write_text('["not", "a", "dict"]', encoding="utf-8")
            self.assertEqual(Settings.load(path).font_size, 15)
            path.write_text('{"font_size": "big", "autosave": false}', encoding="utf-8")
            settings = Settings.load(path)
            self.assertEqual((settings.font_size, settings.autosave), (15, False))

    def test_out_of_range_values_are_fixed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            path.write_text('{"font_size": 200, "appearance": "Purple", "split": 0.99}', encoding="utf-8")
            settings = Settings.load(path)
            self.assertEqual((settings.font_size, settings.appearance, settings.split), (28, "Dark", 0.8))

    def test_the_file_has_only_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            settings = Settings.load(Path(folder) / "settings.json")
            settings.save()
            saved = json.loads(settings.path.read_text(encoding="utf-8"))
            self.assertNotIn("path", saved)
            self.assertEqual(set(saved), set(Settings.saved_fields()))

    def test_settings_without_a_file_only_live_in_memory(self):
        Settings().save()                                    # no file: nothing to do, no crash


if __name__ == "__main__":
    unittest.main()
