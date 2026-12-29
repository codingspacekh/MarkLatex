---
title: Drawings cheat sheet
header: MarkLatex | Drawings cheat sheet | {date}
footer: Graphs, figures and diagrams | | Page {page} of {pages}
columns: 2
font-size: 9.5
---

# Drawings cheat sheet

A code block whose language is **plot** is drawn as a picture: in the preview, the web page and the PDF. Start it with a line ```plot and end it with a line of three back-ticks. Each line inside draws one thing: what it is, its points in brackets, then words that say how it looks.

```text
curve: y = x^2 - 2 for x from -2 to 2, blue, label "y = x² − 2"
```

Here, each example shows its lines first, then the drawing they make. In the editor, type `cur` or `poi` at the start of a line inside the block: the suggestions show every kind of line.

More: [[Cheat sheet - Geometry]] for figures with named points, [[Cheat sheet - Physics diagrams]] for forces, waves, light and circuits, [[Cheat sheet - Graphs of functions]] for graphs, [[Cheat sheet - Diagrams]] for flowcharts, trees and charts, [[Cheat sheet - Math]], [[Cheat sheet - Worksheets and books]].

## A graph

```text
axes: x "x", y "y", numbers, x from -3 to 3, y from -3 to 5
curve: y = (x - 1)^2 - 2 for x from -1.2 to 3, blue, label "y = (x − 1)² − 2"
curve: y = 2 sin(x) for x from -3 to 3, orange, dashed
point: (1, -2), label "minimum" below
width: 7
```

```plot
axes: x "x", y "y", numbers, x from -3 to 3, y from -3 to 5
curve: y = (x - 1)^2 - 2 for x from -1.2 to 3, blue, label "y = (x − 1)² − 2"
curve: y = 2 sin(x) for x from -3 to 3, orange, dashed
point: (1, -2), label "minimum" below
width: 7
```

A formula after `y =` can use `x^2`, `3 sin(2x)`, `e^(-x)`, `sqrt(x)`, `ln(x)`, `abs(x)`, `pi`, and degrees: `cos(60°)`.

## An area under a curve

```text
axes: x "t / s", y "v / m s⁻¹", y from 0 to 26
fill: under y = 20 (1 - e^(-x/3)) for x from 0 to 4, pale orange
curve: y = 20 (1 - e^(-x/3)) for x from 0 to 12, orange
line: (0, 20) (12, 20), dashed, grey, label "terminal velocity" above
text: (6, 8) "area = distance", italic
width: 7
```

```plot
axes: x "t / s", y "v / m s⁻¹", y from 0 to 26
fill: under y = 20 (1 - e^(-x/3)) for x from 0 to 4, pale orange
curve: y = 20 (1 - e^(-x/3)) for x from 0 to 12, orange
line: (0, 20) (12, 20), dashed, grey, label "terminal velocity" above
text: (6, 8) "area = distance", italic
width: 7
```

## A triangle, with named points

Name the points first (a capital letter: `A`, `T₁`, `A'`), then draw with the names.

```text
A = (0, 0)
B = (6, 0)
C = (2, 4)
H = foot of C on A B
M = midpoint B C
polygon: A B C
line: C H, dashed
right angle: H from B to C
ticks: B M, M C
angle: A from B to C
label: A, B, C, H below, M
length: A B "6 cm"
width: 6
```

```plot
A = (0, 0)
B = (6, 0)
C = (2, 4)
H = foot of C on A B
M = midpoint B C
polygon: A B C
line: C H, dashed
right angle: H from B to C
ticks: B M, M C
angle: A from B to C
label: A, B, C, H below, M
length: A B "6 cm"
width: 6
```

| Write | For the point |
|:------|:--------------|
| `midpoint A B` | halfway between A and B |
| `on A B at 1/3` | a third of the way from A to B |
| `6 from A towards B` | 6 along the line A to B |
| `5 from O at 40°` | 5 from O, at 40° |
| `foot of C on A B` | the foot of the perpendicular from C |
| `meet A B, C D` | where lines AB and CD cross |
| `centre of A B C` | the centre of the circle through them |
| `incentre of A B C` | the centre of the circle inside |
| `centroid of A B C` | where the medians meet |
| `A + (2, 3)` | A moved 2 right and 3 up |

## A circle and a tangent

```text
O = (0, 0)
P = (6, 0)
T = tangent from P to circle O radius 3
circle: O radius 3
line: P T
line: O T
line: O P, dashed
right angle: T from O to P
label: O left, P, T above
width: 6
```

```plot
O = (0, 0)
P = (6, 0)
T = tangent from P to circle O radius 3
circle: O radius 3
line: P T
line: O T
line: O P, dashed
right angle: T from O to P
label: O left, P, T above
width: 6
```

## Forces and circuits

```text
rect: (-1, -0.6) (1, 0.6), pale blue
arrow: (1, 0) (3.5, 0), red, thick, label "F = 20 N" above
arrow: (-1, 0) (-3, 0), label "friction" above
arrow: (0, -0.6) (0, -2.5), label "W" right
arrow: (0, 0.6) (0, 2.5), label "R" right
width: 6
```

```plot
rect: (-1, -0.6) (1, 0.6), pale blue
arrow: (1, 0) (3.5, 0), red, thick, label "F = 20 N" above
arrow: (-1, 0) (-3, 0), label "friction" above
arrow: (0, -0.6) (0, -2.5), label "W" right
arrow: (0, 0.6) (0, 2.5), label "R" right
width: 6
```

A circuit: draw the whole loop of wire first, then put each part on a piece of it.

