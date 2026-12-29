# MarkLatex

Write notes, worksheets and exams in Markdown and LaTeX, and export them as PDF, web
pages and LaTeX. Built with Python and CustomTkinter, for Windows and macOS.

MarkLatex is free and open-source software under the GNU GPL v3 (LICENSE), made by
CodingSpaceKH (<https://codingspacekh.dev>). Help ▸ About MarkLatex shows the licence
and the licences of everything it includes.

## Install

Download the installer for your computer from **Releases**
(<https://github.com/codingspacekh/MarkLatex/releases>): see [docs/INSTALL.md](docs/INSTALL.md).
You install it once: after that, new versions arrive inside the app.

## Run it from its code

    pip install -e .
    python -m marklatex          (or the command: marklatex)

## Projects

A **project** is a folder of notes: a book, a course, a set of papers. The sidebar lists
the notes of the project that is open, and the project open last opens again when the
app starts. Your notes are plain .md files in the project's folder.

Where no note is open, the **welcome page** offers New project, Open project and the
recent projects, like VS Code's; so does the project's name at the foot of the sidebar
(click it to switch). **File ▸ New Project…** asks for a name and where to put it
(~/MarkLatex unless you choose), and what to start with:

| Kind | Starts with |
|:--|:--|
| Empty | one empty note, Untitled |
| Book | a book note with the contents and `\include{Chapter 1}`, `\include{Chapter 2}`, and the two chapter notes: export the book note for the whole book |
| Exam paper | an exam paper with a front page, to change |
| Worksheet | a worksheet with name and class boxes, to change |
| Cheat sheet | a maths cheat sheet to change: a note for each topic, one that joins them, and the style they share (`maths.style`) |

Any folder can be opened as a project: its .md files are the notes. **New note** (+, or
Ctrl+N) makes an empty note called Untitled (then Untitled 2 ...): rename it with the
pencil. Close Project (in the project's menu, on the welcome page, or in File) goes back
to the welcome page, where the toolbar is hidden until a note is open. Pinned notes are
kept for each project.

(Before 1.2 there was one notes folder, ~/MarkLatex/notes: it becomes the first project.
The app opens the cheat sheets itself now, so the copies of them in it leave its list: a
copy never changed is deleted, and any other (with the old Welcome note and the samples'
copies) moves to a folder inside it, "Old copies of the cheat sheets", so nothing is lost. Before 1.0 the app was called Markdown Notes, with
a folder MarkdownNotes: the first start renames it to MarkLatex, so your notes come along.)

You can also open any Markdown file on your computer with Open (Ctrl+O), or by naming it:

    python -m marklatex ~/Desktop/plan.md

It opens in a tab like a note, and saving writes it back where it came from.
To save a note as a .md file somewhere else, with its pictures, use Export ▸ Markdown copy.

## Cheat sheets and samples

The **?** button opens **Start here**, which leads to all the cheat sheets: how to use the
app, **Writing faster**, **Fixing problems** (what you see, why, and what to write instead),
**Every setting**, and short notes that show how to write text,
formulas, LaTeX in Markdown, chemistry, graphs of functions, diagrams (flowcharts, trees,
Venn diagrams, charts), drawings and documents, with example papers to copy. They come
with the app and open read-only, never copied into a project: **Copy into this project**,
in the bar above one (it shows for a few seconds, and again when you try to type), makes a
copy of your own to change. A `[[Cheat sheet - Math]]` link in a note opens the cheat
sheet when the project has no note of that name.

The **Samples** tab in the sidebar lists whole documents made with the app: the
**MarkLatex user guide**, a book about the app (a title page, contents, chapters, figures
and an index) to learn from and copy; cheat sheets
for Cambridge 9702 Physics and 9709 Mathematics and the IMO, a geometry lesson (in one
and two columns), a chemistry worksheet, a Khmer physics cheat sheet, and a **Maths cheat sheet** that shows what a
style can do (its `style` block is at its top). Click one to read it or export it; like a cheat sheet, it opens
read-only, and Copy into this project makes it a note of your own (a note of the same
name is never written over: the copy gets a free name).

## Writing: line numbers and suggestions

The editor numbers its lines (a long line that wraps keeps one number), and the
cursor's line number is brighter. While you type, a list of suggestions opens under
the cursor when something fits:

| Where | Type | Suggests |
|:------|:-----|:---------|
| an empty line | `/` | whole blocks: `/table`, `/formula`, `/graph`, `/note`, `/choices` ... |
| a formula (`$ $`, `$$ $$`) | `\fr`, `\al`, `\begin{` ... | LaTeX: `\frac{}{}`, `\alpha`, `\begin{cases}` ... |
| plain words | `\al`, `\sec`, `\begin{` | formulas with their `$ $`; LaTeX's headings, lists, theorems; `\end{...}` of what is open |
| names | `\ref{`, `\cite{`, `[[`, `![](`, `[^`, `#` | the note's own labels, sources, footnotes and tags; the project's notes and pictures |
| your own LaTeX | `\` | what `\newcommand` and `\newtheorem` made |
| the settings at the top | `for`, then after `formulas:` | the settings' names, and their values (`left`, `double`, `khmer` ...) |
| fonts | after `font:`, `khmer-font:`, or `[words]{f` | the computer's fonts (`Georgia`, `Moul` ...), and `font=""` |
| a ```` ```plot ```` block | `cur` at a line's start; `da` after a comma | every kind of line; `dashed`, colours, `label ""`, `x from ... to` |
| a ```` ```variation ```` block | `f` | its rows: `x:`, `f'(x):`, `f(x):`, `frame` ... |
| a style | `h2 { co` | what a style can say, and its values |
| Markdown | ```` ```pl ````, `:::fr`, `> [!W`, `{.ba`, `:bo` | ```` ```plot ````, `::: frame`, `> [!WARNING]`, `{.band}`, icons |

Up and Down choose, Tab or Return puts it in (Return still starts a new line if what
you typed is already complete), and Tab again goes to its next empty place, like the
second `{ }` of a fraction. Escape closes the list, and Ctrl+Space opens it without
typing first. A few letters from the middle of a name, or of what it does, find it too
(`\integral` finds `\int`). A lone `\` at the end of a line waits, so a line break isn't
taken for a command.

Return goes on with a list, a quote or a table (an empty item ends it, and the numbers
after a new one move on), and Tab goes from cell to cell.

The line numbers and the suggestions can be switched off in Settings (the suggestions'
switch is also for Return and Tab). The suggestions come from markup/completion.py, their
tables are in completion_lists.py, the names in a note in note_words.py, and Return and
Tab in typing_help.py: plain Python like format.py, tested with plain strings.

## Tables and diagrams

A table: a row of names, a line of dashes, then the rows. A `:` in the dashes lines
a column up to that side (`:---` left, `:---:` middle, `---:` right).

    | Name | Day    | Score |
    |:-----|:------:|------:|
    | Dara | Monday |    18 |

A diagram: a code block that starts with ```` ```mermaid ````.

    ```mermaid
    flowchart LR
        View --> Presenter --> Model
    ```

The preview, the web page (HTML) and the PDF all show tables. Only the web page draws
diagrams: it loads the Mermaid library from the internet when you open it. Everywhere
else a diagram shows as its text. The preview's font can be changed in Settings.
A table wider than the preview wraps its long cells onto more lines, like a web page.

A cell can take more than one column or row, the LaTeX way: `\multicolumn{2}{c}{Gas}`
spans two columns (the `|` cells it covers stay empty), and `\multirow{2}{*}{Gas}` two rows
(the cell under it is left empty). The preview, the PDF, the web page and the LaTeX
export all merge them.

`\rowcolor{gray}` at the start of a row puts a colour behind it, `\cellcolor{yellow}` behind one cell
(`blue!10` and `[HTML]{FFD6D6}` work too). The preview colours only a cell's words.

The sidebar button (`Ctrl+\`) folds the list of notes into a narrow strip, for more room to write; the
strip keeps the logo and the New note, Open and Search buttons. Every icon button names what it does when
the mouse rests on it.
Drag the bar between the editor and the preview to give one of them more room;
double-click it to make them the same width again.

## Import LaTeX

File ▸ Import LaTeX… makes a note of a `.tex` file, in the open project (opening a `.tex` file
offers it too). The LaTeX file stays as it is. Its preamble becomes the note's settings
(paper, margins, letters' size, header and footer, spaces, numbered sections); its own
commands are written out; the files it puts in (`\input`) come with it, and its pictures and
.bib file are copied into the project. PDF pictures become PNGs on a Mac, or where
`pdftoppm` is installed. At the end the app lists what to check: pictures not found,
TikZ drawings (kept as code, which the LaTeX export writes back) and commands it doesn't know.

## Pictures

```markdown
![a cat](images/cat.png)                its own size
![a cat](images/cat.png){width=4cm}     4 cm wide
![a](a.png){width=45%} ![b](b.png){width=45%}      side by side
```

A picture sits in its line like a word, in a table's cell and a `::: grid` too, where one that is
too wide for its column is made smaller. `%` is always a part of the text's width.

## Graphs and drawings

A code block that starts with ```` ```plot ```` is drawn as a picture, in the
preview, the web page and the PDF. Each line is one thing to draw, with its points
in brackets (x, y), then words that say how it looks:

    ```plot
    axes: x "t / s", y "v / m s⁻¹"
    curve: y = 20 (1 - e^(-x/3)) for x from 0 to 12, orange, label "with drag"
    line: (0, 20) (12, 20), dashed, grey, label "terminal velocity" above
    fill: under y = 20 (1 - e^(-x/3)) for x from 0 to 4, pale orange
    point: (4, 14.6)
    text: (6, 8) "area = distance", italic
    ```

| Line | Draws |
|:-----|:------|
| `axes: x "name", y "name"` | the two axes of a graph, with their names (add `numbers`, or `numbers 2`, for numbers along them; `equal` keeps x and y to the same scale, so a circle stays round; `x from -3 to 3`, `y from -2 to 2` shows just that much, and `exact` stops the axes there) |
| `squares: (corner) (corner)` | squared paper, a line every 1 (`every 2` ...); write it first, so it goes under the rest. Graph paper for results has a step of its own up y: `every 0.1 by 0.5` (0.1 across, 0.5 up), and its squares stay square |
| `place: right` | the drawing at the right (or `left`) of the words after it, in the PDF and web page; `place: right 50%` makes it half the width (if it doesn't say, up to 40%; 70% at most) |
| `curve: y = ... for x from a to b` | a graph of a formula: `x^2`, `3 sin(2x)`, `e^(-x)`, `sqrt(x)`, `ln(x)` ... (without `for x ...`, across the whole graph) |
| `curve: (x, y) for t from a to b` | a curve of t, like `(2 cos t, sin t)`; also `x = ..., y = ... for t from a to b` |
| `curve: r = ... for θ from a to b` | a polar curve, like `r = 1 + cos θ` |
| `curve: x^2 + y^2 = 4` | where an equation in x and y is true, over the graph's `x from` and `y from` |
| `line:` `arrow:` (2 points) | a straight line; an arrow (`both ends` for ↔) |
| `path:` `wire:` `polygon:` (many points) | lines joined up (`smooth` to curve them); a closed shape |
| `fill:` | a filled shape, `fill: under y = ...` (the area under a curve), or `fill: between y = ... and y = ... for x from a to b`; inside a curve of t, or a slice of a polar one; a region, where all of `y >= x^2, x + y <= 4` are true |
| `bars: Mon 3, Tue 5` | a bar chart: a bar for each name; two `bars:` lines side by side; `values` writes the heights |
| `histogram: 0 to 10: 4, 10 to 20: 7` | a histogram, each bar as wide as its class (`density`: as tall as its frequency density) |
| `tree: A 0.3 (B 0.6, B' 0.4), A' 0.7` | a probability tree: each branch, its chance, then (the branches after it); `products` writes each outcome's chance |
| `rect: (corner) (corner)` `circle: (centre) radius r` | a box; a circle (also `circle: O through A`, `circle: through A B C`, `circle: inside A B C`) |
| `ellipse: (centre) radius 2 by 3` | an ellipse, 2 across and 3 up from its centre |
| `arc:` `sector:` | part of a circle, or a slice: `O radius 5, from 0° to 60°`, or `O from A to B` (anticlockwise); `arrow` puts an arrowhead at an arc's end |
| `point:` `points:` | dots; `(x, y ± e)` and `error bars` for a results graph |
| `text: (point) "words"` `caption: "words"` | words anywhere; words under the drawing |
| `angle: (vertex) from (a) to (b)` | the arc that marks an angle (`double` for two arcs) |
| `right angle: (vertex) from (a) to (b)` | the little square of a right angle |
| `ticks: A B, C D, 2` | marks across sides of equal length (2 marks each) |
| `label: A, B below, C "C(2, 4)"` | the names of points: out from the middle, or on the side you say |
| `length: A B "6"` | words beside the side AB, on its outer side |
| `arrows:` `marks:` `grid:` `ring:` | a row of arrows (a field), marks, a grid of × or •, a ring of them |
| `resistor:` `cell:` `battery:` `lamp:` `switch:` | circuit symbols between two points, on a `wire:` drawn all round; also `ammeter:`, `voltmeter:`, `meter: (a) (b) "G"`, `diode:`, `led:`, `capacitor:`, `inductor:`, `variable resistor:`, `fuse:`, `motor:` (`switch: ..., closed`), and `ground: (point)` |
| `legend: right` `panels:` `panel: "title"` | the names of the curves; drawings side by side |
| `width: 8` `height: 5` | the drawing's size, in cm |
| `font: 11` | the size of the drawing's words and numbers, in points (9 if it doesn't say) |
| `align: left` | a drawing on its own line at the left (or `right`), not in the middle; in a list item it starts under the item's words |
| `axes 3d: x, y, z` | axes in space, like a textbook's: y across, z up, x coming toward us (slanting down to the left). Points then have three numbers, `(2, 0, 1)`, and every shape works with them. `z "h"` names an axis, a number says how long they are, and `numbers` puts a number at each step along them |
| `box: (corner) (corner)` `cube: (corner), side 2` | solids in space, with their hidden edges dashed; also `prism: (base) ..., height 3` and `pyramid: (base) ... to (top)`; `fill pale blue` shades the faces in front |
| `cone:` `cylinder:` `sphere:` | round solids, drawn upright as textbooks do: `cone: (centre) radius 1, height 2` |
| `surface: z = ... for x from a to b, y from c to d` | a surface in space, the faces in front hiding the ones behind (`mesh`: white) |
| `projections: A B` | dashed lines that show where each point is: down to the x axis and across to the y axis; for a point in space, down to the floor, from there to the x and y axes, and across to the z axis |

The words after the points: a colour (`orange`, `blue`, `green`, `red`, `grey`,
`pale blue` ...), `dashed`, `dotted`, `thick`, `bold`, `italic`, `hatched` (thin
slanting lines across a shape or a fill), `label "..."` with `left`, `right`, `above`,
`below` or two of them (`above left`). A line's label goes beside its middle, or at
the end it names: `label "y = x" right` at its right end. `\\` in words starts a new
line: `text: (1, 2) "area \\ of the circle"`. A polygon can name
its sides in order: `polygon: A B C, sides "3" "4" "5"`. In dark mode the colours
change with the preview. Things are drawn in the order they are written, so a shape
written after the grid lines covers them.

### Tables of variations

A ```` ```variation ```` block draws the table of variations of a function: the
values of x, then sign rows, then rows where the function goes up and down, with a
slanting arrow from each value to the next.

    ```variation
    x: 1, 2, +\infty
    f'(x): ||, -, 0, +,
    f(x): || +\infty, 2.4, +\infty
    ```

Each row is `name: values`, split by commas; the values are formulas. A sign row has a
`+` or `-` between each two values of x, and if it wants, something at each of them:
`0`, `||` (two bars: the function has no value there) or `|`, with empty places left
empty (`||, -, 0, +,`). It can leave out the first and last place (`+, 0, -, 0, +`).
A function's row has one value at each x; the signs above it say where it rises, so
each value goes high or low by itself. A row can say its arrows instead:
`f(x): 3, ↘, 1, ↗, 4`. At two bars, `-\infty || +\infty` is a value on each side.
`0|` is a 0 on a dotted line, and `through 2` a value one arrow goes through. A line
`frame` draws a line all round the table, and `ends: close` puts the first and last
values at its sides. `width:`, `font:`, `align: left` and
`place: right` work as in a drawing.

### Named points

For a geometry drawing, name the points first and then draw with the names. A
name is a capital letter, maybe with more after it: `A`, `T₁`, `A'`. A point can
also be worked out from points named before it:

    ```plot
    A = (0, 0)
    B = (6, 0)
    C = (2, 4)
    H = foot of C on A B
    M = midpoint B C
    polygon: A B C
    line: C H, dashed
    right angle: H from B to C
    ticks: B M, M C
    label: A, B, C, H below, M
    length: A B "6"
    ```

| Write | For the point |
|:------|:--------------|
| `midpoint A B` | halfway between A and B |
| `on A B at 1/3` | a third of the way from A to B |
| `6 from A towards B` | 6 along the line from A to B |
| `5 from O at 40°` | 5 from O, at 40° (anticlockwise from the right) |
| `foot of C on A B` | where the perpendicular from C meets the line AB |
| `meet A B, C D` | where the lines AB and CD cross (a line can also be `B at 60°`: through B, at 60°) |
| `meet P B, circle O radius 5` | where the line PB cuts the circle: the point nearest P first (`A, A2 = ...` for both) |
| `meet circle O radius 5, circle P through Q` | where two circles cross |
| `centre of A B C` `incentre of A B C` `centroid of A B C` | the centre of the circle through them; of the circle inside; the middle |
| `tangent from P to circle O radius 5` | where a tangent from P touches the circle (`tangents`, and two names, for both: `S, T = ...`) |
| `A + (2, 3)` | A moved 2 right and 3 up |

Numbers can be in degrees anywhere: `cos(60°)`, `(0, 5 tan(72°))`. When a line gives
more points than names, the names go to the first points.

A drawing with `place: right` goes at the right of the words that come after it, like
a question with its figure beside it: put the ```` ```plot ```` block before the question.
The words and formulas go beside it until they get past it; a heading, a table or a box
starts under it. In a PDF with two columns, and in the preview, it stays on its own line. Beside
the words it is drawn 9.5 cm wide and shown about 7 cm wide, so its words stay easy to
read (a `width:` of its own wins).
A line that can't be drawn is named under the drawing (`plot: line 3: ...`), and the
rest is still drawn. A `#` line is a comment.

## Formulas

Write LaTeX between dollar signs: `$A = \pi r^2$` in a sentence, or on lines of its own:

    $$
    x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}
    $$

A formula on its own lines is in the middle of the page. `formulas: left` in the
note's settings puts them all a little in from the left instead, like LaTeX's `fleqn`
(and like many cheat sheets, where each formula sits in a box).

"It costs $5 and $10" stays text, like on GitHub: a formula has no space just inside
its $ signs, and no digit straight after the closing $. `\$` is always a dollar sign.

The LaTeX ways work too: `\(A = \pi r^2\)` in a sentence, and `\[ ... \]` on lines of
its own. A formula in `\begin{equation} ... \end{equation}` gets a number at the right
side, (1), (2), ... like in LaTeX. `\begin{equation*}` or `\nonumber` gives it none, and
`\tag{A}` gives it its own. Words in a formula can be `\textbf{bold}` or `\textit{italic}`.
An arc over letters, `\arc{AB}` (or `\overset{\frown}{AB}`), is as wide as they are. A
formula can be in the title of a box: `> [!IMPORTANT] Pythagoras: $a^2 + b^2 = c^2$`,
and in bold words: `**so $x = 2$**`.

Chemical equations are written the mhchem way: `$\ce{2H2 + O2 -> 2H2O}$`. In `\ce{}`
the numbers after an element or a bracket go down (`Fe2(SO4)3`), a number in front stays
(`4Fe`), charges go up (`Ag+`, `SO4^2-`, `Fe^{3+}`), `(aq)` `(s)` `(l)` `(g)` are states,
` v ` and ` ^ ` are a precipitate (↓) and a gas (↑), `*` is a hydrate's dot (`CuSO4*5H2O`),
`^{14}_{6}C` is an isotope, and `->`, `<-`, `<->` and `<=>` (⇌) are the arrows, with words
over and under them: `->[MnO2]`, `->[heat][Fe]`. `\xrightarrow{MnO_2}` (and
`\xleftarrow`, with `[words under]` too) is an arrow as long as the words over it.
This is the useful part of mhchem, not all of it; the app turns it into plain LaTeX,
so the preview, PDF, web page and LaTeX export all draw it.

`\boxed{x = 2}` draws a box round an answer; `\fbox{The answer: $x = 2$}` holds words,
with maths between $ signs (on lines of its own, in `$$`). The short ways LaTeX allows work too: `\frac12`, `\sqrt3`,
`x^\frac12`. `\big(`, `\Big(`, `\bigg(` and `\Bigg(` make a pair of brackets bigger, and
`\left[ ... \right.` puts your own bracket in front of rows (below), or none.

Rows and columns work too: matrices (`matrix`, `pmatrix`, `bmatrix`, `Bmatrix`,
`vmatrix` for a determinant, `Vmatrix`), systems of equations (`cases`), lines lined
up on their = signs (`aligned`) and `array`. Cells are split with `&`, rows with `\\`.
In an `array`, a `|` between its column letters draws a line down, and `\hline` a line
across: enough for a table of signs or of variations (with `\nearrow`, `\searrow`):

    $$
    \begin{cases}
    x + y = 3 \\
    x - y = 1
    \end{cases}
    $$

    $$
    \begin{array}{c|ccc}
    x & -\infty & 1 & +\infty \\ \hline
    f(x) & \nearrow & 2 & \searrow
    \end{array}
    $$

The preview and the PDF draw formulas with matplotlib. It knows most everyday LaTeX
(fractions, roots, powers, sums, integrals, limits, Greek letters) but has no rows and
columns, so the app lays those out itself (markup/formulas/grid.py). A formula that
can't be drawn shows as its LaTeX, in red in the preview. Formulas work in tables too:
a column is made wide enough for its formulas, and a formula is never cut in two.
The web page draws every formula with KaTeX, loaded from the internet when the page opens.

In a sentence, a sum, product or integral is drawn small with its limits at the side,
and `\lim`, `\max` ... take their limit at the side, like LaTeX does. On a line of its
own it is big, limits above and below. `\limits`, `\nolimits` and `\displaystyle`
choose for themselves.

Reading LaTeX is slow, so each formula is read once and kept, ready to paint in any
colour, in `MarkLatex/cache/formulas`. A note opened again shows at once. The
folder can be deleted at any time; it tidies itself when it gets big. The first PDF of a note
with many new formulas (150 or more) is made faster: the app starts a few helpers
(itself again, with `--draw-formulas`) that draw them at the same time, into that folder.

## Lists

A list can hold lists: move the inner items in by 2 spaces or more. Each level gets
its own bullet. Lines moved in under an item, without a bullet, are more of its words.
After an empty line, they are a paragraph (or a formula, a table ...) of their own,
still under the item: its working, lined up with its words, not its number.

    1. Factorise first:
       - common factor
       - difference of squares
    2. Then solve.

       $$x^2 - 4 = (x - 2)(x + 2)$$

A line that ends with `\` (or two spaces) breaks there: the next line starts a new
line, in the same paragraph or list item, under its words.

    II. Find a and b.\
        Then find the equation of (E).

A numbered list can count other ways, like Pandoc: its first item says how, and where
it starts. `I.` `II.` (Roman), `A.` `B.` and `a.` `b.` (letters), `i.` `ii.`, and in
Khmer `ក.` `ខ.` (letters) or `១.` `២.` (digits). A bracket works as well as a dot:
`a)` `b)`. A list can start anywhere, so the questions of an exam can have formulas
between them: `III.` after a formula carries on from III. (A paragraph that starts
"B. Russell wrote" stays a paragraph: a list of capital letters starts at `A.`)
A question's parts can start on its own line: `VI. ក. Solve ...`, with `ខ. ...` moved
in under it on the next line, lined up with `ក.`. A drawing with `place: right` in a
list item goes beside the words after it there too.

Numbers that jump ahead stay as written, so an answer key can go `1.` `7.` `12.`
(numbers that go up by one, or repeat like `1.` `1.` `1.`, are counted 1 2 3, like Markdown).

`- [ ] job` and `- [x] job` are boxes to tick, like GitHub's (in a numbered list too).
A definition list, like Pandoc's, is a word on one line and what it means on the next,
after `: `:

    Catalyst
    : speeds up a reaction without being used up.

## Words: struck out, marked, small, keys and footnotes

| You write | You get |
|:----------|:--------|
| `~~old~~` | struck out |
| `==key words==` | marked in yellow |
| `H~2~O`, `x^2^` | small and low, small and high (Pandoc's way; no spaces between the marks) |
| `<kbd>Ctrl</kbd>` | a key on the keyboard |
| `a fact[^1]` and, on a line of its own, `[^1]: The source.` | a footnote |

Footnotes are numbered 1, 2, 3 in the order the note first points to them, whatever
their names (`[^source]` works too), and come together at the end of the note: in the
preview, the web page (with links both ways) and the PDF. The LaTeX export makes each a
real `\footnote`, at the foot of its page. Lines under a footnote moved in by 2 spaces
go on with it.

### Citations and an index

`\cite{knuth}` or `[@knuth]` cites a source: [1]. `\cite[p. 5]{knuth}` and
`[@knuth, p. 5]` add a page, `\citet{knuth}` and `@knuth` give "Knuth [1]", and
`\nocite{key}` lists a source without citing it. The sources are BibTeX entries in a
code block marked `bibtex` (not shown), `\bibitem`s, lines like
`[@knuth]: D. E. Knuth, The TeXbook, 1984.`, or a `.bib` file in the project's folder named
by `bibliography: refs.bib` or `\bibliography{refs}`. The list is numbered in the order
the sources are first cited, and goes where `\printbibliography` (or `[REFERENCES]`) is,
or at the end. A key nothing has shows [?].

`citation-style: author-year` in the settings writes names and years, not numbers: `\citep{knuth}`
is (Knuth, 1984) and `\citet{knuth}` Knuth (1984), and the list is in the order of the names.

`\index{wave}` marks a word for the index (`\index{wave!sound}` puts it under wave,
`\index{Euler@\textit{Euler}}` sorts it as Euler, `\index{speed|see{velocity}}` points
on). `\printindex` (or `[INDEX]`) lists them A to Z: with page numbers in the PDF,
links on the web page, and `\printindex` with imakeidx in the LaTeX export.

### One note made of others

`![[Chapter 1]]` on a line of its own puts that note there, as if it were typed in:
a whole book can be one note of chapters. `\input{Chapter 1}` does the same, and
`\include{Chapter 1}` starts it on a new page; a `.tex` file next to the notes works
too. The included note's settings are left out. A note that isn't there, or that
includes itself, shows a warning in its place.

## Quotes and tips boxes

A line starting with `>` is a quote. What is inside a quote is Markdown too, so it can
hold a list, a formula, a table, or code:

    > **Remember**
    >
    > - Check your answer by putting it back in.
    > - $\sqrt{x^2} = |x|$, not $x$.

GitHub's alerts make a coloured box with a title. There are five kinds: `[!NOTE]`,
`[!TIP]`, `[!IMPORTANT]`, `[!WARNING]` and `[!CAUTION]`, and two more from Obsidian:
`[!QUOTE]` (a plain grey box) and `[!EXAMPLE]` (teal). Words after the kind are the
box's own title; without them the title is the kind, like "Tip".

    > [!TIP] Tips & tricks
    > - Sketch the graph first.

The preview, the web page and the PDF all show the boxes in their colours.

## Badges, bands and answer grids

Three things a worksheet often needs. They are written the way Pandoc writes them, so
other Markdown tools show them as plain words.

    # Module 9 [Geometry]{.blue}

    ## Lesson 1: Angles {.band}

    Example 1 [EASY]{.green}

    ::: grid
    - **A.** $30°$
    - **B.** $45°$
    - **C.** $60°$
    :::

| Write | What you get |
|-------|--------------|
| `[EASY]{.green}` | the word in a small coloured badge: `red`, `orange`, `yellow`, `green`, `teal`, `blue`, `purple`, `pink` or `grey`; `**bold**` words and `$formulas$` work in it |
| `[1]{.circle .blue}` | a number in a coloured shape: `.circle`, `.square`, `.diamond` or `.rounded` (`.solid`, `.outline`; `color=#8ed6fb`) |
| `[so $x = 2$]{.box}` | words in a thin box |
| `::: list blue circle` … `:::` | the numbers of the lists inside in shapes (`list-numbers:` and `bullets:` at the top do it for the whole note) |
| `::: table no-lines` … `:::` | the table inside without lines (or `all-lines`, `box`, `no-lines box`) |
| `## Lesson {.band}` | the heading in a dark band across the page; `{.band .blue}` makes it blue |
| `## Title {.band .pale .orange}` | a pale band with dark words |
| `#### Part A {.blue}` | the heading's words in a colour (the badges' colours) |
| `## Answer {.center .underline}` | the heading in the middle of the page, underlined (either one alone too) |
| `::: grid` … `:::` | the list inside laid out in equal columns, as many as fit, like a test's answers A to E (a `1.` or `ក.` list keeps its numbers) |
| `::: grid 2` | the same, in 2 columns (`::: grid 2 down`: down each column first) |
| `::: small` … `:::` | the words inside small and grey, like a note under a figure |
| `::: frame` … `:::` | a thin box around what's inside, its corners in a colour (`::: frame red`; `plain`: only the box): an exam's front page |
| `Name: {fill}` | a dotted line to write on, to the end of the line or table cell; two on one line share it, like LaTeX's `\dotfill` |
| `1\.` `\*` `\_` `\#` | the mark itself, not a list, *slanted* words or a tag |
| `force = {fill 4cm} N` | a dotted line 4 cm long (`cm`, `mm` or `em`); `{fill solid 4cm}` and `{fill solid}` draw a line |

A table whose header row is empty (`| | |` on top) is a form: no header row, as wide
as the page. With `{fill}` in its cells (`Name: {fill}`), it is a candidate box. The
preview shows a `{fill}` as a row of dots of about the same length; the PDF, web page
and LaTeX stretch it to the line's end.

In a Khmer note the preview draws a badge with Latin words as a small picture: Khmer
lines are tall, and a badge as tall as its line would look like a block.

## Notes in Khmer

A note with Khmer in it is written in **Kantumruy Pro** (it comes with the app, in
assets/fonts), in the preview, the web page, the PDF and the drawings: its Khmer and
its Latin letters, so they match. Other notes keep their fonts. In the editor, the
Khmer words are in Kantumruy Pro too, at the text's size, while the rest stays in the
typewriter font so the Markdown lines up.

Khmer letters change shape and place with the letters around them: ្ puts the next
consonant under, and េ goes before its consonant. The preview and the web page do
this themselves; the PDF needs the `uharfbuzz` library (installed with the app).

Khmer isn't written slanted, so a quote in a Khmer note stays upright (the PDF keeps
Khmer words in `*italic*` upright too).

Khmer writes no spaces between words, so the app finds them with a dictionary, ICU's
Khmer word list (the one browsers use; it comes with the app, in assets/words), and a
line breaks between two words, in the preview and the PDF. A word that isn't in the
list, like a name, may break between two syllables (never inside one). A zero-width
space (U+200B) is a place to break too.

Khmer words can be inside a formula too, like `$I_{\text{ចូល}}$` or
`$x = 2 \text{ ឬ } x = 3$`. matplotlib's formulas have no Khmer letters, so the app keeps
an empty space as wide as each word, and writes the word there itself (see `khmer_ink`
in markup/formulas/formula.py). Formulas are drawn a little bigger than the words around them,
so their Khmer words are drawn a little smaller again: the same size as the text.
Words in a drawing can mix the two as well: `text: (2, 4) "ចំណុច $M(2, 4)$"`.

## Your own styles

How headings, blocks and words look can be written once, like a web page's CSS, for as many
notes as you like. In `school.style`, next to the notes (or in a ```` ```style ```` block of a
note called `school`, or of the note itself):

```css
page     { paper: a4; margin: 2cm }
h2       { color: blue; font: Moul; size: 16; border-bottom: 1 solid; space-above: 8mm }
list 1   { marker: square pink; indent: 1cm; gap: 2mm }
table    { lines: rows; header-background: #1d4e89; header-color: white; stripe: pale blue }
formula  { align: left; color: blue }
note     { title: "ចំណាំ"; radius: 2mm }
.theorem { background: #fff8e1; border-left: 3 solid orange; padding: 4mm; title: "Theorem {number}" }
.key     { color: red; bold: yes }
```

`header` and `footer` can be styled too (`header { words: "Grade 12 | | {page}"; background: #1d4e89 }`).
Three styles come with the app: `style: exam`, `style: textbook` and `style: cheat-sheet`
(src/marklatex/assets/styles), and `style: textbook, school` puts yours over one of them. The
editor suggests styles, names and values as you type.

The project's styles are in the list of notes, under **Styles**; its + makes a new one, with a few
things to change. A style file's preview (and its PDF) shows an example of each thing it styles
(markup/style_page.py).

A note asks for it with `style: school` in its settings, and uses the names with a dot:

```markdown
::: theorem Pythagoras
The [longest side]{.key} is $c$.
:::
```

The PDF, the web page and the LaTeX file follow it; the preview shows its colours, fonts and
sizes, and a pale box where there are lines. The note's own settings win over it. What a
style says that can't be read is told, with its line, at the top of the preview and after an
export. Every name and value is in the app's guide "Your own styles" (markup/styles.py reads
them).

## Fonts

A note can choose its own fonts in its settings at the top, and a few words can have
a font of their own:

```markdown
---
font: Georgia               the words and headings (in place of Source Sans 3 and Sora)
khmer-font: Battambang      the Khmer letters (in place of Kantumruy Pro)
heading-font: Moul          the headings alone, whatever the others say
---
[សាលាបង្រៀនគួរតិចប៊ុក្ស]{font="Moul"}  and  [Sok Dara]{font="Times New Roman"}
```

In a Khmer note with `font:`, each letter gets the font for its own script: the Latin
letters in Georgia, the Khmer ones in Battambang (or Kantumruy Pro, without
`khmer-font:`). With only `khmer-font:`, it writes the whole note, as Kantumruy Pro
does. `[words]{font="..."}` writes all its words in that font; a letter it doesn't
have (Khmer in a Latin font) is written in the note's usual font. The preview, the
PDF, the web page and the LaTeX file all follow these, and the suggestions list the
computer's fonts after `font:`, `khmer-font:` and `{font="`.

The PDF and the LaTeX file need a font's file. The app looks for it, by the name
written inside the file (markup/font_finder.py), in this order:

1. a `fonts` folder next to the notes (`notes/fonts/Battambang-Regular.ttf`): put a font
   there that isn't installed (.ttf, .otf, or a .ttc collection of several); free Khmer fonts like Battambang, Siemreap and
   Koulen come from Google Fonts;
2. the fonts that come with the app (Source Sans 3, Sora, Source Code Pro, Kantumruy Pro, and
   21 more for Khmer: Battambang, Siemreap, Hanuman, Moul, Bokor, Koulen ..., and 38 for
   English: textbook, clean, punchy, stylish, fancy and handwriting ones; the guides "Khmer
   fonts" and "English fonts" show them all);
3. the computer's installed fonts.

Each part of a note can have its own, in a style: `h2 { khmer-font: Moul }`,
`list 2 { font: Hanuman }`, `table`, `quote`, `.theorem` ... `font:` is for every letter the
font has, `khmer-font:` only for the Khmer ones. `header-font:` and `footer-font:` are for
the pages' top and foot.

A font that can't be found changes nothing: its words keep the usual font, and the
app says which fonts it didn't find after a PDF or LaTeX export. A font from the
`fonts` folder goes inside the web page, and next to the .tex file; an installed one
is named, for the computer that opens it to find. A font without a bold file writes
bold words (and headings) in its regular one.

## Web page and PDF

Export ▸ Web page and Export ▸ PDF document save the note to share or print. Both use the same fonts:
Sora for headings, Source Sans 3 for the text and Source Code Pro for code. They are
free fonts that come with the app (src/marklatex/assets/fonts, with their licences),
and the PDF carries them inside it, so it looks the same on every computer. A letter
they don't have comes from DejaVu Sans, which matplotlib brings along. The web page
loads the fonts from the internet, and uses the computer's own fonts without it.

### Watermark

`watermark: DRAFT` in a note's settings puts pale words across every page of the PDF, the web
page and the LaTeX file; `watermark: images/logo.png` a picture. `watermark-color:`,
`-opacity:` (10%), `-angle:` (45), `-size:` (60% of the page's width, or points), `-font:` and
`-layer: over` change it, or `watermark { words: "DRAFT"; color: red }` in a style
(markup/watermark.py). The preview has no pages, so it doesn't show it.

### Page border

`page-border: double blue` puts a border around every page of the PDF, the printed web page and
the LaTeX file: `thin`, `thick`, `double`, `dashed`, `dotted`, `thick-thin` or `thin-thick`, a
colour, and a width in points. `page-border-gap:` (1cm from the paper's edge), `-pages:` (all,
first, not-first), `-corners:` (square, rounded, fancy) and `-around:` (page, or text: the header
and footer are outside it) change it, or `page { border: double blue }` in a style. The page's
margins grow if the words would touch it. markup/page_border.py works out the lines once, and
each exporter draws them. (A web page puts them in a `@page` corner box: browsers print that even
with "Background graphics" off.)

### Icons and emoji

`:book:`, `:warning:`, `:clock:` ... are 200 icons that come with the app, suggested after a `:`.
They are letters of a font (assets/icons/MarkLatexIcons.ttf), so they have the words' size and
colour: `[:star:]{color="orange"}`. In a style, `icon: pencil` puts one before each block, heading
or word. markup/icons.py lists them; to add one, add its name there and run
`tools/make_icon_font.py` on the Phosphor icons it comes from. The new names go at the end of the
list or anywhere: a note only holds names.

Emoji are drawn in colour in the PDF with the font Twemoji, also in assets/icons, and are small
pictures in the LaTeX file. The preview and the web page use the computer's own.

### Pages: header, footer and page breaks

Settings at the very top of a note, between two --- lines, give its exports a title,
a header and a footer:

    ---
    title: 9709 Cheat sheet
    header: 9709 Mathematics | | {date}
    footer: Formulas, tips and tricks | | Page {page} of {pages}
    ---

A | splits a line into its left, centre and right parts; a line without one is
centred. {page}, {pages}, {title} and {date} are filled in, and so is any other
setting you add (author: Dara, then {author}). The settings don't show in the
preview, and aren't counted as words.

A header and a footer can hold **bold**, *italic* and $formulas$. More settings:

    first-header: **School name** | | Exam 2026     page 1's own header (empty: none on page 1)
    first-footer: ...                               page 1's own footer
    last-footer: | Page {page} of {pages} |          the last page's own (last-header: too)
    page-start: 2                                   the first page's number
    page-digits: khmer                              page numbers in Khmer digits: ១ ២ ៣
    header-color: red                               its words and line in a colour (footer-color: too)
    header-band: red                                a pale band of the colour behind it (footer-band: too);
                                                   solid red or #1d4e89: a dark one, its words white
    header-rule: double                             two lines under it; none, thick, bar (beside its words), both (footer-rule: too)
    logo: images/logo.png                           a picture at the left of the header

The **Logo** button above the editor adds a logo: choose a picture, and it is copied into
the project's `images` folder and set as the note's `logo:` (a logo already there is
changed). The logo goes at the left of the header on every page, even with no `header:`
words; an empty `first-header:` leaves page 1 without it. `last-footer:` gives the
last page its own footer: an exam's "Turn over" is not wanted there.

The web page's printed header and footer use first-header, page-digits and the colours
(a browser can't tell which page is the last, so last-header and last-footer are not in it);
the logo, bands, lines (double, bar, both) and page-start are only in the PDF.

`\newpage` on a line of its own starts a new page (`\pagebreak` works too).

The paper and its margins:

    paper: a5 landscape          A3, A4 (normal), A5, A6, B5, letter or legal; landscape turns it
    margin: 2cm                  all four; 2cm 3cm (top and bottom, sides); or 4 values, as in CSS
    margin-left: 3cm             one side (margin-top:, margin-right:, margin-bottom: too)
    margin-inside: 3cm           a bound book: at the left of pages 1, 3 ..., at the right of 2, 4 ...
    margin-outside: 2cm          the other side

A length is in cm, mm, in or pt (a number alone is cm). The PDF, the LaTeX export
(`geometry`) and the printed web page (`@page`) all use them.

`align: justify` makes each line of a paragraph as wide as its column, as in a book,
and breaks long words with hyphens at a line's end, using TeX's own English patterns
(assets/words/hyph-en-us.tex). `hyphenate: yes` breaks words without justifying, and
`hyphenate: no` keeps them whole. Lines are broken one at a time, not the whole
paragraph at once as TeX does, so the spacing is a little less even than LaTeX's.

Spaces are set by numbers and names, not by typing spaces (`markup/spacing.py`):

    indent: 1cm            each paragraph's first line moved in
    paragraph-gap: 1em     the space after a paragraph
    line-spacing: 1.5      lines further apart
    list-indent: 2em       how far a list's words are moved in
    answer: 3cm            a length of your own; any name works

`{space answer}` is a space in the line, `{space}` takes what is left of it, `{vspace 2*answer}`
goes down the page, and `::: indent answer`, `::: center` and `::: right` place all that is
between them and `:::`. A length may be a sum (`answer/2 + 5mm`) and use em or % (of the line).
LaTeX's `\hspace`, `\vspace`, `\hfill`, `\bigskip`, `\setlength` ... become the same ones. The
preview, the PDF, the web page and the LaTeX export all use them.

Two more settings make a short, compact PDF, like a printed cheat sheet:

    columns: 2          the page in two columns (or 3)
    font-size: 9        smaller text (points; the normal size is 11.5)

The web page uses them too when it is printed; on screen it stays one column.

The PDF keeps lines together like a word processor: a paragraph never leaves its
first line alone at the bottom of a page, or its last line alone at the top of the
next; a heading always stays with the text under it; a question stays with the
drawing under it, and the drawing with its `::: grid` of answers; a line or two that
leads in to a formula, a box or a table ("So:") stays with it; a small table is never
split, and a long one repeats its header row on each page. In a narrow column, a grid's answers that don't
fit on one line go on to the next. The web page asks the browser to do the same when
it is printed; Chrome and Edge also print its header and footer.

### LaTeX export

The **TeX** button saves the note as a LaTeX document, for when it must look its very
best or a teacher wants to change it in LaTeX. Compile it with XeLaTeX (it can use any
font, which Khmer needs):

    xelatex note.tex        (run it twice, so {pages} in a footer is right)

Next to `note.tex` goes a folder, `note-files`, with what the document uses: each
drawing (```plot and ```variation) as a sharp PDF, the pictures, the logo, and the
Kantumruy Pro font for a Khmer note. Keep the two together.

Headings, bands, lists (I. A. a. i. ក. ១. and the ones with brackets), formulas (numbered
ones too, and `formulas: left`), tables, forms, `::: grid`, tips boxes, frames, `::: small`,
code, `\newpage`, and the header, footer, logo and page settings all come across.
Formulas go in as you wrote them; only Khmer words straight in a formula are put in
`\text{}`, and `\arc{AB}` and `°` are written the standard way. Not yet: a drawing beside
the words inside a list goes at the side under the question instead, `columns:` and
`font-size:`, header bands, and Mermaid diagrams (their text is kept, as code).

## Comments

`<!-- like this -->` is a note to yourself: it shows in the editor (in grey), but not in
the preview or an export. Inside code it is just code, so it shows.

## Test

    pip install -e ".[dev]"     # once: the test extras, the linter and the type checker
    python -m unittest          # the tests
    ruff check .                # the linter: mistakes, likely bugs, untidy imports
    mypy                        # the type checker, for models/, markup/ and exporters/

All three run on Windows, macOS and Linux for every push (see .github/workflows/tests.yml).

### Benchmark

    python tools/benchmark.py           # how fast, and how much LaTeX (about 4 minutes)
    python tools/benchmark.py latex     # only how much LaTeX (about 10 seconds)
    python tools/benchmark.py speed --all   # the time of all 10 samples, not 4

**LaTeX** scores a fixed list (tools/benchmark_cases.py): over 200 formulas drawn in a
sentence and on their own line; pairs that must look the same (`\lvert` and `|`) or
different (`\xcancel` and `\cancel`); LaTeX commands and environments in a note's words,
with none left showing; and whole-document features (references, an index, merged cells,
paper size ...). **Speed** times sample notes, each in a new Python: the first PDF with an
empty formula cache, then the PDF, preview, web page and LaTeX file with it full.

Each run is compared with the last (kept in `benchmark/`, not in git, since speed depends on
the computer): what got slower and what stopped working are listed, and the run ends with
an error if anything stopped working. Other programs busy on the computer make the times
longer; the benchmark says so when it starts on a busy computer.

## Installers and new versions

`python tools/build_installer.py` builds the installer for the computer it runs on, into
release/ (Windows: Inno Setup; macOS: a .dmg). Pushing a version tag builds them all on
GitHub as a draft release; publishing it sends the new version to every installed
MarkLatex. See [docs/RELEASING.md](docs/RELEASING.md).

## Folders

    pyproject.toml          the project: name, version, what to install
    src/marklatex/          the app, as a Python package
        __main__.py         python -m marklatex starts here (--self-check: the installed app checks itself)
        about.py            About MarkLatex: its licence, website, and the licences of what it includes
        app.py              builds the models, views and presenters and connects them
        config.py           fixed settings: names, sizes, folders
        assets.py           where the app's own files are: fonts, the Khmer word list
        models/             data and rules, no widgets: notes on disk
            projects.py     a project is a folder of notes: open, close, recent, new ones
        markup/             reading Markdown: the parser, highlighting, formatting commands
            note.py         a note read once (its settings, blocks, fonts) for every export
            plot/           ```plot drawings, in parts: expressions, parts, geometry,
                            reader, measure, painter, drawing (each uses only the ones before)
            formulas/       LaTeX maths: written out plainly, then drawn, in parts: base,
                            forms, grid, chemistry, macros, units, packages, equations,
                            formula (draws one, and keeps it), batch (many at once)
            latex/          LaTeX in the words: text (\section, \textbf ...), table_spans,
                            captions, references, citations, index, includes
        exporters/          saving a note as a web page, a PDF, a .tex or a .md file
            base.py         what every exporter does: read the note, then write() it
            html_renderer.py   a note's blocks as HTML: the web page, and the few blocks the PDF draws from HTML
            pdf/            the PDF, in parts: style, fonts, page, words, tables,
                            margins, blocks, exporter (each uses only the ones before)
        views/              CustomTkinter widgets, no rules
        presenters/         the middle: react to the views, use the models, update the views
            ports.py        what the presenters need from each view (checked by a test)
            later.py        "wait for a pause in typing", for the preview, search, autosave
            projects_presenter.py   projects, and the welcome page where no note is open
        assets/             the app icon, fonts, word list, cheat sheets (guides/), samples,
                            and whats-new.json (what each version brings, shown after an update)
    tests/                  unittest checks
    tools/make_icon.py      draws the app icon: run it again after changing the drawing
    tools/build_installer.py   the installer for this computer (docs/RELEASING.md)
    tools/release_feed.py   joins each build's part into the release's latest.json
    packaging/              PyInstaller's recipe (marklatex.spec), the Windows installer's
                            (windows/installer.iss) and the Mac icon
    docs/                   INSTALL.md (for the people who use it), RELEASING.md (for the maker)
