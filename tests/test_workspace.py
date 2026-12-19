import unittest

from markdown_notes.models.workspace import Workspace


class WorkspaceTest(unittest.TestCase):

    def setUp(self):
        self.workspace = Workspace()
        self.events = []                                 # a listener that writes things down
        self.workspace.subscribe(lambda event, doc: self.events.append(
            (event, doc.name if doc else None)))

    def test_open_tells_listeners(self):
        self.workspace.open("A", "hello")
        self.assertEqual(self.events, [("opened", "A"), ("activated", "A")])

    def test_open_twice_only_switches(self):
        self.workspace.open("A", "")
        self.workspace.open("B", "")
        self.events.clear()
        self.workspace.open("A", "")
        self.assertEqual(self.events, [("activated", "A")])
        self.assertEqual(len(self.workspace.documents), 2)

    def test_edit_makes_dirty_and_save_cleans(self):
        self.workspace.open("A", "one")
        self.workspace.edit("one two")
        self.assertTrue(self.workspace.active.dirty)
        self.workspace.edit("one")                       # typed it back the way it was
        self.assertFalse(self.workspace.active.dirty)
        self.workspace.edit("one three")
        self.workspace.mark_saved("A")
        self.assertFalse(self.workspace.active.dirty)

    def test_close_shows_the_neighbour(self):
        for name in "ABC":
            self.workspace.open(name, "")
        self.workspace.activate("B")
        self.workspace.close("B")
        self.assertEqual(self.workspace.active.name, "C")
        self.workspace.close("C")
        self.assertEqual(self.workspace.active.name, "A")
        self.workspace.close("A")
        self.assertIsNone(self.workspace.active)

    def test_rename(self):
        self.workspace.open("A", "")
        self.workspace.rename("A", "Apple")
        self.assertEqual(self.workspace.active.name, "Apple")
        self.assertIn(("renamed", "Apple"), self.events)


if __name__ == "__main__":
    unittest.main()
