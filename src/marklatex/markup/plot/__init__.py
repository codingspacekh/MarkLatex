"""Graphs and drawings from a ```plot block, drawn with matplotlib.

Each line of the block is one thing to draw: "what: where, how". For example:

    ```plot
    axes: x "t", y "v"
    curve: y = 3 (1 - exp(-x / 2)) for x from 0 to 10, orange, label "speed"
    line: (0, 3) (10, 3), grey, dashed
    text: (5, 1.5) "drag ↑ so a ↓ to 0"
    ```

Points are (x, y), and numbers can be little formulas: (pi/2, 1), (5 pi/2, 0), 40°.
A point can have a name, then be used by it: "A = (0, 0)", then "line: A B".
A name can also be worked out: "M = midpoint A B", "T = 5 from O at 40°" ...
After the points come options, split by commas: a colour (orange, pale blue ...),
dashed, dotted, thick, label "text" (and where: left, right, above, below) ...
The README lists every kind of line.

A line we can't understand is skipped, and said in problems, so the rest still
gets drawn. Like formulas, drawings are kept in the cache folder (formula.CACHE).

It is in parts, each using only the ones before it: expressions -> parts ->
geometry -> reader -> measure -> painter -> drawing. The names below are what
the rest of the app uses ("plot.draw(...)"); the parts have the rest.
"""
from marklatex.markup.plot.drawing import (
    SHARE,
    Drawing,
    alignment,
    beside_source,
    draw,
    placement,
    problems,
    render,
    share,
    svg_data,
)
from marklatex.markup.plot.expressions import PlotError, value
from marklatex.markup.plot.painter import Colours, Painter
from marklatex.markup.plot.parts import COLORS, FLAGS, SIDES, point
from marklatex.markup.plot.reader import define, read, read_line

__all__ = ["COLORS", "Colours", "Drawing", "FLAGS", "Painter", "PlotError", "SHARE", "SIDES",
           "alignment", "beside_source", "define", "draw", "placement", "point",
           "problems", "read", "read_line", "render", "share", "svg_data", "value"]
