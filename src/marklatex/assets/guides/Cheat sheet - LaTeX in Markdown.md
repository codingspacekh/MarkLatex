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
| `\text{at 20 °C, \textbf{boiling}}` | $\text{at 20 °C, \textbf{boiling}}$ |
| `\left\lvert \frac{a}{b} \right\rvert` | $\left\lvert \frac{a}{b} \right\rvert$ |
| `\textbf{bold}` in maths | $\textbf{bold}$ |
| `\vec{F}` `\overline{AB}` | $\vec{F}$ $\overline{AB}$ |

## LaTeX in the words

A note can be written the LaTeX way too: paste the body of a `.tex` file and it reads as one. Its preamble (`\documentclass`, `\usepackage`, `\begin{document}`) is left out.

| You write | You get |
|:----------|:--------|
| `\section{Motion}` `\subsection*{Speed}` | headings (`*`: no number) |
| `\textbf{bold}` `\emph{stress}` `\underline{line}` | \textbf{bold} \emph{stress} \underline{line} |
| `\textcolor{red}{words}` | \textcolor{red}{words} |
| `\begin{itemize}` `\item` (`enumerate`, `description`) | a list |
| `{\bf bold}` `{\Large big}` `{\color{red} red}` | {\bf bold} {\Large big} {\color{red} red} |
| `\hl{marked}` `\marginpar{words}` | \hl{marked}, a footnote |
| `\begin{theorem}[Name]` (`lemma`, `definition`, `proof` ...) | a box: Theorem 1 (Name) |
| `\newtheorem{rule}{Rule}` then `\begin{rule}` | a box of your own: Rule 1 |
| `\begin{questions}` `\question[5]` `\part` `\choice` (exam) | questions 1. a) A. |
| `\begin{tabular}{lc}` with `&` and `\\` (`tabularx`, `longtable`) | a table |
| `\begin{figure}` `\includegraphics{a.png}` `\caption{...}` | a picture, and Figure 1: ... |
| `\includegraphics[width=0.4\textwidth]{a.png}` | a picture that wide: `{width=40%}` |
| `\begin{subfigure}{0.45\textwidth}` `\subfloat[A]{...}` | pictures side by side, (a) (b) under them |
| `one\quad two\qquad three` | one\quad two\qquad three |
| `\hspace{2cm}` `\hfill` `\,` `\enspace` | a space in the line (`{space 2cm}`, `{space}`) |
| `\vspace{1cm}` `\smallskip` `\medskip` `\bigskip` | a space down the page (`{vspace 1cm}`) |
| `\setlength{\answer}{3cm}` then `\vspace{2\answer}` | a length with a name |
| `\setlength{\parindent}{1cm}` `\parskip` `\linespread{1.5}` | the settings `indent:` `paragraph-gap:` `line-spacing:` |
| `\begin{center}` `\begin{flushright}` | in the middle, at the right |
| `\footnote{...}` `\href{url}{words}` `verbatim` | a footnote, a link, code |

`minipage`, `multicols` and environments the app doesn't know show what is in them. A `tikzpicture` shows as its code, and the LaTeX file draws it: for a drawing here, use a plot block.

## Commands of your own

```latex
\newcommand{\school}{Sisowath High School}
\newcommand{\key}[1]{\textbf{\textcolor{brand}{#1}}}
\definecolor{brand}{HTML}{1A7F37}

At \school, learn the \key{key words}.
```

