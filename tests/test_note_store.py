"""Run from the project folder:  python -m unittest"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from marklatex.models.note_store import NoteError, NoteStore, check_name


class NoteStoreTest(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()          # a fresh, empty folder for each test
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.store = NoteStore(self.folder)

    def test_write_then_read(self):
        self.store.write("Shopping", "- eggs\n- rice\n")
        self.assertEqual(self.store.read("Shopping"), "- eggs\n- rice\n")
        self.assertTrue((self.folder / "Shopping.md").exists())

    def test_list_is_sorted_and_ignores_other_files(self):
        for name in ("banana", "Apple", "cherry"):
            self.store.write(name, "")
        (self.folder / "picture.png").write_bytes(b"not a note")
        self.assertEqual([n.name for n in self.store.list_notes()], ["Apple", "banana", "cherry"])

    def test_missing_note(self):
        with self.assertRaises(NoteError):
            self.store.read("Nope")

    def test_check_name(self):
        self.assertEqual(check_name("  My   notes "), "My notes")
        for bad in ("", "   ", "a/b", "what?", ".hidden", "x" * 61):
            with self.assertRaises(NoteError):
                check_name(bad)

    def test_a_store_with_no_project_open(self):
        closed = NoteStore.closed()
        self.assertFalse(closed.is_open)
        self.assertEqual(closed.list_notes(), [])
        for does in (lambda: closed.write("Plan", "x"), lambda: closed.read("Plan"),
                     lambda: closed.create("Plan")):
            with self.assertRaises(NoteError):
                does()
        self.assertFalse(closed.contains(Path.home() / "Plan.md"))
        self.store.close()                                        # closing an open one
        self.assertEqual(self.store.list_notes(), [])

    def test_create_rename_delete(self):
        self.store.create("Plan")
        with self.assertRaises(NoteError):
            self.store.create("Plan")                           # taken
        self.assertEqual(self.store.rename("Plan", "  Big   plan "), "Big plan")
        self.assertTrue(self.store.exists("Big plan"))
        self.assertFalse(self.store.exists("Plan"))
        self.store.delete("Big plan")
        self.assertEqual(self.store.list_notes(), [])

    def test_unique_name(self):
        self.assertEqual(self.store.unique_name(), "Untitled")
        self.store.write("Untitled", "")
        self.store.write("Untitled 2", "")
        self.assertEqual(self.store.unique_name(), "Untitled 3")

    def test_add_image_never_overwrites(self):
        picture = self.folder / "cat.png"
        picture.write_bytes(b"meow")
        self.assertEqual(self.store.add_image(picture), "images/cat.png")
        self.assertEqual(self.store.add_image(picture), "images/cat-2.png")
        self.assertEqual([n.name for n in self.store.list_notes()], [])   # not notes

    def test_picture_names_are_safe_in_a_note(self):
        picture = self.folder / "my cat (1).png"
        picture.write_bytes(b"meow")
        self.assertEqual(self.store.add_image(picture), "images/my-cat-1.png")

    def test_rename_a_note_deleted_outside_the_app(self):
        with self.assertRaises(NoteError):
            self.store.rename("Ghost", "Spirit")

    def test_use_folder_that_cant_be_made_keeps_the_old_one(self):
        blocker = self.folder / "file.txt"
        blocker.write_text("a file, not a folder", encoding="utf-8")
        with self.assertRaises(OSError):
            self.store.use_folder(blocker / "notes")
        self.assertEqual(self.store.folder, self.folder)

    def test_a_note_changed_by_another_program_is_read_again(self):
        self.store.write("Plan", "first")
        self.assertEqual(self.store.read("Plan"), "first")
        (self.folder / "Plan.md").write_text("changed outside the app", encoding="utf-8")
        self.assertEqual(self.store.read("Plan"), "changed outside the app")

    def test_an_unchanged_note_is_not_read_again(self):
        self.store.write("Plan", "first")
        with mock.patch.object(Path, "read_text", side_effect=AssertionError("read again")):
            self.assertEqual(self.store.read("Plan"), "first")       # from the cache


if __name__ == "__main__":
    unittest.main()
