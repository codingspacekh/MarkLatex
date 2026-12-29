---
title: Start here
header: MarkLatex | Start here | {date}
footer: How to use the app, and where to find the rest | | Page {page} of {pages}
font-size: 10.5
---

# Start here

MarkLatex turns plain text into worksheets, exams, notes and books. You type on the left, the **Preview** shows the result on the right, and **Export** makes a PDF, a web page or a LaTeX file.

> [!TIP] Something isn't right?
> [[Cheat sheet - Fixing problems]] lists what can go wrong, what the app says, and how to put it right.

## Find what you need

| I want to | Read |
|:----------|:-----|
| write words, lists, tables, boxes | [[Cheat sheet - Markdown]] |
| type less: suggestions, `/table`, Tab | [[Cheat sheet - Writing faster]] |
| write formulas | [[Cheat sheet - Math]] |
| use the LaTeX I know, or a `.tex` file I have | [[Cheat sheet - LaTeX in Markdown]] |
| write chemical equations | [[Cheat sheet - Chemistry]] |
| draw a graph of a function | [[Cheat sheet - Graphs of functions]] |
| draw anything else | [[Cheat sheet - Drawings]], [[Cheat sheet - Geometry]], [[Cheat sheet - Physics diagrams]], [[Cheat sheet - Diagrams]] |
| make an exam, a worksheet or a book | [[Cheat sheet - Worksheets and books]] |
| look up a setting | [[Cheat sheet - Every setting]] |
| change how it all looks | [[Cheat sheet - Document styles]], then [[Cheat sheet - Your own styles]] |
| choose a font | [[Cheat sheet - Khmer fonts]], [[Cheat sheet - English fonts]] |
| add icons and signs | [[Cheat sheet - Icons and symbols]] |
| fix something that went wrong | [[Cheat sheet - Fixing problems]] |

Whole notes to copy: [[Example - Worksheet]], [[Example - Physics paper]], [[Example - Khmer maths paper]], [[Example - Khmer physics paper]] and [[Example - Book chapter]]. The **Samples** tab has longer ones, with the *MarkLatex user guide*, a book about the app.

These pages can only be read. **Copy into this project**, in the bar above them, makes a copy you can change.

## Your first page, step by step

**1. Make a project.** **File ▸ New Project…** asks for a name and a kind. A project is a folder of notes; choose *Empty* to follow along.

**2. Write.** Click the note and type this:

```markdown
# Quadratic equations

Solve each equation. **Show your working.**

1. $x^2 - 5x + 6 = 0$
2. $x^2 = 49$
```

**3. Look.** Press **Preview** (Ctrl+P). It follows as you type.

**4. Give it a header.** At the very top, type `---`. The suggestions offer the note's settings: press Return, then type the title. Add a line for the header:

```yaml
---
title: Quadratic equations
header: Grade 10 | | Name: {fill 4cm}
footer: Page {page} of {pages}
---
```

**5. Add a graph.** On an empty line type `/gr` and press Return.

**6. Export.** **Export ▸ PDF document** (Ctrl+E) asks where to put it. The header, the footer and the page breaks are in the PDF; the preview is one long page without them.

On a Mac, Cmd takes the place of Ctrl.

## The window

| Part | What it does |
|:-----|:-------------|
| the list at the left | the notes of the open project; **Notes**, **Search** and **Samples** at its top |
| the pencil, the star, the bin | rename, pin or delete the chosen note |
| the project's name at the foot | switch to another project, or close this one |
| the tabs | the open notes; a dot means not saved yet |
| the toolbar | headings, bold, lists, a picture, a logo; **History**, **Preview**, **Export** |
| the bar between the text and the preview | drag it; a double click puts it back in the middle |
| the gear | the text's size, light or dark, line numbers, suggestions, saving by itself |

## Where your work is

- A note is a plain `.md` file in its project's folder: copy it, send it, or open it in another editor.
- Pictures you add with the **Picture** button are copied into the folder `images` next to it. Send the whole folder, or use **Export ▸ Markdown copy**, which takes the pictures along.
- Notes save by themselves two seconds after you stop typing. **History** keeps the last 5 versions of each note, at most one every 5 minutes.
- Your notes stay on your computer. The app asks the internet only about its own new versions.

## Three rules that prevent most problems

1. **An empty line** before and after a table, a formula on its own line, a code block or a box.
2. **What opens must close**: `**`, `$`, `$$`, `{`, three back-ticks, `:::`, `\begin{...}`.
3. **A space after the mark** at a line's start: `# Title`, `- item`, `1. item`, `> quote`.

#help
