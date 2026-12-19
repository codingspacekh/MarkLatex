"""The preview puts in again only the runs that changed. Here, after each edit, it must
look exactly like a preview that showed the new text from the start."""
import re
import tkinter as tk
import unittest

from markdown_notes.markup.note import read_note
from markdown_notes.markup.rich_text import block_runs

try:
    ROOT = tk.Tk()
    ROOT.withdraw()
except tk.TclError:                                   # no screen (a server)
    ROOT = None

if ROOT is not None:
    from markdown_notes.views.preview import Preview, unchanged_ends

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
        preview.show_runs(runs_of(text))
        return preview

    def test_each_edit_looks_like_a_fresh_preview(self):
        preview = self.fresh(NOTE)
        text = NOTE
        for old, new in EDITS:
            with self.subTest(edit=new):
                text = text.replace(old, new, 1)
                preview.show_runs(runs_of(text))
                self.assertEqual(look(preview), look(self.fresh(text)))

    def test_gone_runs_take_their_tags_and_links_with_them(self):
        preview = self.fresh(NOTE)
        made = len(preview.text.tag_names())
        for _ in range(5):                            # typing in a link's paragraph again and again
            preview.show_runs(runs_of(NOTE.replace("Light is", "Light was")))
            preview.show_runs(runs_of(NOTE))
        self.assertEqual(len(preview.text.tag_names()), made)
        self.assertEqual(sorted(preview.targets.values()), ["https://example.com", "note:Welcome"])

    def test_unchanged_ends(self):
        self.assertEqual(unchanged_ends([1, 2, 3, 4], [1, 9, 4]), (1, 1))
        self.assertEqual(unchanged_ends([1, 2], [1, 2, 2]), (2, 0))     # never one run twice
        self.assertEqual(unchanged_ends([], [1]), (0, 0))


if __name__ == "__main__":
    unittest.main()
