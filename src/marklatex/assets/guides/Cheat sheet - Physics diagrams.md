---
title: Physics diagrams cheat sheet
header: MarkLatex | Physics diagrams cheat sheet | {date}
footer: Forces, motion, waves, light, fields and circuits | | Page {page} of {pages}
columns: 2
font-size: 9.5
---

# Physics diagrams cheat sheet

Each diagram is a **plot** block (see [[Cheat sheet - Drawings]]): copy one, then change its numbers and words. Physics diagrams are mostly **arrows** for forces and velocities, **paths** and **curves** for motion, and a few symbols.

More: [[Cheat sheet - Geometry]], [[Example - Physics paper]], [[Example - Khmer physics paper]].

| For | Use |
|:----|:----|
| a force, a velocity | `arrow: (from) (to), red, thick, label "F"` |
| a size between two marks | `arrow: (a) (b), both ends, label "λ"` |
| a field | `arrows: (a) (b), 5, down 2` (a row) or `arrows: (0, 0) around, 8, 0.4, 1.6` |
| B into or out of the page | `grid: (0, 0) to (6, 4), every 1, "×"` (or `"•"`) |
| a circuit | `wire:` round it, then its parts on it: `cell:`, `lamp:`, `switch:` ... (see *A circuit*) |
| a mass, a trolley | `rect:` or `polygon:` with `fill:` |
| an object or an image | `arrow:` up from the axis (`dashed` for a virtual one) |

Units in names: `axes: x "t / s", y "v / m s⁻¹"`. Formulas work in words: `label "$v_0$"`.

## Forces on a slope

Name the corners and work the block out from them: it then sits exactly on the slope.

```text
A = (0, 0)
B = (8, 0)
C = (8, 4.62)
P = 2.6 from A at 30°
Q = 2.6 from P at 30°
R = 1.6 from Q at 120°
S = 1.6 from P at 120°
G = midpoint P R
W = G + (0, -2.6)
N = 2.4 from G at 120°
F = 2 from G at 30°
fill: A B C, pale grey
polygon: A B C
fill: P Q R S, pale blue
polygon: P Q R S
arrow: G W, red, thick, label "W = mg" right
arrow: G N, blue, thick, label "N" left
arrow: G F, green, thick, label "friction" above
angle: A from B to C, label "30°"
width: 6
```

```plot
A = (0, 0)
B = (8, 0)
C = (8, 4.62)
P = 2.6 from A at 30°
Q = 2.6 from P at 30°
R = 1.6 from Q at 120°
S = 1.6 from P at 120°
G = midpoint P R
W = G + (0, -2.6)
N = 2.4 from G at 120°
F = 2 from G at 30°
fill: A B C, pale grey
polygon: A B C
fill: P Q R S, pale blue
polygon: P Q R S
arrow: G W, red, thick, label "W = mg" right
arrow: G N, blue, thick, label "N" left
arrow: G F, green, thick, label "friction" above
angle: A from B to C, label "30°"
width: 6
```

## Motion graphs side by side

```text
panels: 2
panel: "speed against time"
axes: x "t / s", y "v / m s⁻¹", numbers
fill: (0, 0) (4, 8) (10, 8) (12, 0), pale orange
path: (0, 0) (4, 8) (10, 8) (12, 0), orange, thick
text: (6.5, 4) "area = distance"
panel: "distance against time"
axes: x "t / s", y "s / m", numbers
curve: y = x^2 for x from 0 to 4, blue, thick
line: (4, 16) (10, 64), blue, thick
text: (6, 24) "gradient = speed", right
```

```plot
panels: 2
panel: "speed against time"
axes: x "t / s", y "v / m s⁻¹", numbers
fill: (0, 0) (4, 8) (10, 8) (12, 0), pale orange
path: (0, 0) (4, 8) (10, 8) (12, 0), orange, thick
text: (6.5, 4) "area = distance"
panel: "distance against time"
axes: x "t / s", y "s / m", numbers
curve: y = x^2 for x from 0 to 4, blue, thick
line: (4, 16) (10, 64), blue, thick
text: (6, 24) "gradient = speed", right
```

