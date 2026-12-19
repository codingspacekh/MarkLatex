# Markdown Notes

A notes editor for Markdown files, built with Python and CustomTkinter.

## Install and run

    pip install -e .
    python -m markdown_notes

Your notes are plain .md files in a folder called MarkdownNotes/notes in your home folder.

You can also open any Markdown file on your computer with Open (Ctrl+O), or by naming it:

    python -m markdown_notes ~/Desktop/plan.md

It opens in a tab like a note, and saving writes it back where it came from.
To save a note as a .md file somewhere else, with its pictures, use the MD button.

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

The ☰ button (`Ctrl+\`) hides the list of notes, for more room to write.
Drag the bar between the editor and the preview to give one of them more room;
double-click it to make them the same width again.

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
| `axes: x "name", y "name"` | the two axes of a graph, with their names |
| `curve: y = ... for x from a to b` | a graph of a formula: `x^2`, `3 sin(2x)`, `e^(-x)`, `sqrt(x)`, `ln(x)` ... |
| `line:` `arrow:` (2 points) | a straight line; an arrow (`both ends` for ↔) |
| `path:` `wire:` `polygon:` (many points) | lines joined up (`smooth` to curve them); a closed shape |
| `fill:` | a filled shape, or `fill: under y = ...` (the area under a curve) |
| `rect: (corner) (corner)` `circle: (centre) radius r` | a box; a circle |
| `point:` `points:` | dots; `(x, y ± e)` and `error bars` for a results graph |
| `text: (point) "words"` `caption: "words"` | words anywhere; words under the drawing |
| `angle: (vertex) from (a) to (b)` | the arc that marks an angle |
| `arrows:` `marks:` `grid:` `ring:` | a row of arrows (a field), marks, a grid of × or •, a ring of them |
| `resistor:` `cell:` | circuit symbols between two points (join them with `wire:`) |
| `legend: right` `panels:` `panel: "title"` | the names of the curves; drawings side by side |

The words after the points: a colour (`orange`, `blue`, `green`, `red`, `grey`,
`pale blue` ...), `dashed`, `dotted`, `thick`, `bold`, `italic`, `label "..."` with
`left`, `right`, `above` or `below`. In dark mode the colours change with the preview.
A line that can't be drawn is named under the drawing (`plot: line 3: ...`), and the
rest is still drawn. A `#` line is a comment.

## Formulas

Write LaTeX between dollar signs: `$A = \pi r^2$` in a sentence, or on lines of its own:

    $$
    x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}
    $$

"It costs $5 and $10" stays text, like on GitHub: a formula has no space just inside
its $ signs, and no digit straight after the closing $. `\$` is always a dollar sign.

The LaTeX ways work too: `\(A = \pi r^2\)` in a sentence, and `\[ ... \]` on lines of
its own. A formula in `\begin{equation} ... \end{equation}` gets a number at the right
side, (1), (2), ... like in LaTeX. `\begin{equation*}` or `\nonumber` gives it none, and
`\tag{A}` gives it its own. Words in a formula can be `\textbf{bold}` or `\textit{italic}`.

Rows and columns work too: matrices (`matrix`, `pmatrix`, `bmatrix`, `Bmatrix`,
`vmatrix` for a determinant, `Vmatrix`), systems of equations (`cases`), lines lined
up on their = signs (`aligned`) and `array`. Cells are split with `&`, rows with `\\`:

    $$
    \begin{cases}
    x + y = 3 \\
    x - y = 1
    \end{cases}
    $$

The preview and the PDF draw formulas with matplotlib. It knows most everyday LaTeX
(fractions, roots, powers, sums, integrals, limits, Greek letters) but has no rows and
columns, so the app lays those out itself (markup/formula_grid.py). A formula that
can't be drawn shows as its LaTeX, in red in the preview. Formulas work in tables too:
a column is made wide enough for its formulas, and a formula is never cut in two.
The web page draws every formula with KaTeX, loaded from the internet when the page opens.

In a sentence, a sum, product or integral is drawn small with its limits at the side,
and `\lim`, `\max` ... take their limit at the side, like LaTeX does. On a line of its
own it is big, limits above and below. `\limits`, `\nolimits` and `\displaystyle`
choose for themselves.

Reading LaTeX is slow, so each formula is read once and kept, ready to paint in any
colour, in `MarkdownNotes/cache/formulas`. A note opened again shows at once. The
folder can be deleted at any time; it tidies itself when it gets big.

## Lists

A list can hold lists: move the inner items in by 2 spaces or more. Each level gets
its own bullet. Lines moved in under an item, without a bullet, are more of its words.

    1. Factorise first:
       - common factor
       - difference of squares
    2. Then solve.

## Quotes and tips boxes

A line starting with `>` is a quote. What is inside a quote is Markdown too, so it can
hold a list, a formula, a table, or code:

    > **Remember**
    >
    > - Check your answer by putting it back in.
    > - $\sqrt{x^2} = |x|$, not $x$.

GitHub's alerts make a coloured box with a title. There are five kinds: `[!NOTE]`,
`[!TIP]`, `[!IMPORTANT]`, `[!WARNING]` and `[!CAUTION]`. Words after the kind are the
box's own title; without them the title is the kind, like "Tip".

    > [!TIP] Tips & tricks
    > - Sketch the graph first.

The preview, the web page and the PDF all show the boxes in their colours.

## Web page and PDF

The HTML and PDF buttons save the note to share or print. Both use the same fonts:
Sora for headings, Source Sans 3 for the text and Source Code Pro for code. They are
free fonts that come with the app (src/markdown_notes/assets/fonts, with their licences),
and the PDF carries them inside it, so it looks the same on every computer. A letter
they don't have comes from DejaVu Sans, which matplotlib brings along. The web page
loads the fonts from the internet, and uses the computer's own fonts without it.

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

`\newpage` on a line of its own starts a new page (`\pagebreak` works too).

Two more settings make a short, compact PDF, like a printed cheat sheet:

    columns: 2          the page in two columns (or 3)
    font-size: 9        smaller text (points; the normal size is 11.5)

The web page uses them too when it is printed; on screen it stays one column.

The PDF keeps lines together like a word processor: a paragraph never leaves its
first line alone at the bottom of a page, or its last line alone at the top of the
next; a heading always stays with the text under it; and a long table repeats its
header row on each page. The web page asks the browser to do the same when it is
printed; Chrome and Edge also print its header and footer.

## Comments

`<!-- like this -->` is a note to yourself: it shows in the editor (in grey), but not in
the preview or an export. Inside code it is just code, so it shows.

## Test

    pip install -e ".[dev]"     # once: the test extras, the linter and the type checker
    python -m unittest          # the tests
    ruff check .                # the linter: mistakes, likely bugs, untidy imports
    mypy                        # the type checker, for models/, markup/ and exporters/

All three run on Windows, macOS and Linux for every push (see .github/workflows/tests.yml).

## Folders

    pyproject.toml          the project: name, version, what to install
    src/markdown_notes/     the app, as a Python package
        __main__.py         python -m markdown_notes starts here
        app.py              builds the models, views and presenters and connects them
        config.py           fixed settings: names, sizes, folders
        models/             data and rules, no widgets: notes on disk
        markup/             reading Markdown: the parser, highlighting, formatting commands
        exporters/          saving a note as a web page, a PDF or a .md file
        views/              CustomTkinter widgets, no rules
        presenters/         the middle: react to the views, use the models, update the views
        assets/             the app icon
    tests/                  unittest checks
    tools/make_icon.py      draws the app icon: run it again after changing the drawing
