import tempfile
import unittest

from marklatex.models.history import VersionHistory
from marklatex.models.note_store import NoteStore
from marklatex.models.settings import Settings
from marklatex.models.workspace import Workspace
from marklatex.presenters.editor_presenter import EditorPresenter
from tests.fakes import FakeEditor, FakeTabs, FakeWindow


class EditorPresenterTest(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = NoteStore(folder.name)
        self.store.write("A", "first")
        self.settings = Settings()
        self.settings.autosave = False                 # most tests switch it on themselves
        self.workspace = Workspace()
        self.tabs, self.editor, self.window = FakeTabs(), FakeEditor(), FakeWindow()
        self.history = VersionHistory(self.store)
        self.presenter = EditorPresenter(self.workspace, self.store, self.history, self.settings,
                                         self.tabs, self.editor, self.window)
        self.editor.presenter = self.presenter
        self.workspace.open("A", "first")

    def test_open_adds_a_tab_and_shows_text(self):
        self.assertEqual(self.tabs.names, ["A"])
        self.assertEqual(self.tabs.selected, "A")
        self.assertEqual(self.editor.text, "first")
        self.assertEqual(self.window.title, "A")

    def test_typing_marks_the_tab(self):
        self.presenter.text_changed("first!")
        self.assertEqual(self.tabs.dirty, {"A"})
        self.assertEqual(self.window.title, "● A")

    def test_save_writes_the_file(self):
        self.presenter.text_changed("changed")
        self.presenter.save()
        self.assertEqual(self.store.read("A"), "changed")
        self.assertEqual(self.tabs.dirty, set())

    def test_switching_tabs(self):
        self.workspace.open("B", "second")
        self.presenter.tab_clicked("A")
        self.assertEqual(self.editor.text, "first")

    def test_closing_last_tab_clears_editor(self):
        self.presenter.tab_close_clicked("A")
        self.assertEqual(self.tabs.names, [])
        self.assertIsNone(self.editor.text)
        self.assertEqual(self.window.title, "")


    def test_what_is_near_the_note(self):
        self.store.write("B", "about #exam")
        images = self.store.folder / "images"
        images.mkdir()
        (images / "cat.png").write_bytes(b"")
        (self.store.folder / "refs.bib").write_text("@book{a, title = {T}}")
        near = self.presenter.nearby()
        self.assertEqual((near.notes, near.pictures, near.sources, near.tags),
                         (("B",), ("images/cat.png",), ("refs.bib",), ("exam",)))
        self.assertIn("@book", near.read("refs.bib"))
        self.presenter.close_active()
        self.assertEqual(self.presenter.nearby().notes, ())

    # ---------- Day 53 ----------
    def test_autosave_waits_until_typing_stops(self):
        self.settings.autosave = True
        for text in ("f", "fi", "fin"):                  # three quick key presses
            self.presenter.text_changed(text)
        self.assertTrue(self.presenter.autosaving.waiting)
        self.assertEqual(len(self.window.jobs), 2)       # one save (and one colouring) waiting
        self.assertEqual(self.store.read("A"), "first")  # nothing written yet
        self.window.run_jobs()                           # ... 2 seconds later
        self.assertEqual(self.store.read("A"), "fin")
        self.assertIn("Saved A", self.window.status)

    def test_no_autosave_when_switched_off(self):
        self.presenter.text_changed("changed")
        self.assertFalse(self.presenter.autosaving.waiting)
        self.window.run_jobs()
        self.assertEqual(self.store.read("A"), "first")

    def test_close_dirty_tab_asks(self):
        self.presenter.text_changed("changed")
        self.window.save_answers = ["cancel"]
        self.presenter.tab_close_clicked("A")
        self.assertEqual(self.tabs.names, ["A"])         # still open
        self.window.save_answers = ["discard"]
        self.presenter.tab_close_clicked("A")
        self.assertEqual(self.tabs.names, [])
        self.assertEqual(self.store.read("A"), "first")  # changes thrown away

    def test_quit_saves_when_asked(self):
        self.presenter.text_changed("changed")
        self.window.save_answers = ["save"]
        self.presenter.quit()
        self.assertEqual(self.store.read("A"), "changed")
        self.assertTrue(self.window.closed)

    def test_quit_with_autosave_does_not_ask(self):
        self.settings.autosave = True
        self.presenter.text_changed("changed")
        self.presenter.quit()
        self.assertEqual(self.window.asked_about, [])
        self.assertEqual(self.store.read("A"), "changed")


    # ---------- Day 54 ----------
    def test_format_bold(self):
        self.editor.selection = (0, 5)                   # "first" is selected
        self.presenter.format("bold")
        self.assertEqual(self.workspace.active.text, "**first**")
        self.assertEqual(self.tabs.dirty, {"A"})

    def test_format_with_no_note_open(self):
        self.presenter.close_active()
        self.presenter.format("bold")                    # nothing happens, no crash
        self.assertIsNone(self.editor.text)


    # ---------- Day 55 ----------
    def test_typing_updates_the_colours(self):
        self.presenter.text_changed("# Title")
        self.window.run_jobs()                           # (after a short pause in typing)
        self.assertEqual(self.editor.highlights, [("heading", 0, 7)])

    def test_colours_wait_for_a_pause(self):
        for text in ("#", "# T", "# Ti"):
            self.presenter.text_changed(text)
        self.assertTrue(self.presenter.colouring.waiting)
        self.window.run_jobs()
        self.assertEqual(self.editor.highlights, [("heading", 0, 4)])     # once, for the last


    # ---------- Day 58 ----------
    def test_word_count(self):
        self.presenter.text_changed("# My trip\n\n- went **to** the sea")
        self.window.run_jobs()
        self.assertEqual(self.window.counts, "6 words  ·  1 min read")

    def test_add_image_copies_and_links(self):
        picture = self.store.folder / "outside.png"
        picture.write_bytes(b"pretend picture")
        self.window.image_to_pick = str(picture)
        self.editor.selection = (5, 5)                          # cursor after "first"
        self.presenter.add_image()
        self.assertTrue((self.store.folder / "images" / "outside.png").exists())
        self.assertEqual(self.workspace.active.text, "first\n![outside](images/outside.png)\n")


    def test_add_logo_copies_and_sets_it(self):
        picture = self.store.folder / "school logo.png"
        picture.write_bytes(b"pretend picture")
        self.window.image_to_pick = str(picture)
        self.presenter.add_logo()
        self.assertTrue((self.store.folder / "images" / "school-logo.png").exists())
        self.assertEqual(self.workspace.active.text, "---\nlogo: images/school-logo.png\n---\n\nfirst")


    # ---------- Day 62 ----------
    def test_saving_keeps_the_old_version(self):
        self.presenter.text_changed("second")
        self.presenter.save()
        versions = self.history.versions("A")
        self.assertEqual([self.history.read(v) for v in versions], ["first"])

    def test_replace_text_updates_editor_and_tab(self):
        self.presenter.replace_text("from the past")
        self.assertEqual(self.editor.text, "from the past")
        self.assertEqual(self.tabs.dirty, {"A"})


if __name__ == "__main__":
    unittest.main()
