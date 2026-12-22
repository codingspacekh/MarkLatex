"""Turns Markdown into "runs" for the preview: pieces of text, each with the
names of the styles (tags) it should be drawn with.

    "# Hi\\n\\nA **big** cat"  ->  [Run("Hi\\n", ("h1",)),
                                  Run("A ", ("p",)), Run("big", ("p", "bold")),
                                  Run(" cat", ("p",)), Run("\\n", ("p",))]

The preview view only has to insert the runs. All the deciding happens here,
in plain Python, so it can be tested without a window.
"""
import dataclasses
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from marklatex.markup import plot
from marklatex.markup.alerts import heading_look
from marklatex.markup.formulas import equations
from marklatex.markup.latex.index import places as index_places
from marklatex.markup.latex.references import CONTENTS
from marklatex.markup.latex.table_spans import Cell, has_spans, merged
from marklatex.markup.list_looks import BULLETS, shown_marker
from marklatex.markup.parser import Block, Span, fill_length, parse, parse_inline, task, unmarked
from marklatex.markup.shapes import BOX as BOXED
from marklatex.markup.shapes import shape_of
from marklatex.markup.styles import LETTERS, Look

NOTE_LINK = "note:"             # a target like "note:Welcome" means a note, not a web page
FONT = "font:"                  # a tag like "font:Moul": these words in the font Moul
COLOR = "color:"                # a tag like "color:red": these words red ([words]{color=red})
LISTS = "lists:"                # a tag like "lists:•/0.|00.": in a list in a list (in_list)
BOX = "box"                     # ... a quote or a coloured box, among those lists
SPACE = "space:"                # a tag like "space:20mm": a space that wide ({space 2cm})
STRETCH = "stretch"             # ... or one that takes what is left of its line ({space}): a tab
SPREAD = "spread:"              # a tag on all of such a line: "spread:2", it has two of them
FIRST = "first:"                # a tag like "first:10mm": this line starts further in (indent: 1cm)
INSIDE = "inside:"              # ... or this one and all its other lines (::: indent 1cm)
SHAPE = "shape:"                # a tag like "shape:.circle .blue": in a shape (shapes.py)
LOOK = "look:"                  # a tag like "look:color: red; bold: yes": words in a style (styles.py)
PICTURE = "picture:"            # a tag with how wide a picture is: "picture:45%"
BLOCK_LOOK = "block:"           # ... and one on all of a heading, or of a ::: theorem block
ITEM_GAP = "gap:"               # a tag like "gap:2mm": the space above a list's item
STEP_OF = "\ue021"              # before and after a list's own indent, in its level (in_list)
DOWN = "down:"                  # a tag like "down:10mm": an empty line that tall ({vspace 1cm})
PLACES = {"center": "centered", "right": "at_right"}   # ::: center, ::: right -> their tags
MARKERS_APART = "  "            # after each marker in a marker's run: "VI.  ក.  "
DIAGRAM_CAPTION = "Diagram: the HTML export draws it\n"


@dataclass(frozen=True)
class Run:
    text: str
    tags: tuple[str, ...]
    target: str = ""            # for links and images: where it points


@dataclass
class Table:
    """A table, not laid out yet. How wide its columns can be depends on how wide the
    preview is, and only the preview knows that: it uses markup/table_layout.py."""
    rows: list[list[list[Run]]]  # rows of cells; a cell is a list of runs (bold, links ...)
    align: list[str]            # each column: "left", "center", "right" or ""
    plain: bool = False         # no header row, no shading: a ::: grid
    header: bool = True         # its first row is its header (not in a form: | | | on top)
    # With cells across columns or down rows (\\multicolumn, \\multirow): where each of a
    # row's cells is (rows then holds each row's cells, not one for every column). None: no such cells.
    places: list[list[Cell]] | None = None
    inside: str = ""            # ::: indent 1cm: how far in it goes
    align_all: str = ""         # ::: center: the whole table in the middle (or at the right)
    down: bool = False          # a ::: grid whose answers go down each column
    lines: str = ""             # ::: table no-lines (or all-lines, box)
    look: Look | None = None    # table { stripe: pale blue; ... } in the note's style

    def map_runs(self, change: Callable[[Run], Run]) -> "Table":
        """The same table with change() done to every run in it."""
        return dataclasses.replace(self, rows=[[[change(run) for run in cell] for cell in row]
                                               for row in self.rows])


