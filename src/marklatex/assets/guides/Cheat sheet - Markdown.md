---
title: Markdown cheat sheet
header: MarkLatex | Markdown cheat sheet | {date}
footer: Plain text with a few marks | | Page {page} of {pages}
columns: 2
font-size: 9.5
---

# Markdown cheat sheet

Markdown is plain text with a few marks for formatting. Type on the left. Click **Preview** (or press Ctrl+P) to see the result on the right, as you type: the two scroll together. Your notes are ordinary *.md* files, so any editor can open them.

> [!TIP] A whole book to learn from
> **Samples ▸ MarkLatex user guide** is a book about the app, made with the app: export it as a PDF to see a title page, contents, chapters and an index, then copy it into your project to see how each page is written.

New to the app? [[Cheat sheet - Start here]]. Something wrong? [[Cheat sheet - Fixing problems]]. Type less: [[Cheat sheet - Writing faster]].

More: [[Cheat sheet - Math]] for formulas, [[Cheat sheet - LaTeX in Markdown]], [[Cheat sheet - Chemistry]], [[Cheat sheet - Drawings]] for graphs and figures, [[Cheat sheet - Graphs of functions]], [[Cheat sheet - Diagrams]], [[Cheat sheet - Geometry]] and [[Cheat sheet - Physics diagrams]] for figures, [[Cheat sheet - Worksheets and books]] for pages, headers and exams, [[Cheat sheet - Document styles]] for ready-made looks.

## Using MarkLatex

| To | Do |
|:---|:---|
| start a book, a course, a set of papers | **File ▸ New Project…**: Empty, Book, Exam paper, Worksheet or Cheat sheet |
| open a folder of notes | **File ▸ Open Project…** (its `.md` files are the notes) |
| switch projects, or close one | click the project's name at the foot of the list |
| a new note | **+** or Ctrl+N: an empty note, Untitled |
| rename, pin, delete a note | the pencil, the star and the bin under the list |
| find words in every note | the **Search** tab |
| only the notes with a `#tag` | the menu above the list (*All notes*) |
| start a table, a formula, a graph ... | `/` on an empty line, then choose |
| an older version of a note | **History** (the clock): notes save by themselves |
| a cheat sheet | the **?** button; **Copy into this project** to change one |
| a whole document to learn from | the **Samples** tab |
| use a LaTeX file you have | **File ▸ Import LaTeX…** |
| print or share | **Export ▾**: PDF, web page, LaTeX or a Markdown copy |
| size, colours, line numbers | **Settings** (the gear, Ctrl+,) |

With no note open, the welcome page offers new and recent projects.

## Words

| You write | You get |
|:----------|:--------|
| `**bold**` | **bold** |
| `*italic*` | *italic* |
| `[OK]{.green}` | a badge: [OK]{.green} |
| `[1]{.circle .blue}` | a number in a shape: [1]{.circle .blue} (or `.square`, `.diamond`, `.rounded`) |
| `[x = 2]{.box}` | words in a box: [x = 2]{.box} |
| `$x^2$` | a formula: $x^2$ |
| `\$5` | a dollar sign: \$5 |
| `\*` `\_` `\#` `1\.` | the mark itself: \* \_ \# 1\. |
| `~~old~~` | struck out: ~~old~~ |
| `==key words==` | marked in yellow: ==key words== |
| `H~2~O` `x^2^` | small and low, small and high: H~2~O, x^2^ |
| `<kbd>Ctrl</kbd>` | a key: <kbd>Ctrl</kbd> |
| `a fact[^1]` | a footnote's number[^1]; its words go on a line of their own, anywhere: `[^1]: The source.` |
| `<!-- a note to me -->` | nothing: a comment only shows in the editor |

Code in a sentence goes between two back-ticks (the key left of 1): `print("hi")`.

A line that ends with a back-slash `\` breaks there:\
the next line starts under it, in the same paragraph.

An empty line between two lines starts a new paragraph.

## Headings

| You write | You get |
|:----------|:--------|
| `# Title` | the biggest heading: one per note |
| `## Part` | a part of the note |
| `### Section` | a smaller one (`####` to `######` too) |
| `## Part {.center}` | in the middle of the page |
| `## Part {.underline}` | underlined |
| `## Part {.blue}` | its words in a colour |
| `## Lesson 1 {.band}` | in a dark band across the page |

## Lists

```markdown
- a bullet
- another
  - one level in: 2 spaces first
    - and one more

1. first
2. second, and a line
   moved in under it: more of its words.
```

- a bullet
- another
  - one level in: 2 spaces first
    - and one more

1. first
2. second, and a line
   moved in under it: more of its words.

A numbered list counts the way its first item does:

| Start with | Counts |
|:-----------|:-------|
| `1.` or `1)` | 1. 2. 3. |
| `I.` | I. II. III. (Roman) |
| `A.` `a.` | letters |
| `i.` | i. ii. iii. |
| `ក.` `១.` | Khmer letters, Khmer digits |
| `3.` | starts at 3 |

Numbers that jump, like an answer key's `1.` `7.` `12.`, stay as written.

```markdown
- [ ] a box to tick
- [x] a ticked box

Catalyst
: speeds up a reaction without being used up.
```

- [ ] a box to tick
- [x] a ticked box

Catalyst
: speeds up a reaction without being used up.

[^1]: Footnotes come together at the end of the note, numbered in the order they come.

## Links, notes and tags

