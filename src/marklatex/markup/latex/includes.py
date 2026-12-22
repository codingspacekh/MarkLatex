"""One note made of others, like a book of chapters: a line of its own that names
another note puts all of that note in its place.

    ![[Chapter 1]]                the note "Chapter 1" (as Obsidian writes it)
    \\input{Chapter 1}             the same, as LaTeX writes it (a .tex file too)
    \\include{Chapter 2}           ... on a new page, as LaTeX's \\include does

The note's settings (at its top) are left out: the settings are the main note's. A note
put in may put in others, but not one it is inside (that would never end). One that
can't be found shows a warning in its place. Code blocks are left as they are.
"""
import re
from collections.abc import Callable

from marklatex.markup.formulas.macros import FENCE
from marklatex.markup.front_matter import split_front_matter

EMBED = re.compile(r"^[ \t]*!\[\[([^\[\]|#\n]+)(?:#[^\[\]|\n]*)?(?:\|[^\[\]\n]*)?\]\][ \t]*$")
LATEX = re.compile(r"^[ \t]*\\(input|include)\s*\{([^{}\n]+)\}[ \t]*(?:%.*)?$")
PICTURE = re.compile(r"\.(?:png|jpe?g|gif|svg|webp|bmp|pdf)$", re.IGNORECASE)
DEEPEST = 8                     # notes inside notes inside notes ... at most this deep

Find = Callable[[str], tuple[str, str] | None]   # a name -> (its real name, its text), or None


def has_includes(body: str) -> bool:
    return "![[" in body or "\\input" in body or "\\include" in body


def with_includes(body: str, find: Find, inside: tuple[str, ...] = ()) -> str:
    """The text with each note it names put in place of its line."""
    if not has_includes(body):
        return body
    out, fence = [], ""
    for line in body.splitlines(keepends=True):
        opening = FENCE.match(line)
        if fence:
            if opening and opening[1][0] == fence[0] and len(opening[1]) >= len(fence):
                fence = ""
            out.append(line)
            continue
        if opening:
            fence = opening[1]
            out.append(line)
            continue
        embed, latex = EMBED.match(line), LATEX.match(line)
        name = (embed[1] if embed else latex[2] if latex else "").strip()
        if not name or (embed and PICTURE.search(name)):
            out.append(line)
            continue
        ending = "\n" if line.endswith("\n") else ""
        found = None if name.casefold() in inside else find(name)
        if found is None and name.casefold() not in inside:
            out.append(f"\n> [!WARNING]\n> There is no note “{name}” to put in here.\n\n")
            continue
        real, text = found or (name, "")
        if real.casefold() in inside or len(inside) >= DEEPEST:
            out.append(f"\n> [!WARNING]\n> “{name}” can't be put in here: it is already this note, "
                       "or one around it.\n\n")
            continue
        _, part = split_front_matter(text)
        part = with_includes(part, find, (*inside, real.casefold()))
        page = "\\newpage\n\n" if latex and latex[1] == "include" else ""
        out.append(f"\n{page}{part.strip(chr(10))}\n\n" if part.strip() else ending)
    return "".join(out)