\newcommand{\school}{Sisowath High School}
\newcommand{\key}[1]{\textbf{\textcolor{brand}{#1}}}
\definecolor{brand}{HTML}{1A7F37}

At \school, learn the \key{key words}.

They work in the words and in formulas, anywhere in the note. `\newenvironment{name}{start}{end}` works too. Inside `$ $`, `\newcommand` and `\def` do the same.

## Pointing at things

A name goes on a heading, a caption or a theorem with `\label{name}` or `{#name}`:

| You write | You get |
|:----------|:--------|
| `\ref{fig:a}` `\eqref{energy}` | 1, (1) |
| `\autoref{fig:a}` `\cref{fig:a}` `\Cref{energy}` | Figure 1, fig. 1, Equation (1) |
| `\cref{fig:a,fig:b}` | figs. 1 and 2 |
| `\nameref{sec:one}` | the heading's words |
| `page~\pageref{fig:a}` | page 3, in the PDF and the LaTeX file |

The preview and the web page have no pages, so `\pageref` shows what is there (Figure 1).

## Colours in a table

```latex
| \rowcolor{gray} Gas | Speed |
|:--|--:|
| air | \cellcolor{yellow} 343 m/s |
| \rowcolor{blue!10} helium | 1007 m/s |
```

| \rowcolor{gray} Gas | Speed |
|:--|--:|
| air | \cellcolor{yellow} 343 m/s |
| \rowcolor{blue!10} helium | 1007 m/s |

## Tables with merged cells

```latex
| \multicolumn{3}{c}{Speed of sound} | | |
|:--|:-:|--:|
| \multirow{2}{*}{Gas} | air | 343 m/s |
| | helium | 1007 m/s |
| Liquid | water | 1481 m/s |
```

| \multicolumn{3}{c}{Speed of sound} | | |
|:--|:-:|--:|
| \multirow{2}{*}{Gas} | air | 343 m/s |
| | helium | 1007 m/s |
| Liquid | water | 1481 m/s |

`\multicolumn{2}{c}{words}` takes 2 columns (`l`, `c` or `r` lines it up); `\multirow{2}{*}{words}` takes 2 rows, with the cell under it left empty, as in LaTeX.

## Citations and references

| You write | You get |
|:----------|:--------|
| `\cite{knuth}` or `[@knuth]` | [1] |
| `\cite[p.~5]{knuth}` or `[@knuth, p. 5]` | [1, p. 5] |
| `\citet{knuth}` or `@knuth says` | Knuth [1] |
| `\nocite{key}` | listed, not cited |

The sources are BibTeX entries like the one below. Put them in a code block with the word `bibtex` after its three back-ticks, and the block is not shown; or in a `.bib` file next to your notes, with `bibliography: refs.bib` at the top (or `\bibliography{refs}`). The list is numbered in the order they are first cited, and goes where `\printbibliography` is, or at the end.

```latex
@book{knuth, author = {Knuth, Donald E.}, title = {The TeXbook},
  publisher = {Addison-Wesley}, year = 1984}
```

`citation-style: author-year` at the top writes names and years, not numbers: `\citep{knuth}` gives (Knuth, 1984), `\citet{knuth}` gives Knuth (1984).

A line of its own works too: `[@knuth]: D. E. Knuth, The TeXbook, 1984.`

TeX's spacing in formulas follows \cite[ch.~18]{knuth}.

```bibtex
@book{knuth, author = {Knuth, Donald E.}, title = {The TeXbook},
  publisher = {Addison-Wesley}, address = {Reading, Massachusetts}, year = 1984}
```

\printbibliography[title=References]

## More LaTeX packages that work

| You write | You get |
|:----------|:--------|
| `\dv{y}{x}` `\pdv{f}{x}` (physics) | $\dv{y}{x}$ $\pdv{f}{x}$ |
| `\abs{x}` `\norm{\vec v}` `\ket{\psi}` | $\abs{x}$ $\norm{\vec v}$ $\ket{\psi}$ |
| `\nicefrac{1}{2}` `x \coloneqq 2` | $\nicefrac{1}{2}$ $x \coloneqq 2$ |
| `\cancelto{0}{x}` (cancel) | $\cancelto{0}{x}$ |
| `\overleftarrow{AB}` `\underrightarrow{v}` | $\overleftarrow{AB}$ $\underrightarrow{v}$ |
| `\bcancel{x}` `\xcancel{x}` `\widecheck{abc}` | $\bcancel{x}$ $\xcancel{x}$ $\widecheck{abc}$ |
| `\textcolor{red}{x}` `{\Large x}` `{\scriptstyle x}` | $\textcolor{red}{x}$ ${\Large x}$ ${\scriptstyle x}$ |
| `\bra{a}\ket{b}` `\limsup_n` `\inf_n` | $\bra{a}\ket{b}$ $\limsup_n$ $\inf_n$ |
| `\binom{n}{k}` `{n \choose k}` | $\binom{n}{k}$ ${n \choose k}$ |

Also `\begin{CD}` diagrams, `dcases`, `smallmatrix`, `alignedat`, `\genfrac`, `\hspace`, `\rule` and `\operatorname*`. The LaTeX export loads the packages they need.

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

**The other way**, File ▸ Import LaTeX… makes a note of a `.tex` file you already have, in the open project. The `.tex` file stays as it is.

| In the LaTeX file | In the note |
|:------------------|:------------|
| `\documentclass[12pt,a5paper]` `\geometry{...}` | `font-size:` `paper:` `margin:` |
| `\lhead{...}` `\fancyfoot[C]{\thepage}` | `header:` `footer:` |
| `\newcommand` | written out where it is used |
| `\input{chapter1}` | that file, in its place |
| `\includegraphics{cart}` | the picture, copied to `images` |
| `\bibliography{refs}` | `bibliography: refs.bib`, copied too |
| `\underline{\hspace{3cm}}` `\hrulefill` | a line to write on: `{fill solid 3cm}` |
| `\question[5]` `\numpoints` (exam) | (5 points), and their sum |

Then it lists what to check: pictures it could not find, TikZ drawings (kept as code), and commands it does not know, which stay as they were written.

> [!TIP] When a formula shows in red
> The app couldn't read it. Look for a `{` without its `}`, a command spelled wrong (`\farc` for `\frac`), or `\left(` without its `\right)`.
>
> See [[Cheat sheet - Fixing problems]] for what each mistake looks like.

> [!NOTE] Chemistry too
> `$\ce{2H2 + O2 -> 2H2O}$` writes chemical equations: see [[Cheat sheet - Chemistry]].

#help #latex
