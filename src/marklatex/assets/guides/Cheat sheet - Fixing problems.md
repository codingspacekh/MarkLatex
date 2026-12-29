---
title: Fixing problems
header: MarkLatex | Fixing problems | {date}
footer: What went wrong, and how to put it right | | Page {page} of {pages}
font-size: 10.5
---

# Fixing problems

Find what you see in the tables below. If you can't find it, the four steps at the start work for almost anything.

More: [[Cheat sheet - Start here]], [[Cheat sheet - Writing faster]].

## Find the mistake in four steps

1. **Look where it starts.** Open the **Preview** and find the first thing that looks wrong. The mistake is there or just above it: one mark that isn't closed changes all that follows.
2. **Read what the app says.** Drawings and styles name the line: *plot: line 3: ...* is the third line **inside** the block, counted after its back-ticks.
3. **Cut it in half.** Not sure which part is wrong? Take out half of the block (Ctrl+X). If the rest is right, the mistake is in what you took out: put it back (Ctrl+Z) and halve that.
4. **Start from one that works.** Type `/` on an empty line for a formula, a table or a graph that is right, then change it a little at a time.

Nothing is lost while you try: Ctrl+Z goes back step by step, and **History** has older versions.

## Text and lists

The app says nothing about these: the marks are simply shown as you typed them.

| You see | Because | Write |
|:--------|:--------|:------|
| `#Title`, `-item` or `1.item` as plain words | no space after the mark | `# Title`, `- item`, `1. item` |
| `**bold **` with its stars | a space inside the stars | `**bold**` |
| `_word_` with its lines | the app doesn't use `_` for italic | `*word*` |
| two lines run together | one new line isn't a new paragraph | an empty line between them, or `\` at the end of the first |
| spaces typed in a row become one | that is how Markdown and LaTeX read them | `{space 2cm}`; `{space}` for all that is left of the line |
| a list in a list isn't moved in | only one space before it | 2 spaces or more before its `-` |
| everything below is shown as code | a code block isn't closed | three back-ticks on a line of their own |
| everything below is in the frame | `:::` isn't closed | `:::` on a line of its own |
| a box stops too early | a line in it has no `>` | `>` before every line, the empty ones too |
| `[!INFO]` in a plain quote | there is no such box | `NOTE` `TIP` `IMPORTANT` `WARNING` `CAUTION` `EXAMPLE` `QUOTE` |
| `[words]{color=blurple}` as typed | a colour the app doesn't know | `red` `orange` `yellow` `green` `teal` `blue` `purple` `pink` `grey`, or `#1a7f37` |
| `[words] {color=red}` as typed | a space before the `{` | `[words]{color=red}` |
| `## Title{.band}` as typed | no space before the `{` | `## Title {.band}` |
| `:bok:` as typed | no icon has this name | `:book:` (type `:bo` for the list) |
| `{vspace answer}` as typed | the length has no value | `answer: 3cm` in the settings at the top |
| a page doesn't break at `\newpage` | other words are on its line | `\newpage` on a line of its own |

## Tables

| You see | Because | Write |
|:--------|:--------|:------|
| the rows as plain text | the line of dashes is missing, or has fewer cells than the header | `\|:--\|:--\|` under the first row, a part for each column |
| a cell cut in two | a `\|` inside it, in a formula too | `\\|`, or in a formula `\lvert x \rvert` |
| the first row is bold, and you want none | it is the header | an empty first row: `\| \| \|` |

The easy way: write `| Name | Score |` and press Return. The line of dashes comes by itself.

## Formulas

A formula the app can't read is shown as its LaTeX, in colour. In the PDF it is shown as its LaTeX too.

| You wrote | What is wrong | Write |
|:----------|:--------------|:------|
| `\farc{1}{2}` | the name is spelled wrong | `\frac{1}{2}` |
| `\frac{1}{2` | a `{` has no `}` | `\frac{1}{2}` |
| `\frac{1}` | it needs two parts | `\frac{1}{2}` |
| `\left( x` | `\left` has no `\right` | `\left( x \right)`; for one side only, `\right.` |
| `x^2^3` | two powers on one letter | `x^{2^3}` or `{x^2}^3` |
| `x^10` | only the 1 is raised | `x^{10}` |
| `50%` | `%` starts a comment in LaTeX | `50\%` |
| `\sen x` | not a name LaTeX has | `\operatorname{sen} x` |
| `a \\ b` | a new line needs something round it | `\begin{aligned} a \\ b \end{aligned}` |
| `\begin{cases} ...` | it has no `\end{cases}` | type `\en`: the right end is offered |

