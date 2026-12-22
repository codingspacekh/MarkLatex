"""Numbered sections, figures and tables, as in LaTeX, and the names \\ref points at:

    section-numbers: yes          (in the note's settings; or a chapter's number: 3)

    # Forces                      the note's title: no number (when it is the only #)
    ## Newton's laws {#laws}      1 Newton's laws        ({#laws} or \\label{laws}: its name)
    ### The first law             1.1 The first law
    #### Inertia                  1.1.1 Inertia          (deeper headings: none)
    ## Exercises {-}              Exercises              ({-} or {.unnumbered}: none)

    ![A cart](cart.png)
    Figure: A cart on a slope {#fig:cart}         Figure 1: A cart on a slope

    Table: Forces and masses {#tbl:forces}        Table 1: Forces and masses
    | F | m |                                     (a caption goes above or under it)

    As \\ref{laws} says, and Figure \\ref{fig:cart} shows ...     As 1 says, and Figure 1 ...

With a chapter's number (section-numbers: 3) the sections are 3.1, 3.2 ... and the
figures 3.1, 3.2 too. A heading with no number gives \\ref its words instead. The numbers
are written into the words, so every output shows the same ones; the LaTeX file too.
"""
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from marklatex.markup.parser import Block

CAPTION = re.compile(r"^(Figure|Fig\.|Table|រូប|រូបភាព|តារាង)\s*:\s+(\S.*)$", re.DOTALL)
TABLE_WORDS = ("Table", "តារាង")
NAME = re.compile(r"\s*(?:\{#([^\s{}]+)\}|\\label\{([^{}]*)\})")    # {#laws} or \label{laws}
SECTION_LEVELS = 3                       # numbered: sections, subsections, subsubsections
SETTING = "section-numbers"
THEOREM = re.compile(r"(\S+)\s+(\d[\d.]*)")               # an alert's title: Theorem 1 (Pythagoras)


@dataclass(frozen=True)
class Target:
    """What a name points at, for \\ref and the commands like it."""
    number: str                          # "3.1"; a heading's words, if it has no number
    word: str = ""                       # what it is: Figure, Table, Section, Equation, Theorem ...
    title: str = ""                      # its own words, for \\nameref


def named(text: str) -> tuple[str, str]:
    """The words without their {#name} or \\label{name}, and that name ("" for none)."""
    found = NAME.search(text)
    if found is None:
        return text, ""
    return (text[:found.start()] + text[found.end():]).strip(), (found[1] or found[2] or "").strip()


def caption(text: str) -> tuple[str, str, str] | None:
    """A paragraph "Figure: words {#name}": its word (Figure), its words, its name."""
    found = CAPTION.match(text.strip())
    if found is None:
        return None
    words, name = named(found[2])
    return found[1], words, name


def chapter(settings: dict[str, str]) -> str | None:
    """section-numbers: yes -> "" (1, 1.1 ...); 3 -> "3." (3.1, 3.1.1 ...); else None."""
    value = settings.get(SETTING, "").strip().lower()
    if value.isdigit():
        return f"{int(value)}."
    return "" if value in ("yes", "true", "on") else None


def numbered(every: list["Block"], settings: dict[str, str]) -> dict[str, Target]:
    """Number the note's sections (with section-numbers: in its settings) and its figure
    and table captions, in the words of its blocks (every one, the ones inside quotes
    and lists too, in order); and what each name points at, for \\ref."""
    names: dict[str, Target] = {}
    prefix = chapter(settings)
    headings = [block for block in every if block.kind == "heading"]
    if prefix is not None and headings:
        number_sections(headings, prefix, names)
    for block in headings:                         # not numbered: \ref gives its words
        if block.label and block.label not in names:
            names[block.label] = Target(block.text, "", block.text)
    for block in every:                            # > [!NOTE] Theorem 1 (Name) {#thm:name}
        if block.kind == "quote" and block.label:
            said = THEOREM.match(block.title)
            names[block.label] = Target(said[2], said[1], block.title) if said else \
                Target(block.title, "", block.title)
    counts = {"figure": 0, "table": 0}
    for block in every:
        if block.kind != "caption":
            continue
        kind = "table" if block.title in TABLE_WORDS else "figure"
        counts[kind] += 1
        number = f"{prefix or ''}{counts[kind]}"
        if block.label:
            names[block.label] = Target(number, block.title, block.text)
        block.text = f"{block.title} {number}: {block.text}"
    return names


def number_sections(headings: list["Block"], prefix: str, names: dict[str, Target]) -> None:
    levels = [block.level for block in headings if "unnumbered" not in block.style.split()]
    if not levels:
        return
    top = min(levels)
    if levels.count(top) == 1 and headings[0].level == levels[0] == top and len(levels) > 1:
        top += 1                                   # the one # at the top: the note's title
    counters = [0] * SECTION_LEVELS
    for block in headings:
        depth = block.level - top
        if not 0 <= depth < SECTION_LEVELS or "unnumbered" in block.style.split():
            continue
        counters[depth] += 1
        counters[depth + 1:] = [0] * (SECTION_LEVELS - depth - 1)
        number = prefix + ".".join(str(count) for count in counters[:depth + 1])
        if block.label:
            names[block.label] = Target(number, "Section", block.text)
        block.text = f"{number} {block.text}"
