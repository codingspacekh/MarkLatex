---
title: Graphs of functions cheat sheet
header: MarkLatex | Graphs of functions cheat sheet | {date}
footer: Graphs are drawn with matplotlib | | Page {page} of {pages}
columns: 2
font-size: 9.5
---

# Graphs of functions cheat sheet

The app draws graphs with **matplotlib**, the Python library scientists use, so they are sharp in the preview, the PDF and the web page. You don't write Python: a **plot** block holds short lines, and the app turns them into matplotlib for you. Each example shows its lines first, then the graph.

More: [[Cheat sheet - Drawings]] for every kind of line, [[Cheat sheet - Diagrams]], [[Cheat sheet - Math]].

## Writing a formula

After `y =`, write the formula the way you say it:

| Write | For |
|:------|:----|
| `2x + 1` `3(x - 2)^2` | $2x + 1$, $3(x-2)^2$ |
| `x^3 - 3x` `(x + 1)/(x - 2)` | powers; a fraction in brackets |
| `sqrt(x)` `abs(x)` | $\sqrt{x}$, $\lvert x \rvert$ |
| `sin(x)` `cos(2x)` `tan(x)` | radians; `sin(30°)` in degrees |
| `e^x` `exp(-x/2)` `ln(x)` `log(x)` | $e^x$, $e^{-x/2}$, $\ln x$, $\log_{10} x$ |
| `pi` `e` | $\pi$, $e$ |
| `cos t` `sin 2θ` `ln x` | a function of one thing needs no brackets |

Then `for x from a to b` says how much of it to draw. Without it, `curve: y = x^2` goes across the whole graph (its `x from ... to`).

## Straight lines

```text
axes: x "x", y "y", numbers, x from -1 to 5, y from -2 to 6
curve: y = 2x - 1 for x from -0.5 to 3.5, blue, label "y = 2x − 1" right
curve: y = -x + 5 for x from -0.5 to 4, orange, label "y = −x + 5" right
point: (2, 3), label "(2, 3)" right
width: 6
height: 5
```

```plot
axes: x "x", y "y", numbers, x from -1 to 5, y from -2 to 6
curve: y = 2x - 1 for x from -0.5 to 3.5, blue, label "y = 2x − 1" right
curve: y = -x + 5 for x from -0.5 to 4, orange, label "y = −x + 5" right
point: (2, 3), label "(2, 3)" right
width: 6
height: 5
```

## A parabola: roots, vertex, axis

```text
axes: x "x", y "y", numbers, x from -2 to 5, y from -5 to 6
curve: y = x^2 - 3x - 2 for x from -1.6 to 4.6, blue
line: (1.5, -5) (1.5, 6), dashed, grey, label "x = 1.5" above
point: (1.5, -4.25), label "vertex" below
point: (-0.56, 0), label "−0.56" above left
point: (3.56, 0), label "3.56" above right
width: 6
height: 5
```

```plot
axes: x "x", y "y", numbers, x from -2 to 5, y from -5 to 6
curve: y = x^2 - 3x - 2 for x from -1.6 to 4.6, blue
line: (1.5, -5) (1.5, 6), dashed, grey, label "x = 1.5" above
point: (1.5, -4.25), label "vertex" below
point: (-0.56, 0), label "−0.56" above left
point: (3.56, 0), label "3.56" above right
width: 6
height: 5
```

## Sine and cosine, with a legend

`legend: right` lists the curves' labels in a box, instead of beside each curve. `height:` (in cm, like `width:`) gives a graph room to stand up.

```text
axes: x "x", y "y", x from 0 to 2 pi, y from -1.5 to 1.5
curve: y = sin(x) for x from 0 to 2 pi, blue, label "sin x"
curve: y = cos(x) for x from 0 to 2 pi, orange, dashed, label "cos x"
text: (pi, -0.25) "π"
text: (2 pi, -0.25) "2π"
legend: right
width: 7
```

```plot
axes: x "x", y "y", x from 0 to 2 pi, y from -1.5 to 1.5
curve: y = sin(x) for x from 0 to 2 pi, blue, label "sin x"
curve: y = cos(x) for x from 0 to 2 pi, orange, dashed, label "cos x"
text: (pi, -0.25) "π"
text: (2 pi, -0.25) "2π"
legend: right
width: 7
```

