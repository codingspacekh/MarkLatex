---
title: Your own styles cheat sheet
header: MarkLatex | Your own styles | {date}
footer: One style file for all your notes | | Page {page} of {pages}
header-rule: line
font-size: 10.5
---

```style
h2       { color: #1d4e89; border-bottom: 1.5 solid #1d4e89; space-above: 7mm }
h3       { color: teal; border-left: 4 solid teal }
.theorem { background: #fff8e1; border-left: 3 solid orange; title: "Theorem {number}"; title-color: orange }
.recipe  { border: 0.8 solid purple; radius: 2mm; title: "Try it"; title-background: purple }
.key     { color: red; bold: yes }
list 1   { marker: blue circle; gap: 1mm }
table    { lines: rows; header-background: #1d4e89; header-color: white; stripe: #f3f7fb; padding: 1.3mm 3mm }
code     { background: #f6f8fa; border-left: 3 solid #1d4e89; size: 9.5 }
```

# Your own styles cheat sheet

A **style** says how things look, once: what colour a heading has, what a theorem's box is like. Write it in one file, and every note that asks for it looks the same, in the preview, the PDF, the web page and the LaTeX file. If you know a web page's CSS, you know most of it.

## The first one

::: recipe
1. In the list of notes, press the **+** beside **Styles** (or File ▸ New Style…) and give it a name: `school`. It opens with a few things to change, and its preview shows an example of each:

   ```css
   h2       { color: blue; font: Moul; size: 16 }
   .theorem { background: #fff8e1; border-left: 3 solid orange; title: "Theorem" }
   .key     { color: red; bold: yes }
   ```

2. At the very top of a note, ask for it:

   ```yaml
   ---
   style: school
   ---
   ```

3. Use your own names in its text: `[words]{.key}` and `::: theorem` ... `:::`.
:::

The style is a file, `school.style`, next to the notes. It is in the list under **Styles**, where the buttons at the foot rename and delete it too.

A style can also be in a note: put a `style` block in it (three backquotes and `style`, then the lines, then three backquotes). It is for that note alone, like the one at the top of this cheat sheet; but `style: school` can ask for a note called `school` too, and then that note is under Styles. `style: school, exam` takes both, the second over the first.

### A whole example to learn from

**Maths cheat sheet**, in the Samples tab, is a finished one: a border, icons, coloured boxes and tables, all from the `style` block at its top. To change it, make it a project: **File ▸ New Project…**, then **Cheat sheet**. It has a note for each topic, one that joins them, and `maths.style`, which they share. Change one colour there and look at any of the notes.

### Three that come with the app

| Ask for | What it is | Its own names |
|:--------|:-----------|:--------------|
| `style: exam` | black and white, bold question numbers, `1 / 4` at the foot | `[3 marks]{.marks}`, `::: instructions`, `answer`, `solution` |
| `style: textbook` | blue headings, a box for each kind of block, numbered | `[word]{.term}`, `::: theorem`, `definition`, `example`, `exercise`, `proof`, `remark` |
| `style: cheat-sheet` | small letters in three columns on a turned page | `[words]{.key}`, `::: box`, `::: warn` |

The blocks have Khmer names too, with Khmer titles: `::: ទ្រឹស្តីបទ`, `និយមន័យ`, `ឧទាហរណ៍`, `លំហាត់`, `សម្រាយ`, `ចម្លើយ`, `ដំណោះស្រាយ`. To change one a little, put yours after it: `style: textbook, school`.

## What you can style

| Write | For |
|:------|:----|
| `page { ... }` | the paper and its margins |
| `header { ... }` `footer { ... }` | the top and foot of every page |
| `watermark { ... }` | pale words or a picture across every page |
| `text { ... }` | the words of the whole note |
| `headings { ... }` | every heading |
| `h1 { ... }` to `h6 { ... }` | the headings with one `#`, two ... |
| `list { ... }` | every list; `list 2 { ... }`: a list in a list |
| `numbers { ... }` `bullets { ... }` | only lists with numbers, only those with bullets; `bullets 2` too |
| `table { ... }` | tables |
| `formula { ... }` | formulas on a line of their own |
| `code { ... }` | code blocks |
| `quote { ... }` `frame { ... }` | `> quotes`, and `::: frame` |
| `alerts { ... }` | every `> [!NOTE]`, `> [!TIP]` ...; or one kind: `note`, `tip`, `important`, `warning`, `caution`, `example` |
| `.name { ... }` | a style of your own, by any name, in Khmer too |

`h2, h3 { ... }` is for both. What comes later wins, and `h2` wins over `headings`.

## Your own names

::: theorem Pythagoras
In a right-angled triangle, $a^2 + b^2 = c^2$, where $c$ is the [longest side]{.key}.
:::

```markdown
::: theorem Pythagoras
In a right-angled triangle, $a^2 + b^2 = c^2$, where $c$ is the [longest side]{.key}.
:::
```

- For a block: `::: theorem`, with a few words after it if you like. They go in brackets after the style's `title:`. `{number}` in a title counts: Theorem 1, Theorem 2.
- For words in a line: `[words]{.key}`. A formula inside takes the colour too.
- For one heading: `## Answers {.key}`.
- Without a name, for one place only: `[words]{style="color: teal; size: 1.2em"}` is [a bit bigger]{style="color: teal; size: 1.2em"}.

## What a style can say

### Words

