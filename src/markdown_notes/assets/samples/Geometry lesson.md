---
title: Geometry and coordinates
author: Grade 11-12 training lessons
header: SASMO · Grade 11-12 training lessons | | Module 9
footer: {title} | | Page {page} of {pages}
---

[Module 9]{.red}

# Geometry and coordinates

**14%** of marks, 16 questions. The biggest single topic: 16 questions, 6 of them in 2024. Expect squares with inscribed circles or perpendiculars, similar triangles, circle theorems, plus quick coordinate questions.

Seen in: 2021 Q8, Q24 · 2022 Q9, Q20, Q22 · 2023 Q18, Q20 · 2024 Q5, Q9, Q11, Q15, Q20, Q23 · 2025 Q15, Q19, Q21

## Lesson {.band}

Geometry is the biggest single topic on the Grade 11-12 paper (16 of 125 questions, 6 in 2024 alone), and nearly every question has a diagram. Teach it as eight sub-lessons. For each problem, students should **redraw the figure large, mark every given length and angle, then ask which of the eight toolkits applies**.

### 1. Angles and parallel lines

A transversal across parallel lines makes equal **corresponding** and **alternate** angles (marked $a$), and co-interior angles that add to 180° ($a + b = 180^\circ$).

- Triangle angle sum 180°; exterior angle = sum of the two remote interior angles.
- $n$-gon angle sum $(n-2)\cdot 180^\circ$; each exterior angle of a regular $n$-gon is $\frac{360^\circ}{n}$.
- "Zig-zag" between parallel lines: the bend angle equals the sum of the two outer angles (draw a third parallel line through the bend).
- Isosceles triangles: equal sides face equal angles. Look for radii, which always give isosceles triangles.

```plot
line: (0, 2) (6, 2), label "ℓ₁" right
line: (0, 0) (6, 0), label "ℓ₂" right
line: (1.31, 2.98) (4.09, -0.98), blue
angle: (2, 2) from (6, 2) to (3.4, 0), red, label "a"
angle: (2, 2) from (0, 2) to (1.31, 2.98), red, label "a"
angle: (3.4, 0) from (6, 0) to (4.09, -0.98), red, label "a"
angle: (3.4, 0) from (6, 0) to (2, 2), blue, label "b"
caption: "Alternate and corresponding angles are equal; co-interior angles add to 180°."
```

> [!QUOTE] Quick check 9.1
> Each interior angle of a regular 12-gon? *(answer in Part 2)*

### 2. Right triangles and special triangles

Pythagoras $a^2 + b^2 = c^2$ is the most-used fact on the paper. Memorise the triples 3-4-5, 5-12-13, 8-15-17, 7-24-25, 20-21-29, 9-40-41 and their multiples.

- 30-60-90 sides are $1 : \sqrt{3} : 2$; 45-45-90 sides are $1 : 1 : \sqrt{2}$.
- An angle of 120° or 60° in a non-right triangle: drop a perpendicular to create a 30-60-90 triangle, or use the cosine rule $c^2 = a^2 + b^2 - 2ab\cos C$.
- Altitude to the hypotenuse: $h = \frac{ab}{c}$, and it splits the hypotenuse into $\frac{a^2}{c}$ and $\frac{b^2}{c}$.
- Equilateral triangle of side $s$: height $\frac{\sqrt{3}}{2}s$, area $\frac{\sqrt{3}}{4}s^2$.

```plot
panel: "30-60-90"
polygon: (0, 0) (1.73, 0) (0, 1)
right angle: (0, 0) from (1.73, 0) to (0, 1)
angle: (0, 1) from (0, 0) to (1.73, 0), blue, label "60°"
angle: (1.73, 0) from (0, 1) to (0, 0), blue, label "30°"
length: (0, 0) (0, 1) "1", red
length: (0, 0) (1.73, 0) "√3", red
length: (1.73, 0) (0, 1) "2", red
panel: "45-45-90"
polygon: (0, 0) (1, 0) (0, 1)
right angle: (0, 0) from (1, 0) to (0, 1)
angle: (1, 0) from (0, 1) to (0, 0), blue, label "45°"
length: (0, 0) (0, 1) "1", red
length: (0, 0) (1, 0) "1", red
length: (1, 0) (0, 1) "√2", red
```

> [!QUOTE] Quick check 9.2
> A triangle has sides 5 and 8 with a 60° angle between them. Third side? *(answer in Part 2)*

### 3. Similar triangles

Two pairs of equal angles make triangles similar. Then all lengths are in one ratio $k$, and areas in ratio $k^2$.

- **A-shape:** a line parallel to one side cuts off a smaller similar triangle.
- **X-shape:** two segments crossing between parallel lines make two similar triangles facing each other (the classic square-and-extended-line diagram).
- **Right-angle chains:** in a square or rectangle, a line and a perpendicular to it often create similar right triangles (each has the same acute angle).
- Write the ratio with corresponding vertices in the same order, e.g. $\triangle ADE \sim \triangle ABC \Rightarrow \frac{AD}{AB} = \frac{DE}{BC}$.

```plot
panel: "A-shape: DE ∥ AB"
polygon: (0, 0) (2, 0) (1, 2.6)
line: (0.55, 1.43) (1.45, 1.43), red
panel: "X-shape: two parallel ends"
line: (0.6, 2.6) (1.3, 2.6), red
line: (0.3, 0) (2.4, 0), red
line: (0.6, 2.6) (2.4, 0)
line: (1.3, 2.6) (0.3, 0)
```

> [!QUOTE] Quick check 9.3
> In an A-shape, $AD = 3$, $DB = 6$, $DE = 4$ with $DE \parallel BC$. Find $BC$. *(answer in Part 2)*

### 4. Area methods

Most "find the shaded area" questions need one of a few moves.

- **Same height:** triangles with the same apex and bases on one line have areas in the ratio of the bases ($m : n$ in the figure).
- **Subtraction:** shaded = big shape − unshaded pieces. Sectors: $\frac{\theta}{360}\pi r^2$.
- **Formulas:** $\frac{1}{2}bh$, $\frac{1}{2}ab\sin C$, Heron, $rs$, shoelace, rhombus $\frac{1}{2}d_1 d_2$, trapezium $\frac{a+b}{2}h$.
- **Similar figures:** area scales by $k^2$.
- **Medians:** each median halves the area; the three medians cut a triangle into 6 equal pieces.

```plot
A = (1.3, 2)
B = (0, 0)
D = (1.6, 0)
C = (4, 0)
fill: A B D, pale red
fill: A D C, pale blue
polygon: A B C
line: A D
line: A (1.3, 0), dashed, label "h" left
points: A B D C
caption: "Same height h, so area ratio = m : n."
label: A, B, D, C
length: B D "m", red
length: D C "n", red
```

> [!QUOTE] Quick check 9.4
> D is on BC with BD : DC = 2 : 3 and area ABC = 40. Area ABD? *(answer in Part 2)*

### 5. Angles in circles

One idea drives all circle angle questions: an inscribed angle is half the central angle on the same arc.

- Angles on the same arc are equal; the angle in a semicircle is 90°.
- Cyclic quadrilateral: opposite angles add to 180°; an exterior angle equals the interior opposite angle.
- **Tangent–chord angle:** the angle between a tangent and a chord equals the inscribed angle on the other side (both marked $\theta$).
- Tangent ⊥ radius; two tangents from a point are equal and symmetric about the line to the centre.
- Angle between two chords crossing inside = half the sum of the intercepted arcs.

```plot
A = (0, -1)
B = (0.91, 0.42)
C = (-0.64, 0.77)
circle: (0, 0) radius 1
line: (-1.5, -1) (1.5, -1), blue
polygon: A B C
angle: C from A to B, red, label "θ"
angle: A from (1.5, -1) to B, red, label "θ"
points: A B C
caption: "Tangent–chord angle equals the inscribed angle in the opposite segment."
label: A below, B above right, C above left
```

> [!QUOTE] Quick check 9.5
> Arcs AB and CD measure 80° and 40°, and chords AC, BD cross inside. The angle between them? *(answer in Part 2)*

### 6. Lengths in circles: power of a point

For any point $P$ and any line through it meeting the circle at $A$ and $B$, the product $PA \cdot PB$ is the same. This one fact covers three cases.

- Chords crossing inside: $PA \cdot PB = PC \cdot PD$.
- Two secants from outside: $PA \cdot PB = PC \cdot PD$ (whole lengths, measured from $P$).
- Tangent and secant: $PT^2 = PA \cdot PB$.
- Chord distance: $d^2 + \left(\frac{\ell}{2}\right)^2 = r^2$; two parallel chords on opposite sides of the centre are $d_1 + d_2$ apart.