def inline_runs(text: str, base: str) -> list[Run]:
    """Runs for one block's words. base is the block's own tag, like "p" or "li"."""
    runs: list[Run] = []
    for span in parse_inline(text.replace("\n", " ")):   # one paragraph = one long line
        if span.kind == "break":                         # ... unless a line ended with \
            runs.append(Run("\n", (base, "line_break")))
            continue
        if runs and runs[-1].text.endswith("\u00a0"):    # page~\\ref{..}: Tk starts a new line at one
            runs[-1] = dataclasses.replace(runs[-1], text=runs[-1].text[:-1] + " ")     # before other words
        first = len(runs)
        if span.kind == "text":
            runs.append(Run(span.text, (base,)))
        elif span.kind == "image":
            wide = (PICTURE + span.width,) if span.width else ()     # ![cat](cat.png){width=4cm}
            runs.append(Run(span.text, (base, "image", *wide), span.target))
        elif span.kind == "wikilink":                    # a link to a note: "note:" in front
            runs.append(Run(span.text, (base, "link", "wikilink"), NOTE_LINK + span.target))
        elif span.kind == "tag":
            runs.append(Run(span.text, (base, "tag")))
        elif span.kind == "badge":                       # [EASY]{.green}: a coloured badge
            runs += badge_runs(span, base, "badge")
        elif span.kind == "shape":                       # [1]{.circle .blue}, [words]{.box}
            runs += shape_runs(span, base)
        elif span.kind == "styled":                      # [words]{.key}: the view knows how to
            runs += [Run(run.text, (*run.tags, LOOK + span.target), run.target)       # show its look
                     for run in inline_runs(span.text, base)]
        elif span.kind == "font":                        # [សាលា]{font="Moul"}: the view finds
            runs.append(Run(span.text, (base, FONT + span.target)))   # the font (FONT in front)
        elif span.kind == "color":                       # [words]{color=red}: the view colours
            runs.append(Run(span.text, (base, COLOR + span.target)))   # them (COLOR in front)
        elif span.kind == "footnote":                    # [^1]: its number, small and up
            runs.append(Run(span.text, (base, "sup", "footnote")))
        elif span.kind == "index":                       # \\index{wave}: nothing shown
            continue
        elif span.kind == "space":                       # {space 2cm}: the view makes it so wide
            runs.append(space_run(span.target, base))
        elif span.kind == "fill":                        # {fill}: dots. The preview can't stretch
            dots = fill_dots(span.target)                # them to the line's end
            runs.append(Run(dots.replace(".", "_") if "solid" in span.also else dots, (base, "muted")))
        else:                                            # bold, italic, code, link
            runs.append(Run(span.text, (base, *looks_of(span)), span.target))
        colour = (COLOR + span.color,) if span.color else ()   # bold, a formula ... in [ ]{color=red}
        runs[first:] = [Run(run.text, run.tags + colour, run.target) for run in runs[first:]]
    return whole_lines(glue_punctuation(runs))


def looks_of(span: Span) -> tuple[str, ...]:
    """The tags for bold, italic ... words. Both at once need a font of their own."""
    looks = (span.kind, *span.also)
    if "bold" in looks and "italic" in looks:
        looks = tuple(look for look in looks if look not in ("bold", "italic")) + ("bold_italic",)
    return looks


def badge_runs(span: Span, base: str, *own: str) -> list[Run]:
    """A badge: its words with a space at each end, all in its colour. One that holds more
    than plain words (**bold**, a $formula$) is in several pieces (badge_piece)."""
    tags = (base, *own, f"badge_{span.target}")
    inside = inline_runs(span.text, base)
    if len(inside) == 1 and inside[0].tags == (base,):
        return [Run(f" {inside[0].text} ", tags)]
    edge = Run(" ", (*tags, "badge_piece"))
    return [edge, *(Run(run.text, (*tags, "badge_piece", *run.tags[1:]), run.target) for run in inside), edge]


