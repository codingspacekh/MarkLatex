---
title: Document styles cheat sheet
header: MarkLatex | Document styles | {date}
footer: Ready-made looks for every kind of document | | Page {page} of {pages}
header-rule: line
font-size: 10.5
---

# Document styles cheat sheet

A note's look comes from **its settings**, the lines between two `---` at the very top, and from a few marks in its text. Nothing is hidden in menus: copy a recipe below to the top of a note, change the words, and every page of its PDF follows it.

Every setting is listed in [[Cheat sheet - Worksheets and books]]. Here they are put together into looks that work.

## The recipes

### 1. Plain notes

No settings at all: a clean page in the app's own fonts, the note's name as its title, and page numbers at the bottom.

### 2. A class handout

```yaml
---
title: Photosynthesis
header: Grade 9 Biology | **Photosynthesis** | {date}
footer: Ms Dara · Room 12 | | Page {page} of {pages}
header-rule: line
---
```

The title in the middle of the header, in bold; the class at the left, the date at the right.

### 3. A worksheet or a test

```yaml
---
title: Worksheet 3: Quadratics
header: Grade 10 Mathematics | **Worksheet 3: Quadratics** | {date}
footer: Name: .............................. | | Page {page} of {pages}
first-header: **Example High School** | | Term 2
header-rule: double
header-color: blue
---
```

`first-header:` gives page 1 the school's name; the other pages repeat the worksheet's. A name line in the footer helps when pages get separated. Then `## Part A {.band .blue}` for each part. See [[Example - Worksheet]].

### 4. An exam paper with a front page

```yaml
---
title: Physics, Paper 2
header: Example High School | Physics · Paper 2 | Candidate number: ........
footer: | Page {page} of {pages} | [Turn over]{.grey}
first-header:
first-footer: | Page {page} of {pages} |
last-footer: | Page {page} of {pages} |
header-rule: line
---
```

`last-footer:` leaves "Turn over" off the last page. Page 1 has no header: it is the front page, with a `::: frame` round the candidate's details and the instructions. See [[Example - Physics paper]].

### 5. A Khmer exam paper (Bac II style)

```yaml
---
title: វិញ្ញាសាត្រៀមប្រឡង គណិតវិទ្យា
header: **វិទ្យាល័យគំរូ** | | ថ្នាក់ទី១២
footer: រៀបរៀងដោយ៖ ក្រុមគ្រូគណិតវិទ្យា | **{page}** |
page-digits: khmer
header-band: red
footer-band: red
formulas: left
font-size: 10
---
```

Khmer page numbers, coloured bands top and bottom, formulas at the left like a Khmer textbook, and a slightly smaller size so a question fits on a line. Questions are `I.` `II.` with parts `ក.` `ខ.`. See [[Example - Khmer maths paper]] and [[Example - Khmer physics paper]].

### 6. A cheat sheet

```yaml
---
title: Physics formulas
footer: {title} | | Page {page} of {pages}
columns: 2
font-size: 9
formulas: left
---
```

Two columns and small words fit a whole topic on a page or two; `columns: 3` with `font-size: 8` fits even more. Every cheat sheet in the app uses this look.

### 7. A book chapter

```yaml
---
title: Chapter 3: Sequences
book: Mathematics for Grade 12
header: {book} | | *Chapter 3: Sequences*
footer: | {page} |
first-header:
page-start: 41
font: Georgia
paper: b5
align: justify
---
```

`book:` is a setting of your own: any name works, and `{book}` puts it in the header. The chapter's first page has no header, and its pages carry on from the chapter before. `paper: b5` is a common book size, and `align: justify` gives lines as wide as the page, with hyphens, as in a printed book. See [[Example - Book chapter]].

### 8. A report or a letter

```yaml
---
title: Science fair report
logo: images/logo.png
header: | | **Example High School**
footer: 12 Main Street, Phnom Penh · 012 345 678 | | {page}
header-band: blue
footer-rule: none
font: Times New Roman
---
```

The **Logo** button chooses the picture and writes `logo:` for you. It goes at the left of the header on every page.

## The looks, one by one

| Setting | Choices | Good for |
|:--------|:--------|:---------|
| `header-rule:` `footer-rule:` | `line`, `double`, `thick`, `none` | `double` for exams, `none` for a light page |
| `header-color:` `footer-color:` | a colour | the header's words and line in the school's colour |
| `header-band:` `footer-band:` | a colour | a pale band behind them, like a printed paper |
| `columns:` | `1`, `2`, `3` | cheat sheets, summaries |
| `font-size:` | points: `9`, `10.5`, `12` | small for cheat sheets, big for young readers |
| `formulas:` | `left` | Khmer textbooks and cheat sheets |
| `page-digits:` | `khmer` | Khmer documents |
| `font:` `khmer-font:` | a font's name | a book, a formal letter, a Khmer heading font |
| `paper:` | `a4`, `a5`, `b5`, `letter` ... and `landscape` | a booklet, a wide table, an American school |
| `margin:` | `2cm`, `1.5cm 2cm` | more on a page, or room to write notes |
| `align:` `hyphenate:` | `justify`; `yes`, `no` | books and reports |
| `indent:` `paragraph-gap:` | a length: `1cm`, `0` | novels and essays: first lines moved in, no gaps |
| `line-spacing:` | `1.15`, `1.5`, `2` | drafts to write corrections on |
| `list-indent:` | a length: `2em`, `1cm` | lists further in, or closer to the side |

The colours: `red`, `orange`, `yellow`, `green`, `teal`, `blue`, `purple`, `grey`.

## In the text

| Write | For |
|:------|:----|
| `# Title {.center}` | a title in the middle of the page |
| `## Part A {.band}` | a heading in a dark band (`{.band .blue}`, `{.band .pale .orange}`) |
| `## Answers {.center .underline}` | the answers' page |
| `::: frame blue` ... `:::` | a front page box, or a box round a key result |
| `::: small` ... `:::` | instructions, notes, captions |
| `> [!IMPORTANT] Theorem` | a theorem, a rule, a key formula |
| `[3 marks]{.grey}` `[HARD]{.red}` | marks and badges |
| `[ថ្នាក់ទី១២]{font="Moul"}` | a few words in a font of their own |
| `\newpage` | the answers, or a new section, on a new page |

## Fonts

| Font | Where it comes from |
|:-----|:--------------------|
| Source Sans 3, Sora, Source Code Pro | the app's own: words, headings, code |
| Kantumruy Pro | the app's own: every Khmer letter, unless you choose another |
| Georgia, Times New Roman | on every Mac and Windows computer |
| Moul, Battambang, Siemreap, Koulen | free Khmer fonts: put their .ttf files in a `fonts` folder next to your notes |

A PDF needs the font's own file: .ttf, .otf, or .ttc (one file holding several fonts, like the Mac's Palatino, Baskerville and Khmer MN). If a note asks for a font the app can't find, the export tells you, and the note is written in the app's fonts instead. A web page can't take a .ttc file: it shows the font only on a computer that has it.

## Your own house style

1. Make a note called "Template - My school exam" with the settings you like, a front page, and empty parts.
2. For each new paper, open it, select all, copy, and paste into a new note.
3. Change the title and write the questions: the look comes with it.

> [!TIP] Change one thing at a time
> Export the PDF (Ctrl+E) after each change to the settings: a header that is too long, or a colour that prints too pale, shows at once.

#help #documents