```plot
O = (0, 0)
P = (2.4, 0)
B = 1 from O at 150°
D = 1 from O at 215°
A = meet P B, circle O radius 1
C = meet P D, circle O radius 1
circle: O radius 1
line: P B
line: P D
points: P A B C D
caption: "Two secants from P: PA·PB = PC·PD."
label: A right, B above left, C right, D below left, P right
```

> [!QUOTE] Quick check 9.6
> From P, $PA = 5$, $AB = 7$ on one secant and $PC = 4$ on the other. Find $CD$. *(answer in Part 2)*

### 7. Triangle centres and special segments

Know what each centre does and one fact about it.

- **Centroid G** (medians meet): divides each median 2 : 1 from the vertex; triangle $GBC$ has a third of the area.
- **Incentre I** (angle bisectors): $r = \frac{\text{Area}}{s}$. Angle bisector theorem $\frac{BD}{DC} = \frac{AB}{AC}$.
- **Circumcentre O** (perpendicular bisectors): for a right triangle it is the midpoint of the hypotenuse, so the median to the hypotenuse is half of it. In general $R = \frac{abc}{4\cdot\text{Area}}$.
- **Apollonius:** $m_a^2 = \frac{2b^2 + 2c^2 - a^2}{4}$.
- **Ptolemy** (cyclic $ABCD$): $AC \cdot BD = AB \cdot CD + AD \cdot BC$.

```plot
A = (1.3, 2.7)
B = (0, 0)
C = (3.2, 0)
G = (1.5, 0.9)
polygon: A B C
line: A (1.6, 0), blue
line: B (2.25, 1.35), blue
line: C (0.65, 1.35), blue
points: A B C G
text: (1.28, 1.8) "2", red
text: (1.43, 0.45) "1", red
caption: "The centroid cuts each median 2 : 1."
ticks: B (1.6, 0), (1.6, 0) C
label: A, B, C, G above right
```

> [!QUOTE] Quick check 9.7
> Median $AD = 12$. Find $AG$. *(answer in Part 2)*

### 8. Coordinate geometry

When a figure has a square, rectangle or right angle, coordinates are a reliable fallback.

- Distance $\sqrt{\Delta x^2 + \Delta y^2}$, midpoint $\left(\frac{x_1 + x_2}{2}, \frac{y_1 + y_2}{2}\right)$.
- Slope $m = \frac{\Delta y}{\Delta x}$; parallel lines share a slope, perpendicular slopes multiply to $-1$.
- Distance from a point to a line $\frac{|ax_0 + by_0 + c|}{\sqrt{a^2 + b^2}}$; circle $(x - h)^2 + (y - k)^2 = r^2$.
- Area by shoelace; lattice points on a segment from $(0, 0)$ to $(a, b)$: $\gcd(a, b) + 1$.

```plot
axes: x "x", y "y"
line: (1, 0) (1, 5), pale grey
line: (2, 0) (2, 5), pale grey
line: (3, 0) (3, 5), pale grey
line: (4, 0) (4, 5), pale grey
line: (5, 0) (5, 5), pale grey
line: (6, 0) (6, 5), pale grey
line: (0, 1) (6, 1), pale grey
line: (0, 2) (6, 2), pale grey
line: (0, 3) (6, 3), pale grey
line: (0, 4) (6, 4), pale grey
line: (0, 5) (6, 5), pale grey
line: (0, 1.5) (6, 4.5), red
line: (1.5, 6) (4.5, 0), blue
text: (5.2, 4.6) "slope ½", red
text: (5.2, 0.5) "slope −2", blue
right angle: (3, 3) from (5, 4) to (4, 1)
caption: "Perpendicular lines: slopes ½ and −2 multiply to −1."
```

> [!QUOTE] Quick check 9.8
> How many lattice points lie on the segment from (0, 0) to (12, 18), endpoints included? *(answer in Part 2)*

\newpage

## Why the formulas work {.band}

> [!IMPORTANT] Result 1. Angles in a triangle add to 180°; the exterior angle equals the two remote interior angles
> *Proof.* Draw the line through $C$ parallel to $AB$. Alternate angles copy $\alpha$ and $\beta$ to $C$, and together with $\gamma$ they make a straight angle. The exterior angle at $C$ is $180^\circ - \gamma = \alpha + \beta$. An $n$-gon splits into $n - 2$ triangles from one vertex, so its angles sum to $(n-2)\cdot 180^\circ$.

```plot
A = (0, 0)
B = (4, 0)
C = (1.6, 2)
line: (-0.6, 2) (4.4, 2), blue, dashed
polygon: A B C
angle: A from B to C, blue, label "α"
angle: B from C to A, blue, label "β"
angle: C from (-0.6, 2) to A, blue, label "α"
angle: C from A to B, blue, label "γ"
angle: C from B to (4.4, 2), blue, label "β"
points: A B C
label: A, B, C above
```

> [!IMPORTANT] Result 2. Pythagoras: $a^2 + b^2 = c^2$
> *Proof.* Place four copies of the right triangle inside a square of side $a + b$. They leave a tilted square of side $c$ in the middle. Area: $(a+b)^2 = 4\cdot\frac{ab}{2} + c^2$, so $a^2 + 2ab + b^2 = 2ab + c^2$.

```plot
rect: (0, 0) (7, 7)
polygon: (3, 0) (7, 3) (4, 7) (0, 4), black, fill pale red
text: (3.5, 3.5) "c²", red
text: (1.5, -0.45) "a", red
text: (5, -0.45) "b", red
```

> [!IMPORTANT] Result 3. Inscribed angle theorem: an inscribed angle is half the central angle on the same arc
> *Proof.* Draw $OC$. Triangles $OAC$ and $OBC$ are isosceles ($OA = OB = OC$). If their base angles are $x$ and $y$, the angle at $C$ is $x + y$, and the exterior angles at $O$ are $2x$ and $2y$, so $\angle AOB = 2(x + y)$. Consequences: angles on the same arc are equal, and an angle in a semicircle is $90^\circ$ (central angle $180^\circ$).

```plot
A = (-0.94, -0.34)
B = (0.94, -0.34)
C = (-0.17, 0.98)
O = (0, 0)
circle: O radius 1
line: C A
line: C B
line: A B, blue
line: O A, blue
line: O B, blue
angle: C from A to B, blue, label "θ"
angle: O from A to B, blue, label "2θ"
points: A B C O
label: A left, B right, C above, O above
```

> [!IMPORTANT] Result 4. Opposite angles of a cyclic quadrilateral add to 180°
> *Proof.* $\angle A$ and $\angle C$ stand on the two arcs $BD$, whose central angles add to $360^\circ$. Each inscribed angle is half its central angle, so $\angle A + \angle C = 180^\circ$. The converse also holds and is a common way to prove four points are concyclic.

```plot
A = (-0.97, -0.26)
B = (0.34, -0.94)
C = (0.94, 0.34)
D = (-0.34, 0.94)
circle: (0, 0) radius 1
polygon: A B C D
angle: A from B to D, blue, label "x"
angle: C from D to B, blue, label "180° − x"
points: A B C D
label: A left, B below, C right, D above
```

> [!IMPORTANT] Result 5. A tangent is perpendicular to the radius; the two tangents from a point are equal
> *Proof.* Every point of the tangent other than $T$ lies outside the circle, so $T$ is the closest point of the line to $O$, and the shortest segment to a line is perpendicular. Triangles $OT_1P$ and $OT_2P$ are right triangles with the same hypotenuse $OP$ and equal legs $r$, so $PT_1 = PT_2 = \sqrt{OP^2 - r^2}$.

```plot
O = (0, 0)
P = (3, 0)
T₁, T₂ = tangents from P to circle O radius 1
circle: O radius 1
line: P T₁
line: P T₂
line: O T₁, blue, label "r"
line: O T₂, blue
line: O P, blue, dashed
right angle: T₁ from O to P
right angle: T₂ from O to P
points: O P T₁ T₂
label: O left, P right, T₁ above, T₂ below
```

> [!IMPORTANT] Result 6. Intersecting chords: $PA \cdot PB = PC \cdot PD$
> *Proof.* $\angle A = \angle C$ (both stand on arc $BD$) and the vertical angles at $P$ are equal, so $\triangle PAD \sim \triangle PCB$. Hence $\frac{PA}{PC} = \frac{PD}{PB}$.

```plot
O = (0, 0)
A = 1 from O at 165°
B = 1 from O at -15°
C = 1 from O at 240°
D = 1 from O at 70°
P = meet A B, C D
circle: O radius 1
line: A B
line: C D
line: A D, blue, dashed
line: C B, blue, dashed
points: A B C D P
label: A left, B right, C below left, D above, P above
```

