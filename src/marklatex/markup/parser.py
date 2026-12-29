"""Our own Markdown reader. It turns text into a list of blocks, and a line of
text into a list of spans. The preview (Day 57) and the exporters (Day 61) draw
these, so the reading is done in one place only.

It understands a useful part of Markdown, not all of it: for example, you can't
put bold text inside a link. Day 56 compares it with the real markdown library.
"""
import dataclasses
import html
import re
from collections.abc import Callable
from dataclasses import dataclass, field

from marklatex.markup import list_looks, variation
from marklatex.markup.alerts import BADGE_COLORS
from marklatex.markup.formulas import equations
from marklatex.markup.formulas.base import plain_colours, sidesets
from marklatex.markup.formulas.chemistry import chemistry_latex
from marklatex.markup.formulas.macros import formula_pieces
from marklatex.markup.formulas.packages import with_packages
from marklatex.markup.formulas.units import with_units
from marklatex.markup.front_matter import formulas_left, split_front_matter
from marklatex.markup.grid import arrange
from marklatex.markup.icons import icon_words, with_icons, without_icons
from marklatex.markup.latex import captions
from marklatex.markup.latex.captions import Target
from marklatex.markup.latex.citations import MARK as CITATIONS_MARK
from marklatex.markup.latex.citations import with_citations
from marklatex.markup.latex.index import TITLE as INDEX_TITLE
from marklatex.markup.latex.index import rows as index_rows
from marklatex.markup.latex.index import sections, with_index
from marklatex.markup.latex.references import CONTENTS_LEVELS, TOC_LINE, has_references, with_references
from marklatex.markup.latex.text import with_latex_text
from marklatex.markup.list_looks import bullet_looks, number_looks
from marklatex.markup.numbering import NUMBERED, interrupts, list_marker, starts_list, style_and_number
from marklatex.markup.shapes import CLASSES
from marklatex.markup.spacing import (
    NO_INDENT,
    NUMBER,
    UNIT,
    WRITTEN,
    Length,
    lengths_in,
    spacing,
    with_lengths,
)
from marklatex.markup.styles import WORDS_LOOK, Look, look_of

# "# Title #" may end with closing marks, but only after a space: "# Learn C#" keeps its "#".
HEADING = re.compile(r"^(#{1,6})\s+(.*?)(?:\s+#+)?\s*$")
RULE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")          # ---  or  ***  or  ___
BULLET = re.compile(r"^\s*[-*+]\s+(.*)$")
FENCE = "```"
PAGE_BREAK = re.compile(r"^[ \t]*\\(?:newpage|pagebreak|clearpage)[ \t]*$")   # \newpage: a new page
# A formula on its own lines starts with one of these and ends with its partner.
# equation* before equation, because "\begin{equation*}" also starts with "\begin{equation".
MATH_FENCES = [("$$", "$$"), (r"\[", r"\]"), (r"\begin{equation*}", r"\end{equation*}"),
               (r"\begin{equation}", r"\end{equation}"), *equations.FENCES]
TAG_COMMAND = re.compile(r"\\tag\*?\{([^{}]*)\}")        # \tag{A}: the equation's own number
LABEL_COMMAND = re.compile(r"\\label\{([^{}]*)\}")
NONUMBER_COMMAND = re.compile(r"\\(?:nonumber|notag)\b")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
# A ``` code block, its fences moved in by up to 3 spaces (is_fence). The highlighter uses it too.
# A longer one (````) holds shorter ones as they are written: it ends at one as long as itself.
FENCED_CODE = "(?:" + "|".join(rf"^ {{0,3}}{ticks}(?!`).*?^ {{0,3}}{ticks}`*[ \t]*$"
                               for ticks in ("```", "````", "`````")) + ")"
# A ``` code block, or `code` in a sentence: a comment written there is shown.
CODE = re.compile(rf"({FENCED_CODE}|`[^`\n]+`)", re.MULTILINE | re.DOTALL)
# > [!TIP] starts an alert, a coloured box, like on GitHub. A title of your own may follow.
ALERT = re.compile(r"^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION|QUOTE|EXAMPLE)\][ \t]*(.*)$", re.IGNORECASE)
# ## Lesson {.band}: a heading's classes, after a space at its end (Pandoc writes them so).
HEADING_CLASSES = re.compile(r"\s+\{((?:\s*(?:[.#][^\s{}]+|-))+)\s*\}\s*$")   # {.band .blue}, {#name}, {-}
# ::: grid 5  ...  ::: a list laid out in columns, like a test's answers A to E.
# ::: center, ::: right and ::: indent 1cm say where what is in them goes.
# ::: grid 3, ::: frame red, ::: (its end). These five can say more: ::: grid 2 down.
# ("::: styled theorem" is what a "::: theorem" becomes, if the note has such a style: styles.py)
DIV = re.compile(r"^:::+\s*(?:(grid|frame|list|table|styled)[ \t]+(\S.*?)|(\w*)\s*([\w.%+-]*))\s*$")
VERTICAL_SPACE = re.compile(rf"^[ \t]*\{{vspace ({WRITTEN})\}}[ \t]*$")       # {vspace 1cm}: down the page
TABLE_LINES = ("no-lines", "all-lines", "box")            # ::: table no-lines, ...
GRID_ROOM = 90                                     # letters across the page, to choose the columns
# One cell of the line under a table's header: dashes, with a : at the side to line up to.
DELIMITER_CELL = re.compile(r"^\s*:?-+:?\s*$")
PIPE = re.compile(r"(?<!\\)\|")                        # a | that isn't written as \|

# A #tag and a [[link to a note]]. The highlighter and the note index use these too,
# so all three always agree on what counts as a tag or a link.
# A tag is # then a letter, then letters, digits, - or _.  "# Title" (with a space)
# is a heading, and "C#" or "&#39;" have something stuck in front, so they don't count.
TAG = r"(?<![\w#&\\])#(?P<tag_name>[^\W\d_][\w-]*)"
WIKILINK = r"\[\[(?P<wiki_name>[^\[\]\n]+)\]\]"
# A formula in a sentence: $x^2$. So that "it costs $5 and $10" stays text, like on
# GitHub: no space just inside the $ signs, and no digit straight after the closing $.
MATH = r"(?<![\\$])\$(?P<math_text>[^\s$](?:[^$\n]*?[^\s\\$])?)\$(?![\d$])"
PAREN_MATH = r"\\\((?P<paren_text>[^\n]+?)\\\)"          # \(x^2\), the LaTeX way to write $x^2$
# The words in [ ]: a ] inside a $formula$ doesn't end them: [$x \in [0, 1]$]{color=red}.
def bracketed(name: str) -> str:
    return rf"\[(?P<{name}>(?>\$[^\s$](?:[^$\n]*?[^\s\\$])?\$(?![\d$])|[^\]\n])+)\]"


