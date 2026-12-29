---
title: Writing faster
header: MarkLatex | Writing faster | {date}
footer: Suggestions, snippets, Tab and Return | | Page {page} of {pages}
font-size: 10.5
---

# Writing faster

While you type, a list opens under the cursor with what could come next. It knows Markdown, LaTeX, the settings, the styles, the drawings, and the names in your own notes.

More: [[Cheat sheet - Start here]], [[Cheat sheet - Fixing problems]].

## The keys

| Key | Does |
|:----|:-----|
| <kbd>↑</kbd> <kbd>↓</kbd> | choose in the list |
| <kbd>Tab</kbd> or <kbd>Return</kbd> | put the chosen one in |
| <kbd>Tab</kbd> again | go to its next empty place |
| <kbd>Esc</kbd> | close the list, and forget the empty places |
| <kbd>Ctrl</kbd>+<kbd>Space</kbd> | open the list without typing first |

**Fill in a fraction without the arrow keys**: type `\fr`, Tab, `a`, Tab, `b`, Tab. You have `\frac{a}{b}` and the cursor is after it. A fraction inside a fraction works too: the inner one is filled in first.

If you don't know a name, type what it is: `\integral` finds `\int`, `\matrix` finds `\begin{pmatrix}`, and `color` in the settings finds `header-color:`. Three letters are enough. Commands the note already uses come first.

## Start a block with /

On an empty line, type `/`. The whole list opens; go on typing to make it shorter.

| Type | You get |
|:-----|:--------|
| `/table` `/table3` | a table with 2 or 3 columns |
| `/formula` `/equation` | a formula on its own line; one with a number |
| `/working` `/system` `/matrix` | lines lined up at =, a system of equations, a matrix |
| `/chemistry` | a chemical equation |
| `/graph` `/drawing` `/circuit` `/barchart` | a drawing to change |
| `/variation` | a table of variations |
| `/picture` `/figure` | a picture; one with a number and a name |
| `/note` `/tip` `/warning` `/example` `/theorem` | a coloured box |
| `/frame` `/columns` | a frame; a list in 2 columns |
| `/choices` `/answer` `/tasks` | answers A to D, lines to write on, boxes to tick |
| `/contents` `/newpage` | the table of contents, a new page |
| `/code` `/style` `/sources` | a code block, a style, a source to cite |

On the note's first line, `---` offers its settings.

## What opens the list

| Where | Type | You are offered |
|:------|:-----|:----------------|
| a formula | `\al` | $\alpha$, and every command the app can draw |
| plain words | `\al` | the same, put in with its `$ $`: `$\alpha$` |
| plain words | `\sec` `\begin{` | LaTeX's headings, lists, tables, theorems |
| an open `\begin{center}` | `\en` | `\end{center}` |
| `\SI{9.8}{` | `\me` | units: `\metre` |
| the settings at the top | `foot` | the settings you haven't used yet, then their values |
| a header or footer | `{` | `{page}` `{pages}` `{title}` `{date}` |
| a line's start | three back-ticks, `:::`, `> [!` | kinds of blocks, frames and boxes |
| after a heading | `{` | its looks: `.band`, `.center`, a colour, a name |
| after `[words]` | `{` | a colour, a font, a style, a line under them |
| words | `:bo` | icons: :book: |
| a plot block | `cur`, then after a comma `da` | every kind of line; `dashed`, colours, labels |
| a style | `h2 { co` | what a style can say, and its values |

## Your own names

The list reads your notes, so you don't have to remember what you called things.

| Type | You are offered |
|:-----|:----------------|
| `\ref{` `\eqref{` `\cref{` | the names you gave to headings, figures, tables and equations |
| `\cite{` or `[@` | your sources, from the note or its `.bib` file |
| `[[` `![[` `\input{` | the project's other notes |
| `![words](` | the pictures in the `images` folder |
| `[^` | the next footnote's number; at a line's start, one whose words are missing |
| `#ex` | tags you used in other notes |
| `\` and a letter | the commands and boxes you made with `\newcommand` and `\newtheorem` |
| a long word's first letters, then Ctrl+Space | words you wrote before in this note |

## Lists and tables go on by themselves

- <kbd>Return</kbd> at the end of a list item starts the next one: `-`, `- [ ]`, `3.`, `c)`, `ខ.`, `>`. In the middle of a numbered list, the numbers after it move on by one.
- <kbd>Return</kbd> on an empty item ends the list.
- <kbd>Tab</kbd> on an empty item moves it in, to be a list inside the one above.
- Write a table's first row, `| Name | Score |`, and press <kbd>Return</kbd>: the line of dashes and an empty row are put in for you.
- <kbd>Tab</kbd> in a table goes to the next cell, and from the last cell to a new row. <kbd>Return</kbd> on an empty row ends the table.

## Keys for marks

Choose some words first, or press the key and type.

| Key | Does | Key | Does |
|:----|:-----|:----|:-----|
| Ctrl+B | bold | Ctrl+K | a link |
| Ctrl+I | italic | Ctrl+H | a heading: `#`, `##`, `###`, none |
| Ctrl+L | a list | Ctrl+/ | every key |

On a Mac, Cmd takes the place of Ctrl, but the list is still Ctrl+Space.

> [!NOTE] Too much help?
> **Settings ▸ Suggest while I type** switches off the list, and with it what Return and Tab do in lists and tables.

#help #writing