SHORT_BOX = 24          # letters: a box round so few plain words is a picture, never on two lines


def shape_runs(span: Span, base: str) -> list[Run]:
    """A number in a circle, a square ... is a picture (its words, and SHAPE). A box is a line
    round its words, which may be bold, formulas ..."""
    shape = shape_of(span.target)
    inside = parse_inline(span.text)
    short = len(inside) == 1 and inside[0].kind == "text" and len(span.text) <= SHORT_BOX
    if shape is not None and (shape.name != BOXED or short):
        return [Run(unmarked(span.text), (base, SHAPE + span.target))]
    edge = Run(" ", (base, "boxed"))        # (not \u00a0: Tk starts a new line at one on its own)
    return [edge, *(Run(run.text, (base, "boxed", *run.tags[1:]), run.target)
                    for run in inline_runs(span.text, base)), edge]


def space_run(length: str, base: str) -> Run:
    return Run(" ", (base, SPACE + length)) if length else Run("\t", (base, STRETCH))


def whole_lines(runs: list[Run]) -> list[Run]:
    """Tk takes a line's tab stops, and the space under it, from its first letter. So all the
    runs of a line that has a {space} taking what is left of it say so (SPREAD), and all
    those of a line that ends with a break do too (line_break: the next one is close)."""
    done: list[Run] = []
    line: list[Run] = []
    for run in [*runs, None]:
        if run is not None:
            line.append(run)
        if run is None or run.text == "\n":
            count = sum(STRETCH in each.tags for each in line)
            broken = run is not None and "line_break" in run.tags
            more = (f"{SPREAD}{count}",) * bool(count) + ("line_break",) * broken
            done += [Run(each.text, (*each.tags, *(tag for tag in more if tag not in each.tags)), each.target)
                     for each in line]
            line = []
    return done


def fill_dots(length: str) -> str:
    """A {fill}'s dots in the preview: about as long as {fill 4cm} would be printed (a
    dot and its gap are a little over 1 mm), or 30 for a plain {fill}."""
    millimetres = fill_length(length, 4.0)
    return " " + "." * (round(millimetres / 1.1) if millimetres else 30) + " "


PUNCTUATION = re.compile(r"^[,.;:]+")


def glue_punctuation(runs: list[Run]) -> list[Run]:
    """A formula is a picture, and the preview may start a new line straight after a
    picture, even before a comma. So a comma or full stop right after a formula
    goes into the formula:  "$x$, then"  ->  "$x,$" " then"."""
    glued: list[Run] = []
    for run in runs:
        before = glued[-1] if glued else None
        found = PUNCTUATION.match(run.text) if "math" not in run.tags else None
        if before is not None and "math" in before.tags and found and len(run.tags) == 1 \
                and not any(tag.startswith((COLOR, LOOK)) for tag in before.tags):
            glued[-1] = Run(before.text + found[0], before.tags, before.target)
            run = Run(run.text[found.end():], run.tags, run.target)
            if not run.text:
                continue
        glued.append(run)
    return glued


def heading_runs(text: str, tag: str) -> list[Run]:
    """A heading is all one style, so **bold** or a link in it is just its words.
    Only a formula stays a formula, and `code` stays code, at the heading's size
    ("h2_code"): a label like `Wk 13`."""
    runs: list[Run] = []
    words = ""
    for span in parse_inline(text):
        if span.kind in ("math", "code", "badge", "shape", "font", "space", "break", "styled"):
            if words:
                runs.append(Run(words, (tag,)))
            if span.kind == "badge":                     # in a heading: the heading's size
                runs += badge_runs(span, tag)
            elif span.kind == "shape":
                runs += shape_runs(span, tag)
            elif span.kind == "styled":
                runs += [Run(run.text, (*run.tags, LOOK + span.target), run.target)
                         for run in inline_runs(span.text, tag)]
            elif span.kind == "font":
                runs.append(Run(span.text, (tag, FONT + span.target)))
            elif span.kind == "space":
                runs.append(space_run(span.target, tag))
            elif span.kind == "break":
                runs.append(Run("\n", (tag, "line_break")))
            else:
                runs.append(Run(span.text, (tag, "math" if span.kind == "math" else f"{tag}_code")))
            words = ""
        else:
            words += span.text
    runs.append(Run(words + "\n", (tag,)))
    return whole_lines(runs)


