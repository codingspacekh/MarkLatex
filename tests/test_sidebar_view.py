"""The real sidebar, as a project closes and opens: its parts must stay in their places
(the tags menu, then the list, then the note's buttons at the foot)."""
import unittest
from datetime import datetime

from marklatex.models.note_store import NoteInfo
from tests.screen import ROOT

if ROOT is not None:
    from marklatex.views.sidebar import Sidebar


CHAPTER = NoteInfo("Chapter 1", datetime(2026, 1, 1))


@unittest.skipIf(ROOT is None, "needs a screen")
class ProjectClosesAndOpensTest(unittest.TestCase):

    def test_the_parts_stay_in_order(self):
        sidebar = Sidebar(ROOT)
        self.addCleanup(sidebar.destroy)
        for name, notes in ((None, []), ("Book", [CHAPTER]), (None, []), ("Book", [CHAPTER])):
            sidebar.show_folder(name)
            sidebar.show_notes(notes, [])
            packed = sidebar.notes_page.pack_slaves()
            with self.subTest(project=name):
                self.assertIs(packed[-1], sidebar.actions)                  # the buttons: last
                self.assertEqual(sidebar.tag_menu in packed, name is not None)
                if name is not None:
                    self.assertLess(packed.index(sidebar.tag_menu), len(packed) - 2)   # menu, list, buttons


if __name__ == "__main__":
    unittest.main()
