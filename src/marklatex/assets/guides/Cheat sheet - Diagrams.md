---
title: Diagrams cheat sheet
header: MarkLatex | Diagrams cheat sheet | {date}
footer: Flowcharts, trees, Venn diagrams, number lines and charts | | Page {page} of {pages}
columns: 2
font-size: 9.5
---

# Diagrams cheat sheet

A diagram is a **plot** block too, made of boxes, circles, arrows and words. Give each box its corners, put its words in the middle with `text:`, then join the boxes with `arrow:`. Each example shows its lines first, then what they draw.

More: [[Cheat sheet - Drawings]] for every kind of line, [[Cheat sheet - Graphs of functions]], [[Cheat sheet - Geometry]].

> [!TIP] Plan it on squared paper
> Pick round numbers for the corners: boxes 4 wide and 1 high, 2 apart. Put `squares: (0, 0) (10, 8)` at the top while you work, to see where things go, then take it out.

## A flowchart

```text
rect: (0, 6) (6, 7), fill pale blue, blue
text: (3, 6.5) "Start"
arrow: (3, 6) (3, 5)
rect: (0, 4) (6, 5), fill pale grey, grey
text: (3, 4.5) "Read the question"
arrow: (3, 4) (3, 3)
rect: (0, 2) (6, 3), fill pale grey, grey
text: (3, 2.5) "Write what you know"
arrow: (3, 2) (3, 1)
rect: (0, 0) (6, 1), fill pale green, green
text: (3, 0.5) "Solve and check"
width: 5
```

```plot
rect: (0, 6) (6, 7), fill pale blue, blue
text: (3, 6.5) "Start"
arrow: (3, 6) (3, 5)
rect: (0, 4) (6, 5), fill pale grey, grey
text: (3, 4.5) "Read the question"
arrow: (3, 4) (3, 3)
rect: (0, 2) (6, 3), fill pale grey, grey
text: (3, 2.5) "Write what you know"
arrow: (3, 2) (3, 1)
rect: (0, 0) (6, 1), fill pale green, green
text: (3, 0.5) "Solve and check"
width: 5
```

## A decision

A diamond is a `polygon:` with four corners. Name the arrows with `label`.

```text
polygon: (3, 6) (5, 5) (3, 4) (1, 5), fill pale orange, orange
text: (3, 5) "Δ ≥ 0 ?"
arrow: (3, 4) (3, 2.8), label "yes" right
arrow: (5, 5) (6.6, 5), label "no" above
rect: (0.6, 1.8) (5.4, 2.8), fill pale green, green
text: (3, 2.3) "two roots, or one"
rect: (6.6, 4.5) (10.6, 5.5), fill pale red, red
text: (8.6, 5) "no real roots"
width: 7
```

```plot
polygon: (3, 6) (5, 5) (3, 4) (1, 5), fill pale orange, orange
text: (3, 5) "Δ ≥ 0 ?"
arrow: (3, 4) (3, 2.8), label "yes" right
arrow: (5, 5) (6.6, 5), label "no" above
rect: (0.6, 1.8) (5.4, 2.8), fill pale green, green
text: (3, 2.3) "two roots, or one"
rect: (6.6, 4.5) (10.6, 5.5), fill pale red, red
text: (8.6, 5) "no real roots"
width: 7
```

## A probability tree

Each branch is a `line:` with its chance as a label; the outcomes are words at the ends.

```text
line: (0, 2) (3, 3.5), label "0.6" above
line: (0, 2) (3, 0.5), label "0.4" below
text: (3.4, 3.5) "R", right
text: (3.4, 0.5) "B", right
line: (4, 3.5) (7, 4.3), label "0.6" above
line: (4, 3.5) (7, 2.7), label "0.4" below
line: (4, 0.5) (7, 1.3), label "0.6" above
line: (4, 0.5) (7, -0.3), label "0.4" below
text: (7.3, 4.3) "RR   0.36", right
text: (7.3, 2.7) "RB   0.24", right
text: (7.3, 1.3) "BR   0.24", right
text: (7.3, -0.3) "BB   0.16", right
width: 7
```

```plot
line: (0, 2) (3, 3.5), label "0.6" above
line: (0, 2) (3, 0.5), label "0.4" below
text: (3.4, 3.5) "R", right
text: (3.4, 0.5) "B", right
line: (4, 3.5) (7, 4.3), label "0.6" above
line: (4, 3.5) (7, 2.7), label "0.4" below
line: (4, 0.5) (7, 1.3), label "0.6" above
line: (4, 0.5) (7, -0.3), label "0.4" below
text: (7.3, 4.3) "RR   0.36", right
text: (7.3, 2.7) "RB   0.24", right
text: (7.3, 1.3) "BR   0.24", right
text: (7.3, -0.3) "BB   0.16", right
width: 7
```

## A Venn diagram

```text
rect: (-4, -3) (6, 3)
circle: (0, 0) radius 2.4, blue
circle: (2.2, 0) radius 2.4, orange
text: (-3.4, 2.5) "ξ"
text: (-1.6, 2.6) "A", blue
text: (3.8, 2.6) "B", orange
text: (-1, 0) "5"
text: (1.1, 0) "3"
text: (3.2, 0) "7"
text: (4.9, -2.4) "2"
width: 6
```

```plot
rect: (-4, -3) (6, 3)
circle: (0, 0) radius 2.4, blue
circle: (2.2, 0) radius 2.4, orange
text: (-3.4, 2.5) "ξ"
text: (-1.6, 2.6) "A", blue
text: (3.8, 2.6) "B", orange
text: (-1, 0) "5"
text: (1.1, 0) "3"
text: (3.2, 0) "7"
text: (4.9, -2.4) "2"
width: 6
```

