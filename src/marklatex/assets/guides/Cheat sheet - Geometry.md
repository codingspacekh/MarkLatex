---
title: Geometry cheat sheet
header: MarkLatex | Geometry cheat sheet | {date}
footer: Figures with named points | | Page {page} of {pages}
columns: 2
font-size: 9.5
---

# Geometry cheat sheet

A geometry figure is a **plot** block, like every drawing (see [[Cheat sheet - Drawings]]). The trick: **name the points first**, then draw with their names. A point can be worked out from points named before it, so the figure is exact: a foot of a perpendicular really is at a right angle.

More: [[Cheat sheet - Physics diagrams]], [[Example - Khmer maths paper]].

## Points

| Write | For the point |
|:------|:--------------|
| `A = (2, 3)` | at x = 2, y = 3 |
| `M = midpoint A B` | halfway between A and B |
| `P = on A B at 1/3` | a third of the way from A to B |
| `P = 6 from A towards B` | 6 along the line AB |
| `P = 5 from O at 40°` | 5 from O, at 40° anticlockwise from the right |
| `H = foot of C on A B` | the foot of the perpendicular from C |
| `P = meet A B, C D` | where the lines AB and CD cross |
| `P = meet A B, B at 60°` | a line can be a point and a direction |
| `P, Q = meet A B, circle O radius 3` | where a line cuts a circle |
| `P, Q = meet circle O radius 3, circle A through B` | where two circles cross |
| `O = centre of A B C` | the centre of the circle through A, B, C |
| `I = incentre of A B C` | the centre of the circle inside |
| `G = centroid of A B C` | where the medians meet |
| `S, T = tangents from P to circle O radius 3` | where the tangents from P touch |
| `A' = A + (4, -1)` | A moved 4 right and 1 down |

A name is a capital letter, maybe with more after it: `A`, `A'`, `T₁`, `A2`. Degrees work in any number: `(0, 5 tan(72°))`.

## Shapes and marks

| Write | Draws |
|:------|:------|
| `polygon: A B C` | the closed shape |
| `polygon: A B C, sides "3" "4" "5"` | with the sides' lengths |
| `fill: A B C, pale blue` | a filled shape (then `polygon:` for its edge) |
| `line: A B` `path: A B C` | a side; sides joined up |
| `circle: O radius 3` | a circle (`O through A`, `through A B C`, `inside A B C`) |
| `arc: O radius 3, from 0° to 90°` | part of a circle (or `O from A to B`) |
| `sector: O from A to B` | a slice of a circle |
| `angle: B from A to C` | an angle's arc (`double` for a second one, `label "θ"`) |
| `right angle: H from B to C` | the little square |
| `ticks: A B, A C` | equal sides (`ticks: ..., 2` for two marks) |
| `length: A B "6 cm"` | words beside a side, on its outer side |
| `label: A, B below, C "C(2, 4)"` | the names, outside the figure or where you say |
| `points: A B C` | dots on the points |

Hidden edges are `dashed`, construction lines `dotted`. Draw a `fill:` first, so the lines go over it.

## A triangle's circles

```text
A = (0, 0)
B = (8, 0)
C = (1.5, 5)
I = incentre of A B C
O = centre of A B C
polygon: A B C
circle: inside A B C, blue
circle: through A B C, dashed, grey
point: I, blue
point: O
label: A, B, C, I "I" left, O right
width: 5
```

```plot
A = (0, 0)
B = (8, 0)
C = (1.5, 5)
I = incentre of A B C
O = centre of A B C
polygon: A B C
circle: inside A B C, blue
circle: through A B C, dashed, grey
point: I, blue
point: O
label: A, B, C, I "I" left, O right
width: 5
```

## Altitudes and the orthocentre

```text
A = (0, 0)
B = (8, 0)
C = (3, 6)
D = foot of A on B C
E = foot of B on A C
F = foot of C on A B
H = meet A D, B E
polygon: A B C
line: A D, dashed
line: B E, dashed
line: C F, dashed
right angle: D from C to A
right angle: E from A to B
right angle: F from B to C
point: H, red
label: A, B, C, D, E, F below, H "H" below right
width: 5
```

```plot
A = (0, 0)
B = (8, 0)
C = (3, 6)
D = foot of A on B C
E = foot of B on A C
F = foot of C on A B
H = meet A D, B E
polygon: A B C
line: A D, dashed
line: B E, dashed
line: C F, dashed
right angle: D from C to A
right angle: E from A to B
right angle: F from B to C
point: H, red
label: A, B, C, D, E, F below, H "H" below right
width: 5
```

## Equal sides and equal angles

```text
A = (0, 0)
B = (6, 0)
C = (3, 4)
M = midpoint A B
polygon: A B C
line: C M, dashed
ticks: A C, B C
ticks: A M, M B, 2
angle: A from B to C, double
angle: B from C to A, double
right angle: M from B to C
label: A, B, C, M below
width: 5
```