> [!IMPORTANT] Result 7. Tangent–secant: $PT^2 = PA \cdot PB$
> *Proof.* The angle between tangent $PT$ and chord $TA$ equals the inscribed angle $TBA$ on the other side (tangent–chord angle). So $\triangle PTA \sim \triangle PBT$ (they share angle $P$), giving $\frac{PT}{PB} = \frac{PA}{PT}$.

```plot
O = (0, 0)
P = (3, 0.9)
T = tangent from P to circle O radius 1
B = 1 from O at 230°
A = meet P B, circle O radius 1
circle: O radius 1
line: P T
line: P B
points: P T A B
label: T above, A right, B below left, P right
```

> [!IMPORTANT] Result 8. Similar triangles: sides in ratio $k$ give areas in ratio $k^2$
> *Proof.* If $DE \parallel AB$, corresponding angles are equal, so $\triangle CDE \sim \triangle CAB$. Every length (base and height) scales by $k = \frac{CD}{CA}$, so the area $\frac{1}{2}\,\text{base}\cdot\text{height}$ scales by $k^2$. In the figure $k = \frac{1}{2}$, so $\triangle CDE$ has a quarter of the area.

```plot
A = (0, 0)
B = (4, 0)
C = (1.6, 2.4)
D = (0.8, 1.2)
E = (2.8, 1.2)
polygon: A B C
line: D E, red
points: A B C D E
label: A, B, C, D, E
```

> [!IMPORTANT] Result 9. Angle bisector theorem: $\frac{BD}{DC} = \frac{AB}{AC}$
> *Proof.* Triangles $ABD$ and $ACD$ have the same height from $A$, so their areas are in the ratio $BD : DC$. Using $\text{Area} = \frac{1}{2}\cdot\text{side}\cdot AD\cdot\sin\frac{A}{2}$, the same areas are in the ratio $AB : AC$.

```plot
A = (1.3, 2.5)
B = (0, 0)
C = (4, 0)
D = (1.73, 0)
polygon: A B C
line: A D, blue
angle: A from B to D, blue
angle: A from D to C, blue
points: A B C D
label: A, B, C, D
```

> [!IMPORTANT] Result 10. The median to the hypotenuse is half the hypotenuse
> *Proof.* By the converse of the semicircle theorem, $C$ lies on the circle with diameter $AB$. Its centre is the midpoint $M$, so $MC = MA = MB$.

```plot
A = (-1.5, 0)
B = (1.5, 0)
C = (-0.75, 1.3)
M = (0, 0)
circle: M radius 1.5, blue, dashed
polygon: A B C
line: M C, red
right angle: C from A to B
points: A B C M
label: A left, B right, C above left, M below
```

> [!IMPORTANT] Result 11. Inradius: $r = \frac{\text{Area}}{s}$; for a right triangle $r = \frac{a + b - c}{2}$
> *Proof.* Joining $I$ to the vertices splits the triangle into three triangles of height $r$ on the three sides: Area $= \frac{1}{2}r(a + b + c) = rs$. In a right triangle the incircle cuts off a square of side $r$ at the right angle; equal tangents give legs $r + x$, $r + y$ and hypotenuse $x + y$, so $a + b - c = 2r$. In the figure: $6 + 8 - 10 = 4 = 2r$.

```plot
I = (2, 2)
polygon: (0, 0) (8, 0) (0, 6)
circle: I radius 2, blue
line: I (0, 2), dashed
line: I (2, 0), dashed
right angle: (0, 0) from (8, 0) to (0, 6)
points: I
text: (1, -0.5) "r", red
text: (5, -0.5) "x", red
text: (-0.5, 4) "y", red
label: I above right
```

> [!IMPORTANT] Result 12. Distance from $P(x_0, y_0)$ to $ax + by + c = 0$ is $\frac{|ax_0 + by_0 + c|}{\sqrt{a^2 + b^2}}$
> *Proof.* $(a, b)$ is perpendicular to the line. For any point $Q$ on the line, the distance is the length of the projection of $\overrightarrow{QP}$ onto $(a, b)$: $\frac{|a(x_0 - x_Q) + b(y_0 - y_Q)|}{\sqrt{a^2 + b^2}}$, and $ax_Q + by_Q = -c$.

```plot
P = (3, 3)
Q = foot of P on (0, 0.5) (5, 2)
axes: x "x", y "y"
line: (0, 0.5) (5, 2), blue, label "ax + by + c = 0" below
line: P Q, red, label "d" left
right angle: Q from P to (5, 2)
point: P, "P(x₀, y₀)" above
```

> [!IMPORTANT] Result 13. Tangent–chord angle equals the inscribed angle in the opposite segment
> *Proof.* Draw the diameter $AD$ from the point of contact $A$. The tangent is perpendicular to $AD$, so the tangent–chord angle is $90^\circ - \angle DAB$. In triangle $ADB$, $\angle ABD = 90^\circ$ (semicircle), so $\angle ADB = 90^\circ - \angle DAB$. And $\angle ADB = \angle ACB$ (same arc). So both equal $\theta$.

```plot
A = (0, -1)
B = (0.91, 0.42)
C = (-0.64, 0.77)
circle: (0, 0) radius 1
line: (-1.5, -1) (1.5, -1), blue
polygon: A B C
angle: C from A to B, red, label "θ"
angle: A from (1.5, -1) to B, red, label "θ"
points: A B C
label: A below, B above right, C above left
```

> [!IMPORTANT] Result 14. The centroid divides each median in the ratio 2 : 1
> *Proof.* Let medians $BE$ and $CF$ meet at $G$. $FE$ joins midpoints, so $FE \parallel BC$ and $FE = \frac{1}{2}BC$. Triangles $GFE$ and $GCB$ are similar (X-shape) with ratio $\frac{1}{2}$, so $GE = \frac{1}{2}GB$: $G$ is $\frac{2}{3}$ of the way along $BE$. The same holds for every median, so all three pass through $G$. Each of the 6 small triangles has equal area (equal bases, same height in pairs).

```plot
A = (1.3, 2.7)
B = (0, 0)
C = (3.2, 0)
G = (1.5, 0.9)
polygon: A B C
line: A (1.6, 0), blue
line: B (2.25, 1.35), blue
line: C (0.65, 1.35), blue
points: A B C G
text: (1.28, 1.8) "2", red
text: (1.43, 0.45) "1", red
caption: "The centroid cuts each median 2 : 1."
ticks: B (1.6, 0), (1.6, 0) C
label: A, B, C, G above right
```

> [!IMPORTANT] Result 15. Apollonius: $m_a^2 = \frac{2b^2 + 2c^2 - a^2}{4}$
> *Proof.* Let $M$ be the midpoint of $BC$ and $\phi = \angle AMB$. Cosine rule in $ABM$ and $ACM$: $c^2 = m^2 + \frac{a^2}{4} - am\cos\phi$ and $b^2 = m^2 + \frac{a^2}{4} + am\cos\phi$. Adding: $b^2 + c^2 = 2m^2 + \frac{a^2}{2}$.

> [!IMPORTANT] Result 16. Heron: Area $= \sqrt{s(s-a)(s-b)(s-c)}$
> *Proof.* Drop the altitude $h$ splitting $a$ into $x$ and $a - x$. From $c^2 - x^2 = b^2 - (a - x)^2$, $x = \frac{a^2 + c^2 - b^2}{2a}$. Then $16\,\text{Area}^2 = 4a^2h^2 = 4a^2c^2 - (a^2 + c^2 - b^2)^2$. Factor twice as a difference of squares: $(2ac - a^2 - c^2 + b^2)(2ac + a^2 + c^2 - b^2) = (b^2 - (a - c)^2)((a + c)^2 - b^2) = (b - a + c)(b + a - c)(a + c - b)(a + c + b) = 16(s - a)(s - c)(s - b)s$.

```plot
polygon: (1.8, 4) (0, 0) (5, 0)
line: (1.8, 4) (1.8, 0), red, dashed
right angle: (1.8, 0) from (5, 0) to (1.8, 4)
text: (2.05, 2) "h", red
length: (1.8, 4) (0, 0) "c", red
length: (1.8, 4) (5, 0) "b", red
length: (0, 0) (1.8, 0) "x", red
length: (1.8, 0) (5, 0) "a − x", red
```

