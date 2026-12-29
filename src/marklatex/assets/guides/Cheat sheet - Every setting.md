---
title: Every setting
header: MarkLatex | Every setting | {date}
footer: What a note can say at its top | | Page {page} of {pages}
font-size: 10.5
---

# Every setting

A note's settings are at its very top, between two lines of three dashes. Each is a name, a `:` and a value. Type `---` on the first line and the app starts them for you; then a few letters of a name, and the list shows what fits.

```yaml
---
title: Algebra worksheet 3
header: Grade 10 | **Algebra** | {date}
footer: Page {page} of {pages}
columns: 2
---
```

- The preview shows the fonts, the colours and the spaces. The paper, the margins, the columns, the header and the footer are in the **PDF**.
- A name the app doesn't know changes nothing and gives no message: see [[Cheat sheet - Fixing problems]].
- A `school.style` file can say most of these once, for many notes: see [[Cheat sheet - Your own styles]].

More: [[Cheat sheet - Worksheets and books]] and [[Cheat sheet - Document styles]] show them at work.

## The paper

| Setting | Values | Does |
|:--------|:-------|:-----|
| `paper:` | `a3` `a4` `a5` `a6` `b5` `letter` `legal` | the paper; `a5 landscape` turns it |
| `orientation:` | `portrait` `landscape` | the same, on a line of its own |
| `margin:` | `2cm`; `2cm 3cm` | all round; top and bottom, then the sides. One side: `margin-top:` `margin-right:` `margin-bottom:` `margin-left:` |
| `margin-inside:` `margin-outside:` | `3cm` | for a bound book: they swap on every other page |
| `columns:` | `1` `2` `3` | columns of text |

## The header and the footer

A `|` splits a line in three: left, centre, right. `{page}`, `{pages}`, `{title}`, `{date}` and the name of any setting are filled in.

| Setting | Values | Does |
|:--------|:-------|:-----|
| `header:` `footer:` | words | at the top and the bottom of every page |
| `first-header:` `first-footer:` | words, or nothing | page 1's own |
| `last-header:` `last-footer:` | words, or nothing | the last page's own |
| `header-rule:` `footer-rule:` | `line` `double` `thick` `bar` `both` `none` | the line beside them |
| `header-color:` `footer-color:` | a colour | their words and line |
| `header-band:` `footer-band:` | a colour, `solid blue` | a band behind them |
| `header-font:` `footer-font:` | a font | their font |
| `logo:` | `images/logo.png` | a picture at the header's left |
| `page-start:` | a number | the first page's number |
| `page-digits:` | `khmer` | ១ ២ ៣ |

## The words

| Setting | Values | Does |
|:--------|:-------|:-----|
| `title:` | words | the title of the PDF and the web page |
| `font:` | a font: `Georgia` | the words' font |
| `khmer-font:` | a font: `Battambang` | the Khmer letters' font |
| `heading-font:` | a font: `Moul` | the headings' font |
| `font-size:` | points: `9`, `12` | the text's size (as usual: 11.5) |
| `text-color:` | a colour | the words' colour |
| `align:` | `left` `justify` | `justify`: every line as wide as the column |
| `hyphenate:` | `yes` `no` | long words broken at a line's end |
| `line-spacing:` | `1.15` `1.5` `2` | how far apart the lines are |
| `paragraph-gap:` | `0.8em` | the space after a paragraph |
| `indent:` | `1cm` | each paragraph's first line moved in |
| `style:` | `exam` `textbook` `cheat-sheet`, or your own | how everything looks; two of them: `style: school, exam` |

## Lists, headings and formulas

| Setting | Values | Does |
|:--------|:-------|:-----|
| `section-numbers:` | `yes`, or a chapter's number: `3` | headings 1, 1.1 ...; or 3.1, 3.1.1 ... |
| `list-numbers:` | `I pink square`, `១ blue circle` | the numbers of lists: kind, colour and shape |
| `bullets:` | `• red, –` | the bullets of a list, then of a list in it |
| `list-indent:` | `2em` | how far a list's words are moved in |
| `formulas:` | `left` | formulas on their own line at the left |

## A border and a watermark

| Setting | Values | Does |
|:--------|:-------|:-----|
| `page-border:` | `thin` `double` `thick` `dashed` `dotted` `thick-thin` `thin-thick` `none`, and a colour | a border round every page: `double blue` |
| `page-border-gap:` | `1cm` | how far it is from the paper's edge |
| `page-border-pages:` | `all` `first` `not-first` | the pages that have it |
| `page-border-corners:` | `square` `rounded` `fancy` | its corners |
| `page-border-around:` | `page` `text` | `text`: the header and footer are outside it |
| `watermark:` | `DRAFT`, or `images/logo.png` | pale words, or a picture, across every page |
| `watermark-color:` `watermark-font:` | a colour; a font | how its words look |
| `watermark-opacity:` | `10%` | how strong it is |
| `watermark-angle:` | `0` `45` | how far it is turned |
| `watermark-size:` | `70%`, or points: `90` | how big it is |
| `watermark-layer:` | `behind` `over` | behind the words, or over them |

## Sources

| Setting | Values | Does |
|:--------|:-------|:-----|
| `bibliography:` | `refs.bib` | the file with the sources `\cite{key}` points at |
| `citation-style:` | `numbers` `author-year` | [1], or (Knuth, 1984) |

## Names of your own

Any other name is yours to use:

- **Words**: `author: Ms Dara`, then `{author}` in the header or the footer.
- **A length**: `answer: 3cm`, then `{vspace answer}`, `{space 2*answer}` or `{fill answer}` in the text. Change it once, and every place follows.

## Colours, lengths and fonts

- **Colours**: `red` `orange` `yellow` `green` `teal` `blue` `purple` `pink` `grey`, or any other as `#1a7f37`.
- **Lengths**: a number with `cm`, `mm`, `in` or `pt`; `em` goes with the letters' size, and `%` with the line's width.
- **Fonts**: the ones that come with the app ([[Cheat sheet - Khmer fonts]], [[Cheat sheet - English fonts]]), the computer's own, and `.ttf` files in a folder `fonts` next to the notes.

#help #documents