def with_gaps(lines: list[str], tags: tuple[str, ...]) -> list[Run]:
    """One run per line, with space above the first line and below the last.
    (A tag's spacing goes on every line it touches, so it can't do this by itself.)"""
    runs = []
    for number, line in enumerate(lines):
        extra = (("gap_above",) if number == 0 else ()) + (("gap_below",) if number == len(lines) - 1 else ())
        runs.append(Run(line + "\n", tags + extra))
    return runs


# Inside a quote, words and list items get the quote's look. An alert is not grey and
# slanted like a quote but a coloured box: "alert" and "alert_li", plus "alert_tip" ...
QUOTE_TAGS = {"p": "quote", "li": "quote_li"}
ALERT_TAGS = {"p": "alert", "li": "alert_li"}


def to_runs(text: str) -> list[Run | Table]:
    return block_runs(parse(text))


def quote_runs(block: Block) -> list[Run | Table]:
    """The blocks inside a quote, in the quote's style. An alert starts with its title,
    and every run in it also gets its kind ("alert_tip"), which colours the box."""
    if not block.alert:
        quoted = [inside_box(retag(run, QUOTE_TAGS)) for run in block_runs(block.blocks)]
        return quoted + [Run("\n", ("gap",))]
    kind = (f"alert_{block.alert}",)
    title = ("alert_title",) + kind + (f"alert_title_{block.alert}",)
    runs: list[Run | Table] = []
    for piece in heading_runs(block.title, "alert_title"):   # its words, and any $formula$ in them
        extra = tuple("code" if tag == "alert_title_code" else tag for tag in piece.tags[1:])
        runs.append(Run(piece.text, title + extra))
    for run in block_runs(block.blocks):
        run = inside_box(retag(run, ALERT_TAGS))
        runs.append(run if isinstance(run, Table) else Run(run.text, run.tags + kind, run.target))
    return runs + [Run("\n", ("gap",))]                # so the next block doesn't touch it


def inside_box(run: Run | Table) -> Run | Table:
    """In a quote a list starts further in."""
    if isinstance(run, Table) or not any(tag.startswith(LISTS) for tag in run.tags):
        return run
    return in_list(run, BOX)


def retag(run: Run | Table, names: dict[str, str]) -> Run | Table:
    """The run with its first tag (its block's style) swapped, if names has it."""
    if isinstance(run, Table):
        return run
    first, *rest = run.tags
    return Run(run.text, (names.get(first, first), *rest), run.target)


ROW = "row_"                    # a run's tag row_2: the third row of lines of equations


def row_numbers(block: Block) -> list[str]:
    """Each row's number for lines of equations that have numbers (align: its own; multline:
    its one number on its last row), or [] to show the formula whole."""
    if block.environment == "multline" and block.number:
        return [""] * (equations.row_count(block.text) - 1) + [block.number]
    return block.row_numbers if any(block.row_numbers) and len(block.row_numbers) > 1 else []