SHAPED = bracketed("shape_text") + CLASSES             # [1]{.circle .blue}, [words]{.box} (shapes.py)
BADGE = bracketed("badge_text") + r"\{\.(?P<badge_color>[\w-]+)\}"   # [EASY]{.green}
# [words]{.underline} (Pandoc's way) and [words]{color=red}: underlined, and coloured words.
DRESSED = (bracketed("dressed_text") + r'\{\s*(?:\.(?P<underline>underline)'
           r'|colou?r\s*=\s*"?(?P<dressed_color>#[0-9a-fA-F]{3,6}|[a-zA-Z]+)"?)\s*\}')
FONT_SPAN = (bracketed("font_text") + r'\{\s*font\s*=\s*'          # [សាលារៀន]{font="Moul"}: words
             r'(?:"(?P<font_quoted>[^"\n]+)"|(?P<font_bare>[^}\s]+))\s*\}')   # in a font of their own
STYLED = bracketed("styled_text") + WORDS_LOOK         # [words]{style="color: red"} (styles.py)

# A line that ends with \ (or two spaces) breaks there: the next one starts a new line in
# the same paragraph. The parser marks the place with this (Unicode's "line separator").
LINE_BREAK = "\u2028"

# {fill}: a dotted line to write on, to the end of the line (several on one line share
# what is left of it, like LaTeX's \\dotfill). {fill 4cm}: one 4 cm long (cm, mm or em).
# {fill solid}, {fill solid 4cm}: a line instead of the dots.
FILL = rf"\{{fill(?P<fill_solid>\s+solid)?(?:\s+(?P<fill_width>{WRITTEN}))?\}}"
# {space 2cm}: a space that long; {space}: all that is left of the line (LaTeX's \\hfill).
SPACE = rf"\{{space(?:\s+(?P<space_width>{WRITTEN}))?\}}"

# [^1]: a footnote's mark (its words are at the note's end: see footnotes). The other
# marks, the way GitHub and Pandoc write them: ~~struck out~~, H~2~O, x^2^, ==marked==,
# and <kbd>Ctrl</kbd> for a key. A ~ or ^ pair holds no spaces (so "about ~5 people" stays).
FOOTNOTE_REF = r"\[\^(?P<footnote>[^\]\s]+)\]"
STRIKE = r"~~(?P<strike_text>[^~\n]+?)~~"
SUB = r"(?<![~\w\\])~(?P<sub_text>[^~\s]+)~(?!~)|(?<=\w)~(?P<sub_after>[^~\s]+)~(?!~)"
SUP = r"\^(?P<sup_text>[^\^\s\[\]]+)\^"
MARK = r"==(?P<mark_text>[^=\s](?:[^=\n]*[^=\s])?)=="
KBD = r"<kbd>(?P<kbd_text>[^<\n]+)</kbd>"

# A mark written to be seen, not to do its work: \* \_ \# 1\. (Markdown's own way). Not
# \, \; \: \' \" \\, which are LaTeX's.
# (but \:book: is the words, not the icon).
ESCAPE = r"\\(?P<escape_text>[-.()*_#\[\]{}|<>+~`%&!=^@]|:(?=[a-z][a-z-]*:))"
ENTITY = r"&(?:#\d{1,7}|#[xX][0-9a-fA-F]{1,6}|[a-zA-Z][a-zA-Z0-9]{1,31});"      # &nbsp; &#8203;

INLINE = re.compile(
    r"(?P<line_break>\u2028[ \t\n]*|<br[ \t]*/?>[ \t]*)"
    r"|(?P<index_mark>\ue003(?P<index_number>\d+)\ue003)"
    r"|(?P<page_ref>\ue005(?P<page_label>[^\ue005]*)\ue005(?P<page_words>[^\ue005]*)\ue005)"
    r"|(?P<code>`(?P<code_text>[^`]+)`)"
    r"|(?P<dollar>\\\$)"                                 # \$ is just a dollar sign
    rf"|(?P<math>{MATH})"
    rf"|(?P<paren>{PAREN_MATH})"
    rf"|(?P<escape>{ESCAPE})"
    rf"|(?P<entity>{ENTITY})"
    rf"|(?P<wikilink>{WIKILINK})"
    rf"|(?P<footnote_ref>{FOOTNOTE_REF})"
    r"|(?P<image>!\[(?P<alt>[^\]]*)\]\((?P<src>[^)\s]+)\)"
    rf"(?:\{{\s*width\s*=\s*[\"']?(?P<image_width>(?:{NUMBER})(?:{UNIT}))[\"']?\s*\}})?)"
    rf"|(?P<font>{FONT_SPAN})"
    rf"|(?P<styled>{STYLED})"
    rf"|(?P<dressed>{DRESSED})"
    rf"|(?P<shape>{SHAPED})"
    rf"|(?P<badge>{BADGE})"
    rf"|(?P<fill>{FILL})"
    rf"|(?P<space>{SPACE})"
    r"|(?P<link>\[(?P<label>[^\]]+)\]\((?P<href>[^)\s]+)\))"
    rf"|(?P<strike>{STRIKE})"
    rf"|(?P<mark>{MARK})"
    rf"|(?P<kbd>{KBD})"
    rf"|(?P<sub>{SUB})"
    rf"|(?P<sup>{SUP})"
    r"|(?P<bold>\*\*(?P<bold_text>(?:[^*]|\*(?![*\s])[^*]+\*(?!\*(?!\*)))+?)\*\*)"   # (*italic* in it too)
    r"|(?P<italic>(?<![*\w])\*(?P<italic_text>[^*\s][^*]*?)\*(?!\*))"
    rf"|(?P<tag>{TAG})"
)