| Say | Values |
|:----|:-------|
| `color:` | `red`, `blue` ... or `#1a7f37` |
| `background:` | the same, or `pale blue`: the light shade that badges have |
| `font:` | a font's name: `Moul`, `Georgia` |
| `khmer-font:` | a font for the Khmer letters only; the Latin ones beside them keep theirs |
| `size:` | points: `16`; or next to the text's: `1.2em`, `120%` |
| `bold:` `italic:` `underline:` | `yes` or `no` |
| `icon:` | an icon before them: `pencil`, `key`, or a sign or an emoji: see [[Cheat sheet - Icons and symbols]] |
| `icon-color:` | the icon's colour, if it isn't the words' |

### Headings and blocks, too

| Say | Values |
|:----|:-------|
| `border:` | a line all round: `1 solid red` (points, then `solid`, `dashed`, `dotted` or `double`, then a colour) |
| `border-left:` and `-right` `-top` `-bottom` | a line at one side; `none` takes it away |
| `padding:` | the room between the box and its words: `4mm`, or `2mm 4mm` (above and below, then beside); or one side: `padding-left:` |
| `radius:` | round corners: `2mm` |
| `align:` | `left`, `center`, `right`; for a block `justify` too |
| `indent:` | the whole of it moved in: `1cm` |
| `space-above:` `space-below:` | the space before and after it: `8mm` |

Formulas and code blocks have these too, but not `align` (a formula has `align: left` or `center`), `bold` nor `icon`.

### Lists

| Say | Values |
|:----|:-------|
| `marker:` | for numbers, a colour and a shape: `square pink`, `solid blue circle`, `bold`; for bullets, a sign and a colour: `star`, `– red`, `→`, or an icon: `:check: green` |
| `indent:` | how far in the list's words are: `1cm` |
| `gap:` | more space between two items: `2mm` |
| `font:` `khmer-font:` `color:` `size:` `bold:` `italic:` | the items' words (and what is under them) |

```css
list 1    { marker: square pink; indent: 1cm; gap: 2mm }
list 2    { marker: diamond yellow }
numbers   { marker: I pink square, ក yellow diamond, ១ blue circle }
bullets 2 { marker: – red }
```

### Tables

| Say | Values |
|:----|:-------|
| `lines:` | `none`, `rows` (under each row), `box` (rows, and one round it all), `outside` (only round it), `all` |
| `line-color:` | the lines' colour |
| `header-background:` `header-color:` | the first row's; `header-background: none` for no shading |
| `stripe:` | every second row's background |
| `padding:` | the room in each cell: `1.5mm 3mm` |
| `align:` | where the table is: `left`, `center`, `right` |
| `color:` `background:` `font:` `size:` | all of its words, all of its rows |

### Alerts and blocks of your own

| Say | Values |
|:----|:-------|
| `title:` | words at its top: `"Theorem {number}"`; for an alert, in place of "Note": `note { title: "ចំណាំ" }` |
| `title-color:` `title-font:` | how they look |
| `title-background:` | the title on a band of this colour |

### The text and the page

| Say | Values |
|:----|:-------|
| `text {` `font:` `khmer-font:` `size:` `color:` | the whole note's |
| `text {` `align:` `indent:` `space-below:` `line-spacing:` `hyphenate:` | its paragraphs |
| `page {` `paper:` `orientation:` `margin:` `columns:` | as in a note's settings: `paper: a4`, `margin: 2cm 3cm` |
| `page {` `digits: khmer` | page numbers ១ ២ ៣ |
| `page {` `border:` | a line around every page: `double blue`; also `border-gap: 1cm`, `border-pages: first`, `border-corners: fancy`, `border-around: text` |
| `headings {` `numbers: yes` | 1, 1.1 ... before `##` and `###` |

### Headers and footers

| Say | Values |
|:----|:-------|
| `words:` | left, centre and right, in quotes: `"Grade 12 \| {title} \| {page} of {pages}"` |
| `first-words:` `last-words:` | the first page's own, the last page's own; `""` for none |
| `color:` `background:` | its words, and a band behind them (the band is in the PDF only) |
| `font:` | its words' font |
| `line:` | `line`, `double`, `thick`, `both`, `bar` or `none` |
| `logo:` | a picture at the header's left: `images/logo.png` |

```css
header { words: "Grade 12 | | {date}"; color: white; background: #1d4e89 }
footer { words: "| {page} / {pages} |"; line: none }
```

### A watermark

| Say | Values |
|:----|:-------|
| `words:` or `image:` | `"DRAFT"`, or `images/logo.png` |
| `color:` `font:` `opacity:` `angle:` | `red`, `Moul`, `10%`, `45` |
| `size:` | `60%` of the page's width, or `90` (points) |
| `layer:` | `behind` the words, or `over` them |

CSS's own names are understood as well: `font-size`, `font-weight: bold`, `text-align`, `margin-top`, `border-radius`, `background-color`.

## Good to know

- **A note's own settings win.** With `font-size: 9` at its top, a note keeps it, whatever its style says. So does one heading's own `{.green}`, and a list in `::: list` or a table in `::: table`.
- **A mistake is told, not hidden.** What can't be read is left out, and shown in red at the top of the preview with its line: `school.style, line 2: a heading can't have "colr" (did you mean "color"?)`. The rest still works.
- **The PDF is exact; the preview is simpler.** The preview shows colours, fonts, sizes and boxes. Lines round a box, round corners and exact spaces are in the PDF and on the web page.
- **The app suggests as you type**: styles after `style:`, your own names after `:::` and `[words]{.`, and in a style what can be said and its values. Ctrl+Space shows them all.
- `/* ... */` is a comment.

See also [[Cheat sheet - Every setting]] for the settings a note can have by itself, and [[Cheat sheet - Fixing problems]] for what the app says when it can't read a style.

#help #documents
