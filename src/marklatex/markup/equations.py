"""Lines of equations written as in LaTeX, on their own in a note:

    \\begin{align}                      each row numbered, (1) (2) ..., at its right;
    f(x) &= (x + 1)^2 \\\\               the rows line up at their &
         &= x^2 + 2x + 1 \\label{sq}
    \\end{align}

align, flalign, alignat and eqnarray line up at their &; gather puts each row in the
middle; multline is one long equation over several rows (the first at the left, the
last at the right) with one number. With a * (align*), no numbers. In a row, \\nonumber
(or \\notag) leaves its number out, \\tag{A} gives it "A", and \\label{name} names it
for \\ref{name} and \\eqref{name}. \\intertext{words} puts words between two rows.

Each becomes one formula, drawn as \\begin{aligned} (gathered, multlined) by
formula_grid.py, which says where its rows are, so each number sits level with its row.
"""
import re
from dataclasses import dataclass

from marklatex.markup.formula_base import group_end

# What each is drawn as.
KINDS = {"align": "aligned", "flalign": "aligned", "alignat": "aligned", "eqnarray": "aligned",
         "gather": "gathered", "multline": "multlined"}
# Their fences for parser.parse_math: the starred one first, as "\begin{align*}" also
# starts with "\begin{align".
FENCES = [(rf"\begin{{{name}{star}}}", rf"\end{{{name}{star}}}") for name in KINDS for star in ("*", "")]
OPENINGS = {opening for opening, _ in FENCES}

TAG = re.compile(r"\\tag\*?\{([^{}]*)\}")
LABEL = re.compile(r"\\label\{([^{}]*)\}")
NONUMBER = re.compile(r"\\(?:nonumber|notag)(?![a-zA-Z])")
INTERTEXT = re.compile(r"\\(?:short)?intertext\s*(?=\{)")
ROW_END = re.compile(r"\\\\(?:\s*\[[^\]]*\])?")              # \\ and \\[4pt]
TOKEN = re.compile(r"\\begin\{|\\end\{|\\\\|\\.|[{}&]")


@dataclass
class Row:
    latex: str                  # the row, without its \tag, \label and \nonumber
    tag: str                    # \tag{A}: "A", or ""
    numbered: bool              # it gets the next number (no *, no \nonumber), or a \tag
    label: str                  # \label{name}: "name", or ""


def name_of(opening: str) -> tuple[str, bool]:
    r"""\begin{align*} -> ("align", True)."""
    inside = opening[len(r"\begin{"):-1]
    return inside.rstrip("*"), inside.endswith("*")


def rows_of(latex: str, opening: str) -> list[list[Row] | str]:
    """The environment's rows, in groups: a \\intertext between two rows ends a group,
    and its words come between them, as a str."""
    name, starred = name_of(opening)
    if name == "alignat":                                  # \begin{alignat}{2}: how many pairs
        latex = re.sub(r"^\s*\{\d+\}", "", latex)
    groups: list[list[Row] | str] = []
    rows: list[Row] = []
    pieces: list[tuple[str, str]] = []                    # ("row", latex) and ("words", \intertext's)
    for row in split_rows(latex):
        while (words := INTERTEXT.search(row)) is not None:   # (LaTeX wants a \\ before it)
            end = group_end(row, words.end())
            pieces += [("row", row[:words.start()]), ("words", row[words.end() + 1:end - 1].strip())]
            row = row[end:]
        pieces.append(("row", row))
    for kind, text in pieces:
        if kind == "words":
            if rows:
                groups.append(rows)
                rows = []
            groups.append(text)
            continue
        if not text.strip():
            continue
        tag, label = TAG.search(text), LABEL.search(text)
        numbered = (not starred and not NONUMBER.search(text)) or tag is not None
        text = NONUMBER.sub("", LABEL.sub("", TAG.sub("", text))).strip()
        if name == "eqnarray":                             # a &=& b: three columns, as aligned's two
            cells = split_top(text, "&")
            text = cells[0] + ("&" + "".join(cells[1:]) if len(cells) > 1 else "")
        rows.append(Row(text, tag[1] if tag else "", numbered, label[1].strip() if label else ""))
    if rows:
        groups.append(rows)
    return groups


def split_rows(latex: str) -> list[str]:
    """The rows between the \\\\ that aren't inside { } or an inner \\begin ... \\end."""
    rows, depth, start, at = [], 0, 0, 0
    while (found := TOKEN.search(latex, at)) is not None:
        token, at = found[0], found.end()
        if token in ("{", r"\begin{"):
            depth += 1
        elif token in ("}", r"\end{"):
            depth -= token == "}"                          # (\end{x}: its } closes it)
        elif token == "\\\\" and depth == 0:
            end = ROW_END.match(latex, found.start())
            rows.append(latex[start:found.start()])
            start = at = end.end() if end else at
    rows.append(latex[start:])
    return rows


def split_top(latex: str, mark: str) -> list[str]:
    """The text cut at each mark that isn't inside { }."""
    parts, depth, start = [], 0, 0
    for at, letter in enumerate(latex):
        if letter in "{}" and (at == 0 or latex[at - 1] != "\\"):
            depth += 1 if letter == "{" else -1
        elif letter == mark and depth == 0 and (at == 0 or latex[at - 1] != "\\"):
            parts.append(latex[start:at])
            start = at + 1
    parts.append(latex[start:])
    return parts


def drawn_as(opening: str, rows: list[Row]) -> str:
    """The LaTeX the rows are drawn from: \\begin{aligned} row \\\\ row \\end{aligned}."""
    kind = KINDS[name_of(opening)[0]]
    return rf"\begin{{{kind}}} " + r" \\ ".join(row.latex for row in rows) + rf" \end{{{kind}}}"


def written_out(text: str, environment: str, numbers: list[str], number: str, web: bool) -> str:
    """The rows again as LaTeX writes them, each with its own number, \\tag{2} (or \\notag):
    for the LaTeX file (\\begin{align}) and the web page (KaTeX: \\begin{align*}, which takes
    a \\tag on each row). KaTeX has no multline, so on the web page its rows are gathered."""
    found = re.fullmatch(r"\s*\\begin\{(\w+)\}(.*)\\end\{\1\}\s*", text, re.DOTALL)
    if found is None:
        return text
    rows = [row.strip() for row in split_rows(found[2])]
    if environment == "multline":
        tag = rf" \tag{{{number}}}" if number else ""
        if web:
            return r"\begin{gathered} " + r" \\ ".join(rows) + r" \end{gathered}" + tag
        star = "" if number else "*"
        inside = " \\\\\n".join(rows) + tag
        return rf"\begin{{multline{star}}}" + "\n" + inside + "\n" + rf"\end{{multline{star}}}"
    tags = [rf" \tag{{{row_number}}}" if row_number else r" \notag" for row_number in numbers]
    name = environment + ("*" if web else "")
    lines = [row + tag for row, tag in zip(rows, tags + [""] * (len(rows) - len(tags)), strict=False)]
    return rf"\begin{{{name}}}" + "\n" + " \\\\\n".join(lines) + "\n" + rf"\end{{{name}}}"


def row_count(text: str) -> int:
    """How many rows \\begin{aligned} ... \\end{aligned} has."""
    found = re.fullmatch(r"\s*\\begin\{(\w+)\}(.*)\\end\{\1\}\s*", text, re.DOTALL)
    return len(split_rows(found[2])) if found else 1