And when the dollar signs themselves show:

| You wrote | What is wrong | Write |
|:----------|:--------------|:------|
| `$ x + 1 $` | spaces just inside the `$` | `$x + 1$` |
| `$x + 1` | no `$` at the end | `$x + 1$` |
| `words $$x$$ words` | `$$` is for a line of its own | `$x$` in a sentence |
| `$$`, a formula, then an empty line | the formula isn't closed, or has an empty line in it | `$$` at both ends, and no empty line between |
| `\frac{1}{2}` with no `$` | LaTeX's maths needs its `$` | `$\frac{1}{2}$` |

`\begin{align}` and `\begin{equation}` go on lines of their own, with **no** `$$` round them and no empty line inside.

## Drawings

A line the app can't read is left out, the rest is drawn, and the line is named under the drawing. These are the messages:

| The app says | Because | Write |
|:-------------|:--------|:------|
| `don't know how to draw 'curv'` | the kind of line is spelled wrong | `curve:` |
| `line needs 2 points, not 1` | a point is missing | `line: (0, 0) (1, 1)` |
| `don't know the point 'A'` | A has no place yet | `A = (1, 2)` on a line **above** |
| `don't understand 'purpel'` | a word that isn't one of the looks | `purple` |
| `don't understand 'dashed blue'` | two looks with no comma | `dashed, blue` |
| `don't understand 'hello'` | words with no quotes | `text: (0, 0) "hello"` |
| `can't read the formula '2x +'` | the formula isn't finished | `2x + 1` |
| `can't read the formula 'x²'` | a small ² typed as one letter | `x^2` |
| `can't read the formula '\|x\|'` | bars | `abs(x)` |
| `can't read the formula '\frac{1}{x}'` | LaTeX in a curve | `1/x` |
| `don't know 'sen' in 'sen(x)'` | a function by another name | `sin(x)` |
| `a point is (x, y), or (x, y, z) in space` | another sign between its numbers | `(1, 2)`; a decimal has a point: `(1.5, 2)` |
| `nothing to draw` | no line of the block could be read | start again from `/graph` |
| `the row f(x) has 1 values, but x has 2` | a table of variations with a value missing | as many values as `x:` has |
| `variation: no rows` | no `name:` at the start of a line | `x: 0, 1, 2` |

Nothing is said, but it looks wrong:

| You see | Try |
|:--------|:----|
| the block's words, not a drawing | the word after the back-ticks must be `plot` |
| no curve, or half of one | the formula has no value there: `ln(x)` needs $x > 0$; change `for x from a to b` |
| a curve too flat or too tall | say what the axes show: `axes: x "x", y "y", x from -3 to 3, y from -5 to 5` |
| a circle like an egg | `equal` after `axes: ...` |
| a shape covers another | things are drawn in order: write fills and squares first |

## Settings at the top

| You see | Because | Do |
|:--------|:--------|:---|
| the settings in the page, under a line | they aren't on the very first line, or the second `---` is missing | `---` on line 1, and again after the last setting |
| the same, and both `---` are there | a line in them isn't `name: value` | take it out, or give it a `:` |
| a setting does nothing | its name or its value is spelled wrong: the app doesn't say so | type its first letters and take it from the list; see [[Cheat sheet - Every setting]] |
| no header, columns or page numbers | the preview is one long page | Export ▸ PDF document |
| `{author}` in the footer as typed | there is no such setting | add `author: Ms Dara` |

## Styles

The message is at the top of the preview, and in a window after an export.

| The app says | Do |
|:-------------|:---|
| *no style called "school": there is no school.style in the notes folder* | check its name, or make it: **File ▸ New Style…** |
| *"color: blu" isn't understood: it can be red, pale blue or #1a7f37* | give it one of the values it names |
| *there is no "h7" to style* | headings go from `h1` to `h6`; a name of your own starts with a dot: `.key` |
| *"h2" has a { but no }* | close it: `h2 { color: blue }` |
| *"color = red" isn't "name: value"* | a `:` and not `=` |
| *"h2 color: blue" is out of place* | the `{ }` are missing |

