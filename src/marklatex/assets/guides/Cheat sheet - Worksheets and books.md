---
title: Worksheets and books cheat sheet
header: MarkLatex | Worksheets and books | {date}
footer: Pages, headers, exams and books | | Page {page} of {pages}
columns: 2
font-size: 9.5
---

# Worksheets and books cheat sheet

Any note can become a printed document: its settings at the top give it a title, a header and a footer, then **Export ▸ PDF document** makes the pages. Ready notes to copy: [[Example - Worksheet]], [[Example - Physics paper]], [[Example - Khmer maths paper]], [[Example - Khmer physics paper]] and [[Example - Book chapter]]. [[Cheat sheet - Document styles]] puts the settings together into looks.

More: [[Cheat sheet - Markdown]], [[Cheat sheet - Math]], [[Cheat sheet - Drawings]].

## The settings at the top

The settings go at the very top of the note, between two lines of three dashes. They don't show in the preview. Type a few letters there and the suggestions show every setting and its values.

```yaml
---
title: Algebra worksheet 3
author: Ms Dara
header: Grade 10 | **Algebra** | {date}
footer: {author} | | Page {page} of {pages}
---
```

[[Cheat sheet - Every setting]] has them all. The most used:

| Setting | What it does |
|:--------|:-------------|
| `title:` | the PDF's and web page's title |
| `header:` `footer:` | words at the top and bottom of every page |
| `first-header:` `first-footer:` | page 1's own (empty: none on page 1) |
| `last-header:` `last-footer:` | the last page's own (no "Turn over" there) |
| `page-start: 5` | the first page's number |
| `page-digits: khmer` | page numbers in Khmer digits: ១ ២ ៣ |
| `columns: 2` | the page in 2 columns (or 3) |
| `font-size: 9` | smaller text, in points (normal: 11.5) |
| `formulas: left` | formulas on their own line at the left |
| `section-numbers: yes` | numbers the headings: 1, 1.1, 1.1.1 (`3`: chapter 3's 3.1, 3.1.1) |
| `header-rule: double` | the line under the header: `none`, `thick`, `double` |
| `header-color: blue` | the header's words and line in a colour |
| `header-band: blue` | a pale band of colour behind the header; `solid blue` or `#1d4e89` for a dark one |
| `logo: images/logo.png` | a picture at the left of the header |
| `paper: a5 landscape` | A3 to A6, B5, letter or legal; `landscape` turns it |
| `margin: 2cm` | the margins (`2cm 3cm`: top and bottom, then the sides; `margin-left:` one side) |
| `align: justify` | each line as wide as the column, with words broken by hyphens as in LaTeX |
| `hyphenate: yes` | long words broken by hyphens at a line's end, without justifying |
| `indent: 1cm` | each paragraph's first line moved in |
| `paragraph-gap: 1em` | the space after a paragraph |
| `line-spacing: 1.5` | lines further apart |
| `list-indent: 2em` | how far a list's words are moved in |
| `answer: 3cm` | a length of your own: see Spaces below |
| `font: Georgia` | the words' font |
| `khmer-font: Battambang` | the Khmer letters' font |

The footer has the same `footer-rule:`, `footer-color:` and `footer-band:`. The **Logo** button chooses a picture and sets `logo:` for you.

## Header and footer

A `|` splits the line in three: left, centre and right. A line without one is in the middle.

| Write | Becomes |
|:------|:--------|
| `{page}` `{pages}` | this page's number, how many pages |
| `{title}` `{date}` | the title, today's date |
| `{author}` | any setting you add, by its name |

They can hold **bold**, *italic* and formulas, like `header: **Physics** | | $F = ma$`.

## Pages

- `\newpage` on a line of its own starts a new page.
- The PDF keeps things together like a word processor: a heading stays with the text under it, a paragraph never leaves one line alone at the top or bottom of a page, a question stays with its drawing, and a small table is never split. A long table repeats its header row on each page.
- `columns: 2` with `font-size: 9` makes a compact cheat sheet, like this one.

## Spaces

Don't type spaces to make room: say how much, once. Give a length a name in the settings, use the name everywhere, and one number changes every place.

```markdown
---
answer: 3cm
---

Name: {space 2*answer} Class:

Question 1 {space} [2 marks]
{vspace answer}
Question 2 {space} [3 marks]
{vspace answer + 1cm}
```

| Write | Becomes |
|:------|:--------|
| `{space 2cm}` | an empty space in the line |
| `{space}` | all that is left of the line: what follows goes to its right side |
| `{vspace 1cm}` | an empty space down the page |
| `{fill 4cm}` | dots to write on |
| `::: indent 1cm` to `:::` | everything between, moved in |
| `::: center`, `::: right` to `:::` | everything between, in the middle or at the right |
| `{noindent}` | with `indent:`, this paragraph's first line isn't moved in |

A length is a number with `cm`, `mm`, `in`, `pt`, `em` (as wide as the letters are tall) or `%` (of the line), or a name, or a sum: `2*answer`, `answer/2`, `answer + 5mm`. A name may use another: `big: 2*answer`. A name that isn't set stays as you wrote it, so you see it.

## An exam or a worksheet

**The front page**: a frame round a form. A table whose first row is empty (`| | |`) is a form: no header row, as wide as the page. `{fill}` is a dotted line to write on, to the end of the line or cell (two on a line share it); `{fill 3cm}` is one 3 cm long.

```markdown
::: frame blue
| | |
|:---|:---|
| **Name:** {fill} | **Subject:** Mathematics |
| **Class:** {fill} **Mark:** {fill 1.5cm} / 30 | **Time:** 90 minutes |
:::
```

::: frame blue
| | |
|:---|:---|
| **Name:** {fill} | **Subject:** Mathematics |
| **Class:** {fill} **Mark:** {fill 1.5cm} / 30 | **Time:** 90 minutes |
:::

An answer line: `force = {fill 4cm} N`, or a whole line of dots: `{fill}` on a line of its own. `{fill solid}` and `{fill solid 4cm}` draw a line instead of dots.

A form with no lines goes in `::: table no-lines`; `[ {space 2cm} ]{.box}` boxes one cell, and `\multicolumn{2}{c}{...}` joins two:

::: table no-lines
| | |
|:--|:--|
| Name {fill solid} | Seat [ {space 2cm} ]{.box} |
| \multicolumn{2}{c}{**Do not write below this line**} |
:::

(`::: table all-lines` draws every line, `::: table box` one round the table, and `::: table no-lines box` only that one.)

force = {fill 4cm} N

**Questions**: a numbered list. `I.` counts I. II. III., `a)` counts a) b) c), and `ក.` counts in Khmer. A list starts where its first item says, so the questions can have formulas and drawings between them.

