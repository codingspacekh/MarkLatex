"""Pointing at a note's numbered equations, and its table of contents, as in LaTeX.

    \\begin{equation} E = mc^2 \\label{energy} \\end{equation}     drawn with (1) at its side
    By \\eqref{energy}, ...                    By (1), ...
    Equation \\ref{energy} ...                  Equation 1 ...      (?? if no equation has it)
    \\autoref{energy}, \\cref{energy}           Equation 1, eq. (1)  (\\Cref: Equation (1))
    \\cref{fig:a,fig:b}                        figs. 1 and 2
    on page \\pageref{fig:a}                   on page 3 in the PDF and the LaTeX file. Where there
                                               are no pages, what is there: Figure 1, as a link

    [TOC]                                      on a line of its own: the headings after it
                                               (# to ###), with page numbers in the PDF

The numbers are the ones the equations get (parser.equation_number), so a reference is
written in after the note is read once; code (`...` and ``` blocks) is left as it is.
"""
import re

from marklatex.markup.formulas.macros import FENCE
from marklatex.markup.latex.captions import Target

REFERENCE = re.compile(r"\\(eqref|ref|pageref|autoref|cref|Cref|nameref)\*?\s*\{([^{}]*)\}")
TOC_LINE = re.compile(r"^\s*\[toc\]\s*$", re.IGNORECASE)
CODE_OR_REFERENCE = re.compile(r"(?P<code>(?P<ticks>`+).*?(?P=ticks))|" + REFERENCE.pattern)
CONTENTS_LEVELS = 3                    # the contents lists headings # to ###
UNKNOWN = "??"                         # a label no equation has (LaTeX's own way)
PAGE = "\ue005"                          # a \\pageref in the text: PAGE its name PAGE its words PAGE
# cleveref's short words, as \\cref writes them (its \\Cref has the whole ones).
SHORT = {"Figure": "fig.", "Fig.": "fig.", "Equation": "eq."}
CONTENTS = "Contents"                  # the table of contents' title


def has_references(body: str) -> bool:
    return REFERENCE.search(body) is not None


def label_id(name: str) -> str:
    """A label as an id on the web page, and in the LaTeX file: "fig:a" -> "to-fig-a"."""
    return "to-" + (re.sub(r"[^\w]+", "-", name).strip("-") or "label")


def reference(command: str, name: str, targets: dict[str, Target]) -> str:
    """What one \\ref (or \\autoref ...) shows."""
    names = [each.strip() for each in name.split(",") if each.strip()] or [name.strip()]
    found = [targets.get(each, Target(UNKNOWN)) for each in names]
    first = found[0]
    if command == "eqref":
        return f"({first.number})"
    if command == "nameref":
        return first.title or first.number
    if command == "autoref":
        word = "section" if first.word == "Section" else first.word            # (as hyperref has it)
        return f"{word}\u00a0{first.number}" if word else first.number
    if command == "pageref":
        words = first.number if first.word in ("", "Section") else f"{first.word}\u00a0{first.number}"
        return f"{PAGE}{names[0]}{PAGE}{first.title if first.word == 'Section' else words}{PAGE}"
    if command in ("cref", "Cref"):
        parts, at = [], 0
        while at < len(found):                             # the ones of a kind together: figs. 1 and 2
            end = at + 1
            while end < len(found) and found[end].word == found[at].word:
                end += 1
            parts.append(together(found[at:end], capital=command == "Cref"))
            at = end
        return joined(parts)
    return first.number


def together(found: list[Target], capital: bool) -> str:
    """fig. 1; eqs. (1) and (2); Sections 1, 2 and 3."""
    word = found[0].word
    if word and not capital:
        word = SHORT.get(word, word.lower())
    if word.isascii() and len(found) > 1:
        word = word[:-1] + "s." if word.endswith(".") else word + "s"
    numbers = [f"({each.number})" if each.word == "Equation" else each.number for each in found]
    return f"{word}\u00a0{joined(numbers)}" if word else joined(numbers)


def joined(words: list[str]) -> str:
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def with_references(body: str, numbers: dict[str, Target]) -> str:
    """The text with each \\eqref{name} written as (number), \\ref{name} as number, and the
    others as reference writes them."""
    def written(found: re.Match[str]) -> str:
        return found[0] if found["code"] else reference(found[3], found[4], numbers)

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
            out.append(CODE_OR_REFERENCE.sub(written, line))
    return "".join(out)


def heading_id(words: str) -> str:
    """A heading's id on the web page, for the contents to link to: "Newton's laws" ->
    "newton-s-laws" (the same words always give the same id)."""
    words = re.sub("\ue003[^\ue003]*\ue003", "", words)    # (\index{} marks: index.py)
    words = re.sub(f"{PAGE}[^{PAGE}]*{PAGE}([^{PAGE}]*){PAGE}", r"\1", words)
    words = re.sub(r'\{style="[^"]*"\}', "", words)         # ([words]{.key}: styles.py)
    slug = re.sub(r"[^\w]+", "-", re.sub(r"[`*_$\\{}]", "", words).lower()).strip("-")
    return slug or "section"
