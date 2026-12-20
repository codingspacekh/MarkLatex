import tkinter
import unittest

from markdown_notes.views.repaint import one_repaint, quiet_scrollbar
from markdown_notes.views.text_places import Places


class FakeWindow:
    def __init__(self):
        self.repaints = 0

    def update_idletasks(self):
        self.repaints += 1


class OneRepaintTest(unittest.TestCase):

    def test_repaints_wait_until_the_end(self):
        window = FakeWindow()
        original = tkinter.Misc.update_idletasks
        with one_repaint(window):
            self.assertIsNot(tkinter.Misc.update_idletasks, original)   # paused inside
            self.assertEqual(window.repaints, 0)
        self.assertIs(tkinter.Misc.update_idletasks, original)          # put back
        self.assertEqual(window.repaints, 1)                             # once, at the end

    def test_put_back_even_after_an_error(self):
        original = tkinter.Misc.update_idletasks
        with self.assertRaises(ValueError), one_repaint(FakeWindow()):
            raise ValueError("something went wrong while changing mode")
        self.assertIs(tkinter.Misc.update_idletasks, original)


class QuietScrollbarTest(unittest.TestCase):

    def test_moving_it_no_longer_repaints_the_window(self):
        canvas = FakeWindow()                           # (anything with update_idletasks)
        scrollbar = type("Scrollbar", (), {})()
        scrollbar._canvas = canvas
        quiet_scrollbar(scrollbar)
        scrollbar._canvas.update_idletasks()            # what CTkScrollbar._draw does
        self.assertEqual(canvas.repaints, 0)


class PlacesTest(unittest.TestCase):

    def test_character_counts_become_line_and_column(self):
        places = Places("ab\ncd\n\nef")
        self.assertEqual([places.index(n) for n in (0, 2, 3, 4, 6, 7, 9)],
                         ["1.0", "1.2", "2.0", "2.1", "3.0", "4.0", "4.2"])


if __name__ == "__main__":
    unittest.main()