def block_runs(blocks: list[Block]) -> list[Run | Table]:
    runs: list[Run | Table] = []
    for block in blocks:
        if block.small:                                  # ::: small: small grey words
            runs += [small(run) for run in block_runs([dataclasses.replace(block, small=False)])]
        elif block.kind == "heading":
            tag = f"h{min(block.level, 3)}"              # h4, h5, h6 look like h3
            look = heading_look(block.style)            # ## Lesson {.band}, ## Answer {.center} ...
            looks: tuple[str, ...] = ()
            if look.band:                               # in a coloured band (pale: band_pale_orange)
                looks += ("band", f"band_{'pale_' if look.pale else ''}{look.colour or 'ink'}")
            elif look.colour:                           # its words in a colour
                looks += (f"heading_{look.colour}",)
            looks += ("centered",) * look.center + ("underlined",) * look.underline
            if block.look:                              # as the note's style says (styles.py)
                looks = block_looks(block.look)
            runs += [Run(run.text, run.tags + looks, run.target) for run in heading_runs(block.text, tag)]
        elif block.kind == "code" and block.language == "plot":   # a graph or drawing (markup/plot/)
            side = (f"plot_{plot.alignment(block.text)}",) * (plot.alignment(block.text) != "center")
            runs += [Run(block.text, ("plot", *side)), Run("\n", ("plot", *side))]
        elif block.kind == "code":
            if block.language == "mermaid":              # the preview can't draw it, so say where
                runs.append(Run(DIAGRAM_CAPTION, ("caption",)))
            runs += with_gaps(block.text.split("\n"), ("codeblock",))
            if not block.plain:                          # (in its style's box: the gap is under that)
                runs.append(Run("\n", ("gap",)))        # so the next paragraph doesn't touch it
        elif block.kind == "math" and (numbers := row_numbers(block)):   # align: a number for each row
            left = ("math_left",) * (block.style == "left")
            for row, row_number in enumerate(numbers):  # each row its own line: preview.py cuts
                place = "row_first" if row == 0 else "row_last" if row == len(numbers) - 1 else "row_middle"
                runs += [Run(block.text, ("equation", "math_block", *left, place, f"{ROW}{row}")),
                         Run(f"\t({row_number})" if row_number else "\t", ("equation", place)),
                         Run("\n", ("equation", place))]
        elif block.kind == "math" and block.number:     # numbered: in the middle, (1) at the right
            left = ("math_left",) * (block.style == "left")
            runs += [Run(block.text, ("equation", "math_block", *left)),
                     Run(f"\t({block.number})", ("equation",)), Run("\n", ("equation",))]
        elif block.kind == "math":                       # a formula on its own line
            left = ("math_left",) * (block.style == "left")             # formulas: left
            runs.append(Run(block.text, ("math_block", *left)))
            runs.append(Run("\n", ("math_block", *left)))
        elif block.kind == "table":
            # a ::: grid or a form has no header
            header = not block.plain and not block.style.startswith("headless")
            spans = has_spans(block.rows) and not block.plain            # \\multicolumn, \\multirow
            places = merged(block.rows, len(block.align)) if spans else None
            written = [[cell.text for cell in row] for row in places] if places else block.rows
            rows = [[inline_runs(cell.replace("\t", " "), "th" if number == 0 and header else "td")
                     for cell in row] for number, row in enumerate(written)]      # row 0 is the header
            rows = [[in_cell(cell) for cell in row] for row in rows]
            if places:                                   # \\cellcolor: behind its words
                rows = [[filled(cell, place.fill) for cell, place in zip(row, placed, strict=True)]
                        for row, placed in zip(rows, places, strict=True)]
            runs.append(Table(rows, block.align, block.plain, header, places, down=block.down,
                              lines=block.style.removeprefix("headless").strip(), look=block.look,
                              align_all=block.look.get("align").replace("left", "") if block.look else ""))
            # A short empty line after the table. (Space below its last row would be shaded too.)
            runs.append(Run("\n", ("gap",)))
        elif block.kind == "rule":
            runs.append(Run("* * *\n", ("rule",)))
        elif block.kind == "pagebreak":                   # only the PDF has pages
            runs.append(Run("- - -   new page   - - -\n", ("rule",)))
        elif block.kind in ("list", "numbered"):
            markers = item_markers(block)
            own = block.look or Look()                   # list 2 { indent: 1cm; gap: 2mm }
            level = (STEP_OF + own.get("indent") + STEP_OF) * bool(own.get("indent")) + level_of(markers)
            for number, (marker, item) in enumerate(zip(markers, block.items, strict=True)):
                item = task(item)[1]
                inner = block.nested.get(number, [])
                under = [deeper(run) for run in block_runs(inner)]
                if not item and inner and inner[0].kind in ("list", "numbered"):
                    first = under.pop(0)                 # VI. ក. ...: both markers on one line
                    assert isinstance(first, Run)
                    item_runs: list[Run | Table] = [Run(marker + MARKERS_APART + first.text, first.tags)]
                else:
                    item_runs = [*marked(marker, item), Run("\n", ("li",))]
                if number and own.get("gap"):
                    item_runs[0] = tagged(item_runs[0], ITEM_GAP + own.get("gap"))
                if letters := own.only(LETTERS):         # list 1 { font: Battambang }
                    item_runs = [lettered(run, letters) for run in item_runs]
                    under = [lettered(run, letters) for run in under]
                runs += [in_list(run, level) for run in item_runs + under]
        elif block.kind == "definitions":                # the word in bold, its meaning under it
            for word, meaning in block.rows:
                if word:
                    runs += [Run(run.text, (*run.tags, "bold"), run.target)
                             for run in inline_runs(word, "dt")]
                    runs.append(Run("\n", ("dt",)))
                runs += inline_runs(meaning, "dd")
                runs.append(Run("\n", ("dd",)))
        elif block.kind == "footnotes":                  # at the end: a short line, then them
            runs.append(Run("―――――\n", ("footnote_rule", "small")))
            runs += [small(run) for run in
                     marked_runs([f"{number}." for number in range(1, len(block.items) + 1)], block.items)]
        elif block.kind == "index":                      # \\printindex: each word, and the
            runs.append(Run(f"{block.title}\n", ("h2",)))  # sections it is in
            for level, words, see, marks in block.rows:
                runs.append(Run("      " * int(level), ("li",)))
                runs += inline_runs(words, "li")
                headings = [heading or "↑" for _, heading in index_places(block, marks)]
                if headings:
                    runs.append(Run(",  " + ", ".join(headings), ("li", "muted")))
                if see:
                    runs.append(Run(f", {see}", ("li", "italic")))
                runs.append(Run("\n", ("li",)))
        elif block.kind == "bibliography" and block.style:   # citation-style: author-year
            for words in block.items:
                runs += [*inline_runs(words, "p"), Run("\n", ("p",))]
        elif block.kind == "bibliography":               # the references: [1] its words
            runs += marked_runs([f"[{number}]" for number in range(1, len(block.items) + 1)], block.items)
        elif block.kind == "toc":                        # [TOC]: the headings after it
            runs.append(Run(f"{CONTENTS}\n", ("h3",)))
            top = min((int(level) for level, _ in block.rows), default=1)
            for level, words in block.rows:
                runs.append(Run("      " * (int(level) - top), ("li",)))
                runs += inline_runs(words, "li")
                runs.append(Run("\n", ("li",)))
        elif block.kind == "space":                      # {vspace 1cm}
            runs.append(Run("\n", ("gap", DOWN + block.style)))
        elif block.kind == "placed":                     # ::: center, ::: right
            runs += [placed(run, block.style) for run in block_runs(block.blocks)]
        elif block.kind == "styled":                     # ::: theorem: a style of the note's own
            runs += styled_runs(block, block.look or Look())
        elif block.kind == "indented":                   # ::: indent 1cm
            runs += [moved_in(run, block.style) for run in block_runs(block.blocks)]
        elif block.kind == "quote":
            runs += quote_runs(block)
        elif block.kind == "frame":                      # ::: frame: like a box with no title,
            colour = f"frame_{block.style}"              # pale in the frame's colour
            for run in block_runs(block.blocks):
                run = inside_box(retag(run, ALERT_TAGS))
                runs.append(run if isinstance(run, Table) else Run(run.text, (*run.tags, colour), run.target))
            runs.append(Run("\n", ("gap",)))
        elif block.kind == "caption":                    # Figure 1: words (captions.py)
            runs += [Run(run.text, (*run.tags, "figure_caption"), run.target)
                     for run in inline_runs(block.text, "caption")]
            runs.append(Run("\n", ("caption", "figure_caption")))
        else:                                            # a paragraph
            line_runs = [*inline_runs(block.text, "p"), Run("\n", ("p",))]
            if block.first:                              # indent: 1cm
                end = next(number for number, run in enumerate(line_runs) if run.text == "\n") + 1
                line_runs[:end] = [Run(run.text, (*run.tags, FIRST + block.first), run.target)
                                   for run in line_runs[:end]]
            runs += line_runs
    return runs


