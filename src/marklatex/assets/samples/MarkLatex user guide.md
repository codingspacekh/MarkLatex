---
title: MarkLatex user guide
book: MarkLatex user guide
header: {book} | | *How to write notes, papers and books*
footer: MarkLatex | | Page {page} of {pages}
first-header:
first-footer:
section-numbers: yes
---

# MarkLatex user guide {.center}

::: small
A book about the app, made with the app. Read it here, or press **Export ▸ PDF document** to see it as a printed book: a title page, a table of contents with page numbers, chapters on their own pages, numbered sections, figures and an index.
:::

> [!TIP] Learn from its text
> This guide is one note. Click **Copy into this project** in the bar above it (start typing if it has gone), and you have your own copy to change: every page shows how it is written. The cheat sheets (the **?** button) have more on each part; *Start here* says which one to read.

\newpage

\tableofcontents

\newpage

## Getting started

### Projects

A **project**\index{project} is a folder of notes: a book, a course, a set of exam papers. One project is open at a time, and the list on the left shows only its notes. When the app starts, the project you had open last opens again.

| To | Do |
|:---|:---|
| make a project | **File ▸ New Project…**, or *New project* on the welcome page |
| open a folder as a project | **File ▸ Open Project…**: its `.md` files are the notes |
| switch to another | click the project's name at the foot of the list |
| close it | **Close Project**, in that same menu |

A new project starts **Empty** (one empty note, Untitled), as a **Book** (a book note and two chapters, already joined: see section \ref{books}), an **Exam paper**, a **Worksheet** or a **Cheat sheet** (a note for each topic, and a style they share), ready to change.

### The welcome page

When no note is open, the **welcome page**\index{welcome page} fills the window: start a note or a project, open one you used before, or read the cheat sheets and the samples. The toolbar comes back as soon as a note is open.

### Notes

A **note**\index{note} is a plain text file (`.md`) in the project's folder: any other editor can open it too.

- **+** (or Ctrl+N) makes an empty note, *Untitled*. The pencil at the foot of the list renames it, the star pins it to the top, and the bin deletes it.
- A click on a note opens it in a tab. Several tabs can be open at once; Ctrl+W closes one.
- Notes save by themselves a moment after you stop typing. **History** (the clock) brings back an older version.
- **Search** in the sidebar finds words in every note of the project. A `#tag` in a note puts it under that tag in the menu above the list (*All notes*).

### Writing and the preview

Type on the left; **Preview** (Ctrl+P) shows the result on the right, as you type. The two scroll together: scroll either one and the other shows the same part of the note.

Suggestions come up as you type (Markdown, LaTeX, settings, styles, names of notes): Tab takes one, Tab again goes to its next empty place, and Ctrl+Space shows them any time. A `/` on an empty line offers whole blocks: a table, a formula, a graph, a box\index{suggestions}. More in the cheat sheet *Writing faster*.

### When something looks wrong

A mark that isn't closed is shown as you typed it, a formula the app can't read is shown as its LaTeX, and a line of a drawing it can't read is named under the drawing\index{problems}. The cheat sheet *Fixing problems* lists what you can see, why, and what to write instead.

\newpage

## Writing

### Words and paragraphs

| You write | You get |
|:----------|:--------|
| `**bold**` and `*italic*` | **bold** and *italic* |
| `==key words==` | ==key words== |
| `~~old~~` | ~~old~~ |
| `H~2~O` and `x^2^` | H~2~O and x^2^ |
| `[EASY]{.green}` | a badge: [EASY]{.green} |
| a word between back-ticks | `code` |

An empty line starts a new paragraph. A line that ends with `\` breaks there, in the same paragraph.

### Headings

`#` is the title, `##` a chapter or part, `###` a section, down to `######`. A heading can be centred, coloured or put in a band:

```markdown
## Lesson 1 {.band}
## Answers {.center .underline}
## Part A {.band .pale .orange}
```

### Lists

```markdown
- a bullet
  - one level in: two spaces first
1. first
2. second
- [ ] a box to tick
```

- a bullet
  - one level in: two spaces first

1. first
2. second

- [ ] a box to tick

A numbered list counts the way its first item does: `I.` in Roman numbers, `a)` in letters, `ក.` in Khmer letters.

### Links, pictures and footnotes

- `[a web page](https://example.com)` is a link; `[[Chapter 1]]` is a link to another note.
- The **Picture** button copies a picture into the project's `images` folder and writes `![words](images/name.png)` for you.
- `a fact[^1]` puts a footnote's number there; the footnote's words go on a line of their own, `[^1]: Where it comes from.`, and are gathered at the end of the note.

### Boxes

```markdown
> [!TIP] Check your answer
> Put it back into the question.
```

> [!TIP] Check your answer
> Put it back into the question.

The kinds: `[!NOTE]` [blue]{.blue}, `[!TIP]` [green]{.green}, `[!IMPORTANT]` [purple]{.purple}, `[!WARNING]` [yellow]{.yellow}, `[!CAUTION]` [red]{.red}, `[!EXAMPLE]` [teal]{.teal} and `[!QUOTE]` [grey]{.grey}.

### Tables

```markdown
| Name | Score |
|:-----|------:|
| Dara |    18 |
| Sok  |     9 |
```

| Name | Score |
|:-----|------:|
| Dara |    18 |
| Sok  |     9 |

Table: Two students and their scores {#tab:scores}

A line `Table: words` under a table numbers it; Table \ref{tab:scores} is the one above.

\newpage

## Formulas {#formulas}

### In a sentence and on their own line

A formula between dollar signs sits in the sentence: `$x^2 + y^2 = r^2$` gives $x^2 + y^2 = r^2$\index{formula}. Between two `$$` it has a line of its own:

$$
x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}
$$

