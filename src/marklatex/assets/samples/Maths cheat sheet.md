---
title: Maths cheat sheet
---

```style
/* How the whole cheat sheet looks. Try it: change #1d4e89 (the dark blue) to #7a1f5c everywhere. */

/* The page: two columns, a border with fancy corners, and the words at its top and foot. */

page     { paper: a4; margin: 1.4cm; columns: 2;
           border: double #1d4e89; border-corners: fancy; border-gap: 8mm }
header   { words: ":book: Grade 12 maths | {title} | :clock: Revise in 10 minutes"; color: #1d4e89; line: none }
footer   { words: "| {page} / {pages} |"; color: #1d4e89; line: none }
text     { font: Open Sans; size: 9; space-below: 0.5em }

/* # Topics are white on a dark band, ## parts have a line under them. */
h1       { font: Poppins; size: 17; color: white; background: #1d4e89; padding: 2mm 3mm; align: center;
           radius: 1.5mm; space-below: 3mm }
h2       { font: Poppins; size: 11.5; color: #1d4e89; border-bottom: 1 solid orange;
           space-above: 4mm; space-below: 2mm }

/* Lists get green ticks, tables only lines between the rows, formulas a pale box. */
bullets  { marker: :check: green }
table    { lines: rows; header-background: pale blue; padding: 0.8mm 2mm }
formula  { background: #f3f7fb; padding: 1mm 2mm; radius: 1mm; space-above: 1mm; space-below: 1.5mm }

/* Names of its own: [words]{.key}, and the boxes ::: rule, ::: example and ::: trap. */
.key     { color: red; bold: yes }
.rule    { background: pale blue; border-left: 3 solid blue; padding: 1.5mm 3mm; icon: star; icon-color: blue;
           title: "Rule {number}"; title-color: blue }
.example { background: pale green; border-left: 3 solid green; padding: 1.5mm 3mm; icon: pencil; icon-color: green;
           title: "Example {number}"; title-color: green }
.trap    { background: pale yellow; border-left: 3 solid orange; padding: 1.5mm 3mm; icon: warning;
           icon-color: orange; title: "Watch out"; title-color: orange }
```

<!-- This cheat sheet is here to learn from. The style block above says how it looks; the words below
only say what things are: ::: rule, ::: example, ::: trap, [words]{.key}, and icons like :star:.
To change it, press Copy into this project. Or make it a project, with a note for each topic and the
style in a file they share: File, New Project, Cheat sheet. -->

# :function: Functions

## :target: Domain

| Function | It exists when |
|:--|:--|
| $\dfrac{1}{u}$ | $u \neq 0$ |
| $\sqrt{u}$ | $u \geq 0$ |
| $\ln u$ | $u > 0$ |

## :chart-line: Limits to know

$$\lim_{x\to 0}\frac{\sin x}{x} = 1 \qquad \lim_{x\to 0}\frac{e^x - 1}{x} = 1$$

$$\lim_{x\to +\infty}\frac{\ln x}{x} = 0 \qquad \lim_{x\to +\infty}\frac{e^x}{x} = +\infty$$

::: rule Asymptotes
- $\lim\limits_{x\to a} f(x) = \pm\infty$: the line $x = a$
- $\lim\limits_{x\to \infty} f(x) = b$: the line $y = b$
:::

```plot
axes: x "x", y "y", numbers, x from -3 to 5, y from -3 to 5
curve: y = (x + 1)/(x - 1) for x from -3 to 0.5, blue
curve: y = (x + 1)/(x - 1) for x from 1.5 to 5, blue
line: (1, -3) (1, 5), dashed, orange
line: (-3, 1) (5, 1), dashed, green
width: 6
height: 5
```

# :lightning: Derivatives

## :books: The table

| $f(x)$ | $f'(x)$ | $f(x)$ | $f'(x)$ |
|:--|:--|:--|:--|
| $x^n$ | $n x^{n-1}$ | $\sin x$ | $\cos x$ |
| $\sqrt{x}$ | $\dfrac{1}{2\sqrt{x}}$ | $\cos x$ | $-\sin x$ |
| $\dfrac{1}{x}$ | $-\dfrac{1}{x^2}$ | $e^x$ | $e^x$ |
| $\tan x$ | $\dfrac{1}{\cos^2 x}$ | $\ln x$ | $\dfrac{1}{x}$ |

::: rule Product and quotient
$$(uv)' = u'v + uv' \qquad \left(\frac{u}{v}\right)' = \frac{u'v - uv'}{v^2}$$
:::

::: rule Chain
$$\big(f(u)\big)' = u' \cdot f'(u)$$
:::

::: example
$y = e^{3x^2}$, so $y' = 6x\,e^{3x^2}$ ✅
:::

::: trap
$(uv)'$ is [not]{.key} $u'v'$ ❌
:::

## :pencil: The tangent at $x = a$

$$y = f'(a)(x - a) + f(a)$$

# :sigma: Integrals

## :books: The table

