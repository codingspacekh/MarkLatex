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
```

# Your own styles cheat sheet

A **style** says how things look, once: what colour a heading has, what a theorem's box is like. Write it in one file, and every note that asks for it looks the same, in the preview, the PDF, the web page and the LaTeX file. If you know a web page's CSS, you know most of it.

## The first one

::: recipe
1. In your notes folder, make a note called `school`, and put this in it:

   ````
   ```style
   h2       { color: blue; font: Moul; size: 16 }
   .theorem { background: #fff8e1; border-left: 3 solid orange; title: "Theorem" }
   .key     { color: red; bold: yes }
   ```
   ````

2. At the top of any other note, ask for it:

   ```yaml
   ---
   style: school
   ---
   ```

3. Use your own names in its text: `[words]{.key}` and `::: theorem` ... `:::`.
:::

A plain file called `school.style`, with only the lines inside the block, works too. So does a `style` block in the note itself, for that note alone: this cheat sheet has one at its top. `style: school, exam` takes both, the second over the first.

## What you can style

| Write | For |
|:------|:----|
| `page { ... }` | the paper and its margins |
| `text { ... }` | the words of the whole note |
| `headings { ... }` | every heading |
| `h1 { ... }` to `h6 { ... }` | the headings with one `#`, two ... |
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
| `size:` | points: `16`; or next to the text's: `1.2em`, `120%` |
| `bold:` `italic:` `underline:` | `yes` or `no` |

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

### Blocks of your own

| Say | Values |
|:----|:-------|
| `title:` | words at its top: `"Theorem {number}"` |
| `title-color:` `title-font:` | how they look |
| `title-background:` | the title on a band of this colour |

### The text and the page

| Say | Values |
|:----|:-------|
| `text {` `font:` `khmer-font:` `size:` `color:` | the whole note's |
| `text {` `align:` `indent:` `space-below:` `line-spacing:` `hyphenate:` | its paragraphs |
| `page {` `paper:` `orientation:` `margin:` `columns:` | as in a note's settings: `paper: a4`, `margin: 2cm 3cm` |

CSS's own names are understood as well: `font-size`, `font-weight: bold`, `text-align`, `margin-top`, `border-radius`, `background-color`.

## Good to know

- **A note's own settings win.** With `font-size: 9` at its top, a note keeps it, whatever its style says. So does one heading's own `{.green}`.
- **A mistake is told, not hidden.** What can't be read is left out, and shown in red at the top of the preview with its line: `school.style, line 2: a heading can't have "colr" (did you mean "color"?)`. The rest still works.
- **The PDF is exact; the preview is simpler.** The preview shows colours, fonts, sizes and boxes. Lines round a box, round corners and exact spaces are in the PDF and on the web page.
- `/* ... */` is a comment.

See also [[Cheat sheet - Document styles]] for the settings a note can have by itself.

#help #documents