@dataclass
class Block:
    kind: str                   # heading, paragraph, list, numbered, quote, code, rule, table, math,
                                # frame (::: frame: a box around its blocks), footnotes (the
                                # note's footnotes, at its end: items, numbered 1, 2, 3),
                                # definitions (rows of [word, meaning]), caption (Figure 1:
                                # words, numbered by captions.py; its title is Figure or Table),
                                # bibliography (the references a note cites: items, as [1] [2] ...,
                                # or with no numbers: its style is author-year),
                                # index (\printindex: rows of [level, words, "see x", its marks'
                                # numbers]; items: the heading each mark is under; text: each
                                # mark's entry as written, a line each), space ({vspace 1cm}: its
                                # style is how long), placed (::: center: its style is center or
                                # right), indented (::: indent 1cm: its style is how far),
                                # styled (::: theorem: its style is that name, and look how it looks)
    text: str = ""              # the words (for code: the code itself; for math: the LaTeX)
    level: int = 0              # 1 to 6, for headings
    items: list[str] = field(default_factory=list)  # for list and numbered
    nested: dict[int, list["Block"]] = field(default_factory=dict)   # item number -> blocks under it
    language: str = ""          # for code: what follows ``` like "python" or "mermaid"
    rows: list[list[str]] = field(default_factory=list)   # for table: the header row first (if any)
    align: list[str] = field(default_factory=list)  # for table: "left", "center", "right" or ""
    number: str = ""            # for math: its equation number, like "1", or "" for none
    label: str = ""             # for math, a heading, a caption or an alert: the name \label{energy} (or
                                # {#energy}) gives it, for \ref (references.py, captions.py)
    environment: str = ""       # for math: align, gather or multline, written on its own (equations.py)
    row_numbers: list[str] = field(default_factory=list)   # for align and gather: each row's number,
                                # or "" (then number is "": each row has its own)
    row_labels: list[str] = field(default_factory=list)    # ... and each row's \label, or ""
    blocks: list["Block"] = field(default_factory=list)   # for quote and frame: the blocks inside
    alert: str = ""             # for quote: "note", "tip", "important", "warning", "caution" or ""
    title: str = ""             # for an alert: the words at its top, like "Tip"
    style: str = ""             # for a heading: its classes, like "band blue" (## Lesson {.band .blue});
                                # for a numbered list, its kind of number: I A a i ក ១ ("" for 1 2 3);
                                # for a formula, "left" (formulas: left in the note's settings);
                                # for a table, "headless" (its header row was empty), with the
                                # lines ::: table asks for: "headless no-lines"; for a frame, its
                                # colour, or "plain" for none
    start: int = 1              # for a numbered list: its first number (II. starts at 2)
    numbers: list[int] = field(default_factory=list)   # for a numbered list whose numbers skip,
                                # like an answer key's 1. 7. 12.: each item's own number
    plain: bool = False         # for a table: no header and no lines (a ::: grid); for code: no
                                # box of its own (it is in its style's; style "sized": as big as it says)
    first: str = ""             # for a paragraph: how far its first line is moved in (indent: 1cm)
    small: bool = False         # inside ::: small: small grey words, like a note under a figure
    mark: str = ""              # for a list: how its markers look, if not as usual (list_looks.py)
    numbered: str = ""          # for a ::: grid of a numbered list: its kind of number
    down: bool = False          # for a ::: grid: its answers go down each column, not across
    look: Look | None = None    # how it looks, if the note's own style says something about it


@dataclass
class Span:
    kind: str                   # text, bold, italic, code, math, link, image, wikilink, tag, font,
                                # badge and shape ([1]{.circle}: its target is its look), whose text
                                # is Markdown (it can hold bold words and formulas),
                                # styled ([words]{.key}: Markdown too; its target is its look, as
                                # styles.look_of reads it),
                                # fill ({fill}: its target is its length, like "4cm", or "" for
                                # the rest of the line), space (the same, with no dots), strike,
                                # mark, kbd, sub, sup, footnote (its
                                # text is its number), page (\\pageref: its target is the name
                                # it points at, its text what is there: Figure 1)
    text: str                   # what is shown (for an image: the alt text)
    target: str = ""            # where a link goes, or the image file, a badge's colour, a font
    color: str = ""             # inside [words]{color=red}: the colour of its bold words, formulas ...
                                # (its plain words are of the kind "color", with it as their target)
    also: tuple[str, ...] = ()  # the other looks it has: **bold *and italic* words**; for a fill,
                                # "solid" (a line, not dots)
    width: str = ""             # for an image: how wide: "4cm", or "45%" of the text's width


def fill_length(length: str, em: float, width: float = 170.0, mm: float = 1.0) -> float | None:
    """How long a {fill 4cm} or {space 4cm} is (em: the size of the letters, and width: the
    line's, both in mm). None for a plain {fill}, which takes what is left of its line."""
    return Length.read(length).size(em, width, mm) if length else None


def is_web_address(address: str) -> bool:
    """True for "https://example.com/cat.png", False for "images/cat.png"."""
    return "://" in address


def is_fence(line: str) -> bool:
    """True for ``` (or ```python): it may be moved in by up to 3 spaces, like Markdown's."""
    return len(line) - len(line.lstrip(" ")) <= 3 and line.lstrip(" ").startswith(FENCE)


def ends_fence(line: str, opening: str) -> bool:
    """True if this line ends the code block that the line opening began: a fence with nothing
    after it, and at least as long."""
    ticks = len(opening.strip()) - len(opening.strip().lstrip("`"))
    return is_fence(line) and len(line.strip()) >= ticks and not line.strip().strip("`")


def starts_block(line: str) -> bool:
    """True if this line starts something new, so a paragraph must stop."""
    return bool(line.startswith((">", ":::")) or is_fence(line)
                or line.strip().startswith(tuple(opening for opening, _ in MATH_FENCES))
                or HEADING.match(line) or RULE.match(line) or PAGE_BREAK.match(line)
                or VERTICAL_SPACE.match(line)
                or BULLET.match(line) or interrupts(line)
                or captions.CAPTION.match(line.strip()))    # a caption under a picture


def split_row(line: str) -> list[str]:
    """The cells of one table row:  "| a | b \\| c |"  ->  ["a", "b | c"]."""
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    return [cell.strip().replace("\\|", "|") for cell in PIPE.split(line)]


def table_alignments(line: str) -> list[str] | None:
    """The line under a table's header, like  |:---|:---:|---:|  ->  ["left", "center", "right"].
    None if the line isn't one. It needs a |, so a --- line alone is still a rule."""
    if "|" not in line:
        return None
    cells = split_row(line)
    if not all(DELIMITER_CELL.match(cell) for cell in cells):
        return None
    sides = {(True, True): "center", (True, False): "left", (False, True): "right", (False, False): ""}
    return [sides[cell.startswith(":"), cell.endswith(":")] for cell in cells]


def is_table_start(lines: list[str], i: int) -> bool:
    """A table starts with a header row, then a line of dashes with the same number of cells."""
    if "|" not in lines[i] or i + 1 >= len(lines):
        return False
    align = table_alignments(lines[i + 1])
    return align is not None and len(align) == len(split_row(lines[i]))


def parse_table(lines: list[str], i: int) -> tuple[Block, int]:
    """The table that starts at line i, and the number of the line after it."""
    align = table_alignments(lines[i + 1]) or []
    rows = [split_row(lines[i])]
    i += 2                                                 # the header, and the line of dashes
    while i < len(lines) and "|" in lines[i] and not starts_block(lines[i]):
        cells = split_row(lines[i])
        rows.append((cells + [""] * len(align))[:len(align)])  # as many cells as the header
        i += 1
    if len(rows) > 1 and not any(cell.strip() for cell in rows[0]):   # | | | : a form, without a
        return Block("table", rows=rows[1:], align=align, style="headless"), i   # header, page-wide
    return Block("table", rows=rows, align=align), i


