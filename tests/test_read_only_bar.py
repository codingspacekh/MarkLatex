"""The bar over a cheat sheet: it shows for a few seconds, then goes out of the way, and
comes back when someone tries to type in the cheat sheet (but not for Cmd+C)."""
import unittest
from types import SimpleNamespace

import customtkinter as ctk

from tests.screen import ROOT

if ROOT is not None:
    from marklatex.views import main_window
    from marklatex.views.main_window import ReadOnlyBar


def key(char, keysym="", state=0):
    return SimpleNamespace(char=char, keysym=keysym or char, state=state)


@unittest.skipIf(ROOT is None, "needs a screen")
class ReadOnlyBarTest(unittest.TestCase):

    def setUp(self):
        self.old = main_window.BAR_SHOWN
        main_window.BAR_SHOWN = 50                  # quicker than 3 seconds, for the test
        self.addCleanup(setattr, main_window, "BAR_SHOWN", self.old)
        frame = ctk.CTkFrame(ROOT)
        self.addCleanup(frame.destroy)
        self.bar = ReadOnlyBar(frame)
        self.bar.grid(row=0, column=0)
        self.bar.grid_remove()

    def shown(self):
        return bool(self.bar.grid_info())

    def wait(self, ms):
        done = []
        ROOT.after(ms, lambda: done.append(True))
        while not done:
            ROOT.update()

    def test_it_shows_then_goes(self):
        self.bar.show(can_copy=True)
        self.assertTrue(self.shown())
        self.wait(120)
        self.assertFalse(self.shown())

    def test_typing_brings_it_back(self):
        self.bar.show(can_copy=True)
        self.wait(120)
        self.bar.typed(key("a"))
        self.assertTrue(self.shown())

    def test_a_shortcut_or_an_arrow_does_not(self):
        self.bar.show(can_copy=True)
        self.wait(120)
        for event in (key("c", state=0x8), key("c", state=0x4), key("", "Down")):
            self.bar.typed(event)
            self.assertFalse(self.shown(), event)

    def test_not_after_an_ordinary_note_opens(self):
        self.bar.show(can_copy=True)
        self.bar.hide()
        self.bar.typed(key("a"))
        self.assertFalse(self.shown())
        self.wait(120)                              # and no job left to run
        self.assertFalse(self.shown())


if __name__ == "__main__":
    unittest.main()
