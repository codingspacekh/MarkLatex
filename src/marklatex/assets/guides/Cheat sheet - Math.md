---
title: Math (LaTeX) cheat sheet
header: MarkLatex | Math (LaTeX) cheat sheet | {date}
footer: Formulas are written in LaTeX | | Page {page} of {pages}
columns: 2
font-size: 9.5
---

# Math (LaTeX) cheat sheet

Formulas are written in LaTeX, the language of maths papers. The preview and the PDF draw them as you type. Start typing a command, like `\fr`, and a list of suggestions opens: Tab puts the chosen one in, and Tab again goes to its next empty place. You can type what it is, too: `\integral` finds `\int` ([[Cheat sheet - Writing faster]]).

More: [[Cheat sheet - LaTeX in Markdown]] for how notes and LaTeX fit together, [[Cheat sheet - Chemistry]], [[Cheat sheet - Markdown]], [[Cheat sheet - Drawings]], [[Cheat sheet - Worksheets and books]].

## Where formulas go

| You write | You get |
|:----------|:--------|
| `$x^2 + 1$` | in a sentence: $x^2 + 1$ |
| `\(x^2 + 1\)` | the same, the LaTeX way |
| `$$ ... $$` | on a line of its own, in the middle |
| `\[ ... \]` | the same, the LaTeX way |

```latex
$$
x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}
$$
```

$$
x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}
$$

A formula has no space just inside its `$` signs, so "it costs $5 and $10" stays words. `\$` is always a dollar sign.

**Numbered**: `\begin{equation}` ... `\end{equation}` gets (1), (2) ... at the right. `\tag{A}` gives it a name of its own, and `\nonumber` none. `\label{energy}` names it, so the words can point at it: `\eqref{energy}` writes its number in brackets, and `\ref{energy}` without them. The numbers stay right when equations are added above.

\begin{equation}
E = mc^2 \label{energy}
\end{equation}

By \eqref{energy}, a little mass is a lot of energy. (Equation \ref{energy}.)

## Basics

| You write | You get |
|:----------|:--------|
| `x^2` `x^{n+1}` | $x^2$ $x^{n+1}$ |
| `x_1` `u_{n+1}` | $x_1$ $u_{n+1}$ |
| `\frac{a}{b}` | $\frac{a}{b}$ |
| `\dfrac{a}{b}` | $\dfrac{a}{b}$ (big, in a sentence) |
| `\sqrt{x}` `\sqrt[3]{x}` | $\sqrt{x}$ $\sqrt[3]{x}$ |
| `\pm` `\times` `\div` `\cdot` | $\pm$ $\times$ $\div$ $\cdot$ |
| `\ne` `\le` `\ge` `\approx` | $\ne$ $\le$ $\ge$ $\approx$ |
| `\equiv` `\propto` `\infty` | $\equiv$ $\propto$ $\infty$ |
| `30^\circ` or `30°` | $30^\circ$ |
| `\%` | $\%$ |

`{ }` group: `x^{10}` is $x^{10}$, but `x^10` is $x^10$.

## Greek letters

| | | | |
|:--|:--|:--|:--|
| `\alpha` $\alpha$ | `\beta` $\beta$ | `\gamma` $\gamma$ | `\delta` $\delta$ |
| `\epsilon` $\epsilon$ | `\theta` $\theta$ | `\lambda` $\lambda$ | `\mu` $\mu$ |
| `\pi` $\pi$ | `\rho` $\rho$ | `\sigma` $\sigma$ | `\tau` $\tau$ |
| `\phi` $\phi$ | `\omega` $\omega$ | `\Delta` $\Delta$ | `\Omega` $\Omega$ |

A capital first letter gives the capital: `\Sigma` $\Sigma$, `\Pi` $\Pi$, `\Gamma` $\Gamma$.

## Functions and brackets

| You write | You get |
|:----------|:--------|
| `\sin x` `\cos^2 x` | $\sin x$ $\cos^2 x$ |
| `\ln x` `\log_2 x` `e^{x}` | $\ln x$ $\log_2 x$ $e^{x}$ |
| `\left( \frac{a}{b} \right)` | $\left( \frac{a}{b} \right)$ |
| `\{ 1, 2 \}` | $\{ 1, 2 \}$ |
| `\big(` `\Big(` `\bigg(` | bigger brackets, by hand |
| `\lfloor x \rfloor` | $\lfloor x \rfloor$ |

Absolute value and length, with bars (not in a table: a bar there starts a new cell):

```latex
$\lvert x - 2 \rvert < 3$   $\|\vec{u}\| = \sqrt{x^2 + y^2}$
```

