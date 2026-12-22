"""The editor and the preview scroll together (views/scroll_link.py): the headings
they share line them up, and between two the place is spread evenly."""
import unittest

from marklatex.views.scroll_link import line_to_y, pair, source_headings, words, y_to_line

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


class StretchTest(unittest.TestCase):
    anchors = [(11, 100), (21, 300)]                  # line 11 at y 100, line 21 at y 300

    def test_between_two_headings_evenly(self):
        self.assertEqual(line_to_y(self.anchors, 16, 40, 1000), 200)
        self.assertEqual(y_to_line(self.anchors, 200, 40, 1000), 16)

    def test_the_top_and_the_end(self):
        self.assertEqual(line_to_y(self.anchors, 1, 40, 1000), 0)
        self.assertEqual(line_to_y(self.anchors, 41, 40, 1000), 1000)
        self.assertEqual(line_to_y([], 21, 40, 1000), 500)    # no headings: by how far down


if __name__ == "__main__":
    unittest.main()