| You write | You get |
|:----------|:--------|
| `[Python](https://www.python.org)` | [Python](https://www.python.org) |
| `[[Cheat sheet - Math]]` | a link to another note: [[Cheat sheet - Math]] (a note of the project, or a cheat sheet) |
| `#school` | a tag: #school |
| `![a cat](images/cat.png)` | a picture, at its own size |
| `![a cat](images/cat.png){width=4cm}` | the same, 4 cm wide |
| `![a cat](images/cat.png){width=45%}` | the same, 45% as wide as the text |

The **Picture** button puts a picture in for you: it copies the picture into the `images` folder next to your notes. The menu above the list of notes shows only the notes with one tag.

A picture sits in its line like a word, so two that fit on one line are **side by side**. In a table's cell, a picture too wide for its column is made smaller. A `::: grid` puts words under each one:

```markdown
![a](images/a.png){width=45%} ![b](images/b.png){width=45%}

| Animal | Picture |
|:-------|:-------:|
| Cat    | ![a cat](images/cat.png){width=3cm} |

::: grid 2
- ![a](images/a.png) \
  (a) Before
- ![b](images/b.png) \
  (b) After
:::
Figure: The two together
```

## Quotes and boxes

```markdown
> A quote. It can hold **bold**, lists and formulas.

> [!TIP] Check your answer
> Put it back into the question.
```

> A quote. It can hold **bold**, lists and formulas.

> [!TIP] Check your answer
> Put it back into the question.

The kinds of box: `[!NOTE]` [blue]{.blue}, `[!TIP]` [green]{.green}, `[!IMPORTANT]` [purple]{.purple}, `[!WARNING]` [yellow]{.yellow}, `[!CAUTION]` [red]{.red}, `[!EXAMPLE]` [teal]{.teal} and `[!QUOTE]` [grey]{.grey}. Words after the kind are the box's title; without them the title is the kind.

> [!WARNING]
> Every line of a box starts with `>`, the empty ones too.

## Tables

```markdown
| Name | Day    | Score |
|:-----|:------:|------:|
| Dara | Monday |    18 |
| Sok  | Friday |     9 |
```

| Name | Day    | Score |
|:-----|:------:|------:|
| Dara | Monday |    18 |
| Sok  | Friday |     9 |

The `:` in the line of dashes lines a column up: `:---` left, `:---:` middle, `---:` right. The columns don't need to line up in the text: one `|` between each two cells is enough. A cell can hold a formula, like $\frac{1}{2}$.

## Code blocks

Put a line of three back-ticks (```) before the code, and another after it. A word straight after the first three back-ticks says the language, like python:

```python
for name in ["Dara", "Sok"]:
    print("Hello,", name)
```

A code block whose language is **plot**, **variation** or **mermaid** is drawn instead of shown as code: graphs and figures ([[Cheat sheet - Drawings]]), tables of variations ([[Cheat sheet - Math]]), and diagrams (drawn in the web page only).

## Lines and pages

| You write | You get |
|:----------|:--------|
| `---` on its own line | a line across the page |
| `\newpage` on its own line | a new page in the PDF |
| `\` or `<br>` at a line's end | a new line in the same paragraph |
| `{space 2cm}` `{space}` | an empty space; one to the end of the line |
| `{vspace 1cm}` | an empty space down the page |
| `::: center` ... `:::` | what is between, in the middle (or `right`, or `indent 1cm`) |

Lengths can have names, set once at the top of the note: see Spaces in [[Cheat sheet - Worksheets and books]].

## Fonts

```markdown
[Sok Dara]{font="Sora"} wrote [x = 2]{font="Source Code Pro"}
```

[Sok Dara]{font="Sora"} wrote [x = 2]{font="Source Code Pro"}

Any font on the computer works, like `[សាលារៀន]{font="Moul"}`. Moul and 21 other Khmer fonts ([[Cheat sheet - Khmer fonts]]) and 38 English ones ([[Cheat sheet - English fonts]]) come with the app; another font that isn't installed can go in a `fonts` folder next to your notes. A whole note gets its own fonts in its settings at the top (`font: Georgia`, `khmer-font: Battambang`): see [[Cheat sheet - Worksheets and books]]. A Khmer note is written in Kantumruy Pro unless it says otherwise.

## Icons and emoji

```markdown
:book: Read page 12, :clock: 20 minutes, [:star:]{color="orange"} for a perfect score 🏆
```

:book: Read page 12, :clock: 20 minutes, [:star:]{color="orange"} for a perfect score 🏆

Type `:` and a letter to see the icons, or look in [[Cheat sheet - Icons and symbols]].

## Keys

| Key | Does |
|:----|:-----|
| Ctrl+B / Ctrl+I | bold / italic |
| Ctrl+H | heading |
| Ctrl+L | list |
| Ctrl+K | link |
| `/` on an empty line | a table, a formula, a graph, a box ... |
| Tab, Return | take a suggestion; Tab again: its next empty place |
| Return in a list | the next item; on an empty one, the end of the list |
| Tab in a table | the next cell, or a new row |
| Ctrl+Space | suggestions, any time |
| Ctrl+S | save (it also saves by itself) |
| Ctrl+N / Ctrl+O | new note / open a .md file |
| Ctrl+W | close the tab |
| Ctrl+F | find a note by its name |
| Ctrl+P | show or hide the preview (each tab opens without it) |
| Ctrl+E | export a PDF |
| Ctrl+\ | show or hide the list of notes |
| Ctrl+, | settings |
| Ctrl+/ | every key |

On a Mac, Cmd takes the place of Ctrl.

> [!NOTE] Not in this app
> `_underscores_` for italic show as they are typed. Use `*one star*` for italic.

#help #markdown
