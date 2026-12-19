import tkinter
import unittest

from markdown_notes.views.repaint import one_repaint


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


if __name__ == "__main__":
    unittest.main()