def parse_math(lines: list[str], i: int) -> tuple[str, str, int] | None:
    """A formula on its own line(s), between a pair of MATH_FENCES:

        $$                                  $$ x = \\frac{1}{2} $$
        x = \\frac{1}{2}            or
        $$

    (LaTeX, the fence it opened with, the number of the line after it), or None if
    nothing closes it: then it is just text, so a stray $$ can't swallow the rest of
    the note."""
    line = lines[i].strip()
    fence = next((pair for pair in MATH_FENCES if line.startswith(pair[0])), None)
    if fence is None:
        return None
    opening, closing = fence
    first = line[len(opening):]
    if first.rstrip().endswith(closing):                   # all on one line
        latex = first.rstrip()[:-len(closing)].strip()
        return (latex, opening, i + 1) if latex else None
    found = [first]
    for j in range(i + 1, len(lines)):
        line = lines[j].rstrip()
        if line.endswith(closing):
            found.append(line[:-len(closing)])
            return "\n".join(found).strip(), opening, j + 1
        if not line.strip():
            return None                                    # a blank line: it never closed
        found.append(line)
    return None


def lines_of_equations(latex: str, opening: str, count: int) -> tuple[list[Block], int]:
    """\begin{align} ... \\end{align} (and gather, multline ...): one formula for each group of
    rows (a \\intertext between two rows: its words come between them), each row numbered
    like LaTeX does. Gives the blocks and the count of numbered equations so far."""
    blocks = []
    multline = equations.name_of(opening)[0] == "multline"
    for group in equations.rows_of(latex, opening):
        if isinstance(group, str):                         # \intertext{so}: words between rows
            blocks.append(Block("paragraph", group))
            continue
        text = portable(equations.drawn_as(opening, group))
        if multline:                                       # one long equation: one number
            tag = next((row.tag for row in group if row.tag), "")
            number = tag or (str(count + 1) if all(row.numbered for row in group) else "")
            count += number == str(count + 1) and not tag
            label = next((row.label for row in group if row.label), "")
            blocks.append(Block("math", text, number=number, label=label, environment="multline"))
            continue
        numbers = []
        for row in group:
            if row.tag:
                numbers.append(row.tag)
            elif row.numbered:
                count += 1
                numbers.append(str(count))
            else:
                numbers.append("")
        name = "gather" if equations.KINDS[equations.name_of(opening)[0]] == "gathered" else "align"
        blocks.append(Block("math", text, environment=name, row_numbers=numbers,
                            row_labels=[row.label for row in group]))
    return blocks, count


def equation_number(latex: str, opening: str, count: int) -> tuple[str, str, int]:
    """Like LaTeX: every \\begin{equation} gets the next number, \\tag{A} gives it
    "A" instead, and \\nonumber gives it none. \\label{...} only matters for
    \\ref{...} in LaTeX, which notes don't have, so it is taken out.
    Gives (the LaTeX without those, its number or "", the count so far)."""
    tag = TAG_COMMAND.search(latex)
    latex = LABEL_COMMAND.sub("", TAG_COMMAND.sub("", latex)).strip()
    if NONUMBER_COMMAND.search(latex):
        return NONUMBER_COMMAND.sub("", latex).strip(), "", count
    if tag:
        return latex, tag[1], count
    if opening == r"\begin{equation}":
        return latex, str(count + 1), count + 1
    return latex, "", count


def without_comments(text: str) -> str:
    """<!-- a comment --> is a note to the writer: like on GitHub, it isn't shown.
    Inside code it is just code, so it stays."""
    parts = CODE.split(text)                               # the code is the odd parts
    return "".join(part if number % 2 else COMMENT.sub("", part) for number, part in enumerate(parts))


def parse_quote(lines: list[str]) -> Block:
    """What is inside a quote is Markdown too, so it can hold a list, a formula ...

        > [!TIP] Tips & tricks          an alert: its kind, and its title (or just "Tip")
        > - Check your answer.          then the blocks inside it"""
    text = "\n".join(lines).strip()
    alert = title = ""
    if lines and (match := ALERT.match(lines[0].strip())):
        alert, title = match[1].lower(), match[2].strip() or match[1].capitalize()
        lines = lines[1:]
    title, label = captions.named(title) if alert else (title, "")     # Theorem 1 {#thm:a}
    return Block("quote", text, blocks=parse_blocks("\n".join(lines)), alert=alert, title=title, label=label)


def div(line: str) -> tuple[str, str] | None:
    """What a ::: line says: "::: frame red" -> ("frame", "red"); ("", "") for one that ends
    it; None for any other line."""
    found = DIV.match(line)
    return (found[1] or found[3], found[2] or found[4] or "") if found else None


def parse_div(name: str, count: str, text: str) -> list[Block]:
    """::: grid (or ::: grid 3): the items of the list inside, in columns, as a
    table with no header or lines (a 1. or ក. list keeps its numbers). Without a
    count, as many columns as fit; ::: grid 2 down fills each column first. Any other :::
    just holds its blocks; ::: small makes them small and grey, ::: list blue circle says how
    its lists look and ::: table no-lines which lines its tables have."""
    inside = parse_blocks(text)
    if name in ("small", "note"):
        return [dataclasses.replace(block, small=True) for block in inside]
    if name in ("center", "centre", "right"):
        return [Block("placed", blocks=inside, style="right" if name == "right" else "center")]
    if name == "styled":                                   # ::: theorem Pythagoras (styles.py)
        own, _, title = count.partition(" ")
        return [Block("styled", blocks=inside, style=own, title=title.strip())]
    if name == "indent":                                   # ::: indent 1cm (alone: 2em)
        return [Block("indented", blocks=inside, style=str(Length.read(count or "2em")))]
    if name == "frame":                                    # ::: frame red: a box with red corners
        said = count.lower().split()                       # (plain: a thin box, no corners)
        colour = next((word for word in said if word in BADGE_COLORS), "plain" if "plain" in said else "blue")
        return [Block("frame", blocks=inside, style=colour)]
    if name == "list":                                     # ::: list blue circle, ::: list dash
        kinds = number_looks(count)
        list_looks.dress_lists(inside, kinds, [] if kinds else bullet_looks(count))
        return inside
    if name == "table":                                    # ::: table no-lines (or all-lines, box)
        lines = [word for word in count.lower().split() if word in TABLE_LINES]
        for block in inside:
            if block.kind == "table" and not block.plain:
                block.style = " ".join(filter(None, (block.style, *lines)))
        return inside
    items = grid_items(inside)
    if name != "grid" or not items:
        return inside
    said = count.lower().split()
    number = next((int(word) for word in said if word.isdigit()), 0)
    down = "down" in said
    columns = max(1, min(number or grid_columns(items, down), len(items)))
    lists = [block for block in inside if block.kind in ("list", "numbered")]
    styles = {block.style or "1" if block.kind == "numbered" else "" for block in lists}
    rows = arrange(items, columns, "", down)
    side = "center" if all("![" in item for item in items) else ""       # pictures: in the middle
    return [Block("table", rows=rows, align=[side] * len(rows[0]), plain=True, down=down,
                  numbered=styles.pop() if len(styles) == 1 else "")]