> [!IMPORTANT] Result 17. Ptolemy: in cyclic $ABCD$, $AC \cdot BD = AB \cdot CD + AD \cdot BC$
> *Proof.* Choose $E$ on $AC$ with $\angle ABE = \angle DBC$. Then $\triangle ABE \sim \triangle DBC$ (also $\angle BAE = \angle BDC$, same arc), so $AE = \frac{AB\cdot CD}{BD}$. Also $\triangle BEC \sim \triangle BAD$ ($\angle EBC = \angle ABD$, $\angle BCE = \angle BDA$), so $EC = \frac{AD\cdot BC}{BD}$. Add: $AC = AE + EC$. Special case: an equilateral triangle $ABC$ with $P$ on arc $BC$ gives $PA = PB + PC$.

```plot
A = (-0.98, -0.17)
B = (0.17, -0.98)
C = (0.98, 0.17)
D = (-0.26, 0.97)
circle: (0, 0) radius 1
polygon: A B C D
line: A C, blue
line: B D, blue
points: A B C D
label: A left, B below, C right, D above
```

> [!IMPORTANT] Result 18. Angle between crossing chords = half the sum of the arcs
> *Proof.* Chords $AC$ and $BD$ cross at $X$. $\angle AXB$ is an exterior angle of triangle $BXC$, so $\angle AXB = \angle XBC + \angle XCB = \angle DBC + \angle ACB$. These inscribed angles are half of arcs $DC$ and $AB$, so $\angle AXB = \frac{1}{2}\left(\overset{\frown}{AB} + \overset{\frown}{CD}\right)$.

\newpage

## Worked examples {.band}

#### Example 1

```plot
place: right
A = (0, 16)
B = (16, 16)
C = (16, 0)
D = (0, 0)
O = (8, 6)
rect: D B
circle: O radius 10, blue
line: O (8, 16), red, dashed, label "r" right
line: O (8, 0), dashed, label "16 − r" right
line: O D, red, dashed
points: A B C D O
text: (4, -1.2) "8", red
label: A above left, B above right, C below right, D below left, O above right
```

$ABCD$ is a square of side 16. A circle passes through $C$ and $D$ and touches side $AB$. Find its radius.


> [!NOTE] Solution
> The centre $O$ is on the perpendicular bisector of $CD$, at distance $r$ from $AB$, so at height $16 - r$ above $CD$. In the right triangle with legs $8$ and $16 - r$ and hypotenuse $OD = r$: $(16 - r)^2 + 8^2 = r^2 \Rightarrow 320 = 32r \Rightarrow$ **r = 10**.

#### Example 2

```plot
place: right
A = (-5, 0)
B = (5, 0)
C = (-1.4, 4.8)
arc: (0, 0) radius 5, from 0° to 180°
polygon: A B C
right angle: C from A to B
points: A B C
label: A left, B right, C above
length: A C "6", red
length: A B "10" below, red
```

$AB$ is a diameter, $AB = 10$ and $AC = 6$. Find the area of triangle $ABC$.


> [!NOTE] Solution
> Angle in a semicircle: $\angle C = 90^\circ$, so $BC = \sqrt{100 - 36} = 8$. Area $\frac{1}{2}\cdot 6\cdot 8 =$ **24**.

#### Example 3

```plot
place: right
O = (0, 0)
P = (13, 0)
T = tangent from P to circle O radius 5
circle: O radius 5
line: O T, blue, label "5" left
line: T P, label "?" above
line: O P, blue, dashed, label "13" below
right angle: T from O to P
points: O T P
label: O left, T above right, P right
```

$P$ is 13 from the centre of a circle of radius 5, and $PT$ is a tangent. Find $PT$.


> [!NOTE] Solution
> $OT \perp PT$, so $PT = \sqrt{13^2 - 5^2} =$ **12**.

#### Example 4

```plot
place: right
A = (-8, 6)
B = (8, 6)
O = (0, 0)
circle: O radius 10
line: A B, label "16" above
line: O (0, 6), red, label "d" left
line: O B, blue, label "10" right
right angle: (0, 6) from O to B
points: O A B
label: A above left, B above right, O below
```

A chord of length 16 lies in a circle of radius 10. Find its distance $d$ from the centre.


> [!NOTE] Solution
> The perpendicular from $O$ bisects the chord: $d = \sqrt{10^2 - 8^2} =$ **6**.

#### Example 5

```plot
place: right
circle: (0, 0) radius 9
circle: (13, 0) radius 4
line: (3.46, 8.31) (14.54, 3.69), red, label "?" above
line: (0, 0) (3.46, 8.31), blue, label "9" left
line: (13, 0) (14.54, 3.69), blue, label "4" right
line: (0, 0) (13, 0), blue, dashed
points: (0, 0) (13, 0)
```

Circles of radii 9 and 4 touch externally. Find the length of their common external tangent (between the points of contact).


> [!NOTE] Solution
> Centres are $9 + 4 = 13$ apart. Slide the tangent down to the small centre: it makes a right triangle with hypotenuse 13 and leg $9 - 4 = 5$. Tangent $= \sqrt{169 - 25} =$ **12**. In general $2\sqrt{r_1 r_2}$.

#### Example 6

```plot
place: right
A = (0, 0)
B = (25, 0)
C = (9, 12)
H = (9, 0)
polygon: A B C
line: C H, red, label "h" right
right angle: H from B to C
right angle: C from A to B
points: A B C H
label: A, B, C, H below
length: A C "15", red
length: C B "20", red
```

Triangle $ABC$ has a right angle at $C$, $AC = 15$, $BC = 20$. Find the altitude $h = CH$.


> [!NOTE] Solution
> $AB = 25$. Two ways to write the area: $\frac{1}{2}\cdot 15\cdot 20 = \frac{1}{2}\cdot 25\cdot h \Rightarrow$ **h = 12**. (Also $AH = \frac{15^2}{25} = 9$, $HB = 16$.)

#### Example 7

```plot
place: right
B = (0, 0)
C = (10, 0)
D = (4, 0)
A = (2.75, sqrt(36 - 2.75^2))
polygon: A B C
line: A D, blue
angle: A from B to D, blue
angle: A from D to C, blue
points: A B C D
label: A, B, C, D below
length: A B "6", red
length: A C "9", red
length: B C "10", red
```

$AB = 6$, $AC = 9$, $BC = 10$ and $AD$ bisects angle $A$. Find $BD$.


> [!NOTE] Solution
> $BD : DC = 6 : 9 = 2 : 3$, so $BD = \frac{2}{5}\cdot 10 =$ **4**.

#### Example 8

```plot
place: right
A = (-0.91, -0.42)
B = (0.91, -0.42)
C = (0, 1)
O = (0, 0)
circle: O radius 1
line: C A
line: C B
line: O A, blue
line: O B, blue
angle: O from A to B, blue, label "130°"
angle: C from A to B, red, label "x"
points: A B C O
label: A below left, B below right, C above, O above
```

$O$ is the centre and $\angle AOB = 130^\circ$. Find the inscribed angle $x = \angle ACB$.


> [!NOTE] Solution
> Inscribed angle = half the central angle on the same arc: **65°**.

#### Example 9

```plot
place: right
A = (-0.82, -0.57)
B = (0.5, -0.87)
C = (0.91, 0.42)
D = (-0.42, 0.91)
circle: (0, 0) radius 1
polygon: A B C D
angle: B from A to C, blue, label "75°"
angle: D from A to C, red, label "x"
points: A B C D
label: A below left, B below right, C above right, D above left
```

$ABCD$ is cyclic and $\angle ABC = 75^\circ$. Find $x = \angle ADC$.


> [!NOTE] Solution
> Opposite angles of a cyclic quadrilateral add to 180°: **105°**.

#### Example 10

```plot
place: right
P = (0, 0)
A = 4 from P at 165°
B = 6 from P at -15°
C = 3 from P at 255°
D = 8 from P at 75°
circle: through A B C
line: A B
line: C D
points: A B C D P
label: A left, B below right, C below left, D above, P above left
length: P A "4" above, red
length: P B "6" above, red
length: P C "3" left, red
length: P D "?" left, red
```

Chords $AB$ and $CD$ meet at $P$ with $PA = 4$, $PB = 6$, $PC = 3$. Find $PD$.


> [!NOTE] Solution
> $PA \cdot PB = PC \cdot PD \Rightarrow 24 = 3\cdot PD \Rightarrow$ **PD = 8**.

#### Example 11

```plot
place: right
A = (0, 0)
B = (10, 0)
C = (10, 10)
D = (0, 10)
rect: A C, fill pale red
sector: A radius 10, from 0° to 90°, black, fill white
rect: A C
points: A B C D
label: A below left, B below right, C above right, D above left
length: A B "10" below, red
```

$ABCD$ is a square of side 10. A quarter circle centred at $A$ has radius 10. Find the shaded area.


> [!NOTE] Solution
> Square minus quarter circle: $100 - \frac{1}{4}\pi\cdot 100 = 100 - 25\pi \approx 21.5$.

