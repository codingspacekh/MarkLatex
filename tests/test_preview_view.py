"""The preview puts in again only the runs that changed. Here, after each edit, it must
look exactly like a preview that showed the new text from the start."""
import re
import tkinter as tk
import unittest

from marklatex.markup.note import read_note
from marklatex.markup.rich_text import block_runs

try:
    ROOT = tk.Tk()
    ROOT.withdraw()
except tk.TclError:                                   # no screen (a server)
    ROOT = None

if ROOT is not None:
    from marklatex.views import preview as preview_module
    from marklatex.views.preview import Preview, unchanged_ends

NOTE = """# Waves

Light is a wave. See [the notes](https://example.com) and [[Welcome]].

| Name | Speed |
|------|-------|
| light | $c$ |
| sound | 340 m/s |

$$E = mc^2 \\tag{1}$$

- one
- two **bold**

> [!TIP]
> Remember $f = 1/T$.

The end.
"""

EDITS = [
    ("Light is a wave.", "Light is a wave, and a particle."),     # in the middle
    ("# Waves", "# Waves and light"),                             # the first line
    ("The end.", "The end, really."),                             # the last line
    ("| sound | 340 m/s |\n", ""),                                # a table row
    ("$$E = mc^2 \\tag{1}$$\n", ""),                              # a numbered equation
    ("- two **bold**", "- two **bold**\n- three [link](https://a.b)"),
    ("Light", "ពន្លឺ Light"),                                      # now in Khmer: all again
]


def runs_of(text):
    return block_runs(read_note(text, "Waves").blocks)


def look(preview):
    """What is shown: the text (a picture as one mark), and where each tag is. The
    numbers in made names (target-12, table-3 ...) are left out."""
    text = preview.text
    shown = "".join(value if kind == "text" else "\x00"
                    for kind, value, _ in text.dump("1.0", "end", text=True, image=True))
    tags = {}
    for name in text.tag_names():
        ranges = [str(index) for index in text.tag_ranges(name)]
        if ranges:
            name = re.sub(r"-\d+(-\d+)?$", "", name)
            tags.setdefault(name, []).extend(zip(ranges[::2], ranges[1::2], strict=True))
    return shown, {name: sorted(places) for name, places in tags.items()}


@unittest.skipIf(ROOT is None, "needs a screen")
class PreviewUpdateTest(unittest.TestCase):

    def fresh(self, text):
        preview = Preview(ROOT)
        self.addCleanup(preview.destroy)
        preview.show_runs(runs_of(text))
        preview.finish()
        return preview

    def test_each_edit_looks_like_a_fresh_preview(self):
        preview = self.fresh(NOTE)
        text = NOTE
        for old, new in EDITS:
            with self.subTest(edit=new):
                text = text.replace(old, new, 1)
                preview.show_runs(runs_of(text))
                preview.finish()
                self.assertEqual(look(preview), look(self.fresh(text)))

    # ---------- a long note goes in a piece at a time ----------
    def one_run_at_a_time(self):
        """Each piece is one run: the time for the first piece and the others is 0."""
        for name, value in (("FIRST_PIECE", 0), ("PIECE", 0)):
            self.addCleanup(setattr, preview_module, name, getattr(preview_module, name))
            setattr(preview_module, name, value)

    def test_the_top_comes_first_then_the_rest(self):
        self.one_run_at_a_time()
        preview = Preview(ROOT)
        self.addCleanup(preview.destroy)
        runs = runs_of(NOTE)
        preview.show_runs(runs)
        self.assertEqual(preview.runs, runs[:1])                 # only the top, at first
        self.assertIsNotNone(preview.filling)                    # the rest is on its way
        for _ in range(200):
            if preview.filling is None:
                break
            ROOT.update()                                         # the window gets its turns
        self.assertIsNone(preview.filling)
        self.assertEqual(look(preview), look(self.fresh(NOTE)))

    def test_typing_while_it_fills_carries_on_from_there(self):
        self.one_run_at_a_time()
        for pieces in (1, 4, 9):
            text = NOTE
            for old, new in EDITS:
                with self.subTest(edit=new, pieces=pieces):
                    preview = Preview(ROOT)
                    self.addCleanup(preview.destroy)
                    preview.show_runs(runs_of(text))
                    for _ in range(pieces - 1):
                        preview.fill()                            # part of it is in ...
                    text = text.replace(old, new, 1)
                    preview.show_runs(runs_of(text))              # ... when the note changes
                    preview.finish()
                    self.assertEqual(look(preview), look(self.fresh(text)))

    def test_clearing_stops_the_filling(self):
        self.one_run_at_a_time()
        preview = Preview(ROOT)
        self.addCleanup(preview.destroy)
        preview.show_runs(runs_of(NOTE))
        preview.clear()
        self.assertIsNone(preview.filling)
        self.assertEqual(preview.text.get("1.0", "end-1c"), preview_module.EMPTY_MESSAGE)

    def test_gone_runs_take_their_tags_and_links_with_them(self):
        preview = self.fresh(NOTE)
        made = len(preview.text.tag_names())
        for _ in range(5):                            # typing in a link's paragraph again and again
            preview.show_runs(runs_of(NOTE.replace("Light is", "Light was")))
            preview.finish()
            preview.show_runs(runs_of(NOTE))
            preview.finish()
        self.assertEqual(len(preview.text.tag_names()), made)
        self.assertEqual(sorted(preview.targets.values()), ["https://example.com", "note:Welcome"])

    def test_unchanged_ends(self):
        self.assertEqual(unchanged_ends([1, 2, 3, 4], [1, 9, 4]), (1, 1))
        self.assertEqual(unchanged_ends([1, 2], [1, 2, 2]), (2, 0))     # never one run twice
        self.assertEqual(unchanged_ends([], [1]), (0, 0))


if __name__ == "__main__":
    unittest.main()
