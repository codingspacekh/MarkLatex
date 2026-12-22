---
title: Chapter 3: Sequences
book: Mathematics for Grade 12
header: {book} | | *Chapter 3: Sequences*
footer: | {page} |
first-header:
page-start: 41
section-numbers: 3
---

# Chapter 3: Sequences {.band}

::: small
In this chapter: arithmetic and geometric sequences, their sums, and their limits. You need Chapter 2 (functions) first.
:::

## What a sequence is {#what}

A **sequence** is a list of numbers in order: $u_0, u_1, u_2, \dots$ The number $u_n$ is its **term** of index $n$.

> [!NOTE] Definition
> A sequence $(u_n)$ is **increasing** if $u_{n+1} \ge u_n$ for every $n$, and **decreasing** if $u_{n+1} \le u_n$ for every $n$.

A sequence can be given by a formula, like $u_n = 2n + 1$, or by its first term and a rule from each term to the next, like $u_0 = 1$ and $u_{n+1} = 2u_n$.

## Arithmetic sequences {#arithmetic}

> [!IMPORTANT] Theorem 1
> If $u_{n+1} = u_n + r$ for every $n$ (an *arithmetic* sequence, with common difference $r$), then its terms and their sum are:

\begin{equation}
u_n = u_0 + nr
\end{equation}

\begin{equation}
u_0 + u_1 + \dots + u_n = \frac{(n + 1)(u_0 + u_n)}{2} \label{arithmetic-sum}
\end{equation}

> [!EXAMPLE] Example 1
> A theatre has 20 seats in its first row, and 2 more in each row after it. How many seats are there in the first 15 rows?
>
> $u_0 = 20$ and $r = 2$, so the 15th row has $u_{14} = 20 + 14 \times 2 = 48$ seats. By \eqref{arithmetic-sum}:
>
> $$
> S = \frac{15 \times (20 + 48)}{2} = 510
> $$

## Geometric sequences {#geometric-sequences}

> [!IMPORTANT] Theorem 2
> If $u_{n+1} = q\,u_n$ for every $n$ (a *geometric* sequence, with common ratio $q \ne 1$), then:

\begin{equation}
u_n = u_0\,q^n
\qquad
u_0 + u_1 + \dots + u_n = u_0\,\frac{1 - q^{n+1}}{1 - q} \label{geometric}
\end{equation}

```plot
axes: x "n", y "uₙ", numbers
points: (0, 1) (1, 0.8) (2, 0.64) (3, 0.51) (4, 0.41) (5, 0.33) (6, 0.26) (7, 0.21) (8, 0.17), blue
width: 6.8
height: 4
```

Figure: The first terms of $u_n = 0.8^n$, a geometric sequence that tends to 0 {#fig:terms}

## Limits

> [!IMPORTANT] Theorem 3
> If $-1 < q < 1$, then $\lim_{n \to +\infty} q^n = 0$. If $q > 1$, then $\lim_{n \to +\infty} q^n = +\infty$.

> [!WARNING] A common mistake
> $q^n$ tends to 0 only when $-1 < q < 1$. For $q = 1.01$ the terms grow without end, however slowly.

> [!TIP]
> To find the limit of a sum of a geometric sequence (section \ref{geometric-sequences}), find the limit of $q^{n+1}$ first, as in Figure \ref{fig:terms}. With $-1 < q < 1$, the sum in \eqref{geometric} tends to $\dfrac{u_0}{1 - q}$.

## Exercises {-}

1. Find $u_{10}$ for the arithmetic sequence with $u_0 = 7$ and $r = -3$. [EASY]{.green}
2. A geometric sequence has $u_0 = 5$ and $u_3 = 40$. Find its ratio $q$. [EASY]{.green}
3. Work out $\displaystyle\sum_{k=0}^{9} 3 \times 2^k$. [MEDIUM]{.orange}
4. Show that $u_n = \dfrac{n}{n + 1}$ is increasing, and find its limit. [HARD]{.red}

#example #book