```text
wire: (0, 0) (0, 3) (6, 3) (6, 0) (0, 0)
cell: (0, 1) (0, 2), label "12 V" left
resistor: (2, 3) (4, 3), label "R₁ = 4 Ω" above
resistor: (6, 1) (6, 2), label "R₂ = 2 Ω" right
width: 6
```

```plot
wire: (0, 0) (0, 3) (6, 3) (6, 0) (0, 0)
cell: (0, 1) (0, 2), label "12 V" left
resistor: (2, 3) (4, 3), label "R₁ = 4 Ω" above
resistor: (6, 1) (6, 2), label "R₂ = 2 Ω" right
width: 6
```

## Results with error bars

```text
axes: x "V / V", y "I / mA", numbers
points: (1, 2.1 ± 0.3) (2, 3.9 ± 0.3) (3, 6.2 ± 0.4) (4, 7.8 ± 0.4), error bars
line: (0, 0) (4.5, 9), dashed, label "best fit" right
width: 7
```

```plot
axes: x "V / V", y "I / mA", numbers
points: (1, 2.1 ± 0.3) (2, 3.9 ± 0.3) (3, 6.2 ± 0.4) (4, 7.8 ± 0.4), error bars
line: (0, 0) (4.5, 9), dashed, label "best fit" right
width: 7
```

## In space

```text
axes 3d: x, y, z
A = (2, 0, 0)
B = (0, 3, 0)
C = (0, 0, 2)
polygon: A B C, blue, hatched
label: A, B below, C
width: 6
```

```plot
axes 3d: x, y, z
A = (2, 0, 0)
B = (0, 3, 0)
C = (0, 0, 2)
polygon: A B C, blue, hatched
label: A, B below, C
width: 6
```

`numbers` puts a number at each step along the axes, and `projections: P` draws the dashed lines that show where a point is: down to the floor, then to the axes. On a flat graph it goes down to x and across to y.

```text
axes 3d: x, y, z, 6, numbers
P = (3, 1, 5)
projections: P
point: P, label "P(3, 1, 5)" right
width: 6
```

```plot
axes 3d: x, y, z, 6, numbers
P = (3, 1, 5)
projections: P
point: P, label "P(3, 1, 5)" right
width: 6
```

A surface is `z = ... for x from a to b, y from c to d`: the faces in front hide the ones behind. `mesh` draws it white, like a net.

```text
axes 3d: x, y, z, 3
surface: z = 2 - (x^2 + y^2)/2 for x from -2 to 2, y from -2 to 2
width: 6
```

```plot
axes 3d: x, y, z, 3
surface: z = 2 - (x^2 + y^2)/2 for x from -2 to 2, y from -2 to 2
width: 6
```

## Every kind of line

| Line | Draws |
|:-----|:------|
| `axes: x "name", y "name"` | the axes; add `numbers`, `equal`, `x from a to b` |
| `squares: (corner) (corner)` | squared paper (write it first) |
| `curve: y = ... for x from a to b` | the graph of a formula; also `(cos t, sin t) for t from a to b`, `r = 1 + cos θ for θ from a to b`, `x^2 + y^2 = 4` |
| `line:` `arrow:` | a line; an arrow (`both ends` for ↔) |
| `path:` `wire:` `polygon:` | joined lines (`smooth`); a closed shape |
| `fill:` | a filled shape, `under y = ...`, `between y = ... and y = ...`, inside a curve of t, or a region: `y >= x^2, x + y <= 4` |
| `bars: Mon 3, Tue 5` `histogram: 0 to 10: 4` | a bar chart (`values` on top); a histogram (`density`) |
| `tree: A 0.3 (B 0.6, B' 0.4), A' 0.7` | a probability tree (`products` for each outcome's chance) |
| `rect:` `circle:` `ellipse:` | a box; `circle: O radius 3`; `ellipse: O radius 2 by 3` |
| `arc:` `sector:` | `O radius 5, from 0° to 60°` |
| `point:` `points:` | dots; `(x, y ± e)` with `error bars` |
| `text: (point) "words"` | words anywhere (`\\` for a new line) |
| `caption: "words"` | words under the drawing |
| `angle:` `right angle:` | the marks of an angle |
| `ticks: A B, C D` | marks on sides of equal length |
| `projections: A B` | dashed lines from points to the axes (in space too) |
| `label: A, B below` | the names of points |
| `length: A B "6"` | words beside a side |
| `resistor:` `cell:` `lamp:` `switch:` ... | circuit symbols on a wire: also `battery`, `ammeter`, `voltmeter`, `meter "G"`, `diode`, `led`, `capacitor`, `inductor`, `variable resistor`, `fuse`, `motor`, `ground` |
| `box:` `cube:` `prism:` `pyramid:` | solids in space, the hidden edges dashed |
| `cone:` `cylinder:` `sphere:` | round solids, upright: `(centre) radius 1, height 2` |
| `surface: z = ... for x from a to b, y from c to d` | a surface in space |
| `legend: right` | the names of the curves |
| `width: 8` `height: 5` | its size in cm |
| `font: 11` | the size of its words |
| `place: right` | beside the words after it (in the PDF) |
| `align: left` | on its own line, at the left |
| `# a comment` | nothing: a note to yourself |

**How it looks**, after the points: a colour (`blue`, `red`, `green`, `orange`, `purple`, `grey`, `pale blue` ...), `dashed`, `dotted`, `thick`, `bold`, `italic`, `hatched`, and `label "..."` with `left`, `right`, `above`, `below` (or two: `above left`).

> [!TIP] When a line can't be drawn
> The rest is still drawn, and the line is named under the drawing, like *plot: line 3: ...*. Things are drawn in the order they are written: write squares and fills first. [[Cheat sheet - Fixing problems]] explains the messages.

#help #drawings