def block_looks(look: Look) -> tuple[str, ...]:
    """The tags of a heading, or of what is in a ::: theorem, for its style."""
    side = PLACES.get(look.get("align"), "")
    return (BLOCK_LOOK + look.without(("title", "align")).written(), *filter(None, (side,)))


def styled_runs(block: Block, look: Look) -> list[Run | Table]:
    """::: theorem ... :::: like a frame, in the colours of its style, its title in bold."""
    runs: list[Run | Table] = []
    boxed = {"p": "alert", "li": "alert_li"} if look.is_box() else {}
    if block.title:
        own = Look(tuple((name.removeprefix("title-"), value) for name, value in look.said
                         if name in ("title-color", "title-background", "title-font")))
        first = "alert_title" if boxed else "p"
        title = [Run(run.text, (*run.tags, "bold"), run.target) for run in inline_runs(block.title, first)]
        looks = own.over(look.only(("color", "background", "font", "size", *(
            name for name in look.values if name.startswith("border")))))
        runs += [Run(run.text, (*run.tags, BLOCK_LOOK + looks.written()), run.target)
                 for run in [*title, Run("\n", (first,))]]
    for run in block_runs(block.blocks):
        run = inside_box(retag(run, boxed)) if boxed else run
        runs.append(run if isinstance(run, Table) else
                    Run(run.text, (*run.tags, *block_looks(look)), run.target))
    moved = look.get("indent")
    return [*(moved_in(run, moved) if moved else run for run in runs), Run("\n", ("gap",))]