#### Example 12

```plot
place: right
axes: x "x", y "y", numbers
squares: (0, 0) (9, 8)
polygon: (0, 0) (8, 2) (3, 7), black, fill pale red
point: (3, 7), "(3, 7)" above
point: (8, 2), "(8, 2)" right
point: (0, 0)
```

Find the area of the triangle with vertices $(0, 0)$, $(8, 2)$, $(3, 7)$.


> [!NOTE] Solution
> Shoelace: $\frac{1}{2}|8\cdot 7 - 3\cdot 2| = \frac{50}{2} =$ **25**. Check by boxing: $8 \times 7 = 56$ minus three right triangles $8 + 10.5 + 12.5 = 31$, leaving 25.

#### Example 13

```plot
place: right
polygon: (0, 0) (6, 0) (3, 5.2)
line: (3, 5.2) (3, 0), blue, dashed, label "3√3" right
right angle: (3, 0) from (6, 0) to (3, 5.2)
text: (3, -0.6) "6", red
ticks: (0, 0) (3, 5.2), (6, 0) (3, 5.2)
```

Find the height and area of an equilateral triangle with side 6.


> [!NOTE] Solution
> The height splits it into two 30-60-90 triangles with hypotenuse 6 and short leg 3, so $h = 3\sqrt{3}$. Area $\frac{1}{2}\cdot 6\cdot 3\sqrt{3} = 9\sqrt{3}$. In general $\frac{\sqrt{3}}{4}s^2$.

#### Example 14

```plot
place: right
A = (0, 1)
B = (-0.95, 0.31)
C = (-0.59, -0.81)
D = (0.59, -0.81)
E = (0.95, 0.31)
path: A C E B D A
angle: A from C to D, red
angle: B from D to E, red
angle: C from E to A, red
angle: D from A to B, red
angle: E from B to C, red
points: A B C D E
label: A above, B left, C below left, D below right, E right
```

Find the sum of the five marked tip angles of the star.


> [!NOTE] Solution
> Each tip triangle's base angles are exterior angles of small triangles, so each equals the sum of two other tip angles. The five tips collapse into the three angles of one triangle: **180°**. This works for any five-pointed star, regular or not.

#### Example 15

```plot
place: right
A = (0, -1)
B = (0.91, 0.42)
C = (-0.64, 0.77)
circle: (0, 0) radius 1
line: (-1.5, -1) (1.5, -1), blue
polygon: A B C
angle: C from A to B, red, label "x"
angle: A from (1.5, -1) to B, red, label "40°"
points: A B C
label: A below, B above right, C above left
```

The line is tangent to the circle at $A$, and the angle between the tangent and chord $AB$ is 40°. Find $x = \angle ACB$.


> [!NOTE] Solution
> Tangent–chord angle = inscribed angle in the opposite segment: **x = 40°**.

#### Example 16

```plot
place: right
A = (1.3, 2.7)
B = (0, 0)
C = (3.2, 0)
G = (1.5, 0.9)
fill: G B C, pale red
polygon: A B C
line: A (1.6, 0), blue
line: B (2.25, 1.35), blue
line: C (0.65, 1.35), blue
points: A B C G
label: A, B, C, G above right
```

$G$ is the centroid of triangle $ABC$, whose area is 54. Find the area of triangle $GBC$.


> [!NOTE] Solution
> The medians cut $ABC$ into 6 equal triangles, and $GBC$ is two of them: $\frac{1}{3}\cdot 54 =$ **18**. (Or: $G$ is a third of the way up from $BC$, so the height is a third.)

#### Example 17

```plot
place: right
A = (0.6, 3)
B = (0, 0)
C = (5, 0)
D = (2, 0)
fill: A B D, pale red
polygon: A B C
line: A D
points: A B C D
text: (1, -0.55) "2", red
text: (3.5, -0.55) "3", red
label: A, B, C, D
```

$BD : DC = 2 : 3$ and the area of triangle $ABC$ is 40. Find the shaded area $ABD$.


> [!NOTE] Solution
> Same height from $A$: $\frac{2}{5}\cdot 40 =$ **16**.

#### Example 18

```plot
place: right
polygon: (0, 0) (6, 0) (3, 4)
line: (3, 4) (3, 0), blue, dashed
right angle: (3, 0) from (6, 0) to (3, 4)
text: (3, -0.55) "6", red
length: (0, 0) (3, 4) "5", red
length: (6, 0) (3, 4) "5", red
```

Find the area of a triangle with sides 5, 5, 6, first with Heron and then with the height.


> [!NOTE] Solution
> Heron: $s = 8$, $\sqrt{8\cdot 3\cdot 3\cdot 2} = \sqrt{144} = 12$. Height: the altitude to 6 bisects it, $\sqrt{25 - 9} = 4$, area $\frac{1}{2}\cdot 6\cdot 4 =$ **12**.

#### Example 19

```plot
place: right
A = (0, 0)
B = (2.5, 4.33)
C = (8, 0)
polygon: A B C
angle: A from C to B, blue, label "60°"
text: (4, -0.7) "8", red
points: A B C
label: A, B, C
length: A B "5", red
length: B C "?", red
```

$AB = 5$, $AC = 8$ and $\angle A = 60^\circ$. Find $BC$.


> [!NOTE] Solution
> Cosine rule: $BC^2 = 25 + 64 - 2\cdot 5\cdot 8\cdot\frac{1}{2} = 49$. **BC = 7**. Without the cosine rule: drop the perpendicular from $B$; it lands 2.5 from $A$ at height $\frac{5\sqrt{3}}{2}$, so $BC^2 = 5.5^2 + \frac{75}{4} = 49$.

#### Example 20

```plot
place: right
A = (0, 1)
B = (-0.87, -0.5)
C = (0.87, -0.5)
P = (-0.34, -0.94)
circle: (0, 0) radius 1
polygon: A B C
line: P A, red
line: P B, blue, label "3" left
line: P C, blue, label "5" below
points: A B C P
label: A above, B below left, C below right, P below
```

Equilateral triangle $ABC$ is inscribed in a circle, and $P$ is on arc $BC$ with $PB = 3$, $PC = 5$. Find $PA$.


> [!NOTE] Solution
> Ptolemy on cyclic $ABPC$: $PA\cdot BC = PB\cdot AC + PC\cdot AB$. All sides of the triangle are equal, so $PA = PB + PC =$ **8**.

\newpage

## Exam-style practice (Section A) {.band}

24 problems, easy to hard: 13 easy, 7 medium, 4 hard.

#### P1 [EASY]{.green}

```plot
place: right
axes: x "x", y "y", numbers
squares: (0, 0) (13, 7)
polygon: (1, 2) (4, 6) (12, 0)
right angle: (4, 6) from (1, 2) to (12, 0)
point: (1, 2), "A(1, 2)" left
point: (4, 6), "B(4, 6)" above
point: (12, 0), "C(x, 0)" above
```

In the figure, $\angle ABC = 90^\circ$. Find $x$.


::: grid
- **A.** −4
- **B.** 8
- **C.** 10
- **D.** 12
- **E.** None of the above
:::

#### P2 [EASY]{.green}

```plot
place: right
A = (0, 3)
C = (0, 0)
B = (4, 3)
D = (4, 0)
E = meet A at -50°, C at 70°
line: A B
line: C D
line: A E
line: E C
angle: A from B to E, blue, label "50°"
angle: C from D to E, blue, label "70°"
angle: E from A to C, red, label "x"
points: A B C D E
label: A above, B above, C below, D below, E right
```

$AB \parallel CD$, $\angle BAE = 50^\circ$ and $\angle DCE = 70^\circ$. Find $x = \angle AEC$.


::: grid
- **A.** 50°
- **B.** 70°
- **C.** 110°
- **D.** 120°
- **E.** None of the above
:::

#### P3 [EASY]{.green}

```plot
place: right
P = (0, 0)
A = (-4, 0)
B = (-16, 0)
O = (-10, -3)
S, T = tangents from P to circle O through A
circle: O through A
line: P B
line: P T
points: P A B T
label: P right, T below right, A above, B above left
length: P A "4" below, red
length: A B "12" above, red
length: P T "?", red
```

$PT$ is a tangent, $PA = 4$ and $AB = 12$. Find $PT$.


::: grid
- **A.** 6
- **B.** 8
- **C.** $4\sqrt{3}$
- **D.** 10
- **E.** None of the above
:::

#### P4 [EASY]{.green}

```plot
place: right
A = (-6.5, 0)
B = (6.5, 0)
C = (-4.58, 4.62)
circle: (0, 0) radius 6.5
polygon: A B C
right angle: C from A to B
points: A B C
text: (0, -0.8) "13", red
label: A left, B right, C above left
length: A C "5", red
```