## A projectile

```text
axes: x "x / m", y "y / m"
curve: y = x (8 - x) / 4 for x from 0 to 8, dashed, orange
arrow: (0, 0) (1.6, 3.2), label "u" left
arrow: (4, 4) (6, 4), blue, label "v" above
arrow: (6, 3) (6, 1.6), green, label "g" right
point: (4, 4)
angle: (0, 0) from (2, 0) to (1.6, 3.2), label "θ"
width: 6
```

```plot
axes: x "x / m", y "y / m"
curve: y = x (8 - x) / 4 for x from 0 to 8, dashed, orange
arrow: (0, 0) (1.6, 3.2), label "u" left
arrow: (4, 4) (6, 4), blue, label "v" above
arrow: (6, 3) (6, 1.6), green, label "g" right
point: (4, 4)
angle: (0, 0) from (2, 0) to (1.6, 3.2), label "θ"
width: 6
```

## Circles and swings

```text
O = (0, 0)
P = 3 from O at 40°
V = P + (-1.6, 1.9)
F = 1.6 from P at 220°
circle: O radius 3, dashed
point: O
point: P, big
arrow: P V, green, label "v" left
arrow: P F, red, label "F" below
line: O P, dotted
length: O P "r"
width: 4
```

```plot
O = (0, 0)
P = 3 from O at 40°
V = P + (-1.6, 1.9)
F = 1.6 from P at 220°
circle: O radius 3, dashed
point: O
point: P, big
arrow: P V, green, label "v" left
arrow: P F, red, label "F" below
line: O P, dotted
length: O P "r"
width: 4
```

```text
P = (0, 0)
B = 4 from P at 290°
L = 4 from P at 270°
line: (-1.5, 0) (1.5, 0), thick
line: P B
line: P L, dotted
circle: B radius 0.35, fill pale blue
arc: P radius 4, from 250° to 290°, dashed, grey
angle: P from L to B, label "θ"
length: P B "l"
width: 3
```

```plot
P = (0, 0)
B = 4 from P at 290°
L = 4 from P at 270°
line: (-1.5, 0) (1.5, 0), thick
line: P B
line: P L, dotted
circle: B radius 0.35, fill pale blue
arc: P radius 4, from 250° to 290°, dashed, grey
angle: P from L to B, label "θ"
length: P B "l"
width: 3
```

A spring is a `path:` that zigzags:

```text
line: (0, -1) (0, 1), thick
path: (0, 0) (0.6, 0) (0.9, 0.5) (1.5, -0.5) (2.1, 0.5) (2.7, -0.5) (3.3, 0.5) (3.6, 0) (4.2, 0)
rect: (4.2, -0.6) (5.4, 0.6), pale blue
text: (4.8, 0) "m"
arrow: (5.4, 0) (6.6, 0), red, label "F = −kx" above
line: (-0.5, -1) (7, -1)
width: 5
```

```plot
line: (0, -1) (0, 1), thick
path: (0, 0) (0.6, 0) (0.9, 0.5) (1.5, -0.5) (2.1, 0.5) (2.7, -0.5) (3.3, 0.5) (3.6, 0) (4.2, 0)
rect: (4.2, -0.6) (5.4, 0.6), pale blue
text: (4.8, 0) "m"
arrow: (5.4, 0) (6.6, 0), red, label "F = −kx" above
line: (-0.5, -1) (7, -1)
width: 5
```

## Waves

```text
axes: x "x / m", y "y / cm", y from -2 to 3
curve: y = 1.5 sin(pi x / 2) for x from 0 to 8, blue, thick
arrow: (1, 1.9) (5, 1.9), both ends, label "λ" above
arrow: (3, 0) (3, -1.5), both ends, green, label "A" right
width: 7
height: 3.5
```