### Numbered equations

```latex
\begin{equation}
E = mc^2 \label{energy}
\end{equation}
```

\begin{equation}
E = mc^2 \label{energy}
\end{equation}

`\eqref{energy}` then writes its number wherever you need it: \eqref{energy}.

### Chemistry

`\ce{2H2 + O2 -> 2H2O}` writes a reaction: $\ce{2H2 + O2 -> 2H2O}$.

More in the cheat sheets: *Math*, *LaTeX in Markdown* and *Chemistry*.

\newpage

## Drawings {#drawings}

### A graph

A code block whose language is **plot** is drawn\index{graph}. These lines, after a line of three back-ticks and the word plot, and before a line of three back-ticks:

```text
axes: x "x", y "y", numbers, x from -2 to 5, y from -5 to 6
curve: y = x^2 - 3x - 2 for x from -1.6 to 4.6, blue
line: (1.5, -5) (1.5, 6), dashed, grey, label "x = 1.5" above
point: (1.5, -4.25), label "vertex" below
width: 6
height: 4
```

draw this:

```plot
axes: x "x", y "y", numbers, x from -2 to 5, y from -5 to 6
curve: y = x^2 - 3x - 2 for x from -1.6 to 4.6, blue
line: (1.5, -5) (1.5, 6), dashed, grey, label "x = 1.5" above
point: (1.5, -4.25), label "vertex" below
width: 6
height: 4
```

Figure: The graph of $y = x^2 - 3x - 2$ {#fig:parabola}

Figure \ref{fig:parabola} has a caption: a line `Figure: words` under a drawing or a picture.

### A table of variations

The language **variation** makes one (the cheat sheets *Drawings*, *Graphs of functions*, *Geometry*, *Physics diagrams* and *Diagrams* show many more drawings):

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

\newpage

## Pages {#pages}

### The settings at the top

A note's settings go at its very top, between two lines of three dashes. They don't show in the preview; they shape the printed pages\index{settings}. Type a few letters there and the suggestions list them all. This guide starts like this:

```yaml
---
header: {book} | | *How to write notes, papers and books*
footer: MarkLatex | | Page {page} of {pages}
section-numbers: yes
---
```

| Setting | Does |
|:--------|:-----|
| `header:` `footer:` | words at the top and bottom of every page, in three parts: left, middle, right |
| `{page}` `{pages}` `{date}` | the page's number, how many pages, today |
| `first-header:` | page 1's own header (empty: none) |
| `section-numbers: yes` | numbers the headings, as in this guide |
| `columns: 2` | two columns, for a cheat sheet |
| `paper: a5` `margin: 2cm` | the paper and its margins |
| `font: Georgia` | the words' font |

### New pages

`\newpage` on a line of its own starts a new page; each chapter of this guide starts with one. The PDF keeps a heading with the words under it, and never leaves one line of a paragraph alone at the top or bottom of a page.

### An exam's front page

A `::: frame blue` box round a table whose first row is empty (open your copy to see how):

::: frame blue
| | |
|:---|:---|
| **Name:** {fill} | **Subject:** Mathematics |
| **Class:** {fill} | **Time:** 90 minutes |
:::

`{fill}` is a dotted line to write on. See the cheat sheet *Worksheets and books*, and the *Exam paper* and *Worksheet* kinds of project.

\newpage

## Books {#books}

### One note per chapter

A long book is easier as one note per chapter\index{book}, and one more note that joins them:

```latex
\tableofcontents

\include{Chapter 1}
\include{Chapter 2}
```

- `\include{Chapter 1}` puts that note in its place, on a new page.
- `\input{Chapter 1}`, or `![[Chapter 1]]`, puts it in without a new page.
- `\tableofcontents` (or `[TOC]`) lists the headings, with their page numbers in the PDF.

Export the book note, and the whole book comes out as one PDF. A **Book** project starts this way: a book note and two chapters, already joined.

### Numbers that follow

Sections, figures, tables and equations are numbered for you, and `\ref{name}` or `\eqref{name}` finds the number: section \ref{books} is this chapter, Figure \ref{fig:parabola} is the parabola, and \eqref{energy} is Einstein's equation.

### Citations and an index

`\cite{key}` points to a book or paper in a list of references, and `\index{word}` marks a word for the index: `\printindex` at the end lists them with their page numbers, like the index at the end of this guide.

\newpage

## Sharing your work {#export}

**Export ▾** makes\index{export}:

| Export ▾ | Makes |
|:---------|:------|
| **PDF document** (Ctrl+E) | pages to print or send, with the fonts inside |
| **Web page (HTML)** | a page for a browser, that prints with its header and footer |
| **LaTeX document (TeX)** | a `.tex` file, to compile with `xelatex` |
| **Markdown copy (MD)** | a copy of the note with its pictures |

> [!NOTE] Khmer
> A note with Khmer in it is written in Kantumruy Pro, and its lines break between Khmer words. `page-digits: khmer` numbers the pages ១ ២ ៣.

### Keys

| Key | Does |
|:----|:-----|
| Ctrl+N | a new note |
| Ctrl+O | open a `.md` file from anywhere |
| Ctrl+S | save (it saves by itself too) |
| Ctrl+W | close the tab |
| Ctrl+B, Ctrl+I | bold, italic |
| Ctrl+H, Ctrl+L, Ctrl+K | a heading, a list, a link |
| Ctrl+P | show or hide the preview |
| Ctrl+E | export a PDF |
| Ctrl+F | find a note by its name |
| Ctrl+\ | show or hide the list of notes |
| Ctrl+, | settings |
| Ctrl+/ | all the keys |

On a Mac, Cmd takes the place of Ctrl.

\newpage

\printindex