$AB = 13$ is a diameter and $AC = 5$. Find the area of triangle $ABC$.


::: grid
- **A.** 30
- **B.** 32.5
- **C.** 60
- **D.** 65
- **E.** None of the above
:::

#### P5 [EASY]{.green}

```plot
place: right
O = (0, 0)
sector: O radius 6, from 0° to 60°, black, fill pale red
angle: O from (6, 0) to (3, 5.2), blue, label "60°"
points: O
label: O below left
length: O (6, 0) "6" below, red
```

Find the area of the shaded sector (radius 6, angle 60°).


::: grid
- **A.** $3\pi$
- **B.** $6\pi$
- **C.** $9\pi$
- **D.** $12\pi$
- **E.** None of the above
:::

#### P6 [EASY]{.green}

```plot
place: right
polygon: (0, 0) (14, 0) (11, 5) (3, 5)
line: (1.5, 2.5) (12.5, 2.5), red, dashed, label "?" above
text: (7, 5.6) "8", red
text: (7, -0.7) "14", red
ticks: (0, 0) (1.5, 2.5), (1.5, 2.5) (3, 5)
ticks: (14, 0) (12.5, 2.5), (12.5, 2.5) (11, 5), 2
```

The red segment joins the midpoints of the legs of a trapezium with parallel sides 8 and 14. Find its length.


::: grid
- **A.** 10
- **B.** 11
- **C.** 12
- **D.** 22
- **E.** None of the above
:::

#### P7 [EASY]{.green}

```plot
place: right
A = (-0.82, -0.57)
B = (-0.5, 0.87)
C = (0.5, 0.87)
D = (0.82, -0.57)
circle: (0, 0) radius 1
line: B A
line: B D
line: C A
line: C D
angle: B from A to D, blue, label "35°"
angle: C from A to D, red, label "?"
points: A B C D
label: A below left, B above left, C above right, D below right
```

$\angle ABD = 35^\circ$. Find $\angle ACD$.


::: grid
- **A.** 35°
- **B.** 55°
- **C.** 70°
- **D.** 145°
- **E.** None of the above
:::

#### P8 [EASY]{.green}

```plot
place: right
rect: (0, 0) (4, 4), fill pale red
sector: (2, 0) radius 2, from 0° to 180°, black, fill white
rect: (0, 0) (4, 4)
length: (0, 0) (4, 0) "4" below, red
```

A semicircle sits inside a square of side 4 on its bottom side. Find the shaded area.


::: grid
- **A.** $16 - 2\pi$
- **B.** $16 - 4\pi$
- **C.** $8 - \pi$
- **D.** $16 - \pi$
- **E.** None of the above
:::

#### P9 [EASY]{.green}

```plot
place: right
A = (2, 4.5)
B = (0, 0)
C = (6, 0)
D = (1.33, 3)
E = (3.33, 3)
polygon: A B C
line: D E, red, label "4" below
points: A B C D E
text: (3, -0.55) "?", red
label: A, B, C, D left, E right
length: A D "3", red
length: D B "6", red
```

$DE \parallel BC$, $AD = 3$, $DB = 6$, $DE = 4$. Find $BC$.


::: grid
- **A.** 8
- **B.** 10
- **C.** 12
- **D.** 18
- **E.** None of the above
:::

#### P10 [EASY]{.green}

What is the sum of the coordinates of the midpoint of $(-3, 5)$ and $(7, -1)$?

::: grid
- **A.** 2
- **B.** 3
- **C.** 4
- **D.** 6
- **E.** None of the above
:::

#### P11 [EASY]{.green}

```plot
place: right
polygon: (-12, 0) (0, 5) (12, 0) (0, -5)
line: (-12, 0) (12, 0), blue, dashed
line: (0, 5) (0, -5), blue, dashed
right angle: (0, 0) from (12, 0) to (0, 5)
text: (6, 0.9) "24", blue
text: (1.2, -2.5) "10", blue
length: (-12, 0) (0, 5) "?", red
```

A rhombus has diagonals 10 and 24. Find its side.


::: grid
- **A.** 12
- **B.** 13
- **C.** 17
- **D.** 26
- **E.** None of the above
:::

#### P12 [EASY]{.green}

```plot
place: right
A = (0, 0)
B = (4, 0)
C = meet A at 40°, B at 115°
polygon: A B C
line: B (6, 0)
angle: A from B to C, blue, label "40°"
angle: C from A to B, blue, label "75°"
angle: B from (6, 0) to C, red, label "?"
points: A B C
label: A, B below, C above
```

Find the exterior angle marked ?.


::: grid
- **A.** 105°
- **B.** 115°
- **C.** 125°
- **D.** 140°
- **E.** None of the above
:::

#### P13 [EASY]{.green}

```plot
place: right
axes: x "x", y "y", numbers
squares: (0, 0) (8, 10)
polygon: (1, 1) (7, 1) (4, 9), black, fill pale red
point: (1, 1), "(1, 1)" left
point: (7, 1), "(7, 1)" right
point: (4, 9), "(4, 9)" above
```

Find the area of the shaded triangle.


::: grid
- **A.** 18
- **B.** 24
- **C.** 27
- **D.** 48
- **E.** None of the above
:::

#### P14 [MEDIUM]{.orange}

```plot
place: right
line: (-3, -3) (-3, 3), pale grey
line: (-3, -3) (3, -3), pale grey
line: (-2, -3) (-2, 3), pale grey
line: (-3, -2) (3, -2), pale grey
line: (-1, -3) (-1, 3), pale grey
line: (-3, -1) (3, -1), pale grey
line: (0, -3) (0, 3), pale grey
line: (-3, 0) (3, 0), pale grey
line: (1, -3) (1, 3), pale grey
line: (-3, 1) (3, 1), pale grey
line: (2, -3) (2, 3), pale grey
line: (-3, 2) (3, 2), pale grey
line: (3, -3) (3, 3), pale grey
line: (-3, 3) (3, 3), pale grey
circle: (0, 0) radius 3, red
grid: (-2, -2) to (2, 2), every 1
```

How many lattice points (dots) lie strictly inside the circle $x^2 + y^2 = 9$?


::: grid
- **A.** 21
- **B.** 25
- **C.** 29
- **D.** 37
- **E.** None of the above
:::

#### P15 [MEDIUM]{.orange}

```plot
place: right
A = (2, 5.49)
B = (0, 0)
C = (4, 0)
polygon: A B C
line: C (6, 0)
angle: B from C to A, red, label "x"
angle: C from A to B, blue, label "70°"
angle: C from (6, 0) to A, red, label "y"
points: A B C
ticks: A B, A C
label: A, B below left, C below
```

$AB = AC$ and $\angle ACB = 70^\circ$. Find $x + y$, where $x = \angle ABC$ and $y$ is the exterior angle at $C$.


::: grid
- **A.** 140°
- **B.** 170°
- **C.** 180°
- **D.** 210°
- **E.** None of the above
:::

#### P16 [MEDIUM]{.orange}

```plot
place: right
polygon: (4, 0) (2, 3.46) (-2, 3.46) (-4, 0) (-2, -3.46) (2, -3.46)
line: (4, 0) (-4, 0), blue, dashed
line: (2, 3.46) (-2, -3.46), blue, dashed
line: (-2, 3.46) (2, -3.46), blue, dashed
text: (0, -4.1) "4", red
```

Find the area of the regular hexagon with side 4.


::: grid
- **A.** $16\sqrt{3}$
- **B.** $24\sqrt{3}$
- **C.** $32\sqrt{3}$
- **D.** 48
- **E.** None of the above
:::

#### P17 [MEDIUM]{.orange}

```plot
place: right
M = (12, 3.5)
polygon: (0, 7) (24, 0) (0, 0)
line: (0, 0) M, red
right angle: (0, 0) from (24, 0) to (0, 7)
points: M
text: (-1, 3.5) "7", red
text: (12, -1.2) "24", red
label: M above
```

Find the length of the median $AM$ to the hypotenuse.


::: grid
- **A.** 12
- **B.** 12.5
- **C.** 13
- **D.** 25
- **E.** None of the above
:::

#### P18 [MEDIUM]{.orange}

```plot
place: right
O = (0, 0)
A = 1 from O at 150°
B = 1 from O at 70°
C = 1 from O at -20°
D = 1 from O at -60°
X = meet A C, B D
circle: O radius 1
arc: O from B to A, blue, thick, "80°"
arc: O from D to C, blue, thick, "40°"
line: A C
line: B D
angle: X from A to B, red, label "?"
points: A B C D
label: A above left, B above, C right, D below right
```

