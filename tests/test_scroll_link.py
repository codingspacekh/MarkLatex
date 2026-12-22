"""The editor and the preview scroll together (views/scroll_link.py): the headings
they share line them up, and between two the place is spread evenly."""
import tkinter as tk
import unittest

from marklatex.markup.note import read_note
from marklatex.markup.rich_text import block_runs
from marklatex.views.scroll_link import (
    ScrollLink,
    in_order,
    line_starts,
    line_to_y,
    line_up,
    pair,
    same_lines,
    source_headings,
    words,
    y_to_line,
)
from tests.screen import ROOT

if ROOT is not None:
    from marklatex.views.editor import Editor
    from marklatex.views.preview import Preview

NOTE = """---
title: Waves
---

# Waves {.band .blue}

Light is a wave.

```python
# not a heading
```

## **Sound** and `light`

\\section{Speed}

Text.
"""


class HeadingsTest(unittest.TestCase):

    def test_the_notes_headings_with_their_lines(self):
        self.assertEqual(source_headings(NOTE), [(5, "waves"), (13, "soundandlight"), (15, "speed")])

    def test_words_drop_the_marks(self):
        self.assertEqual(words("**Bold** `x` — 1.2"), "boldx12")

    def test_pairs_follow_the_preview_skipping_what_it_has_more_of(self):
        source = [(5, "waves"), (13, "soundandlight"), (15, "speed")]
        preview = [(0, "waves"), (40, "contents"), (100, "soundandlight"), (180, "2speed")]
        self.assertEqual(pair(source, preview), [(5, 0), (13, 100), (15, 180)])

    def test_a_heading_the_preview_hasnt_is_left_out(self):
        self.assertEqual(pair([(3, "gone"), (9, "here")], [(50, "here")]), [(9, 50)])


class LinesTest(unittest.TestCase):
    """Between the headings: the lines that start with the same words."""

    def test_a_lines_first_words(self):
        note = ("---\ntitle: Waves of light\n---\nII. Find the $x$ and\n\n- $y$ is it\n"
                "   1. Another **one** here")
        self.assertEqual(line_starts(note), [(4, "iifindthe"), (7, "1anotheronehere")])

    def test_only_words_found_once_on_each_side(self):
        source = [(1, "first"), (3, "again"), (5, "again"), (7, "third"), (9, "gone1")]
        preview = [(1, "firstline"), (2, ""), (3, "again"), (4, "third"), (5, "x")]
        self.assertEqual(same_lines(source, preview), [(1, 1), (7, 4)])
        self.assertEqual(same_lines([(1, "first")], [(1, "firstone"), (2, "firsttwo")]), [])

    def test_a_question_written_again_in_the_answers(self):
        source = [(1, "question"), (5, "answers"), (6, "question"), (9, "thesame"), (12, "thesame")]
        preview = [(1, "question"), (2, "answers"), (3, "question"), (4, "thesame"), (5, "thesame")]
        self.assertEqual(line_up(source, preview, []), [(1, 1), (5, 2), (6, 3)])

    def test_one_that_goes_back_up_is_left_out(self):
        self.assertEqual(in_order([(1, 0), (5, 90), (9, 20), (12, 40), (20, 60)]),
                         [(1, 0), (9, 20), (12, 40), (20, 60)])
        self.assertEqual(in_order([]), [])


class StretchTest(unittest.TestCase):
    anchors = [(11, 100), (21, 300)]                  # line 11 at y 100, line 21 at y 300

    def test_between_two_headings_evenly(self):
        self.assertEqual(line_to_y(self.anchors, 16, 40, 1000), 200)
        self.assertEqual(y_to_line(self.anchors, 200, 40, 1000), 16)

    def test_the_top_and_the_end(self):
        self.assertEqual(line_to_y(self.anchors, 1, 40, 1000), 0)
        self.assertEqual(line_to_y(self.anchors, 41, 40, 1000), 1000)
        self.assertEqual(line_to_y([], 21, 40, 1000), 500)    # no headings: by how far down


