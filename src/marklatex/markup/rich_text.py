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
from collections.abc import Callable
from dataclasses import dataclass

from marklatex.markup import plot
from marklatex.markup.alerts import heading_look
from marklatex.markup.formulas import equations
from marklatex.markup.latex.index import places as index_places
from marklatex.markup.latex.references import CONTENTS
from marklatex.markup.latex.table_spans import Cell, has_spans, merged
from marklatex.markup.numbering import list_marker
from marklatex.markup.parser import Block, fill_length, parse, parse_inline, task

NOTE_LINK = "note:"             # a target like "note:Welcome" means a note, not a web page
FONT = "font:"                  # a tag like "font:Moul": these words in the font Moul
COLOR = "color:"                # a tag like "color:red": these words red ([words]{color=red})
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

    def map_runs(self, change: Callable[[Run], Run]) -> "Table":
        """The same table with change() done to every run in it."""
        return Table([[[change(run) for run in cell] for cell in row] for row in self.rows], self.align,
                     self.plain, self.header, self.places)


def inline_runs(text: str, base: str) -> list[Run]:
    """Runs for one block's words. base is the block's own tag, like "p" or "li"."""
    runs: list[Run] = []
    hang: tuple[str, ...] = ()
    for span in parse_inline(text.replace("\n", " ")):   # one paragraph = one long line
        if span.kind == "break":                         # ... unless a line ended with \: a new
            runs.append(Run("\n", (base, "line_break")))  # line, which starts under the words
            hang = ("hang",)                             # of a list item, not its number
            continue
        first = len(runs)
        if span.kind == "text":
            runs.append(Run(span.text, (base,)))
        elif span.kind == "image":
            runs.append(Run(span.text, (base, "image"), span.target))
        elif span.kind == "wikilink":                    # a link to a note: "note:" in front
            runs.append(Run(span.text, (base, "link", "wikilink"), NOTE_LINK + span.target))
        elif span.kind == "tag":
            runs.append(Run(span.text, (base, "tag")))
        elif span.kind == "badge":                       # [EASY]{.green}: a coloured badge
            runs.append(Run(f" {span.text} ", (base, "badge", f"badge_{span.target}")))
        elif span.kind == "font":                        # [សាលា]{font="Moul"}: the view finds
            runs.append(Run(span.text, (base, FONT + span.target)))   # the font (FONT in front)
        elif span.kind == "color":                       # [words]{color=red}: the view colours
            runs.append(Run(span.text, (base, COLOR + span.target)))   # them (COLOR in front)
        elif span.kind == "footnote":                    # [^1]: its number, small and up
            runs.append(Run(span.text, (base, "sup", "footnote")))
        elif span.kind == "index":                       # \\index{wave}: nothing shown
            continue
        elif span.kind == "fill":                        # {fill}: dots. The preview can't stretch
            runs.append(Run(fill_dots(span.target), (base, "muted")))   # them to the line's end
        else:                                            # bold, italic, code, link
            runs.append(Run(span.text, (base, span.kind), span.target))
        colour = (COLOR + span.color,) if span.color else ()   # bold, a formula ... in [ ]{color=red}
        runs[first:] = [Run(run.text, run.tags + colour + hang, run.target) for run in runs[first:]]
    return glue_punctuation(runs)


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
                and not any(tag.startswith(COLOR) for tag in before.tags):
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
        if span.kind in ("math", "code", "badge", "font"):
            if words:
                runs.append(Run(words, (tag,)))
            if span.kind == "badge":                     # in a heading: the heading's size
                runs.append(Run(f" {span.text} ", (tag, f"badge_{span.target}")))
            elif span.kind == "font":
                runs.append(Run(span.text, (tag, FONT + span.target)))
            else:
                runs.append(Run(span.text, (tag, "math" if span.kind == "math" else f"{tag}_code")))
            words = ""
        else:
            words += span.text
    runs.append(Run(words + "\n", (tag,)))
    return runs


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
    """In a quote a list starts further in, so a list inside it does too: "box_nest1"."""
    if isinstance(run, Table):
        return run
    tags = tuple("box_" + tag if tag.startswith("nest") else tag for tag in run.tags)
    return Run(run.text, tags, run.target)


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
            runs += [Run(run.text, run.tags + looks, run.target) for run in heading_runs(block.text, tag)]
        elif block.kind == "code" and block.language == "plot":   # a graph or drawing (markup/plot/)
            side = (f"plot_{plot.alignment(block.text)}",) * (plot.alignment(block.text) != "center")
            runs += [Run(block.text, ("plot", *side)), Run("\n", ("plot", *side))]
        elif block.kind == "code":
            if block.language == "mermaid":              # the preview can't draw it, so say where
                runs.append(Run(DIAGRAM_CAPTION, ("caption",)))
            runs += with_gaps(block.text.split("\n"), ("codeblock",))
            runs.append(Run("\n", ("gap",)))            # so the next paragraph doesn't touch it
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
            header = not block.plain and block.style != "headless"   # a ::: grid or a form has none
            spans = has_spans(block.rows) and not block.plain            # \\multicolumn, \\multirow
            places = merged(block.rows, len(block.align)) if spans else None
            written = [[cell.text for cell in row] for row in places] if places else block.rows
            rows = [[inline_runs(cell.replace("\t", " "), "th" if number == 0 and header else "td")
                     for cell in row] for number, row in enumerate(written)]      # row 0 is the header
            runs.append(Table(rows, block.align, block.plain, header, places))
            # A short empty line after the table. (Space below its last row would be shaded too.)
            runs.append(Run("\n", ("gap",)))
        elif block.kind == "rule":
            runs.append(Run("* * *\n", ("rule",)))
        elif block.kind == "pagebreak":                   # only the PDF has pages
            runs.append(Run("- - -   new page   - - -\n", ("rule",)))
        elif block.kind in ("list", "numbered"):
            for number, item in enumerate(block.items, start=1):
                marker = "•  " if block.kind == "list" else f"{list_marker(block, number)}  "
                ticked, item = task(item)
                if ticked is not None:                   # - [ ] / - [x]: a box, ticked or not
                    box = "☑" if ticked else "☐"
                    marker = f"{box}  " if block.kind == "list" else f"{marker}{box} "
                runs.append(Run(marker, ("li", "marker")))
                inner = block.nested.get(number - 1, [])
                if item or not inner or inner[0].kind not in ("list", "numbered"):
                    runs += inline_runs(item, "li")
                    runs.append(Run("\n", ("li",)))
                runs += [deeper(run) for run in block_runs(inner)]     # (VI. ក. ...: on its line)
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
            for number, words in enumerate(block.items, start=1):
                runs.append(Run(f"{number}.  ", ("li", "small", "marker")))
                runs += [small(run) for run in inline_runs(words, "li")]
                runs.append(Run("\n", ("li", "small")))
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
        elif block.kind == "bibliography":               # the references: [1] its words
            for number, words in enumerate(block.items, start=1):
                runs.append(Run(f"[{number}]  ", ("li", "marker")))
                runs += inline_runs(words, "li")
                runs.append(Run("\n", ("li",)))
        elif block.kind == "toc":                        # [TOC]: the headings after it
            runs.append(Run(f"{CONTENTS}\n", ("h3",)))
            top = min((int(level) for level, _ in block.rows), default=1)
            for level, words in block.rows:
                runs.append(Run("      " * (int(level) - top), ("li",)))
                runs += inline_runs(words, "li")
                runs.append(Run("\n", ("li",)))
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
            runs += inline_runs(block.text, "p")
            runs.append(Run("\n", ("p",)))
    return runs


BULLETS = ["•  ", "◦  ", "▪  "]                         # one for each level of a list
DEEPEST = 4


def small(run: Run | Table) -> Run | Table:
    """A run inside ::: small. Its bold and italic get small ones of their own, or
    they would make it full size again."""
    if isinstance(run, Table):
        return run
    tags = tuple({"bold": "small_bold", "italic": "small_italic"}.get(tag, tag) for tag in run.tags)
    return Run(run.text, (*tags, "small"), run.target)


def deeper(run: Run | Table) -> Run | Table:
    """A run of a list inside a list: moved in one more step ("nest1", "nest2" ...),
    with the next kind of bullet."""
    if isinstance(run, Table):
        return run
    level = next((int(tag[4:]) for tag in run.tags if tag.startswith("nest")), 0)
    tags = tuple(tag for tag in run.tags if not tag.startswith("nest"))
    tags += (f"nest{min(level + 1, DEEPEST)}",)
    text = run.text
    if "marker" in run.tags and text in BULLETS:
        text = BULLETS[(level + 1) % len(BULLETS)]
    return Run(text, tags, run.target)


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