$\lvert x - 2 \rvert < 3$ and $\|\vec{u}\| = \sqrt{x^2 + y^2}$

## Calculus

| You write | You get |
|:----------|:--------|
| `\lim_{x \to 0} \frac{\sin x}{x}` | $\lim_{x \to 0} \frac{\sin x}{x}$ |
| `\lim_{n \to +\infty} u_n` | $\lim_{n \to +\infty} u_n$ |
| `f'(x)` `f''(x)` | $f'(x)$ $f''(x)$ |
| `\frac{dy}{dx}` `\frac{d^2y}{dx^2}` | $\frac{dy}{dx}$ $\frac{d^2y}{dx^2}$ |
| `\frac{\partial f}{\partial x}` | $\frac{\partial f}{\partial x}$ |
| `\int_a^b f(x)\,dx` | $\int_a^b f(x)\,dx$ |
| `\iint` `\oint` | $\iint$ $\oint$ |
| `\sum_{k=1}^{n} k` | $\sum_{k=1}^{n} k$ |
| `\prod_{k=1}^{n} k` | $\prod_{k=1}^{n} k$ |

On a line of its own, a sum, product, integral or limit is big, with its limits above and below:

$$
\sum_{k=1}^{n} k = \frac{n(n+1)}{2} \qquad \int_0^1 x^2\,dx = \frac{1}{3}
$$

`\,` is a thin space: write `\,dx`, not `dx`, after an integral.

## Vectors and geometry

| You write | You get |
|:----------|:--------|
| `\vec{u}` `\overrightarrow{AB}` | $\vec{u}$ $\overrightarrow{AB}$ |
| `\vec{u} \cdot \vec{v}` | $\vec{u} \cdot \vec{v}$ |
| `\widehat{ABC}` `\angle A` | $\widehat{ABC}$ $\angle A$ |
| `\arc{AB}` | $\arc{AB}$ (an arc of a circle) |
| `\triangle ABC` | $\triangle ABC$ |
| `(AB) \perp (CD)` `\parallel` | $(AB) \perp (CD)$ $\parallel$ |
| `\overline{z}` `\bar{x}` | $\overline{z}$ $\bar{x}$ |

## Sets and logic

