"""Pointing at a note's numbered equations, and its table of contents, as in LaTeX.

    \\begin{equation} E = mc^2 \\label{energy} \\end{equation}     drawn with (1) at its side
    By \\eqref{energy}, ...                    By (1), ...
    Equation \\ref{energy} ...                  Equation 1 ...      (?? if no equation has it)

    [TOC]                                      on a line of its own: the headings after it
                                               (# to ###), with page numbers in the PDF

The numbers are the ones the equations get (parser.equation_number), so a reference is
written in after the note is read once; code (`...` and ``` blocks) is left as it is.
"""
import re

from marklatex.markup.formulas.macros import FENCE

REFERENCE = re.compile(r"\\(eqref|ref)\s*\{([^{}]*)\}")
TOC_LINE = re.compile(r"^\s*\[toc\]\s*$", re.IGNORECASE)
CODE_OR_REFERENCE = re.compile(r"(?P<code>(?P<ticks>`+).*?(?P=ticks))|" + REFERENCE.pattern)
CONTENTS_LEVELS = 3                    # the contents lists headings # to ###
UNKNOWN = "??"                         # a label no equation has (LaTeX's own way)
CONTENTS = "Contents"                  # the table of contents' title


def has_references(body: str) -> bool:
    return REFERENCE.search(body) is not None


def with_references(body: str, numbers: dict[str, str]) -> str:
    """The text with each \\eqref{name} written as (number), and \\ref{name} as number."""
    def written(found: re.Match[str]) -> str:
        if found["code"]:
            return found[0]
        number = numbers.get(found[4].strip(), UNKNOWN)
        return f"({number})" if found[3] == "eqref" else number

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
    words = re.sub(r'\{style="[^"]*"\}', "", words)         # ([words]{.key}: styles.py)
    slug = re.sub(r"[^\w]+", "-", re.sub(r"[`*_$\\{}]", "", words).lower()).strip("-")
    return slug or "section"
