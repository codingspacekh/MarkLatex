"""An index at the note's end, as in LaTeX:

    Light is a wave\\index{wave}, and so is sound\\index{wave!sound}.
    ...
    \\printindex                      (or [INDEX] on a line of its own)

\\index{...} shows nothing where it is. The index lists the words in order, each with
where it is: its page numbers in the PDF, the section it is in on the web page and in
the preview (each a link there), and \\printindex in the LaTeX file. makeindex's forms work:

    \\index{wave!sound}               "sound" under "wave"
    \\index{Planck@\\textit{Planck}}   sorted as Planck, shown in italic
    \\index{light|see{wave}}          "see wave", in place of a page

Without \\printindex (or [INDEX]) there is no index, as in LaTeX. Code is left as it is.
"""
import re
from dataclasses import dataclass, field

from marklatex.markup.formulas.base import group_end
from marklatex.markup.formulas.macros import FENCE

COMMAND = re.compile(r"\\index\s*\{")
WHERE = re.compile(r"^[ \t]*(?:\\printindex|\[index\])[ \t]*$", re.IGNORECASE | re.MULTILINE)
MAKEINDEX = re.compile(r"^[ \t]*\\makeindex\b.*\n?", re.MULTILINE)
OPEN = "\ue003"                         # a mark in the text: OPEN its number OPEN
MARK = re.compile(f"{OPEN}(\\d+){OPEN}")
TITLE = "Index"


@dataclass
class Entries:
    """The \\index{} marks a note has, by number, and whether it shows an index."""
    raw: list[str] = field(default_factory=list)
    wanted: bool = False


def with_index(body: str) -> tuple[str, Entries]:
    """The text with each \\index{entry} as a mark (in the text, not shown), and the
    \\printindex line taken out."""
    if "\\index" not in body and "\\printindex" not in body and "[index]" not in body.lower():
        return body, Entries()
    entries = Entries()
    body = MAKEINDEX.sub("", body)
    body, count = WHERE.subn("", body)
    entries.wanted = count > 0
    out, fence = [], ""
    for line in body.splitlines(keepends=True):
        opening = FENCE.match(line)
        if fence:
            if opening and opening[1][0] == fence[0] and len(opening[1]) >= len(fence):
                fence = ""
            out.append(line)
        elif opening:
            fence = opening[1]
            out.append(line)
        else:
            pieces = re.split(r"(`+.*?`+)", line)        # (code, in the odd pieces)
            out.append("".join(piece if odd % 2 else marked(piece, entries)
                               for odd, piece in enumerate(pieces)))
    return "".join(out), entries


def marked(text: str, entries: Entries) -> str:
    out, at = [], 0
    while found := COMMAND.search(text, at):
        end = group_end(text, found.end() - 1)
        out.append(text[at:found.start()] + f"{OPEN}{len(entries.raw)}{OPEN}")
        entries.raw.append(" ".join(text[found.end():end - 1].split()))
        at = end
    return "".join(out) + text[at:]


@dataclass
class Row:
    level: int                          # 0 for a word, 1 for one under it, 2 under that
    words: str                          # as it is shown (Markdown)
    marks: list[int]                    # the marks that point here, in the note's order
    see: str = ""                       # "see wave": in place of its places


def shown(part: str) -> tuple[str, str]:
    """ "Planck@\\textit{Planck}" -> ("planck", "*Planck*"): how it is sorted, and shown."""
    sort, _, look = part.partition("@")
    look = look or sort
    look = re.sub(r"\\(?:textit|emph)\s*\{([^{}]*)\}", r"*\1*", look)
    look = re.sub(r"\\textbf\s*\{([^{}]*)\}", r"**\1**", look)
    look = re.sub(r"\\texttt\s*\{([^{}]*)\}", r"`\1`", look)
    sort = re.sub(r"[\\{}$*_`]|\b(?:textit|emph|textbf|texttt)\b", "", sort).strip()
    return sort.casefold(), look.strip()


def rows(raw: list[str]) -> list[Row]:
    """The index's lines, in order: each word, then the ones under it."""
    found: dict[tuple[tuple[str, str], ...], Row] = {}
    for number, entry in enumerate(raw):
        entry, _, encap = entry.partition("|")
        see = re.fullmatch(r"\s*see(also)?\s*\{(.*)\}\s*", encap)
        path = tuple(shown(part) for part in entry.split("!")[:3] if part.strip())
        if not path:
            continue
        for depth in range(1, len(path) + 1):
            key = path[:depth]
            if key not in found:
                found[key] = Row(depth - 1, key[-1][1], [])
        row = found[path]
        if see:
            row.see = ("see also " if see[1] else "see ") + see[2].strip()
        else:
            row.marks.append(number)
    return [found[key] for key in sorted(found, key=lambda key: [(sort, look) for sort, look in key])]


def sections(blocks: list, count: int) -> list[str]:
    """For each mark, the words of the heading it is under ("" before the first).
    blocks: every block of the note, the ones inside others too (parser.every_block)."""
    under = [""] * count
    heading = ""
    for block in blocks:
        if block.kind == "heading":
            heading = MARK.sub("", block.text).strip()
        written = " ".join([block.text, block.title, *block.items, *(" ".join(row) for row in block.rows)])
        for found in MARK.finditer(written):
            number = int(found[1])
            if number < count:
                under[number] = heading
    return under


def places(block, marks: str) -> list[tuple[int, str]]:
    """An index row's marks, one for each heading they are under: (mark, heading)."""
    found: dict[str, int] = {}
    for mark in marks.split():
        number = int(mark)
        heading = block.items[number] if number < len(block.items) else ""
        found.setdefault(heading, number)
    return [(number, heading) for heading, number in found.items()]