def grid_items(inside: list[Block]) -> list[str]:
    """The words of each answer in a ::: grid, a numbered one's number first. A formula on
    its own line goes into the words. [] if an answer holds more than words (a table, a
    list ...): that is no grid."""
    items = []
    for block in inside:
        if block.kind not in ("list", "numbered"):
            continue
        for number, item in enumerate(block.items, start=1):
            parts = [list_marker(block, number)] * (block.kind == "numbered") + [item] * bool(item)
            for under in block.nested.get(number - 1, []):
                if under.kind != "math" or under.environment or "$" in under.text:
                    return []
                parts.append(r"$\displaystyle " + under.text.replace("\n", " ") + "$")
            items.append(" ".join(parts))
    return items


def shown_length(item: str) -> int:
    """Roughly how many letters an answer shows: "**A.** $\\sqrt{2}$" -> 4."""
    return len(re.sub(r"\\[a-z]+|[*$\\{}]", "", item))


def grid_columns(items: list[str], down: bool = False) -> int:
    """The most columns (up to 6) whose widest items fit across the page."""
    sizes = [shown_length(item) for item in items]
    for columns in range(min(len(items), 6), 1, -1):
        widest = [max(column) for column in zip(*arrange(sizes, columns, 0, down), strict=True)]
        if sum(widest) + 4 * columns <= GRID_ROOM:
            return columns
    return 1


def indent(line: str) -> int:
    """How many spaces a line starts with (a tab counts as 4)."""
    line = line.expandtabs(4)
    return len(line) - len(line.lstrip(" "))


def goes_on(lines: list[str], i: int, base: int) -> bool:
    """Empty lines at i, then a line moved in under a list's items: the item goes on,
    with another paragraph, formula ... of its own."""
    j = i
    while j < len(lines) and not lines[j].strip():
        j += 1
    return i < j < len(lines) and indent(lines[j]) >= base + 2


def starts_formula(line: str, after: list[str], base: int) -> bool:
    """True if a list item's words start a formula on lines of its own ($$ .. $$, \\[ .. \\]),
    whose other lines (after) are moved in under the item."""
    found = parse_math([line, *after], 0)
    return found is not None and all(indent(other) >= base + 2 for other in after[:found[2] - 1])


def parse_list(lines: list[str], i: int) -> tuple[Block, int]:
    """A list, from line i. Lines moved in by 2 spaces or more belong to the item
    above them: a list inside the list, or more words for that item. After an empty
    line, they are a paragraph (or formula ...) of their own under the item.

        - Fruit                 items ["Fruit", "Bread"]
          - apples              nested {0: [a list of "apples", "pears"]}
          - pears
        - Bread
    """
    base = indent(lines[i])
    pattern = BULLET if BULLET.match(lines[i]) else NUMBERED
    style, start, bracket = "", 1, ""
    if first := NUMBERED.match(lines[i]):                     # I. II. ..., ក. ខ. ...: see numbering.py
        (style, start), bracket = style_and_number(first[1]), first[2].replace(".", "")
    items: list[str] = []
    written: list[int] = []                                  # each item's number, as written
    nested: dict[int, list[Block]] = {}
    while i < len(lines) and (lines[i].strip() or items and goes_on(lines, i, base)):
        if indent(lines[i]) >= base + 2 and items or not lines[i].strip():   # under the item above
            gap = not lines[i].strip()                       # after an empty line: a paragraph
            inner = []                                       # of its own, under the item
            while i < len(lines) and (lines[i].strip() and indent(lines[i]) >= base + 2
                                      or not lines[i].strip() and goes_on(lines, i, base)):
                inner.append(lines[i].expandtabs(4))
                i += 1
            least = min(indent(line) for line in inner if line.strip())
            under = parse_blocks("\n".join(line[least:] for line in inner))
            if under and under[0].kind == "paragraph" and len(items) - 1 not in nested and not gap:
                items[-1] += "\n" + under.pop(0).text         # more words for the item
            if under:
                nested.setdefault(len(items) - 1, []).extend(under)
        elif (match := pattern.match(lines[i])) and (pattern is BULLET
                                                     or style_and_number(match[1], style)[0] == style):
            words = match[match.re.groups]                  # its words: the last group
            if pattern is NUMBERED:
                written.append(style_and_number(match[1], style)[1])
            if pattern is NUMBERED and starts_list(words):  # VI. ក. Solve ...: a list on the item's
                items.append("")                            # line. It is read as if "ក. Solve ..."
                lines[i] = " " * match.start(match.re.groups) + words   # were on the next line,
                continue                                    # under the item (lines is our own copy)
            formula = " " * max(match.start(match.re.groups), base + 2) + words
            if starts_formula(formula, lines[i + 1:], base):      # 3. $$x = 1$$: the same
                items.append("")
                lines[i] = formula
                continue
            items.append(with_break(words))
            i += 1
        else:                                                # another kind of list: a new one
            break
    items = [item.rstrip(LINE_BREAK) for item in items]     # (a break at its very end: none)
    if pattern is BULLET:
        return Block("list", items=items, nested=nested), i
    kind = ("" if style == "1" else style) + bracket                 # "", "I", "a)" ...
    # Numbers that go up by one are counted from the first, like Markdown (1. 1. 1. is 1 2 3
    # too). Numbers that jump ahead, like an answer key's 1. 7. 12., are kept as written.
    jumps = len(written) == len(items) and any(later > earlier + 1 for earlier, later
                                                 in zip(written, written[1:], strict=False))
    return Block("numbered", items=items, nested=nested, style=kind, start=start,
                 numbers=written if jumps else []), i


def portable(latex: str) -> str:
    """A formula written so every part of the app draws it: \\ce{..} and \\sideset as plain LaTeX,
    and red!50 as a #colour."""
    return plain_colours(sidesets(chemistry_latex(latex)))


def parse(text: str) -> list[Block]:
    """Split a note into blocks. The settings at its top (front_matter) are left out,
    but formulas: left puts every formula on its own line at the left (LaTeX's fleqn)."""
    settings, body = split_front_matter(text)
    return parse_body(with_own_lengths(settings, body), body)


def with_own_lengths(settings: dict[str, str], body: str) -> dict[str, str]:
    """The settings, and any that LaTeX's \\setlength{\\parindent}{1cm} in the note makes."""
    return {**lengths_in(CODE.sub("", body)), **settings}


KEPT = "\ue004"                                           # marks where code or a formula was taken out