## A function and its inverse

`equal` keeps x and y to the same scale, so the two curves mirror each other in y = x. (`exact` stops the axes right at the numbers you give, and `frame`, on a line of its own, draws a thin box round any drawing.)

```text
axes: x "x", y "y", equal, x from -2 to 4, y from -2 to 4
curve: y = e^x for x from -2 to 1.35, blue, label "y = eˣ" left
curve: y = ln(x) for x from 0.14 to 4, orange, label "y = ln x" right
curve: y = x for x from -2 to 4, dotted, grey, label "y = x" right
width: 6
```

```plot
axes: x "x", y "y", equal, x from -2 to 4, y from -2 to 4
curve: y = e^x for x from -2 to 1.35, blue, label "y = eˣ" left
curve: y = ln(x) for x from 0.14 to 4, orange, label "y = ln x" right
curve: y = x for x from -2 to 4, dotted, grey, label "y = x" right
width: 6
```

## Asymptotes

A curve that breaks is drawn in two pieces, one each side of the gap. The asymptotes are dashed lines; `label ... above` puts a line's name at its top end, `right` at its right end.

```text
axes: x "x", y "y", numbers, x from -4 to 6, y from -4 to 6
curve: y = 1 + 2/(x - 1) for x from -4 to 0.65, blue
curve: y = 1 + 2/(x - 1) for x from 1.35 to 6, blue
line: (1, -4) (1, 6), dashed, grey, label "x = 1" above
line: (-4, 1) (6, 1), dashed, grey, label "y = 1" right
width: 6
height: 5
```

```plot
axes: x "x", y "y", numbers, x from -4 to 6, y from -4 to 6
curve: y = 1 + 2/(x - 1) for x from -4 to 0.65, blue
curve: y = 1 + 2/(x - 1) for x from 1.35 to 6, blue
line: (1, -4) (1, 6), dashed, grey, label "x = 1" above
line: (-4, 1) (6, 1), dashed, grey, label "y = 1" right
width: 6
height: 5
```

## A function in pieces

Each piece is a curve of its own. A `hollow` point is a value it doesn't reach.

```text
axes: x "x", y "y", numbers, x from -3 to 4, y from -1 to 5
curve: y = x^2 for x from -2 to 1, blue
curve: y = 4 - x for x from 1 to 4, blue
point: (1, 1), blue
point: (1, 3), hollow, blue
caption: "f(x) = x² for x ≤ 1, and 4 − x for x > 1"
width: 6
height: 4.5
```

```plot
axes: x "x", y "y", numbers, x from -3 to 4, y from -1 to 5
curve: y = x^2 for x from -2 to 1, blue
curve: y = 4 - x for x from 1 to 4, blue
point: (1, 1), blue
point: (1, 3), hollow, blue
caption: "f(x) = x² for x ≤ 1, and 4 − x for x > 1"
width: 6
height: 4.5
```

## The area between two curves

```text
axes: x "x", y "y", x from -0.5 to 3.5, y from -0.5 to 5
fill: between y = 2x and y = x^2 for x from 0 to 2, pale green
curve: y = 2x for x from -0.2 to 2.4, blue, label "y = 2x"
curve: y = x^2 for x from -0.2 to 2.2, orange, label "y = x²"
text: (1.1, 1.6) "A", italic
legend: right
width: 6
height: 4.5
```

```plot
axes: x "x", y "y", x from -0.5 to 3.5, y from -0.5 to 5
fill: between y = 2x and y = x^2 for x from 0 to 2, pale green
curve: y = 2x for x from -0.2 to 2.4, blue, label "y = 2x"
curve: y = x^2 for x from -0.2 to 2.2, orange, label "y = x²"
text: (1.1, 1.6) "A", italic
legend: right
width: 6
height: 4.5
```

$$
A = \int_0^2 (2x - x^2)\,dx = \frac{4}{3}
$$

## A tangent at a point

The tangent to $y = x^2$ at $x = 1$ has slope $2$: $y = 2x - 1$.

```text
axes: x "x", y "y", numbers, x from -2 to 3, y from -2 to 5
curve: y = x^2 for x from -2 to 2.2, blue, label "y = x²" left
curve: y = 2x - 1 for x from -0.5 to 3, orange, label "tangent" right
point: (1, 1), label "(1, 1)" right
width: 6
height: 5
```

