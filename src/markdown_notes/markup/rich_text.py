"""Turns Markdown into "runs" for the preview: pieces of text, each with the
names of the styles (tags) it should be drawn with.

    "# Hi\\n\\nA **big** cat"  ->  [Run("Hi\\n", ("h1",)),
                                  Run("A ", ("p",)), Run("big", ("p", "bold")),
                                  Run(" cat", ("p",)), Run("\\n", ("p",))]

The preview view only has to insert the runs. All the deciding happens here,
in plain Python, so it can be tested without a window.
"""
from collections.abc import Callable
from dataclasses import dataclass

from markdown_notes.markup.parser import Block, parse, parse_inline

NOTE_LINK = "note:"             # a target like "note:Welcome" means a note, not a web page
TABLE = "table:"                # a table's tag: "table:left,right:0" (how each column lines up, a number)
DIAGRAM_CAPTION = "Diagram: the HTML export draws it\n"


@dataclass(frozen=True)
class Run:
    text: str
    tags: tuple[str, ...]
    target: str = ""            # for links and images: where it points


def inline_runs(text: str, base: str) -> list[Run]:
    """Runs for one block's words. base is the block's own tag, like "p" or "li"."""
    runs = []
    for span in parse_inline(text.replace("\n", " ")):   # one paragraph = one long line
        if span.kind == "text":
            runs.append(Run(span.text, (base,)))
        elif span.kind == "image":
            runs.append(Run(span.text, (base, "image"), span.target))
        elif span.kind == "wikilink":                    # a link to a note: "note:" in front
            runs.append(Run(span.text, (base, "link", "wikilink"), NOTE_LINK + span.target))
        elif span.kind == "tag":
            runs.append(Run(span.text, (base, "tag")))
        else:                                            # bold, italic, code, link
            runs.append(Run(span.text, (base, span.kind), span.target))
    return runs


def table_runs(block: Block, number: int) -> list[Run]:
    """A table, one line per row, with a tab in front of every cell:

        "\tName\tScore\t\n"      tags: th (the header row)
        "\tDara\t18\t\n"         tags: td

    Every run also gets the table's own tag. The preview gives that tag a tab stop
    for each column (see tab_stops), which lines the columns up."""
    tag = f"{TABLE}{','.join(block.align)}:{number}"
    runs = []
    for row_number, row in enumerate(block.rows):
        base = "th" if row_number == 0 else "td"         # the header row, or a row of the body
        shade = ("stripe",) if row_number and row_number % 2 == 0 else ()  # every 2nd row of the body
        tags = (base, tag) + shade
        for cell in row:
            runs.append(Run("\t", tags))
            for run in inline_runs(cell.replace("\t", " "), base):
                runs.append(Run(run.text, run.tags + tags[1:], run.target))
        runs.append(Run("\t", tags))                   # up to the right side, so the shading is even
        runs.append(Run("\n", ("td", tag)))           # no shading here: it would go to the edge
    # A short empty line after the table. (Space below the last row would be shaded too.)
    runs.append(Run("\n", ("gap",)))
    return runs


def with_gaps(lines: list[str], tags: tuple[str, ...]) -> list[Run]:
    """One run per line, with space above the first line and below the last.
    (A tag's spacing goes on every line it touches, so it can't do this by itself.)"""
    runs = []
    for number, line in enumerate(lines):
        extra = (("gap_above",) if number == 0 else ()) + (("gap_below",) if number == len(lines) - 1 else ())
        runs.append(Run(line + "\n", tags + extra))
    return runs


def tab_stops(rows: list[list[str]], align: list[str], measure: Callable[[str], int],
              gap: int = 24, pad: int = 10) -> list[int | str]:
    """Where each column's tab stop goes, for tkinter's "tabs" option.

    rows are the cells' words, and measure(words) says how many pixels wide they are.
    A column that lines up left has its stop at its left side, "right" at its right
    side and "center" in the middle. The last stop is the table's right side.

        With 10 pixels a letter:
        tab_stops([["Name", "Score"], ["Dara", "18"]], ["", "right"], measure)
        ->  [10, "left", 124, "right", 134, "left"]"""
    stops: list[int | str] = []
    x = pad
    for column, side in enumerate(align):
        width = max(measure(row[column]) if column < len(row) else 0 for row in rows)
        if side == "right":
            stops += [x + width, "right"]
        elif side == "center":
            stops += [x + width // 2, "center"]
        else:
            stops += [x, "left"]
        x += width + gap
    return stops + [x - gap + pad, "left"]


def to_runs(text: str) -> list[Run]:
    runs = []
    tables = 0                                           # gives each table its own tag
    for block in parse(text):
        if block.kind == "heading":
            level = min(block.level, 3)                  # h4, h5, h6 look like h3
            words = "".join(span.text for span in parse_inline(block.text))
            runs.append(Run(words + "\n", (f"h{level}",)))
        elif block.kind == "code":
            if block.language == "mermaid":              # the preview can't draw it, so say where
                runs.append(Run(DIAGRAM_CAPTION, ("caption",)))
            runs += with_gaps(block.text.split("\n"), ("codeblock",))
            runs.append(Run("\n", ("gap",)))            # so the next paragraph doesn't touch it
        elif block.kind == "table":
            runs += table_runs(block, tables)
            tables += 1
        elif block.kind == "rule":
            runs.append(Run("* * *\n", ("rule",)))
        elif block.kind in ("list", "numbered"):
            for number, item in enumerate(block.items, start=1):
                marker = "•  " if block.kind == "list" else f"{number}.  "
                runs.append(Run(marker, ("li", "marker")))
                runs += inline_runs(item, "li")
                runs.append(Run("\n", ("li",)))
        else:                                            # paragraph or quote
            base = "quote" if block.kind == "quote" else "p"
            runs += inline_runs(block.text, base)
            runs.append(Run("\n", (base,)))
    return runs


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