```plot
A = (0, 0)
B = (6, 0)
C = (3, 4)
M = midpoint A B
polygon: A B C
line: C M, dashed
ticks: A C, B C
ticks: A M, M B, 2
angle: A from B to C, double
angle: B from C to A, double
right angle: M from B to C
label: A, B, C, M below
width: 5
```

## Tangents from a point

```text
O = (0, 0)
P = (7, 0)
S, T = tangents from P to circle O radius 3
circle: O radius 3
line: P S
line: P T
line: O S, dashed
line: O T, dashed
line: O P, dotted
right angle: S from O to P
right angle: T from P to O
ticks: P S, P T
label: O left, P, S above, T below
width: 5
```

```plot
O = (0, 0)
P = (7, 0)
S, T = tangents from P to circle O radius 3
circle: O radius 3
line: P S
line: P T
line: O S, dashed
line: O T, dashed
line: O P, dotted
right angle: S from O to P
right angle: T from P to O
ticks: P S, P T
label: O left, P, S above, T below
width: 5
```

## Angles in a circle

```text
O = (0, 0)
A = 3 from O at 215°
B = 3 from O at 325°
C = 3 from O at 100°
circle: O radius 3
polygon: A B C
line: O A
line: O B
angle: O from A to B, label "2x"
angle: C from A to B, label "x"
label: O right, A, B, C
width: 4
```

```plot
O = (0, 0)
A = 3 from O at 215°
B = 3 from O at 325°
C = 3 from O at 100°
circle: O radius 3
polygon: A B C
line: O A
line: O B
angle: O from A to B, label "2x"
angle: C from A to B, label "x"
label: O right, A, B, C
width: 4
```

A sector, and a line that cuts a circle:

```text
O = (0, 0)
A = 4 from O at 0°
B = 4 from O at 60°
sector: O from A to B, orange, hatched
arc: O radius 4, from 60° to 360°, dashed, grey
angle: O from A to B, label "θ"
length: O A "r"
label: O below, A, B
width: 3.5
```

```plot
O = (0, 0)
A = 4 from O at 0°
B = 4 from O at 60°
sector: O from A to B, orange, hatched
arc: O radius 4, from 60° to 360°, dashed, grey
angle: O from A to B, label "θ"
length: O A "r"
label: O below, A, B
width: 3.5
```

```text
O = (0, 0)
P = (-6, 1)
B = (6, -1)
circle: O radius 3
A, A2 = meet P B, circle O radius 3
line: P B
points: A A2 O
label: O below, P, A above, A2 above, B
width: 5
```

```plot
O = (0, 0)
P = (-6, 1)
B = (6, -1)
circle: O radius 3
A, A2 = meet P B, circle O radius 3
line: P B
points: A A2 O
label: O below, P, A above, A2 above, B
width: 5
```

## On a grid

`equal` keeps x and y to one scale, so a square stays square; `squares:` is squared paper (write it first). For a results graph, `squares: (0, 0) (1.2, 5), every 0.05 by 0.2` is graph paper with a step of its own up y.

```text
squares: (0, 0) (7, 6)
axes: x "x", y "y", numbers, equal, x from 0 to 7, y from 0 to 6
A = (2, 1)
B = (6, 2)
C = (4, 5)
M = midpoint A B
fill: A B C, pale blue
polygon: A B C, blue
line: C M, dashed
label: A "A(2, 1)" below, B "B(6, 2)" right, C "C(4, 5)" above, M below
width: 5
```

```plot
squares: (0, 0) (7, 6)
axes: x "x", y "y", numbers, equal, x from 0 to 7, y from 0 to 6
A = (2, 1)
B = (6, 2)
C = (4, 5)
M = midpoint A B
fill: A B C, pale blue
polygon: A B C, blue
line: C M, dashed
label: A "A(2, 1)" below, B "B(6, 2)" right, C "C(4, 5)" above, M below
width: 5
```

A translation by the vector $\vec{u} = (4, -1)$:

```text
axes: x "x", y "y", numbers, equal, x from 0 to 9, y from 0 to 6
A = (2, 3)
B = (4, 3)
C = (2, 5)
A' = A + (4, -1)
B' = B + (4, -1)
C' = C + (4, -1)
polygon: A B C, blue
polygon: A' B' C', orange
arrow: C C', dashed, grey, label "u" above
label: A left, B, C left, A' below, B' below, C'
width: 5
```