```plot
axes: x "x", y "y", numbers, x from -2 to 3, y from -2 to 5
curve: y = x^2 for x from -2 to 2.2, blue, label "y = x²" left
curve: y = 2x - 1 for x from -0.5 to 3, orange, label "tangent" right
point: (1, 1), label "(1, 1)" right
width: 6
height: 5
```

## A sequence

A sequence is points, not a curve: $u_n = 3 \cdot 0.7^n$.

```text
axes: x "n", y "uₙ", numbers, x from 0 to 8, y from 0 to 3.5
points: (0, 3) (1, 2.1) (2, 1.47) (3, 1.03) (4, 0.72) (5, 0.5) (6, 0.35) (7, 0.25), blue
curve: y = 3 * 0.7^x for x from 0 to 7.5, dotted, grey
width: 6
```

```plot
axes: x "n", y "uₙ", numbers, x from 0 to 8, y from 0 to 3.5
points: (0, 3) (1, 2.1) (2, 1.47) (3, 1.03) (4, 0.72) (5, 0.5) (6, 0.35) (7, 0.25), blue
curve: y = 3 * 0.7^x for x from 0 to 7.5, dotted, grey
width: 6
```

## Results from an experiment

Squared paper first, then the results with their error bars, then the best line.

```text
squares: (0, 0) (6, 30), every 1 by 5
axes: x "I / A", y "V / V", numbers 5, x from 0 to 6, y from 0 to 30
points: (1, 4.8 ± 1) (2, 10.3 ± 1) (3, 14.6 ± 1) (4, 20.4 ± 1) (5, 24.7 ± 1), error bars, blue
curve: y = 4.95x for x from 0 to 5.8, orange, label "R ≈ 4.95 Ω" right
width: 7
```

```plot
squares: (0, 0) (6, 30), every 1 by 5
axes: x "I / A", y "V / V", numbers 5, x from 0 to 6, y from 0 to 30
points: (1, 4.8 ± 1) (2, 10.3 ± 1) (3, 14.6 ± 1) (4, 20.4 ± 1) (5, 24.7 ± 1), error bars, blue
curve: y = 4.95x for x from 0 to 5.8, orange, label "R ≈ 4.95 Ω" right
width: 7
```

## Two graphs side by side

`panels: 2` splits the drawing; each `panel:` starts the next one with its title.

```text
panels: 2
panel: "f(x) = x³ − 3x"
axes: x "x", y "y", x from -2.5 to 2.5, y from -4 to 4
curve: y = x^3 - 3x for x from -2.2 to 2.2, blue
panel: "f′(x) = 3x² − 3"
axes: x "x", y "y", x from -2.5 to 2.5, y from -4 to 4
curve: y = 3x^2 - 3 for x from -1.7 to 1.7, orange
width: 8
```

```plot
panels: 2
panel: "f(x) = x³ − 3x"
axes: x "x", y "y", x from -2.5 to 2.5, y from -4 to 4
curve: y = x^3 - 3x for x from -2.2 to 2.2, blue
panel: "f′(x) = 3x² − 3"
axes: x "x", y "y", x from -2.5 to 2.5, y from -4 to 4
curve: y = 3x^2 - 3 for x from -1.7 to 1.7, orange
width: 8
```

## Curves of t, and polar curves

A curve can go along $t$: give its $x$ and its $y$, `(x, y) for t from a to b`, or `x = ..., y = ... for t from a to b`. A polar curve is `r = ... for θ from a to b` (or `t`). Add `equal` to the axes, so a circle stays round. `fill:` fills inside a curve of t, and a polar slice from O.

```text
axes: x "x", y "y", equal, x from -2.5 to 2.5, y from -1.8 to 1.8
curve: x = 2 cos t, y = sin t for t from 0 to 2pi, blue, label "ellipse"
fill: r = 1 + cos θ for θ from 0 to pi/2, pale purple
curve: r = 1 + cos θ for θ from 0 to 2pi, purple, label "cardioid"
legend: right
width: 7
```