@unittest.skipIf(ROOT is None, "needs a screen")
class StepTest(unittest.TestCase):
    """A wheel or a scrollbar moves both sides in one step, before anything is drawn."""

    def setUp(self):
        self.window = tk.Toplevel(ROOT)
        self.addCleanup(self.window.destroy)
        self.window.attributes("-alpha", 0)                # (there, but not seen)
        self.window.geometry("900x400")
        self.editor, self.preview = Editor(self.window), Preview(self.window)
        for pane in (self.editor, self.preview):
            pane.pack(side="left", fill="both", expand=True)
        note = "\n\n".join(f"# Part {n}\n\n" + "Some words. " * 30 + "$x^2$" for n in range(20))
        self.editor.textbox.configure(state="normal")
        self.editor.inner.insert("1.0", note)
        self.preview.show_runs(block_runs(read_note(note, "Parts").blocks))
        self.preview.finish()
        self.link = ScrollLink(self.editor, self.preview)
        self.syncs = 0
        real = self.link.sync

        def counted():
            self.syncs += 1
            real()
        self.link.sync = counted
        self.settle()
        self.editor.inner.mark_set("insert", "1.0")        # start at the top, both of them
        for text in (self.editor.inner, self.preview.text):
            text.yview_moveto(0)
        self.settle()
        if not self.preview.winfo_ismapped():
            self.skipTest("the window isn't shown")

    def settle(self):
        for text in (self.editor.inner, self.preview.text):
            text.tk.call(text, "sync")                     # Tk has measured every line
        for _ in range(5):
            self.window.update()
        self.window.after(40)
        self.window.update()
        self.syncs = 0

    def places(self):
        return self.editor.inner.yview()[0], self.preview.text.yview()[0]

    def wheel(self, text, delta=None):                     # about 100 pixels down
        if delta is None:                                  # (Tk 8 on a Mac: 15 pixels for each 1)
            old_mac = tk.TkVersion < 8.7 and text.tk.call("tk", "windowingsystem") == "aqua"
            delta = -7 if old_mac else -400
        pane = self.editor if text is self.editor.inner else self.preview
        self.link.lead = lambda: pane                      # (the mouse is over it)
        text.event_generate("<MouseWheel>", delta=delta, x=5, y=5)

    def test_a_wheel_moves_both_at_once(self):
        for text in (self.preview.text, self.editor.inner):
            before = self.places()
            self.wheel(text)
            after = self.places()                          # (nothing was drawn in between)
            self.assertGreater(after[0], before[0])
            self.assertGreater(after[1], before[1])
            self.assertEqual(self.syncs, 1)
            self.assertIsNone(self.link.waiting)
            self.window.update()                           # drawn: that isn't a scroll of its own
            self.assertIsNone(self.link.waiting)
            self.assertAlmostEqual(self.places()[0], after[0], delta=0.002)
            self.assertAlmostEqual(self.places()[1], after[1], delta=0.002)
            self.settle()

    def test_the_line_numbers_are_drawn_once(self):
        self.wheel(self.preview.text)
        self.assertIsNone(self.editor.drawing)
        self.window.update()
        self.assertIsNone(self.editor.drawing)
        self.assertEqual(self.editor.numbered_at, self.editor.inner.yview())

    def test_scrolling_on_at_the_end_does_nothing(self):
        self.wheel(self.preview.text, -100000)
        self.assertEqual(self.preview.text.yview()[1], 1)
        self.settle()
        self.wheel(self.preview.text)
        self.assertEqual(self.syncs, 0)

    def test_the_scrollbars_move_both(self):
        for bar in (self.preview.scrollbar, self.editor.textbox._y_scrollbar):
            before = self.places()
            bar._command("scroll", 20, "units")
            after = self.places()
            self.assertGreater(after[0], before[0])
            self.assertGreater(after[1], before[1])
            self.settle()

    def test_turned_off_each_scrolls_alone(self):
        self.link.on = False
        before = self.places()
        self.wheel(self.preview.text)
        self.assertGreater(self.places()[1], before[1])
        self.assertEqual(self.places()[0], before[0])


if __name__ == "__main__":
    unittest.main()