def in_words(change: Callable[[str], str], body: str) -> str:
    """The note with change() done to it, but not to its code and formulas."""
    pieces = formula_pieces(body)
    marked = "".join(text if kind == "text" else f"{KEPT}{number}{KEPT}"
                     for number, (kind, text) in enumerate(pieces))
    return re.sub(f"{KEPT}(\\d+){KEPT}", lambda found: pieces[int(found[1])][1], change(marked))


def parse_body(settings: dict[str, str], body: str,
               read: Callable[[str], str | None] | None = None) -> list[Block]:
    """The blocks of a note whose settings are split off already (note.read_note).
    read(name) gives a file's text from the notes folder, like a .bib file (None: none)."""
    body, entries = with_index(body)
    body = in_words(lambda words: with_lengths(words, settings), with_latex_text(body))
    cited = with_citations(body, settings, read)
    body, notes = footnotes(with_packages(with_units(cited.body)))
    blocks = parse_blocks(body)
    names = captions.numbered(every_block(blocks), settings)   # sections, figures, tables
    if has_references(body) or any(has_references(note) for note in notes):
        numbers = {block.label: Target(block.number, "Equation") for block in every_block(blocks)
                   if block.kind == "math" and block.label and block.number} | names
        numbers.update((label, Target(number, "Equation")) for block in every_block(blocks)   # an align's row
                       for label, number in zip(block.row_labels, block.row_numbers, strict=True)
                       if label and number)
        body, notes = with_references(body, numbers), [with_references(note, numbers) for note in notes]
        blocks = parse_blocks(body)                        # (read again, with the numbers in)
        captions.numbered(every_block(blocks), settings)
    contents(blocks)
    if cited.references:                               # the list of references, where its mark is
        blocks = [Block("bibliography", items=cited.references,
                        style="author-year" if cited.author_year else "") if block.kind == "paragraph"
                  and block.text.strip() == CITATIONS_MARK else block for block in blocks]
    if notes:
        blocks.append(Block("footnotes", items=notes))
    if entries.wanted and entries.raw:                 # \printindex: the index, at the end
        blocks.append(Block("index", "\n".join(entries.raw), title=INDEX_TITLE,
                            items=sections(every_block(blocks), len(entries.raw)),
                            rows=[[str(row.level), row.words, row.see, " ".join(map(str, row.marks))]
                                  for row in index_rows(entries.raw)]))
    first_lines(blocks, settings)
    list_looks.dress(blocks, settings)
    if formulas_left(settings):
        for block in every_block(blocks):
            if block.kind == "math":
                block.style = "left"
    return blocks


def first_lines(blocks: list[Block], settings: dict[str, str]) -> None:
    """indent: 1cm: how far each paragraph's first line is moved in, but not in a list, a
    quote or a box, nor where the paragraph starts with {noindent}."""
    length = spacing(settings).indent
    if length is None:
        return
    for block in blocks:
        if block.kind == "paragraph" and not block.text.startswith((NO_INDENT, "![")):
            block.first = str(length)
        elif block.kind == "indented":
            first_lines(block.blocks, settings)
    for block in every_block(blocks):
        block.text = block.text.removeprefix(NO_INDENT) if block.kind == "paragraph" else block.text


FOOTNOTE_TEXT = re.compile(r"^\[\^([^\]\s]+)\]:[ \t]?(.*)$")      # [^1]: the footnote's words


def footnotes(body: str) -> tuple[str, list[str]]:
    """Footnotes, like GitHub's: "see this[^1]", and anywhere in the note a line
    "[^1]: what it says" (lines under it moved in by 2 spaces go on with it).

    The lines with their words are taken out, and they come back at the note's end
    in a "footnotes" block, numbered 1, 2, 3 in the order the note first points to
    them, whatever their names were ([^note] too). The marks become those numbers.
    A footnote nothing points to is left out."""
    texts: dict[str, str] = {}
    kept: list[str] = []
    lines, i, fenced = body.split("\n"), 0, ""
    while i < len(lines):
        line = lines[i]
        if fenced:
            fenced = "" if ends_fence(line, fenced) else fenced
        elif is_fence(line):
            fenced = line
        elif (found := FOOTNOTE_TEXT.match(line)):
            words = [found[2].strip()]
            i += 1
            while i < len(lines) and lines[i].strip() and indent(lines[i]) >= 2:
                words.append(lines[i].strip())
                i += 1
            texts[found[1]] = " ".join(words)
            continue
        kept.append(line)
        i += 1
    if not texts:
        return body, []
    numbers: dict[str, int] = {}

    def number(found: re.Match[str]) -> str:
        if found[1] not in texts:
            return found[0]                               # no words for it: left as it is
        numbers.setdefault(found[1], len(numbers) + 1)
        return f"[^{numbers[found[1]]}]"

    parts = CODE.split("\n".join(kept))                   # (not in code: the odd parts)
    body = "".join(part if odd % 2 else re.sub(FOOTNOTE_REF, number, part)
                   for odd, part in enumerate(parts))
    return body, [texts[name] for name in sorted(numbers, key=numbers.__getitem__)]


def contents(blocks: list[Block]) -> None:
    """The first [TOC] gets the headings after it (# to ###) as rows: [level, words]."""
    found = every_block(blocks)
    toc = next((block for block in found if block.kind == "toc"), None)
    if toc is None:
        return
    after = found[found.index(toc) + 1:]
    toc.rows = [[str(block.level), block.text.strip()] for block in after
                if block.kind == "heading" and block.level <= CONTENTS_LEVELS]


def bare(block: Block) -> Block:
    """The block itself, for one that is only in its style's box (styled_blocks.around)."""
    alone = block.kind == "styled" and len(block.blocks) == 1 and not block.title
    return block.blocks[0] if alone and block.style in ("formula", "code") else block


def every_block(blocks: list[Block]) -> list[Block]:
    """The blocks, and the blocks inside them (in quotes and lists), at every depth."""
    found = []
    for block in blocks:
        found.append(block)
        found += every_block(block.blocks)
        for inner in block.nested.values():
            found += every_block(inner)
    return found