| $f(x)$ | $\int f(x)\,dx$ |
|:--|:--|
| $x^n$, $n \neq -1$ | $\dfrac{x^{n+1}}{n+1} + C$ |
| $\dfrac{1}{x}$ | $\ln\lvert x\rvert + C$ |
| $e^{ax}$, $a \neq 0$ | $\dfrac{1}{a}\,e^{ax} + C$ |
| $\cos ax$ | $\dfrac{1}{a}\sin ax + C$ |
| $\sin ax$ | $-\dfrac{1}{a}\cos ax + C$ |

::: rule By parts
$$\int_a^b u\,v'\,dx = \big[u\,v\big]_a^b - \int_a^b u'\,v\,dx$$
:::

::: example
$$\int_0^1 x e^x\,dx = \big[x e^x\big]_0^1 - \int_0^1 e^x\,dx = 1$$
:::

::: trap
Don't forget the $+\,C$ 😮
:::

## :ruler: Area under a curve

$$A = \int_a^b f(x)\,dx \quad \text{if } f(x) \geq 0$$

```plot
axes: x "x", y "y", numbers, x from -1 to 5, y from -1 to 5
fill: under y = 4x - x^2 for x from 1 to 3, pale blue
curve: y = 4x - x^2 for x from -0.2 to 4.2, blue
width: 6
height: 4.5
```

# :compass: Complex numbers

## :book-open: Three ways to write one

| Form | $z$ |
|:--|:--|
| Algebraic | $a + ib$ |
| Trigonometric | $r(\cos\theta + i\sin\theta)$ |
| Exponential | $r e^{i\theta}$ |

$$r = \sqrt{a^2 + b^2} \qquad \cos\theta = \frac{a}{r} \qquad \sin\theta = \frac{b}{r}$$

::: rule De Moivre
$$(\cos\theta + i\sin\theta)^n = \cos n\theta + i\sin n\theta$$
:::

::: rule Multiply and divide
$$z_1 z_2 = r_1 r_2\,e^{i(\theta_1 + \theta_2)}$$
$$\frac{z_1}{z_2} = \frac{r_1}{r_2}\,e^{i(\theta_1 - \theta_2)}$$
:::

::: example
$1 + i = \sqrt{2}\,e^{i\pi/4}$, so $(1 + i)^8 = 16$ 🎯
:::

::: trap
Find $\theta$ from [both]{.key} $\cos\theta$ and $\sin\theta$, not from $\tan\theta$ alone.
:::

\newpage

# :cube: Vectors in space

For $\vec{u}\,(a, b, c)$ and $\vec{v}\,(a', b', c')$:

## :plus-circle: Dot product

$$\vec{u}\cdot\vec{v} = aa' + bb' + cc' = \lvert\vec{u}\rvert\,\lvert\vec{v}\rvert\cos\theta$$

## :x-circle: Cross product

$$\vec{u}\times\vec{v} = (bc' - cb',\; ca' - ac',\; ab' - ba')$$

| To show that | Check |
|:--|:--|
| $\vec{u} \perp \vec{v}$ | $\vec{u}\cdot\vec{v} = 0$ |
| $\vec{u} \parallel \vec{v}$ | $\vec{u}\times\vec{v} = \vec{0}$ |

::: rule Plane and distance
The plane $P$ through $A$ with normal $\vec{n}\,(a, b, c)$ is $ax + by + cz + d = 0$, and

$$d(M, P) = \frac{\lvert ax_M + by_M + cz_M + d\rvert}{\sqrt{a^2 + b^2 + c^2}}$$
:::

::: rule Areas and volumes
- Triangle $ABC$: $\frac{1}{2}\lvert\overrightarrow{AB}\times\overrightarrow{AC}\rvert$
- Tetrahedron $ABCD$: $\frac{1}{6}\lvert(\overrightarrow{AB}\times\overrightarrow{AC})\cdot\overrightarrow{AD}\rvert$
:::

::: example
$\vec{u}\,(1, 2, 2)$ and $\vec{v}\,(2, 1, -2)$: $\vec{u}\cdot\vec{v} = 2 + 2 - 4 = 0$, so they are perpendicular 📐
:::

::: trap
$\vec{u}\cdot\vec{v}$ is a [number]{.key}, $\vec{u}\times\vec{v}$ is a [vector]{.key}, and $\vec{v}\times\vec{u} = -\vec{u}\times\vec{v}$.
:::

# :dice: Probability

## :calculator: Counting

| Choose $k$ from $n$ | Ways |
|:--|:--|
| in order | $A(n, k) = \dfrac{n!}{(n-k)!}$ |
| in any order | $C(n, k) = \dfrac{n!}{k!\,(n-k)!}$ |

::: rule Two events
$$P(A \cup B) = P(A) + P(B) - P(A \cap B)$$
$$P(A \mid B) = \frac{P(A \cap B)}{P(B)}$$
:::

::: rule Binomial
$$P(X = k) = C(n, k)\,p^k (1 - p)^{n-k}$$
:::

::: example
Take 2 balls from 3 red and 2 blue: 🔴🔴 has probability $\dfrac{C(3, 2)}{C(5, 2)} = \dfrac{3}{10}$.
:::

::: trap
"At least one" is $1 - P(\text{none})$ 💡
:::

## :trophy: Before the exam

- Write the formula, then the numbers
- Give exact values: $\sqrt{2}$, not 1.41
- Keep 10 minutes to check :clock:
- Good luck! 🇰🇭 💪