```markdown
I. Solve $2x + 3 = 11$. [2 marks]{.grey}
II. Factorise:
    a) $x^2 - 9$
    b) $x^2 + 5x + 6$
```

I. Solve $2x + 3 = 11$. [2 marks]{.grey}
II. Factorise:
    a) $x^2 - 9$
    b) $x^2 + 5x + 6$

**Answers to choose from**: a `::: grid` lays its list out in columns (`::: grid 2` for 2). `::: grid 2 down` goes down the first column, then the second. The answers can be pictures: `- **A.** ![a](images/a.png){width=3cm}`.

```markdown
::: grid
- **A.** $30°$
- **B.** $45°$
- **C.** $60°$
- **D.** $90°$
:::
```

::: grid
- **A.** $30°$
- **B.** $45°$
- **C.** $60°$
- **D.** $90°$
:::

**A figure beside the question**: a plot block with `place: right`, inside the question: after its first line and an empty line, moved in like its parts. Its parts then go beside it. See [[Example - Worksheet]] and [[Cheat sheet - Drawings]].

| Write | You get |
|:------|:--------|
| `## Lesson 1 {.band}` | a heading in a dark band |
| `## Part A {.band .pale .orange}` | a pale band, dark words |
| `## Answers {.center .underline}` | in the middle, underlined |
| `[EASY]{.green}` | a badge: [EASY]{.green} [HARD]{.red} |
| `::: small` ... `:::` | small grey words, for notes |
| `::: frame red` ... `:::` | a box with coloured corners |

The colours: `red`, `orange`, `yellow`, `green`, `teal`, `blue`, `purple`, `pink`, `grey`. Numbers in coloured shapes, and a list's own bullets: see [[Cheat sheet - Document styles]].

## A book or course notes

- One note per chapter. `page-start:` carries the page numbers on from the chapter before.
- `first-header:` with nothing after it leaves the chapter's first page without a header.
- A box for each kind of thing: `> [!IMPORTANT] Theorem 1` for a theorem, `> [!NOTE] Definition` for a definition, `> [!EXAMPLE] Example 1` for a worked example, `> [!TIP]` for a tip and `> [!WARNING]` for a common mistake.
- Numbered equations: `\begin{equation}` ... `\end{equation}` count (1), (2) ... down the chapter. Name one with `\label{sum}` and write `\eqref{sum}` for its number, "(2)", wherever it is needed.
- A table of contents: `[TOC]` on a line of its own lists the headings after it (`#` to `###`). In the PDF each has its page number, as the footer writes it, and takes you there; the PDF's side panel lists them too. On a web page they are links, and in a LaTeX file it is `\tableofcontents`.
- Numbered sections: `section-numbers: 3` in the settings numbers `##` 3.1, 3.2 ... and `###` 3.1.1 ... (the one `#` at the top is the title). `## Exercises {-}` has no number.
- A caption: a line `Figure: words` under a picture or drawing gives "Figure 3.1: words"; `Table: words` above or under a table gives "Table 3.1: words". They are counted down the note.
- Pointing at them: give a heading, figure or table a name, `## Limits {#limits}` or `Figure: The graph {#fig:graph}`, and `\ref{limits}` writes its number, as in "section 3.4" or "Figure 3.1". A name nothing has shows `??`, as in LaTeX.
- `font: Georgia` gives the classic look of a printed book; `heading-font:` is for the headings alone.
- A book to be bound: `margin-inside: 3cm` and `margin-outside: 1.5cm` swap left and right on every other page.
- A whole book from its chapters: a note with `![[Chapter 1]]`, `![[Chapter 2]]` ... on lines of their own puts each chapter in its place (`\input{Chapter 1}` too, and `\include{...}` starts it on a new page). Export that one note.
- Citations: `\cite{key}` or `[@key]` gives [1], and a numbered References list goes at the end (see [[Cheat sheet - LaTeX in Markdown]]).
- An index: `\index{wave}` after a word marks it, `\index{wave!sound}` puts sound under wave; `\printindex` at the end lists them with their page numbers.

## Exports

| Export ▾ | Makes |
|:-------|:------|
| **PDF document** (Ctrl+E) | pages to print or share, with the fonts inside |
| **Web page (HTML)** | a web page; it prints with the header and footer in Chrome and Edge |
| **LaTeX document (TeX)** | a LaTeX file, to compile with `xelatex`: for a print shop, or a teacher who uses LaTeX |
| **Markdown copy (MD)** | a copy of the note with its pictures, to send |

> [!TIP] Khmer documents
> A note with Khmer in it is written in Kantumruy Pro, and lines break between Khmer words. `page-digits: khmer` numbers its pages ១ ២ ៣, and `khmer-font: Moul` gives it another Khmer font (a font that isn't installed can go in a `fonts` folder next to your notes).

#help #documents