def parse_blocks(text: str) -> list[Block]:
    """Split Markdown text into blocks."""
    lines = without_comments(text.replace("\r\n", "\n")).split("\n")
    blocks = []
    equations_so_far = 0                                   # numbered equations so far
    i = 0
    while i < len(lines):
        line = lines[i]
        if is_fence(line):                                 # ``` code block ```
            moved = len(line) - len(line.lstrip(" "))     # its lines lose as many spaces
            language = line.strip().lstrip("`").strip().split(" ")[0]   # ```python -> "python"
            i += 1
            code = []
            while i < len(lines) and not ends_fence(lines[i], line):
                code.append(lines[i][min(moved, len(lines[i]) - len(lines[i].lstrip(" "))):])
                i += 1
            if language == "variation":                   # a table of variations: drawn
                blocks.append(Block("code", variation.to_plot("\n".join(code)), language="plot"))
            else:
                blocks.append(Block("code", "\n".join(code), language=language))
            i += 1                                         # skip the closing ```
        elif not line.strip():                             # blank lines only separate
            i += 1
        elif TOC_LINE.match(line):                         # [TOC]: the table of contents
            blocks.append(Block("toc"))
            i += 1
        elif (found := parse_math(lines, i)) and found[1] in equations.OPENINGS:
            latex, opening, i = found                      # \begin{align} ... : lines of equations
            more, equations_so_far = lines_of_equations(latex, opening, equations_so_far)
            blocks += more
        elif found := parse_math(lines, i):
            latex, opening, i = found
            label = LABEL_COMMAND.search(latex)
            latex, number, equations_so_far = equation_number(latex, opening, equations_so_far)
            blocks.append(Block("math", portable(latex), number=number,   # \ce{..}: plain LaTeX
                                label=label[1].strip() if label else ""))
        elif match := HEADING.match(line):
            text, style, name = match[2], "", ""
            if classes := HEADING_CLASSES.search(text):    # ## Lesson {.band}, ## Laws {#laws}
                text = text[:classes.start()]
                parts = classes[1].split()
                style = " ".join("unnumbered" if part == "-" else part[1:]    # {-}: Pandoc's {.unnumbered}
                                 for part in parts if part.startswith(".") or part == "-")
                name = next((part[1:] for part in parts if part.startswith("#")), "")
            text, called = captions.named(text) if "\\label" in text else (text, "")
            blocks.append(Block("heading", text, level=len(match[1]), style=style, label=name or called))
            i += 1
        elif (opening_div := div(line)) is not None:       # ::: grid ... :::
            inside, depth = [], 1
            i += 1
            while i < len(lines):                          # (one may be inside another)
                if (other := div(lines[i])) is not None:
                    depth += 1 if other[0] else -1
                    if not depth:
                        break
                inside.append(lines[i])
                i += 1
            i += 1                                         # skip the closing :::
            blocks += parse_div(opening_div[0].lower(), opening_div[1], "\n".join(inside))
        elif RULE.match(line):
            blocks.append(Block("rule"))
            i += 1
        elif PAGE_BREAK.match(line):                       # the PDF starts a new page here
            blocks.append(Block("pagebreak"))
            i += 1
        elif match := VERTICAL_SPACE.match(line):          # {vspace 1cm}
            blocks.append(Block("space", style=match[1]))
            i += 1
        elif line.startswith(">"):
            quoted = []
            while i < len(lines) and lines[i].startswith(">"):
                quoted.append(lines[i][2:] if lines[i].startswith("> ") else lines[i][1:])
                i += 1
            blocks.append(parse_quote(quoted))
        elif BULLET.match(line) or starts_list(line):
            block, i = parse_list(lines, i)
            blocks.append(block)
        elif is_table_start(lines, i):
            block, i = parse_table(lines, i)
            blocks.append(block)
        elif i + 1 < len(lines) and DEFINITION_LINE.match(lines[i + 1]):
            block, i = parse_definitions(lines, i)        # a word, then ": what it means"
            blocks.append(block)
        elif captions.CAPTION.match(line.strip()):        # Figure: words {#name} (captions.py)
            words = [line.strip()]
            i += 1
            while i < len(lines) and lines[i].strip() and not starts_block(lines[i]) \
                    and not is_table_start(lines, i):
                words.append(lines[i].strip())
                i += 1
            word, text, name = captions.caption(" ".join(words)) or ("", "", "")
            blocks.append(Block("caption", text, title=word, label=name))
        else:                                              # a paragraph: lines until a gap
            words = [with_break(line)]
            i += 1
            while (i < len(lines) and lines[i].strip() and not starts_block(lines[i])
                   and not is_table_start(lines, i)):     # like GitHub: a table ends it
                words.append(with_break(lines[i]))
                i += 1
            blocks.append(Block("paragraph", "\n".join(words).rstrip(LINE_BREAK)))
    return blocks


DEFINITION_LINE = re.compile(r"^:[ \t]+(.*)$")              # ": what the word above means"


def parse_definitions(lines: list[str], i: int) -> tuple[Block, int]:
    """A definition list (Pandoc's): a word or words on one line, and what they mean
    on the next, after ": ". More lines moved in go on with the meaning, and more words
    may follow, with or without an empty line between.

        Catalyst
        : speeds up a reaction without being used up.

    rows: [[the word, what it means], ...]; a second meaning has "" for its word."""
    rows: list[list[str]] = []
    while i + 1 < len(lines) and lines[i].strip() and DEFINITION_LINE.match(lines[i + 1]):
        term, i = lines[i].strip(), i + 1
        while i < len(lines) and (found := DEFINITION_LINE.match(lines[i])):
            meaning = [with_break(found[1])]
            i += 1
            while i < len(lines) and lines[i].strip() and indent(lines[i]) >= 2:
                meaning.append(with_break(lines[i]))
                i += 1
            rows.append([term, "\n".join(meaning).rstrip(LINE_BREAK)])
            term = ""
        j = i
        while j < len(lines) and not lines[j].strip():
            j += 1                                         # an empty line, then another word?
        if j + 1 < len(lines) and DEFINITION_LINE.match(lines[j + 1]) and not starts_block(lines[j]):
            i = j
    return Block("definitions", rows=rows), i


TASK = re.compile(r"^\[([ xX])\][ \t]+")                    # - [ ] to do,  - [x] done


def task(item: str) -> tuple[bool | None, str]:
    """A list item that is a checkbox, like GitHub's: (ticked?, its words). (None,
    the item) for any other item."""
    found = TASK.match(item)
    if found is None:
        return None, item
    return found[1] != " ", item[found.end():]


def with_break(line: str) -> str:
    r"""One line of a paragraph or list item, without the spaces around it. If it ends
    with \ or two spaces, LINE_BREAK takes their place: "x = 1\" -> "x = 1" + LINE_BREAK.
    (LaTeX's \\ at the end of a line is a formula's, so it stays.)"""
    words = line.strip(" \t")
    if words.endswith("\\") and not words.endswith("\\\\"):
        return words[:-1].rstrip() + LINE_BREAK
    if line.endswith("  ") and words:
        return words + LINE_BREAK
    return words


TYPED_SPACES = re.compile(r"[ \t]{2,}|\t")
AS_TYPED = ("code", "math", "styled", "badge", "shape")   # (the words in the last three are read later)


def parse_inline(text: str) -> list[Span]:
    """Split one block's words into spans: plain text, bold, italic, code, links ... Spaces typed
    in a row are one, as on a web page and in LaTeX: {space 2cm} and &nbsp; make more room."""
    return [span if span.kind in AS_TYPED or TYPED_SPACES.search(span.text) is None
            else dataclasses.replace(span, text=TYPED_SPACES.sub(" ", span.text))
            for span in cut_inline(text)]