```plot
axes: x "x", y "y", numbers, equal, x from 0 to 9, y from 0 to 6
A = (2, 3)
B = (4, 3)
C = (2, 5)
A' = A + (4, -1)
B' = B + (4, -1)
C' = C + (4, -1)
polygon: A B C, blue
polygon: A' B' C', orange
arrow: C C', dashed, grey, label "u" above
label: A left, B, C left, A' below, B' below, C'
width: 5
```

## Solids

A point with three numbers is in space: x comes toward you, y goes right, z goes up. Add `axes 3d: x, y, z` to draw the axes too. The edges behind are `dashed`.

```text
A = (0, 0, 0)
B = (3, 0, 0)
C = (3, 3, 0)
D = (0, 3, 0)
E = (0, 0, 3)
F = (3, 0, 3)
G = (3, 3, 3)
H = (0, 3, 3)
path: B C D
line: A B, dashed
line: A D, dashed
line: A E, dashed
path: E F G H E
line: B F
line: C G
line: D H
label: A, B, C, D, E, F, G, H
width: 4
```

```plot
A = (0, 0, 0)
B = (3, 0, 0)
C = (3, 3, 0)
D = (0, 3, 0)
E = (0, 0, 3)
F = (3, 0, 3)
G = (3, 3, 3)
H = (0, 3, 3)
path: B C D
line: A B, dashed
line: A D, dashed
line: A E, dashed
path: E F G H E
line: B F
line: C G
line: D H
label: A, B, C, D, E, F, G, H
width: 4
```

```text
A = (0, 0, 0)
B = (4, 0, 0)
C = (4, 4, 0)
D = (0, 4, 0)
S = (2, 2, 4)
O = (2, 2, 0)
path: B C D
line: D A, dashed
line: A B, dashed
line: S A, dashed
line: S B
line: S C
line: S D
line: S O, dashed
line: A C, dotted, grey
line: B D, dotted, grey
label: A, B, C, D, S, O below
width: 4
```

```plot
A = (0, 0, 0)
B = (4, 0, 0)
C = (4, 4, 0)
D = (0, 4, 0)
S = (2, 2, 4)
O = (2, 2, 0)
path: B C D
line: D A, dashed
line: A B, dashed
line: S A, dashed
line: S B
line: S C
line: S D
line: S O, dashed
line: A C, dotted, grey
line: B D, dotted, grey
label: A, B, C, D, S, O below
width: 4
```

Ready-made solids draw their own hidden edges `dashed`. A box is two opposite corners; `cube: (0, 0, 0), side 2`; a prism is its base and `height`; a pyramid is its base, then `to` its top. Add `fill pale blue` to shade the faces you see.

```text
panels: 3
panel: "box"
box: (0, 0, 0) (2, 3, 1.5), fill pale blue
panel: "prism"
prism: (0, 0, 0) (2, 0, 0) (0, 2.5, 0), height 2.5
panel: "pyramid"
pyramid: (0, 0, 0) (2, 0, 0) (2, 2, 0) (0, 2, 0) to (1, 1, 3), fill pale orange
width: 9
```

```plot
panels: 3
panel: "box"
box: (0, 0, 0) (2, 3, 1.5), fill pale blue
panel: "prism"
prism: (0, 0, 0) (2, 0, 0) (0, 2.5, 0), height 2.5
panel: "pyramid"
pyramid: (0, 0, 0) (2, 0, 0) (2, 2, 0) (0, 2, 0) to (1, 1, 3), fill pale orange
width: 9
```

A cone, a cylinder and a sphere are drawn upright, the way textbooks draw them: the centre of the base, then `radius` and `height`. A cone with a `height` below 0 points down.

```text
panels: 3
panel: "cone"
cone: (0, 0) radius 1.5, height 3, fill pale green
line: (0, 0) (1.5, 0), dashed, label "r" below
line: (0, 0) (0, 3), dashed, label "h" right
panel: "cylinder"
cylinder: (0, 0) radius 1, height 2.5, fill pale blue
panel: "sphere"
sphere: (0, 0) radius 1.5
point: (0, 0)
line: (0, 0) (1.5, 0), label "R"
width: 9
```

```plot
panels: 3
panel: "cone"
cone: (0, 0) radius 1.5, height 3, fill pale green
line: (0, 0) (1.5, 0), dashed, label "r" below
line: (0, 0) (0, 3), dashed, label "h" right
panel: "cylinder"
cylinder: (0, 0) radius 1, height 2.5, fill pale blue
panel: "sphere"
sphere: (0, 0) radius 1.5
point: (0, 0)
line: (0, 0) (1.5, 0), label "R"
width: 9
```

> [!TIP] Getting a figure right
> - Start from the points the question gives, then work out the rest with `midpoint`, `foot of`, `meet` ... rather than guessing numbers.
> - A label in the way? Give it a side: `label: H below right`.
> - `place: right` puts the figure beside its question (see [[Cheat sheet - Worksheets and books]]).

#help #geometry