def problem_runs(problems: Iterable[str]) -> list[Run | Table]:
    """What is wrong in a note's style, in small red lines at its top."""
    return [Run(f"style: {problem}\n", ("style_problem", "math_error")) for problem in problems]


def in_cell(cell: list[Run]) -> list[Run]:
    """A table's cell: its columns are tab stops, so a {space} that stretches is a short one."""
    return [Run("   ", run.tags[:1]) if STRETCH in run.tags else
            Run(run.text, tuple(tag for tag in run.tags if not tag.startswith(SPREAD)), run.target)
            for run in cell]


def placed(run: Run | Table, side: str) -> Run | Table:
    """A run inside ::: center or ::: right. A list, code, a drawing or a formula stays as it is."""
    if isinstance(run, Table):
        return dataclasses.replace(run, align_all=run.align_all or side)
    if run.tags[0] in ("codeblock", "plot", "math_block", "equation", "gap") or \
            any(tag.startswith((LISTS, *PLACES.values())) for tag in run.tags):
        return run
    return Run(run.text, (*run.tags, PLACES[side]), run.target)


def moved_in(run: Run | Table, length: str) -> Run | Table:
    """A run inside ::: indent. Inside two of them it goes in by both."""
    if isinstance(run, Table):
        return dataclasses.replace(run, inside="+".join(filter(None, (length, run.inside))))
    inner = next((tag for tag in run.tags if tag.startswith(INSIDE)), "")
    lengths = "+".join(filter(None, (length, inner.removeprefix(INSIDE))))
    return Run(run.text, (*(tag for tag in run.tags if tag != inner), INSIDE + lengths), run.target)