def cut_inline(text: str) -> list[Span]:
    text = with_icons(text)                               # :book: (icons.py)
    spans = []
    position = 0
    for match in INLINE.finditer(text):
        if match.start() > position:                       # plain text before the match
            spans.append(Span("text", text[position:match.start()]))
        if match["line_break"]:
            spans.append(Span("break", ""))
        elif match["index_mark"]:                        # \index{wave}: nothing shown (index.py)
            spans.append(Span("index", "", match["index_number"]))
        elif match["page_ref"]:                          # \pageref{fig:a} (references.py)
            spans.append(Span("page", unmarked(match["page_words"]), match["page_label"]))
        elif match["code"]:
            spans.append(Span("code", match["code_text"]))
        elif match["dollar"]:
            spans.append(Span("text", "$"))
        elif match["escape"]:                            # \*: just the *
            spans.append(Span("text", match["escape_text"]))
        elif match["entity"]:                            # &nbsp; as on a web page
            spans.append(Span("text", html.unescape(match["entity"])))
        elif match["math"]:
            spans.append(Span("math", portable(match["math_text"])))
        elif match["paren"]:
            latex = match["paren_text"].strip()
            spans.append(Span("math", portable(latex)) if latex else Span("text", match[0]))
        elif match["wikilink"]:
            name = match["wiki_name"].strip()
            spans.append(Span("wikilink", name, name))
        elif match["tag"]:
            spans.append(Span("tag", match["tag"]))
        elif match["image"]:
            spans.append(Span("image", match["alt"], match["src"], width=match["image_width"] or ""))
        elif match["link"]:
            spans.append(Span("link", match["label"], match["href"]))
        elif match["font"]:
            family = match["font_quoted"] or match["font_bare"]
            spans.append(Span("font", match["font_text"], family.strip()))
        elif match["styled"]:                            # [words]{.key}, its style in it
            words = match["styled_text"]
            if "icon" in match["look"] and (look := look_of(match["look"])).get("icon"):
                words = f"{icon_words(look.get('icon'), look.get('icon-color'))} {words}"
            spans.append(Span("styled", words, match["look"]))
        elif match["dressed"]:                           # [words]{.underline}, [words]{color=red}
            if match["underline"]:
                spans += styled("underline", match["dressed_text"])
            else:
                spans += styled("color", match["dressed_text"], match["dressed_color"].lower())
        elif match["shape"]:                             # [1]{.circle .blue}, [so $x = 2$]{.box}
            spans.append(Span("shape", match["shape_text"], match["shape_look"]))
        elif match["badge"]:
            spans.append(Span("badge", match["badge_text"], match["badge_color"].lower()))
        elif match["fill"]:
            spans.append(Span("fill", "", match["fill_width"] or "",
                              also=("solid",) if match["fill_solid"] else ()))
        elif match["space"]:
            spans.append(Span("space", "", match["space_width"] or ""))
        elif match["footnote_ref"]:                       # [^2]: its number (see footnotes)
            spans.append(Span("footnote", match["footnote"]))
        elif match["strike"]:
            spans += styled("strike", match["strike_text"])
        elif match["mark"]:
            spans += styled("mark", match["mark_text"])
        elif match["kbd"]:
            spans.append(Span("kbd", match["kbd_text"]))
        elif match["sub"]:
            spans.append(Span("sub", match["sub_text"] or match["sub_after"]))
        elif match["sup"]:
            spans.append(Span("sup", match["sup_text"]))
        elif match["bold"]:
            spans += styled("bold", match["bold_text"])
        else:
            spans += styled("italic", match["italic_text"])
        position = match.end()
    if position < len(text):
        spans.append(Span("text", text[position:]))
    return joined(spans)


def joined(spans: list[Span]) -> list[Span]:
    """Plain words next to each other as one span: "1", "." and " x" from 1\\. x."""
    found: list[Span] = []
    for span in spans:
        if found and span.kind == found[-1].kind == "text":
            found[-1] = Span("text", found[-1].text + span.text)
        else:
            found.append(span)
    return found


MARKS = re.compile(r"[*_#\[\]{}~^=`$<&|]")


def as_written(text: str) -> str:
    """Words to be shown just as they are, with a \\ before each mark Markdown would read."""
    return MARKS.sub(r"\\\g<0>", text)


LOOKS = ("bold", "italic", "underline", "strike", "mark")   # words can have several of these at once


def styled(kind: str, text: str, target: str = "") -> list[Span]:
    """Bold or italic words, which may hold a formula or a link: **so $x = 2$**. Their
    words are bold (or italic); a formula stays a formula, and words with a look of their own
    have both (also). In coloured words, all of it has the colour (unless it has one of its own)."""
    found = []
    for span in parse_inline(text):
        if span.kind == "text":
            span = Span(kind, span.text, target)
        elif kind == "color":
            if span.kind != "color" and not span.color:
                span = dataclasses.replace(span, color=target)
        elif span.kind == "color":                        # **[words]{color=red}**: bold, and red
            span = Span(kind, span.text, color=span.target, also=span.also)
        elif span.kind == "styled" and kind in ("bold", "italic", "underline"):   # **[words]{.key}**
            more = look_of(span.target).over(Look(((kind, "yes"),)))
            span = dataclasses.replace(span, target=more.written())
        elif span.kind in (*LOOKS, "link") and kind not in (span.kind, *span.also):
            span = dataclasses.replace(span, also=(*span.also, kind))
        found.append(span)
    return found


def block_words(block: Block) -> list[str]:
    """The words of one block that can hold **bold**, links, pictures ... (not the
    blocks inside it). Code, formulas and rules have none."""
    if block.kind in ("code", "math", "rule", "pagebreak"):
        return []
    if block.kind in ("list", "numbered"):
        return block.items
    if block.kind == "table":
        return [cell for row in block.rows for cell in row]
    return [block.text] if block.text else []


def spans_of(blocks: list[Block], kind: str) -> list[Span]:
    """Every span of one kind ("image", "font" ...) in the blocks, at every depth."""
    return [span for block in every_block(blocks) for words in block_words(block)
            for span in spans_in(words) if span.kind == kind]


def plain_words(text: str) -> str:
    """The words without their marks: **so** [it]{.key} is -> so it is. Icons are left out."""
    return without_icons(unmarked(text))


def unmarked(text: str) -> str:
    """The same, with its icons' letters."""
    return "".join(unmarked(span.text) if span.kind == "styled" else span.text for span in parse_inline(text))


def spans_in(words: str) -> list[Span]:
    """The spans of some words, and the ones inside [words]{.key}."""
    return [inner for span in parse_inline(words)
            for inner in ([span, *spans_in(span.text)] if span.kind == "styled" else [span])]

