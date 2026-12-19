---
title: Physics, Paper 2
header: Example High School | Physics · Paper 2 | Candidate number: ........
footer: | Page {page} of {pages} | [Turn over]{.grey}
first-header:
first-footer: | Page {page} of {pages} |
last-footer: | Page {page} of {pages} |
header-rule: line
---

# Physics {.center}

## Paper 2 · Structured questions {.center}

::: frame blue
| | |
|:---|:---|
| **Candidate name:** .............................................. | **Centre number:** .................. |
| **Date:** .............................................. | **Candidate number:** .................. |
:::

**Time:** 1 hour

**Instructions**

- Answer **all** questions.
- Write your answers in the spaces given. Show your working.
- Take $g = 9.8\ \mathrm{m\,s^{-2}}$.
- You may use a calculator.

**Information**

- The total mark for this paper is 30.
- The number of marks for each part is shown in brackets [ ].

| Question | 1 | 2 | 3 | 4 | Total |
|:--------:|:-:|:-:|:-:|:-:|:-----:|
| Marks | / 8 | / 8 | / 8 | / 6 | / 30 |

::: small
This paper is an example that comes with Markdown Notes. Its settings at the top make the front page without a header, the header and "Turn over" on the pages in between, and a last page without "Turn over". See [[Cheat sheet - Document styles]].
:::

\newpage

1. A car starts from rest. The graph shows how its speed changes during a journey of 20 s.

   ```plot
   axes: x "t / s", y "v / m s⁻¹", numbers 5, x from 0 to 21, y from 0 to 18
   path: (0, 0) (5, 15) (15, 15) (20, 0), blue, thick
   width: 8
   ```

   a) Calculate the acceleration of the car during the first 5 s. **[2]**

      acceleration = ............................ $\mathrm{m\,s^{-2}}$

   b) Calculate the distance the car travels in the 20 s. **[3]**

      distance = ............................ m

   c) The mass of the car is 1200 kg. Calculate the resultant force on it during the first 5 s. **[2]**

      force = ............................ N

   d) Describe the motion of the car between 15 s and 20 s. **[1]**

      .................................................................................................

2. The diagram shows a circuit. The cell has an e.m.f. of 12 V and no internal resistance.

   ```plot
   wire: (0, 0) (0, 3) (5, 3)
   wire: (5, 3) (5, 4.2) (7, 4.2) (7, 3)
   wire: (5, 3) (5, 1.8) (7, 1.8) (7, 3)
   wire: (7, 3) (8, 3) (8, 0) (0, 0)
   cell: (0, 1) (0, 2), label "12 V" left
   resistor: (1.8, 3) (3.6, 3), label "4 Ω" below
   resistor: (5.5, 4.2) (6.5, 4.2), label "6 Ω" above
   resistor: (5.5, 1.8) (6.5, 1.8), label "3 Ω" below
   wire: (1.2, 3) (1.2, 4.4) (4.2, 4.4) (4.2, 3)
   circle: (2.7, 4.4) radius 0.35, fill white
   text: (2.7, 4.4) "V", bold
   circle: (4, 0) radius 0.35, fill white
   text: (4, 0) "A", bold
   width: 6
   ```

   a) Calculate the combined resistance of the 6 Ω and 3 Ω resistors. **[2]**

      resistance = ............................ Ω

   b) Show that the reading on the ammeter is 2.0 A. **[2]**

      .................................................................................................

   c) Calculate the reading on the voltmeter. **[2]**

      reading = ............................ V

   d) Calculate the power in the 6 Ω resistor. **[2]**

      power = ............................ W

3. A student measures the period $T$ of a pendulum for five lengths $l$.

   | $l$ / m | $T$ / s | $T^2$ / s² |
   |:-------:|:-------:|:----------:|
   | 0.20 | 0.90 | 0.81 |
   | 0.40 | 1.27 | |
   | 0.60 | 1.55 | |
   | 0.80 | 1.79 | |
   | 1.00 | 2.01 | |

   a) Complete the table. **[2]**

   b) Plot a graph of $T^2$ against $l$ on the grid, and draw the line of best fit. **[3]**

   ```plot
   squares: (0, 0) (1.2, 5), every 0.05 by 0.2
   axes: x "l / m", y "T² / s²", numbers, x from 0 to 1.2, y from 0 to 5
   width: 11
   height: 10
   ```

   c) Find the gradient of your line. **[2]**

      gradient = ............................ s² m⁻¹

   d) Use $g = \dfrac{4\pi^2}{\text{gradient}}$ to find $g$. **[1]**

      $g$ = ............................ $\mathrm{m\,s^{-2}}$

4. An object 2.0 cm tall stands 30 cm from a converging lens of focal length 10 cm.

   ```plot
   line: (-35, 0) (25, 0), grey
   ellipse: (0, 0) radius 1 by 6, pale blue
   point: (10, 0), label "F" below
   point: (-10, 0), label "F" below
   arrow: (-30, 0) (-30, 2), thick, label "object" left
   width: 12
   height: 4
   ```

   a) Complete the ray diagram to show where the image is. **[3]**

   b) Use $\dfrac{1}{u} + \dfrac{1}{v} = \dfrac{1}{f}$ to calculate the distance of the image from the lens. **[2]**

      distance = ............................ cm

   c) State one property of the image. **[1]**

      .................................................................................................

[END OF PAPER]{.grey}

\newpage

## Mark scheme {.center .underline}

| Question | Answer | Marks |
|:---------|:-------|:-----:|
| 1 a) | $a = \dfrac{15}{5} = 3\ \mathrm{m\,s^{-2}}$ | 2 |
| 1 b) | area under the graph: $\frac{1}{2}(5)(15) + (10)(15) + \frac{1}{2}(5)(15) = 225$ m | 3 |
| 1 c) | $F = ma = 1200 \times 3 = 3600$ N | 2 |
| 1 d) | it slows down at a steady rate, to rest | 1 |
| 2 a) | $\dfrac{6 \times 3}{6 + 3} = 2\ \Omega$ | 2 |
| 2 b) | $R = 4 + 2 = 6\ \Omega$, $I = \dfrac{12}{6} = 2.0$ A | 2 |
| 2 c) | $V = IR = 2.0 \times 4 = 8.0$ V | 2 |
| 2 d) | 4.0 V across it: $P = \dfrac{V^2}{R} = \dfrac{16}{6} = 2.7$ W | 2 |
| 3 a) | 1.61, 2.40, 3.20, 4.04 | 2 |
| 3 b) | points within half a square; a straight line through the origin | 3 |
| 3 c) | about 4.0 | 2 |
| 3 d) | $g = \dfrac{4\pi^2}{4.0} = 9.9\ \mathrm{m\,s^{-2}}$ | 1 |
| 4 a) | two rays from the top of the object, meeting 15 cm past the lens | 3 |
| 4 b) | $\dfrac{1}{v} = \dfrac{1}{10} - \dfrac{1}{30}$, $v = 15$ cm | 2 |
| 4 c) | real, upside down, or smaller (1.0 cm tall) | 1 |

#example #exam #physics