```plot
axes: x "x / m", y "y / cm", y from -2 to 3
curve: y = 1.5 sin(pi x / 2) for x from 0 to 8, blue, thick
arrow: (1, 1.9) (5, 1.9), both ends, label "λ" above
arrow: (3, 0) (3, -1.5), both ends, green, label "A" right
width: 7
height: 3.5
```

## Light through a lens

Three rays from the top of the object: one parallel then through F, one through the centre, one through F then parallel. Work out where the image is first ($\frac{1}{u} + \frac{1}{v} = \frac{1}{f}$), then draw the rays to it.

```text
line: (-7, 0) (6, 0), grey
ellipse: (0, 0) radius 0.25 by 2.6, pale blue
point: (2, 0), label "F" below
point: (-2, 0), label "F" below
arrow: (-5, 0) (-5, 1.5), thick, label "object" left
arrow: (3.33, 0) (3.33, -1), thick, label "image" right
path: (-5, 1.5) (0, 1.5) (3.33, -1), orange
line: (-5, 1.5) (3.33, -1), orange
path: (-5, 1.5) (0, -1) (3.33, -1), orange
width: 7
```

```plot
line: (-7, 0) (6, 0), grey
ellipse: (0, 0) radius 0.25 by 2.6, pale blue
point: (2, 0), label "F" below
point: (-2, 0), label "F" below
arrow: (-5, 0) (-5, 1.5), thick, label "object" left
arrow: (3.33, 0) (3.33, -1), thick, label "image" right
path: (-5, 1.5) (0, 1.5) (3.33, -1), orange
line: (-5, 1.5) (3.33, -1), orange
path: (-5, 1.5) (0, -1) (3.33, -1), orange
width: 7
```

## Fields

Between two plates, a row of arrows; round a charge, arrows all round:

```text
rect: (0, 3) (6, 3.2), red
rect: (0, -0.2) (6, 0), blue
text: (6.4, 3.1) "+ + + +", red, right
text: (6.4, -0.1) "− − − −", blue, right
arrows: (0.6, 2.9) (5.4, 2.9), 5, down 2.8
text: (3.3, 1.5) "E", italic, right
width: 4.5
```

```plot
rect: (0, 3) (6, 3.2), red
rect: (0, -0.2) (6, 0), blue
text: (6.4, 3.1) "+ + + +", red, right
text: (6.4, -0.1) "− − − −", blue, right
arrows: (0.6, 2.9) (5.4, 2.9), 5, down 2.8
text: (3.3, 1.5) "E", italic, right
width: 4.5
```

```text
arrows: (0, 0) around, 8, 0.45, 1.6, red
circle: (0, 0) radius 0.35, red
text: (0, 0) "+", red, bold
width: 2.5
```

```plot
arrows: (0, 0) around, 8, 0.45, 1.6, red
circle: (0, 0) radius 0.35, red
text: (0, 0) "+", red, bold
width: 2.5
```

A charge moving in a magnetic field: a grid of • (out of the page) or × (into it).

```text
grid: (0, 0) to (6, 4), every 1, "•"
circle: (3, 2) radius 1.4, blue, dashed
point: (3, 3.4), big
arrow: (3, 3.4) (4.4, 3.4), green, label "v" above
arrow: (3, 3.4) (3, 2.4), red, label "F" left
caption: "B out of the page"
width: 4.5
```

```plot
grid: (0, 0) to (6, 4), every 1, "•"
circle: (3, 2) radius 1.4, blue, dashed
point: (3, 3.4), big
arrow: (3, 3.4) (4.4, 3.4), green, label "v" above
arrow: (3, 3.4) (3, 2.4), red, label "F" left
caption: "B out of the page"
width: 4.5
```

## A circuit

Draw the wire all the way round first, then put each part on it, from one point to the other: the part covers the wire under it.