Arcs $AB$ and $CD$ measure 80° and 40°. Find the marked angle between the chords.


::: grid
- **A.** 40°
- **B.** 60°
- **C.** 80°
- **D.** 120°
- **E.** None of the above
:::

#### P19 [MEDIUM]{.orange}

```plot
place: right
circle: (0, 0) radius 7.07, fill pale blue
circle: (0, 0) radius 5, fill pale red
rect: (-5, -5) (5, 5)
text: (0, -4.4) "10", red
```

A circle is inscribed in a square of side 10 and another circumscribed about it. What is the ratio of the larger circle's area to the smaller's?


::: grid
- **A.** $\sqrt{2}$
- **B.** 2
- **C.** $2\sqrt{2}$
- **D.** 4
- **E.** None of the above
:::

#### P20 [MEDIUM]{.orange}

```plot
place: right
polygon: (0, 0) (8.66, 0) (8.66, 5)
right angle: (8.66, 0) from (0, 0) to (8.66, 5)
angle: (0, 0) from (8.66, 0) to (8.66, 5), blue, label "30°"
length: (0, 0) (8.66, 5) "10", red
```

A right triangle has hypotenuse 10 and a 30° angle. Find its area.


::: grid
- **A.** 25
- **B.** $\frac{25\sqrt{3}}{2}$
- **C.** $25\sqrt{3}$
- **D.** 50
- **E.** None of the above
:::

#### P21 [HARD]{.red}

```plot
place: right
polygon: (0, 20) (21, 0) (0, 0)
circle: (6, 6) radius 6, blue
right angle: (0, 0) from (21, 0) to (0, 20)
text: (-1.3, 10) "20", red
text: (10.5, -1.3) "21", red
length: (0, 20) (21, 0) "29", red
```

Find the radius of the inscribed circle.


::: grid
- **A.** 5
- **B.** 6
- **C.** 7
- **D.** 8
- **E.** None of the above
:::

#### P22 [HARD]{.red}

```plot
place: right
A = (0, 12)
B = (12, 12)
C = (12, 0)
D = (0, 0)
E = (4, 0)
F = (12, -24)
rect: D B
line: A F, blue
line: C F, dotted
points: A B C D E F
text: (-1.2, 6) "12", red
text: (2, -1.5) "4", red
label: A above left, B above right, C above right, D below left, E below, F right
```

$ABCD$ is a square of side 12 and $DE = 4$. Line $AE$ meets line $BC$ at $F$. Find $CF$.


::: grid
- **A.** 16
- **B.** 18
- **C.** 24
- **D.** 36
- **E.** None of the above
:::

#### P23 [HARD]{.red}

```plot
place: right
circle: (0, 0) radius 10, fill pale red
circle: (0, 0) radius 6, fill white
line: (-8, 6) (8, 6), red, label "16" above
line: (0, 0) (0, 6), blue, dashed
right angle: (0, 6) from (0, 0) to (8, 6)
```

A chord of the larger circle, of length 16, touches the smaller circle. Find the shaded area between the circles.


::: grid
- **A.** $36\pi$
- **B.** $64\pi$
- **C.** $100\pi$
- **D.** $128\pi$
- **E.** None of the above
:::

#### P24 [HARD]{.red}

```plot
place: right
O = (0, 0)
P = (12, 0)
A = (3, 5.2)
B = (3, -5.2)
circle: O radius 6
line: P A
line: P B
line: O A, blue, label "6" left
line: O B, blue
right angle: A from O to P
right angle: B from O to P
angle: P from A to B, blue, label "60°"
points: O P A B
label: O left, P right, A above right, B below right
```

$PA$ and $PB$ are tangents with $\angle APB = 60^\circ$, radius 6. Find $PA$.


::: grid
- **A.** 6
- **B.** $6\sqrt{2}$
- **C.** $6\sqrt{3}$
- **D.** 12
- **E.** None of the above
:::

\newpage

## Challenge (Section B style) {.band}

24 problems, easy to hard: 8 easy, 8 medium, 8 hard.

#### C1 [EASY]{.green}

```plot
place: right
A = (0, 0)
B = (12, 0)
C = (12, 12)
D = (0, 12)
E = (6, 0)
F = (4, 4)
fill: A E F, pale red
rect: A C
line: A C
line: D E, blue
points: A B C D E F
text: (13, 6) "12", red
ticks: A E, E B
label: A below left, B below right, C above right, D above left, E below, F right
```

$ABCD$ is a square of side 12 and $E$ is the midpoint of $AB$. $DE$ meets diagonal $AC$ at $F$. Find the area of triangle $AEF$.


Answer: ________

#### C2 [EASY]{.green}

```plot
place: right
A = (0, 20)
B = (21, 0)
C = (0, 0)
polygon: A B C
circle: (6, 6) radius 6, blue, fill pale blue
right angle: C from B to A
points: (6, 6)
text: (-1.3, 10) "20", red
text: (10.5, -1.3) "21", red
label: A, B, C
```

A right triangle has legs 20 and 21. Find the radius of its inscribed circle.


Answer: ________

#### C3 [EASY]{.green}

```plot
place: right
A = (0, 12)
B = (-5, 0)
C = (5, 0)
O = centre of A B C
circle: through A B C, blue
polygon: A B C
points: A B C
point: O, red, "O" right
label: A above, B below left, C below right
length: A B "13", red
length: A C "13", red
length: B C "10" below, red
```

Triangle $ABC$ has $AB = AC = 13$ and $BC = 10$. If $R$ is the radius of its circumscribed circle, find $24R$.


Answer: ________

#### C4 [EASY]{.green}

```plot
place: right
circle: (0, 0) radius 12.65, fill pale blue
circle: (0, 0) radius 4, fill white
line: (-12, 4) (12, 4), red, label "24" above
points: (0, 0) (0, 4)
```

Two circles have the same centre. A chord of the larger circle of length 24 touches the smaller circle. The area of the ring between them is $k\pi$. Find $k$.


Answer: ________

#### C5 [EASY]{.green}

```plot
place: right
A = (0, 6)
B = (-5.2, 3)
C = (-5.2, -3)
D = (0, -6)
E = (5.2, -3)
F = (5.2, 3)
polygon: A C E, black, fill pale red
polygon: A B C D E F
points: A B C D E F
label: A above, B above left, C below left, D below, E below right, F above right
length: A B "6" above left, red
```

$ABCDEF$ is a regular hexagon of side 6. The area of triangle $ACE$ is $k\sqrt{3}$. Find $k$.


Answer: ________

#### C6 [EASY]{.green}

```plot
place: right
I = (2, 2)
A = (0, 5)
B = (12, 0)
C = (0, 0)
polygon: A B C
circle: I radius 2, blue, fill pale blue
line: I (6, 2.5), red, dashed
right angle: C from B to A
points: I C A B
point: (6, 2.5), red, "O" above
text: (-0.8, 2.5) "5", red
text: (6, -0.8) "12", red
label: I above left, A, B, C
```

A right triangle has sides 5, 12 and 13. $O$ and $I$ are the centres of its circumscribed and inscribed circles. Find $4\cdot OI^2$.


Answer: ________

#### C7 [EASY]{.green}

```plot
place: right
polygon: (0, 0) (18, 0) (13, 12) (5, 12), black, fill pale blue
line: (5, 12) (5, 0), blue, dashed
text: (9, 12.9) "8", red
text: (9, -1.2) "18", red
length: (0, 0) (5, 12) "13", red
length: (18, 0) (13, 12) "13", red
```

An isosceles trapezium has parallel sides 18 and 8 and two legs of length 13. Find its area.


Answer: ________

#### C8 [EASY]{.green}

```plot
place: right
O = (0, 0)
P = (13, 0)
S, T = tangents from P to circle O radius 5
polygon: O S P T, red, fill pale red
circle: O radius 5
line: O P, blue, dashed, label "13" below
line: O S, blue, label "5" left
right angle: S from O to P
right angle: T from O to P
points: O P S T
label: O left, P right, S above right, T below right
```

$P$ is 13 units from the centre $O$ of a circle of radius 5. The tangents from $P$ touch the circle at $S$ and $T$. Find the area of quadrilateral $OSPT$.


Answer: ________

#### C9 [MEDIUM]{.orange}

```plot
place: right
A = (5, 12)
B = (0, 0)
C = (14, 0)
D = (5, 0)
M = (7, 0)
fill: A D M, pale red
polygon: A B C
line: A D
line: A M, red
right angle: D from C to A
points: A B C D M
text: (10.5, -1) "14", red
label: A, B, C, D below left, M below right
length: A B "13", red
length: A C "15", red
```

In triangle $ABC$, $AB = 13$, $BC = 14$, $CA = 15$. $AD$ is the altitude and $AM$ the median from $A$. Find the area of triangle $ADM$.


