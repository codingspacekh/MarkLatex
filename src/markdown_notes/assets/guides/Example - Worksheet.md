---
title: Worksheet 3: Quadratics
header: Grade 10 Mathematics | **Worksheet 3: Quadratics** | {date}
footer: Name: .............................. | | Page {page} of {pages}
first-header: **Example High School** | | Term 2
header-rule: double
header-color: blue
---

# Worksheet 3: Quadratics {.center}

::: frame blue
| | |
|:---|:---|
| **Name:** .............................. | **Class:** .......... |
| **Date:** .............................. | **Mark:** ......... / 30 |
:::

::: small
Answer every question in the space given. Show your working: a right answer without working may not get every mark. Calculators are allowed.
:::

## Part A: Solving {.band .blue}

I. Solve each equation. [EASY]{.green} [6 marks]{.grey}
   a) $x^2 - 9 = 0$
   b) $x^2 - 5x + 6 = 0$
   c) $2x^2 + 3x - 2 = 0$
II. Use the formula below to solve $x^2 - 4x + 1 = 0$. Give your answers to 2 decimal places. [4 marks]{.grey}

    $$
    x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}
    $$

III. For which values of $k$ does $x^2 + kx + 9 = 0$ have two equal roots? [MEDIUM]{.orange} [3 marks]{.grey}

## Part B: Graphs {.band .blue}

IV. The graph shows $y = x^2 - 4x + 3$. [MEDIUM]{.orange} [6 marks]{.grey}

    ```plot
    place: right
    axes: x "x", y "y", numbers, x from -1 to 5, y from -2 to 6
    curve: y = x^2 - 4x + 3 for x from -0.6 to 4.6, blue
    point: (2, -1), label "V" below
    ```

    a) Read off the roots of $x^2 - 4x + 3 = 0$.
    b) Write down the coordinates of the vertex $V$.
    c) Write $x^2 - 4x + 3$ in the form $(x - p)^2 + q$.
    d) For which values of $x$ is $x^2 - 4x + 3 < 0$?

V. Which is the line of symmetry of $y = x^2 - 6x + 1$? [2 marks]{.grey}

::: grid
- **A.** $x = -3$
- **B.** $x = 3$
- **C.** $x = 6$
- **D.** $x = 1$
:::

## Part C: Problem solving {.band .blue}

VI. A rectangle is 3 cm longer than it is wide, and its area is 40 cm². [HARD]{.red} [9 marks]{.grey}

    ```plot
    place: right 30%
    A = (0, 0)
    B = (5, 0)
    C = (5, 3)
    D = (0, 3)
    polygon: A B C D, green, hatched
    length: A B "w + 3"
    length: D A "w"
    text: (2.5, 1.5) "40 cm²", bold
    ```

    a) Show that its width $w$ satisfies $w^2 + 3w - 40 = 0$.
    b) Find its width and its length.
    c) Find the length of its diagonal, to 1 decimal place.

> [!TIP] Check your answers
> Put each root back into its equation: both sides must be equal.

\newpage

## Answers {.center .underline}

I. a) $x = 3$ or $x = -3$
   b) $(x - 2)(x - 3) = 0$, so $x = 2$ or $x = 3$
   c) $(2x - 1)(x + 2) = 0$, so $x = \frac{1}{2}$ or $x = -2$
II. $a = 1$, $b = -4$, $c = 1$:

    $$
    x = \frac{4 \pm \sqrt{16 - 4}}{2} = 2 \pm \sqrt{3}
    $$

    so $x \approx 3.73$ or $x \approx 0.27$.
III. Two equal roots when $b^2 - 4ac = 0$: $k^2 - 36 = 0$, so $k = 6$ or $k = -6$.
IV. a) $x = 1$ and $x = 3$
    b) $V(2, -1)$
    c) $(x - 2)^2 - 1$
    d) $1 < x < 3$
V. **B.** The line of symmetry is $x = -\frac{b}{2a} = 3$.
VI. a) $w(w + 3) = 40$, so $w^2 + 3w - 40 = 0$.
    b) $(w + 8)(w - 5) = 0$ and $w > 0$, so the width is 5 cm and the length 8 cm.
    c) $\sqrt{5^2 + 8^2} = \sqrt{89} \approx 9.4$ cm

#example #worksheet