```plot
axes: x "x", y "y", equal, x from -2.5 to 2.5, y from -1.8 to 1.8
curve: x = 2 cos t, y = sin t for t from 0 to 2pi, blue, label "ellipse"
fill: r = 1 + cos θ for θ from 0 to pi/2, pale purple
curve: r = 1 + cos θ for θ from 0 to 2pi, purple, label "cardioid"
legend: right
width: 7
```

## Curves like x² + y² = 4

Write the equation, with $x$ and $y$ on either side: the curve goes wherever it is true on the graph, so give the axes' `x from` and `y from`.

```text
axes: x "x", y "y", equal, numbers, x from -3 to 3, y from -3 to 3
curve: x^2 + y^2 = 4, blue, label "x² + y² = 4"
curve: x^2/4 - y^2 = 1, orange, label "hyperbola"
legend: right
width: 7
```

```plot
axes: x "x", y "y", equal, numbers, x from -3 to 3, y from -3 to 3
curve: x^2 + y^2 = 4, blue, label "x² + y² = 4"
curve: x^2/4 - y^2 = 1, orange, label "hyperbola"
legend: right
width: 7
```

## A region from inequalities

`fill:` with `<`, `>`, `<=` or `>=` shades where all of them are true, as in linear programming. Draw the lines on top with `curve:`, `dashed` for a line that isn't in the region.

```text
axes: x "x", y "y", numbers, x from -0.5 to 5, y from -0.5 to 5
fill: x + y <= 4, y <= 2x, y >= 0, pale green
curve: y = 4 - x for x from -0.5 to 4.5, blue, label "x + y = 4"
curve: y = 2x for x from -0.25 to 2.4, orange, dashed, label "y = 2x"
legend: right
width: 7
```

```plot
axes: x "x", y "y", numbers, x from -0.5 to 5, y from -0.5 to 5
fill: x + y <= 4, y <= 2x, y >= 0, pale green
curve: y = 4 - x for x from -0.5 to 4.5, blue, label "x + y = 4"
curve: y = 2x for x from -0.25 to 2.4, orange, dashed, label "y = 2x"
legend: right
width: 7
```

`hatched` shades with lines instead (`fill: y >= x^2, hatched, red`). A condition can use both sides of a number: `0 <= x <= 2`.

## Bar charts and histograms

`bars:` is each name and how tall it is. Two `bars:` lines share each place, side by side; `values` writes each height on top, and `label "..."` names them in the legend.

```text
axes: x "Day", y "Students", numbers
bars: Mon 12, Tue 15, Wed 9, Thu 14, Fri 7, values, label "Week 1"
bars: Mon 10, Tue 13, Wed 11, Thu 12, Fri 9, orange, label "Week 2"
legend: right
width: 8
```

```plot
axes: x "Day", y "Students", numbers
bars: Mon 12, Tue 15, Wed 9, Thu 14, Fri 7, values, label "Week 1"
bars: Mon 10, Tue 13, Wed 11, Thu 12, Fri 9, orange, label "Week 2"
legend: right
width: 8
```

A histogram's bars touch, each as wide as its class: `10 to 20: 7` is the class from 10 to 20, with frequency 7. With `density`, each is as tall as its frequency density, frequency ÷ width, for classes of different widths.

```text
axes: x "Time (min)", y "Frequency density", numbers
histogram: 0 to 10: 4, 10 to 20: 7, 20 to 40: 6, 40 to 50: 2, density
width: 8
```

```plot
axes: x "Time (min)", y "Frequency density", numbers
histogram: 0 to 10: 4, 10 to 20: 7, 20 to 40: 6, 40 to 50: 2, density
width: 8
```

## A probability tree

Each branch is where it goes, its chance, then (in brackets) the branches after it. `products` writes each outcome's chance at its end: with fractions, as a fraction. Put a name with a space, or a formula like `"$\bar{A}$"`, in quotes.

```text
tree: R 3/8 (R 2/7, B 5/7), B 5/8 (R 3/7, B 4/7), products
```

```plot
tree: R 3/8 (R 2/7, B 5/7), B 5/8 (R 3/7, B 4/7), products
```

> [!TIP] When part of a graph is missing
> A curve stops where its formula has no value (`sqrt(x)` left of 0, `ln(x)` at 0), and a line the app can't read is named under the drawing, like `plot: line 3: ...`. The rest is still drawn. [[Cheat sheet - Fixing problems]] explains the messages.

#help #graphs