## A number line

`marks:` spreads that many marks evenly between two points (9 from −4 to 4: one at each whole number). A `hollow` point is "not included", a filled one is "included".

```text
arrow: (-4.5, 0) (4.5, 0), both ends
marks: (-4, 0) (4, 0), 9, "|"
text: (-4, -0.5) "−4"
text: (-2, -0.5) "−2"
text: (0, -0.5) "0"
text: (2, -0.5) "2"
text: (4, -0.5) "4"
point: (-1, 0), hollow, blue
point: (3, 0), blue
line: (-1, 0) (3, 0), thick, blue
caption: "−1 < x ≤ 3"
width: 8
```

```plot
arrow: (-4.5, 0) (4.5, 0), both ends
marks: (-4, 0) (4, 0), 9, "|"
text: (-4, -0.5) "−4"
text: (-2, -0.5) "−2"
text: (0, -0.5) "0"
text: (2, -0.5) "2"
text: (4, -0.5) "4"
point: (-1, 0), hollow, blue
point: (3, 0), blue
line: (-1, 0) (3, 0), thick, blue
caption: "−1 < x ≤ 3"
width: 8
```

## A cycle

Arcs with `arrow` at their end go round; the stages sit in the gaps between them.

```text
arc: (0, 0) radius 2.5, from 112° to 158°, arrow, blue
arc: (0, 0) radius 2.5, from 202° to 248°, arrow, blue
arc: (0, 0) radius 2.5, from 292° to 338°, arrow, blue
arc: (0, 0) radius 2.5, from 22° to 68°, arrow, blue
text: (0, 2.5) "evaporation", bold
text: (-2.5, 0) "condensation", bold
text: (0, -2.5) "rain", bold
text: (2.5, 0) "rivers", bold
width: 5
```

```plot
arc: (0, 0) radius 2.5, from 112° to 158°, arrow, blue
arc: (0, 0) radius 2.5, from 202° to 248°, arrow, blue
arc: (0, 0) radius 2.5, from 292° to 338°, arrow, blue
arc: (0, 0) radius 2.5, from 22° to 68°, arrow, blue
text: (0, 2.5) "evaporation", bold
text: (-2.5, 0) "condensation", bold
text: (0, -2.5) "rain", bold
text: (2.5, 0) "rivers", bold
width: 5
```

## A bar chart

Each bar is a `rect:` standing on the x axis, with its value over it.

```text
axes: x "", y "pupils", y from 0 to 12
rect: (0.6, 0) (1.4, 7), fill pale blue, blue
rect: (1.6, 0) (2.4, 11), fill pale blue, blue
rect: (2.6, 0) (3.4, 9), fill pale blue, blue
rect: (3.6, 0) (4.4, 4), fill pale blue, blue
text: (1, 7.7) "7"
text: (1, -1.3) "Mon"
text: (2, 11.7) "11"
text: (2, -1.3) "Tue"
text: (3, 9.7) "9"
text: (3, -1.3) "Wed"
text: (4, 4.7) "4"
text: (4, -1.3) "Thu"
width: 6
```

```plot
axes: x "", y "pupils", y from 0 to 12
rect: (0.6, 0) (1.4, 7), fill pale blue, blue
rect: (1.6, 0) (2.4, 11), fill pale blue, blue
rect: (2.6, 0) (3.4, 9), fill pale blue, blue
rect: (3.6, 0) (4.4, 4), fill pale blue, blue
text: (1, 7.7) "7"
text: (1, -1.3) "Mon"
text: (2, 11.7) "11"
text: (2, -1.3) "Tue"
text: (3, 9.7) "9"
text: (3, -1.3) "Wed"
text: (4, 4.7) "4"
text: (4, -1.3) "Thu"
width: 6
```

## A timeline

```text
arrow: (0, 0) (11, 0), thick
point: (1, 0), label "1863" below
point: (4, 0), label "1907" below
point: (7, 0), label "1953" below
point: (10, 0), label "1993" below
text: (1, 0.9) "French \\ protectorate"
text: (4, 0.9) "Angkor \\ returned"
text: (7, 0.9) "Independence"
text: (10, 0.9) "New \\ constitution"
width: 8.5
font: 8
```

```plot
arrow: (0, 0) (11, 0), thick
point: (1, 0), label "1863" below
point: (4, 0), label "1907" below
point: (7, 0), label "1953" below
point: (10, 0), label "1993" below
text: (1, 0.9) "French \\ protectorate"
text: (4, 0.9) "Angkor \\ returned"
text: (7, 0.9) "Independence"
text: (10, 0.9) "New \\ constitution"
width: 8.5
font: 8
```

## Good to know

| Want | Write |
|:-----|:------|
| a box with a colour | `rect: (0, 0) (4, 1), fill pale blue, blue` (inside, edge) |
| a round box | `ellipse: (2, 0.5) radius 2 by 0.6` |
| words on two lines | `text: (2, 1) "first \\ second"` |
| an arrow both ways | `arrow: A B, both ends` |
| a dashed join | `line: A B, dashed` |
| words under it all | `caption: "Figure 1"` |
| the figure beside a question | `place: right` as its first line |

> [!NOTE] What can't be drawn
> Mermaid flowcharts (a **mermaid** code block) are kept as code: the preview can't draw them. Build the chart from boxes and arrows here instead, and it shows the same in the preview, the PDF and the web page.

#help #diagrams