def item_markers(block: Block) -> list[str]:
    """What goes before each item of a list: "•", "IV.", or a box for - [ ] and - [x]."""
    markers = []
    for number, item in enumerate(block.items, start=1):
        marker = shown_marker(block, number)
        ticked = task(item)[0]
        if ticked is not None:                           # a box, ticked or not
            box = "☑" if ticked else "☐"
            marker = box if block.kind == "list" else f"{marker} {box}"
        markers.append(marker)
    return markers


def filled(cell: list[Run], colour: str) -> list[Run]:
    """A cell's words with a colour behind them ("" for none)."""
    return [Run(run.text, (*run.tags, f"{LOOK}background: {colour}"), run.target) if colour else run
            for run in cell]


def marked_runs(markers: list[str], items: list[str]) -> list[Run | Table]:
    """Items with their markers, like a list's: the footnotes, the references."""
    runs: list[Run | Table] = []
    for marker, words in zip(markers, items, strict=True):
        runs += [*marked(marker, words), Run("\n", ("li",))]
    return [in_list(run, level_of(markers)) for run in runs]


def marked(marker: str, words: str) -> list[Run]:
    """An item's marker and its words, on one line."""
    runs = inline_runs(words, "li")
    line = tuple(tag for run in runs[:1] for tag in run.tags if tag.startswith((SPREAD, "line_break")))
    return [Run(marker + MARKERS_APART, ("li", "marker", *line)), *runs]


def lettered(run: Run | Table, look: Look) -> Run | Table:
    """A run in the letters of the list it is in, but for what it says itself."""
    if isinstance(run, Table):
        return dataclasses.replace(run, look=look.around(run.look or Look()))
    return run if "gap" in run.tags else Run(run.text, (*run.tags, BLOCK_LOOK + look.written()), run.target)


def tagged(run: Run | Table, tag: str) -> Run | Table:
    return run if isinstance(run, Table) else Run(run.text, (*run.tags, tag), run.target)


def level_of(markers: list[str]) -> str:
    """The markers a list has, for in_list: each kind once (all digits are as wide as 0, so
    another item seldom changes it, and the preview needn't put the whole list in again)."""
    return "|".join(dict.fromkeys(marker if "{" in marker else re.sub("[0-9]", "0", marker)
                                  for marker in markers))


def in_list(run: Run | Table, level: str) -> Run | Table:
    """The run inside a list with these markers (level_of), or inside a BOX. Its tag then has
    each list it is in, the outer ones first: "lists:0.|00./a.|b.". From their markers the
    preview works out where its line starts (list_layout.py)."""
    if isinstance(run, Table):
        return run
    inner = next((tag for tag in run.tags if tag.startswith(LISTS)), "")
    levels = "/".join(filter(None, (level, inner.removeprefix(LISTS))))
    return Run(run.text, (*(tag for tag in run.tags if tag != inner), LISTS + levels), run.target)


def small(run: Run | Table) -> Run | Table:
    """A run inside ::: small. Its bold and italic get small ones of their own, or
    they would make it full size again."""
    if isinstance(run, Table):
        return run
    tags = tuple({"bold": "small_bold", "italic": "small_italic", "bold_italic": "small_bold"}.get(tag, tag)
                 for tag in run.tags)
    return Run(run.text, (*tags, "small"), run.target)


def deeper(run: Run | Table) -> Run | Table:
    """A run of a list inside a list: with the next kind of bullet."""
    if isinstance(run, Table) or "marker" not in run.tags:
        return run
    markers = [BULLETS[(BULLETS.index(marker) + 1) % len(BULLETS)] if marker in BULLETS else marker
               for marker in run.text.split(MARKERS_APART)]
    return Run(MARKERS_APART.join(markers), run.tags, run.target)


def backlink_runs(names: list[str]) -> list[Run]:
    """The "Linked from" line at the bottom of the preview."""
    if not names:
        return []
    runs = [Run("Linked from:  ", ("backlinks", "muted"))]
    for number, name in enumerate(names):
        if number:
            runs.append(Run(",  ", ("backlinks", "muted")))
        runs.append(Run(name, ("backlinks", "link", "wikilink"), NOTE_LINK + name))
    runs.append(Run("\n", ("backlinks",)))
    return runs