| You write | You get |
|:----------|:--------|
| `\in` `\notin` | $\in$ $\notin$ |
| `\subset` `\cup` `\cap` | $\subset$ $\cup$ $\cap$ |
| `\emptyset` | $\emptyset$ |
| `\mathbb{N}` `\mathbb{Z}` `\mathbb{R}` | $\mathbb{N}$ $\mathbb{Z}$ $\mathbb{R}$ |
| `[0, +\infty[` | $[0, +\infty[$ |
| `\forall` `\exists` | $\forall$ $\exists$ |
| `\Rightarrow` `\Leftrightarrow` `\iff` | $\Rightarrow$ $\Leftrightarrow$ $\iff$ |
| `\to` `\mapsto` | $\to$ $\mapsto$ |

## Rows and columns

Cells are split with `&`, rows with `\\`.

**Systems of equations**: `cases`

```latex
$$
\begin{cases}
x + y = 3 \\
x - y = 1
\end{cases}
$$
```

$$
\begin{cases}
x + y = 3 \\
x - y = 1
\end{cases}
$$

**Working lined up on =**: `aligned`, with `&` before each `=`

```latex
$$
\begin{aligned}
(x + 2)^2 &= x^2 + 4x + 4 \\
          &= (x + 1)(x + 3) + 1
\end{aligned}
$$
```

$$
\begin{aligned}
(x + 2)^2 &= x^2 + 4x + 4 \\
          &= (x + 1)(x + 3) + 1
\end{aligned}
$$

**Matrices**: `pmatrix` ( ), `bmatrix` [ ], `vmatrix` for a determinant

```latex
$$
A = \begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}
\qquad
\det A = \begin{vmatrix} 1 & 2 \\ 3 & 4 \end{vmatrix} = -2
$$
```

$$
A = \begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}
\qquad
\det A = \begin{vmatrix} 1 & 2 \\ 3 & 4 \end{vmatrix} = -2
$$

**A table of signs**: `array`, with `|` for a line down and `\hline` for a line across

```latex
$$
\begin{array}{c|ccccc}
x & -\infty & & 1 & & +\infty \\ \hline
f'(x) & & + & 0 & - & \\ \hline
f(x) & & \nearrow & 2 & \searrow &
\end{array}
$$
```

$$
\begin{array}{c|ccccc}
x & -\infty & & 1 & & +\infty \\ \hline
f'(x) & & + & 0 & - & \\ \hline
f(x) & & \nearrow & 2 & \searrow &
\end{array}
$$

## Tables of variations

A code block whose language is **variation** draws a full table of variations, with slanting arrows. Its lines (between a line ```variation and a line of three back-ticks):

```text
x: -\infty, 1, +\infty
f'(x): +, 0, -
f(x): -\infty, 2, -\infty
```

```variation
x: -\infty, 1, +\infty
f'(x): +, 0, -
f(x): -\infty, 2, -\infty
```

In a sign row, `||` (two bars) means no value there, and `0|` is a 0 on a dotted line. `through 2` in the function's row is a value on the way: one arrow goes through it. On lines of their own, `frame` draws a box round the table and `ends: close` puts the first and last values at its sides.

```variation
x: -\infty, 0, +\infty
f'(x): +, 0|, +
f(x): -\infty, through 2, +\infty
frame
ends: close
```

## Words, boxes and spaces

| You write | You get |
|:----------|:--------|
| `x > 0 \text{ if } t > 1` | $x > 0 \text{ if } t > 1$ |
| `\textbf{so}` `\textit{so}` | $\textbf{so}$ $\textit{so}$ |
| `\boxed{x = 2}` | $\boxed{x = 2}$ |
| `\mathrm{m\,s^{-1}}` | $\mathrm{m\,s^{-1}}$ (units, upright) |
| `a\,b` `a\;b` `a\quad b` | $a\,b$ $a\;b$ $a\quad b$ |
| `x = 2 \text{ ឬ } x = 3` | $x = 2 \text{ ឬ } x = 3$ |

## Braces, crossing out, and your own commands

| You write | You get |
|:----------|:--------|
| `\overbrace{1+2+\cdots+n}^{n\ \text{terms}}` | $\overbrace{1+2+\cdots+n}^{n\ \text{terms}}$ |
| `\underbrace{x \cdots x}_{n}` | $\underbrace{x \cdots x}_{n}$ |
| `\frac{\cancel{(x-1)}(x+1)}{\cancel{(x-1)}}` | $\frac{\cancel{(x-1)}(x+1)}{\cancel{(x-1)}}$ |
| `a \stackrel{?}{=} b` | $a \stackrel{?}{=} b$ |
| `\sideset{}{'}\sum_{n} a_n` | $\sideset{}{'}\sum_{n} a_n$ |
| `x = 1 + \cfrac{1}{1 + \cfrac{1}{x}}` | $x = 1 + \cfrac{1}{1 + \cfrac{1}{x}}$ |
| `a \not= b` `x \not\in A` | $a \not= b$ $x \not\in A$ |

Write a command once, in any formula, and use it in every formula of the note:

```
$\newcommand{\R}{\mathbb{R}}$
$\newcommand{\abs}[1]{\left|#1\right|}$
$\DeclareMathOperator{\tr}{tr}$
```

$\newcommand{\R}{\mathbb{R}}\newcommand{\abs}[1]{\left|#1\right|}\DeclareMathOperator{\tr}{tr}$
Then `$x \in \R$`, `$\abs{x - 1}$` and `$\tr A$` give $x \in \R$, $\abs{x - 1}$ and $\tr A$. A formula that only defines commands shows nothing.

## Science

| You write | You get |
|:----------|:--------|
| `F = ma` `\Delta v` | $F = ma$ $\Delta v$ |
| `v = 3.0 \times 10^8\ \mathrm{m\,s^{-1}}` | $v = 3.0 \times 10^8\ \mathrm{m\,s^{-1}}$ |
| `\mathrm{H_2O}` | $\mathrm{H_2O}$ |
| `\mathrm{2H_2 + O_2 \rightarrow 2H_2O}` | $\mathrm{2H_2 + O_2 \rightarrow 2H_2O}$ |
| `\rightleftharpoons` | $\rightleftharpoons$ |
| `R = 4.7\ \mathrm{k\Omega}` | $R = 4.7\ \mathrm{k\Omega}$ |
| `R = \SI{4.7}{\kilo\ohm}` (siunitx) | $R = \SI{4.7}{\kilo\ohm}$ |
| `g = \SI{9.81}{\metre\per\second\squared}` | $g = \SI{9.81}{\metre\per\second\squared}$ |

> [!TIP] When a formula shows in red
> The app couldn't read it. Look for a `{` without its `}`, a command spelled wrong (`\farc` for `\frac`), or `\left(` without its `\right)`.
>
> See [[Cheat sheet - Fixing problems]] for what each mistake looks like.

> [!NOTE] The other exports
> The web page draws formulas with KaTeX, and Export ▸ LaTeX document keeps them as you wrote them, so they look the same everywhere.

#help #math