```text
wire: (0, 0) (0, 3) (5, 3)
wire: (5, 3) (5, 4.2) (7, 4.2) (7, 3)
wire: (5, 3) (5, 1.8) (7, 1.8) (7, 3)
wire: (7, 3) (8, 3) (8, 0) (0, 0)
wire: (1.2, 3) (1.2, 4.4) (4.2, 4.4) (4.2, 3)
cell: (0, 1) (0, 2), label "6 V" left
resistor: (1.8, 3) (3.6, 3), label "R₁" below
resistor: (5.5, 4.2) (6.5, 4.2), label "R₂" above
lamp: (5.5, 1.8) (6.5, 1.8), label "L" below
voltmeter: (2.1, 4.4) (3.3, 4.4)
ammeter: (4.4, 0) (5.6, 0)
switch: (1.4, 0) (2.6, 0), label "S" below
width: 6
```

```plot
wire: (0, 0) (0, 3) (5, 3)
wire: (5, 3) (5, 4.2) (7, 4.2) (7, 3)
wire: (5, 3) (5, 1.8) (7, 1.8) (7, 3)
wire: (7, 3) (8, 3) (8, 0) (0, 0)
wire: (1.2, 3) (1.2, 4.4) (4.2, 4.4) (4.2, 3)
cell: (0, 1) (0, 2), label "6 V" left
resistor: (1.8, 3) (3.6, 3), label "R₁" below
resistor: (5.5, 4.2) (6.5, 4.2), label "R₂" above
lamp: (5.5, 1.8) (6.5, 1.8), label "L" below
voltmeter: (2.1, 4.4) (3.3, 4.4)
ammeter: (4.4, 0) (5.6, 0)
switch: (1.4, 0) (2.6, 0), label "S" below
width: 6
```

| Part | Line |
|:-----|:-----|
| a cell; a battery of two | `cell: (a) (b)`; `battery: (a) (b)` |
| a resistor; a variable one | `resistor: (a) (b)`; `variable resistor: (a) (b)` |
| a lamp, a fuse, a motor | `lamp:`, `fuse:`, `motor:` |
| meters | `ammeter:`, `voltmeter:`, or any letter: `meter: (a) (b) "G"` |
| a switch | `switch: (a) (b)`, or `switch: (a) (b), closed` |
| a diode, an LED | `diode: (a) (b)`, pointing from a to b; `led:` |
| a capacitor, a coil | `capacitor:`; `inductor:` |
| earth | `ground: (a)` |

```text
wire: (0, 0) (0, 2.5) (6, 2.5) (6, 0) (0, 0)
battery: (0, 0.7) (0, 1.8), label "12 V" left
diode: (1.5, 2.5) (2.5, 2.5), label "D"
capacitor: (3.5, 2.5) (4.3, 2.5), label "C"
led: (6, 1.8) (6, 0.7), label "LED"
inductor: (2, 0) (3.6, 0), label "L" below
variable resistor: (4.2, 0) (5.4, 0), label "R" below
ground: (0, 0)
width: 6
```

```plot
wire: (0, 0) (0, 2.5) (6, 2.5) (6, 0) (0, 0)
battery: (0, 0.7) (0, 1.8), label "12 V" left
diode: (1.5, 2.5) (2.5, 2.5), label "D"
capacitor: (3.5, 2.5) (4.3, 2.5), label "C"
led: (6, 1.8) (6, 0.7), label "LED"
inductor: (2, 0) (3.6, 0), label "L" below
variable resistor: (4.2, 0) (5.4, 0), label "R" below
ground: (0, 0)
width: 6
```

> [!TIP] Good physics diagrams
> - One colour per kind of thing: forces red, velocities green, fields blue.
> - Draw the main thing first and the arrows last, so they sit on top.
> - Check the physics, not only the picture: a force on a charge, a ray through F, a meter in series or in parallel.

#help #physics
