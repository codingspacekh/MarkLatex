---
title: LaTeX in Markdown cheat sheet
header: MarkLatex | LaTeX in Markdown cheat sheet | {date}
footer: Write in Markdown, get LaTeX | | Page {page} of {pages}
columns: 2
font-size: 9.5
---

# LaTeX in Markdown cheat sheet

A note is **Markdown for the words and LaTeX for the maths**. You get LaTeX's formulas without writing a whole LaTeX document: no `\documentclass`, no `\begin{document}`, no packages. When you need a real `.tex` file, Export ▸ LaTeX document writes one for you.

More: [[Cheat sheet - Math]] for every symbol, [[Cheat sheet - Markdown]], [[Cheat sheet - Worksheets and books]].

## Markdown here, LaTeX in the export

| You write | Export ▸ LaTeX gives |
|:----------|:--------------------|
| `# Motion` | `\section*{Motion}` |
| `## Speed` | `\subsection*{Speed}` |
| `**bold**` `*italic*` | `\textbf{bold}` `\textit{italic}` |
| code between back-ticks | `\texttt{code}` |
| `- item` | `\begin{itemize} \item ...` |
| `1. item` | `\begin{enumerate} \item ...` |
| a table | `\begin{tabular}` |
| `word[^1]` and `[^1]: note` | `word\footnote{note}` |
| `> [!NOTE] Title` | a coloured `tcolorbox` |
| `$x^2$` `$$ ... $$` | `$x^2$` `\[ ... \]`, as written |

So you write less, and the maths stays exactly as you typed it.

## Maths in a sentence, and on its own

In a sentence: `the roots of $ax^2 + bx + c = 0$ are` gives the roots of $ax^2 + bx + c = 0$ are

On a line of its own, between `$$` lines:

```latex
$$
x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}
$$
```

$$
x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}
$$

`\( ... \)` and `\[ ... \]` work too, if your fingers know LaTeX.

## Numbered equations

```latex
\begin{equation}
F = ma
\end{equation}
```

\begin{equation}
F = ma
\end{equation}

Each one gets the next number. `\tag{★}` gives it a name of its own; `\begin{equation*}` or `\nonumber` gives it none.

## Working, lined up on =

`aligned` lines up the rows at `&`; `\\` ends a row.

```latex
$$
\begin{aligned}
2x + 3 &= 11 \\
2x &= 8 \\
x &= 4
\end{aligned}
$$
```

$$
\begin{aligned}
2x + 3 &= 11 \\
2x &= 8 \\
x &= 4
\end{aligned}
$$

LaTeX's own environments work too, written on their own with no `$$`. `align` numbers each row; `\nonumber` leaves a row without, `\label{name}` names one for `\eqref{name}`, and `\intertext{words}` puts words between two rows. `gather` puts each row in the middle, and `multline` breaks one long equation over rows, with one number. A `*` (`align*`) means no numbers.

```latex
\begin{align}
f(x) &= (x + 1)^2 \nonumber \\
     &= x^2 + 2x + 1 \label{square}
\end{align}
```

\begin{align}
f(x) &= (x + 1)^2 \nonumber \\
     &= x^2 + 2x + 1 \label{square}
\end{align}

By \eqref{square}, $f(0) = 1$.

## Cases and systems

```latex
$$
|x| =
\begin{cases}
x & \text{if } x \ge 0 \\
-x & \text{if } x < 0
\end{cases}
$$
```

$$
|x| =
\begin{cases}
x & \text{if } x \ge 0 \\
-x & \text{if } x < 0
\end{cases}
$$

## Matrices

```latex
$$
A = \begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix},
\quad \det A = \begin{vmatrix} 1 & 2 \\ 3 & 4 \end{vmatrix} = -2
$$
```

$$
A = \begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix},
\quad \det A = \begin{vmatrix} 1 & 2 \\ 3 & 4 \end{vmatrix} = -2
$$

## Words and units in maths

| You write | You get |
|:----------|:--------|
| `\text{if } x > 0` | $\text{if } x > 0$ |
| `9.8\ \mathrm{m\,s^{-2}}` | $9.8\ \mathrm{m\,s^{-2}}$ |
| `\SI{9.8}{\metre\per\second\squared}` (siunitx) | \SI{9.8}{\metre\per\second\squared} |
| `\SI{3}{m/s}`, `\si{\kilo\ohm}`, `\SI{20}{\celsius}` | \SI{3}{m/s}, \si{\kilo\ohm}, \SI{20}{\celsius} |
| `\num{6.02e23}`, `\ang{30}` | \num{6.02e23}, \ang{30} |
| `\boxed{x = 4}` | $\boxed{x = 4}$ |
| `\textbf{bold}` in maths | $\textbf{bold}$ |
| `\vec{F}` `\overline{AB}` | $\vec{F}$ $\overline{AB}$ |

## Markdown and LaTeX side by side

Markdown's marks don't reach inside `$ ... $`: there `*`, `_`, `^` and `#` belong to LaTeX.

| Careful with | Because |
|:-------------|:--------|
| `$5 and $10` | a space just inside `$` keeps it words: $5 and $10 |
| `\$` | always a dollar sign |
| `x_1` outside `$` | stays as typed, x_1: write `$x_1$` for $x_1$ |
| a `%` in maths | write `\%`: `%` starts a comment in LaTeX |

## A whole LaTeX file

Export ▸ LaTeX document writes a `.tex` file with the preamble filled in: the page size, the fonts, the header and footer from the note's settings, and the packages it needs. Open it in Overleaf, TeXstudio or any LaTeX editor and build it with **XeLaTeX** (it handles Khmer and Unicode letters).

> [!TIP] When a formula shows in red
> The app couldn't read it. Look for a `{` without its `}`, a command spelled wrong (`\farc` for `\frac`), or `\left(` without its `\right)`.

> [!NOTE] Chemistry too
> `$\ce{2H2 + O2 -> 2H2O}$` writes chemical equations: see [[Cheat sheet - Chemistry]].

#help #latex