`::: theorem` shows as plain words when no style of the note has `.theorem { ... }`.

## Names, sources and links

| You see | Because | Do |
|:--------|:--------|:---|
| `??` | nothing has the name in `\ref{...}` | give one: `## Title {#name}`; or take it from the list after `\ref{` |
| `[?]` | no source has that key | add it: `/sources`, or `bibliography: refs.bib` at the top |
| *There is no note "Chapter 3" to put in here* | `![[Chapter 3]]` isn't a note of this project | check its name in the list at the left |
| *it is already this note, or one around it* | a note puts itself in | take that line out |
| *There is no note called "..." yet. Make it now?* | a `[[link]]` to a note that isn't there | make it, or correct the link |
| *Can't open this link* | it isn't a web address | begin it with `https://` |
| `[^1]` as typed | the footnote has no words | `[^1]: Its words.` on a line of its own |

## Pictures

| You see | Do |
|:--------|:---|
| *[missing picture: ...]* | the file isn't where the note says: put it in with the **Picture** button, which copies it |
| the same, and the file is there | it is a kind the preview can't show (SVG, HEIC): save it as PNG or JPG |
| `![cat](my cat.png)` as typed | no spaces in the file's name: `my-cat.png` |
| `{width=big}` as typed | a number: `{width=4cm}` or `{width=45%}` |
| no pictures on another computer | send the `images` folder too, or use Export ▸ Markdown copy |

## Exports

| What happens | Do |
|:-------------|:---|
| *Couldn't export: ... Permission denied* | the old PDF is open in another program: close it, or save under another name |
| *Fonts not found* | install the font, or put its `.ttf` file in a folder `fonts` next to your notes |
| a big gap near a page's end | the PDF keeps a drawing with its question: make the drawing smaller (`height: 4`), or put `\newpage` before it |
| a table wider than the page | `font-size: 9`, `paper: a4 landscape`, or fewer columns |
| the web page shows formulas as `$...$` | it loads what draws them from the internet: connect, and open it again |
| a mermaid diagram is only code in the PDF | only the web page draws those: use [[Cheat sheet - Diagrams]] |
| the `.tex` file stops with errors, or its Khmer is missing | compile it with **XeLaTeX**, not pdfLaTeX |

## Import LaTeX

After **File ▸ Import LaTeX…** the app lists what to check.

| The list says | Do |
|:--------------|:---|
| *TikZ drawing is kept as code* | draw it again in a plot block: `/drawing` |
| *These commands have no meaning in a note* | take them out, or make them with `\newcommand` |
| a picture wasn't found | put it in with the **Picture** button |

## The app

| What happens | Do |
|:-------------|:---|
| you can't type in a note | it comes with the app: **Copy into this project** |
| a note is gone | look at the project's name at the foot of the list: another may be open. Is a `#tag` chosen above the list? |
| you wrote over something | Ctrl+Z; after closing the note, **History** |
| *No older versions yet* | a version is kept when you save, at most one every 5 minutes |
| *There is already a note called "..."* | names must differ, and `Notes` and `notes` are the same |
| *A note name can't contain ...* | leave out `/ \ : * ? " < > \|` |
| *isn't saved as UTF-8 text* | open the file in its old program and save it as UTF-8 |
| *Open a project first* | **File ▸ Open Project…**, or New Project… |
| the list of suggestions doesn't open | **Settings ▸ Suggest while I type**; or press Ctrl+Space |
| Return puts in a suggestion when you wanted a new line | press Esc first |
| Khmer letters look wrong | choose a Khmer font: `khmer-font: Battambang` at the top |
| the preview is slow in a very long note | hide it while you write (Ctrl+P), or give each chapter a note |

> [!NOTE] Still stuck?
> Copy the smallest part that goes wrong into a new note. Often the mistake shows by itself there. If it doesn't, send that note with your question: **Help ▸ About MarkLatex** says which version you have, and has the app's web site.

#help #problems