Answer: ________

#### C10 [MEDIUM]{.orange}

```plot
place: right
A = (0, 0)
B = (8, 0)
C = (8, 8)
D = (0, 8)
E = (4, 8)
rect: A C
circle: (4, 3) radius 5, blue
points: A B C D E
point: (4, 3), red, "O" right
text: (4, -0.7) "8", red
label: A below left, B below right, C above right, D above left, E above
```

$ABCD$ is a square of side 8 and $E$ is the midpoint of $CD$. A circle passes through $A$, $B$ and $E$. Find the square of its radius.


Answer: ________

#### C11 [MEDIUM]{.orange}

```plot
place: right
B = (0, 0)
C = (10, 0)
A = (5, 5 tan(72°))
D = meet B at 36°, A C
polygon: A B C
line: B D, red
angle: A from B to C, blue, label "36°"
points: A B C D
label: A, B, C, D right
length: B C "10" below, red
```

In triangle $ABC$, $AB = AC$ and $\angle A = 36^\circ$. The bisector of angle $B$ meets $AC$ at $D$. If $BC = 10$, find $AD$.


Answer: ________

#### C12 [MEDIUM]{.orange}

```plot
place: right
A = (0, 0)
B = (25, 0)
C = (25, 12)
D = (0, 12)
E = (9, 12)
rect: A C
polygon: A B E, black, fill pale blue
right angle: E from A to B
points: A B C D E
text: (12.5, -1.4) "25", red
text: (26.4, 6) "12", red
label: A below left, B below right, C above right, D above left, E above
```

Rectangle $ABCD$ has $AB = 25$ and $BC = 12$. Point $E$ on $CD$ satisfies $\angle AEB = 90^\circ$. Find $AE + BE$.


Answer: ________

#### C13 [MEDIUM]{.orange}

```plot
place: right
P = (0, 0)
A = (-4, 0)
B = (6, 0)
C = (0, 3)
D = (0, -8)
circle: through A B C
line: A B
line: C D
right angle: P from B to C
points: P A B C D
label: A above left, B above right, C above, D below, P below left
length: P A "4" above, red
length: P B "6" above, red
length: P C "3" right, red
```

Chords $AB$ and $CD$ of a circle are perpendicular and meet at $P$, with $AP = 4$, $PB = 6$ and $CP = 3$. If $r$ is the radius, find $4r^2$.


Answer: ________

#### C14 [MEDIUM]{.orange}

```plot
place: right
A = (0, 0)
B = (6, 0)
C = (2, 5)
D = (2, 0)
E = (4.67, 1.67)
F = (1.33, 3.33)
polygon: D E F, black, fill pale red
polygon: A B C
points: A B C D E F
label: A, B, C, D below, E right, F left
```

Triangle $ABC$ has area 60. $D$, $E$, $F$ lie on $AB$, $BC$, $CA$ with $AD : DB = BE : EC = CF : FA = 1 : 2$. Find the area of triangle $DEF$.


Answer: ________

#### C15 [MEDIUM]{.orange}

An ant walks on the surface of a closed $3 \times 4 \times 5$ box from one corner to the opposite corner. If $d$ is the length of the shortest path, find $d^2$.

Answer: ________

#### C16 [MEDIUM]{.orange}

```plot
place: right
A = (0, 6)
B = (8, 0)
C = (0, 0)
polygon: A B C
circle: (2, 2) radius 2, blue, fill pale blue
right angle: C from B to A
point: (3.2, 3.6), red
label: A, B, C
length: A (3.2, 3.6) "4", red
length: (3.2, 3.6) B "6", red
```

The circle inscribed in a right triangle touches the hypotenuse at a point that divides it into segments 4 and 6. Find the area of the triangle.


Answer: ________

#### C17 [HARD]{.red}

```plot
place: right
A = (0, 0)
B = (12, 0)
C = (12, 12)
D = (0, 12)
E = (12, 4)
F = (6, 12)
polygon: A E F, black, fill pale red
rect: A C
angle: A from E to F, blue, label "45°"
points: A B C D E F
text: (6, -1.1) "12", red
text: (13, 2) "4", red
label: A below left, B below right, C above right, D above left, E above right, F above
```

$ABCD$ is a square of side 12. $E$ is on $BC$ with $BE = 4$, and $F$ is on $CD$ with $\angle EAF = 45^\circ$. Find $DF$.


Answer: ________

#### C18 [HARD]{.red}

```plot
place: right
A = (0, 0)
B = (7, 0)
C = (4, 6.93)
polygon: A B C
angle: A from B to C, blue, label "60°"
points: A B C
text: (3.5, -0.8) "7", red
label: A, B, C
length: A C "8", red
```

In triangle $ABC$, $AB = 7$, $AC = 8$ and $\angle A = 60^\circ$. If $R$ is the radius of its circumscribed circle, find $R^2$.


Answer: ________

#### C19 [HARD]{.red}

```plot
place: right
A = (0, 1)
B = (-0.87, -0.5)
C = (0.87, -0.5)
P = (-0.26, -0.97)
circle: (0, 0) radius 1
polygon: A B C
line: P A, red
line: P B, blue, label "3" left
line: P C, blue, label "5" below
points: A B C P
label: A above, B below left, C below right, P below
```

Equilateral triangle $ABC$ is inscribed in a circle. Point $P$ lies on the arc $BC$ not containing $A$, with $PB = 3$ and $PC = 5$. Find $PA$.


Answer: ________

#### C20 [HARD]{.red}

```plot
place: right
circle: (0, 4) radius 3, fill pale blue
circle: (3, 0) radius 2, fill pale blue
circle: (0, 0) radius 1, fill pale blue
polygon: (0, 0) (3, 0) (0, 4), blue, dashed
circle: (1, 1) radius 1, red
points: (0, 0) (3, 0) (0, 4)
text: (-0.3, -0.35) "1", bold
text: (3.35, -0.35) "2", bold
text: (-0.35, 4.35) "3", bold
```

Three circles with radii 1, 2 and 3 touch each other from outside. Find the radius of the circle that passes through the three points where they touch.


Answer: ________

#### C21 [HARD]{.red}

```plot
place: right
O = (0, 0)
arc: O radius 10, from 0° to 180°
line: (-10, 0) (10, 0)
rect: (-sqrt(80)/2, 0) (sqrt(80)/2, sqrt(80)), black, fill pale red
points: O
label: O below
length: O (-10, 0) "10" below, red
```

A square stands with its base on the diameter of a semicircle of radius 10, and its top two corners on the arc. Find the area of the square.


Answer: ________

#### C22 [HARD]{.red}

```plot
place: right
B = (-1, 0)
C = (1, 0)
A = (0, tan(80°))
D = meet B at 60°, A C
E = meet C at 130°, A B
polygon: A B C
line: B D, blue
line: C E, blue
line: E D, red
angle: A from B to C, blue, label "20°"
angle: C from B to E, blue, label "50°"
angle: B from C to D, blue, label "60°"
points: A B C D E
label: A, B, C, D right, E left
```

In triangle $ABC$, $AB = AC$ and $\angle A = 20^\circ$. $D$ is on $AC$ with $\angle DBC = 60^\circ$, and $E$ is on $AB$ with $\angle ECB = 50^\circ$. Find $\angle EDB$ in degrees.


Answer: ________

#### C23 [HARD]{.red}

A triangle has medians of lengths 9, 12 and 15. Find its area.

Answer: ________

#### C24 [HARD]{.red}

```plot
place: right
A = (0, 5)
B = (-12, 0)
C = (0, -16)
D = (12, 0)
polygon: A B C D, black, fill pale blue
line: B D, blue, dashed
line: A C, blue, dashed
points: A B C D
text: (6, 1) "24", blue
label: A above, B left, C below, D right
length: A B "13", red
length: B C "20", red
```

Kite $ABCD$ has $AB = AD = 13$, $CB = CD = 20$ and diagonal $BD = 24$. Find its area.


Answer: ________

## Tips and tricks {.band}

- Redraw every diagram large and roughly to scale; mark all given lengths and angles before thinking.
- In a square or rectangle, label the side and look for two similar right triangles first.
- Any radius drawn to a tangent point or to the end of a chord creates a right triangle. Draw it.
- Two chords crossing, or a tangent and a secant from one point: think power of a point.
- Shaded area = big shape minus small shapes. Look for the subtraction, not a direct formula.
- If two angles of a trapezium add to 90°, extend the legs. If a triangle has 120° or 60°, drop a perpendicular to make 30-60-90 triangles.
- Coordinates are a safe fallback for squares and rectangles: put a corner at the origin and compute.
