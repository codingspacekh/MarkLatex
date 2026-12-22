"""Where a list's markers and words go, the same in the preview and the PDF.

    |<- EDGE ->|<---- column ---->|
    |          |          9. |GAP |words, and their other lines
    |          |         10. |    |words
    |          |                  |<---- column ---->|
    |          |                  |           a.|GAP |words of a list in the list

As in LaTeX, all of a list's words start at one place, and its markers end at one place
before it. How far in that is comes from the list itself: its widest marker and a gap, but
never less than STEP. A list in a list starts where the words of the item it is in do. All
of it is in ems (the text's size), so bigger words get bigger margins. A note may set its
own STEP (list-indent: 2em): then a list has no EDGE, so its words are just that far in.
"""
from collections.abc import Iterable

EDGE = 0.75                     # from the side of the page to a list that is in no other list
STEP = 1.75                     # the least room for the markers: as much as "10." and its gap need
GAP = 0.5                       # between a marker and its words (LaTeX's \\labelsep)


def column(widths: Iterable[float], em: float, step: float | None = None) -> float:
    """How far a list's words are from its left side, if its markers are this wide. step: the
    note's own list-indent:, in the units em is in."""
    return max(STEP * em if step is None else step, max(widths, default=0) + GAP * em)
