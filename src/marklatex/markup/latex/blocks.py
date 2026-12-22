"""Parts of LaTeX's environments, for text.py: their {arguments} and [options], the numbers of
their lists, and tabular's rows and cells as a Markdown table."""
import re

from marklatex.markup.formulas.base import group_end


def words_of(caption: str) -> str:
    """ "Figure: A cart {#fig:c}" -> "A cart": a picture's words, for those who can't see it."""
    return caption.partition(": ")[2].split(" {#")[0]


def argument(text: str) -> tuple[str, str]:
    """The {argument} at the start of text (after spaces), and the text after it."""
    stripped = text.lstrip()
    if not stripped.startswith("{"):
        return "", text
    end = group_end(stripped, 0)
    return stripped[1:end - 1], stripped[end:]


def leading_option(inside: str) -> tuple[str, str]:
    """\\begin{theorem}[Pythagoras]: the option, and what is inside without it."""
    if inside.startswith("["):
        end = group_end(inside, 0, "[", "]")
        return inside[1:end - 1].strip(), inside[end:]
    return "", inside


def quoted(text: str) -> str:
    return "\n".join("> " + line if line.strip() else ">" for line in text.split("\n"))


def list_kind(option: str) -> str:
    """enumerate's [label=(\\alph*)], [a)], [(i)] ...: which kind of number: 1, a, A, i or I."""
    for kind, pattern in (("a", r"\\alph|^\(?a[.)]?$"), ("A", r"\\Alph|^\(?A[.)]?$"),
                          ("i", r"\\roman|^\(?i[.)]?$"), ("I", r"\\Roman|^\(?I[.)]?$")):
        if re.search(pattern, option.strip()):
            return kind
    return "1"


def list_mark(kind: str, number: int) -> str:
    """The item's number, as the app writes it: 3. c) C. iii. III."""
    if kind == "a":
        return chr(96 + number) + ") " if number <= 26 else f"{number}. "
    if kind == "A":
        return chr(64 + number) + ". " if number <= 26 else f"{number}. "
    if kind in "iI":
        numeral = roman(number)
        return (numeral if kind == "I" else numeral.lower()) + ". "
    return f"{number}. "


def roman(number: int) -> str:
    out = ""
    for value, letters in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
                           (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while number >= value:
            out, number = out + letters, number - value
    return out


def long_table(inside: str) -> str:
    """longtable's rows without the heads and feet it repeats on each page (\\endhead ...): its
    first page's head, then its rows."""
    parts = re.split(r"\\end(firsthead|head|foot|lastfoot)(?![a-zA-Z])", inside)
    heads = {name: rows for rows, name in zip(parts[::2], parts[1::2], strict=False)}
    if not heads:
        return inside
    first = parts[0]                                       # (with the columns' letters before it)
    if parts[1] not in ("firsthead", "head"):              # a foot is written first: only the letters
        columns = re.match(r"\s*(?:\[[^\]]*\])?\s*(?=\{)", first)
        first = first[:group_end(first, columns.end())] if columns else ""
        first += heads.get("firsthead", heads.get("head", ""))
    return first + parts[-1]


REPEATED = re.compile(r"\*\s*\{\s*(\d+)\s*\}\s*\{([^{}]*)\}")       # *{3}{c}: ccc


def table(inside: str) -> str:
    """tabular: rows cut at \\\\, cells at &; its columns' letters say how they line up.
    \\hline and the like are left out; the first row is the header."""
    found = re.match(r"\s*(?:\[[^\]]*\])?\s*\{", inside)
    columns = ""
    if found:
        end = group_end(inside, found.end() - 1)
        columns, inside = inside[found.end():end - 1], inside[end:]
    columns = REPEATED.sub(lambda many: many[2] * min(int(many[1]), 50), columns)
    letters = [letter for letter in re.sub(r"\{[^{}]*\}|@|!|>|<|\|", "", columns) if letter in "lcrpmbXLCRJ"]
    align = [{"c": ":-:", "r": "--:"}.get(letter.lower(), ":--") for letter in letters]
    inside = re.sub(r"\\(?:hline|toprule|midrule|bottomrule|cline\{[^{}]*\}"
                    r"|cmidrule(?:\([^)]*\))?\{[^{}]*\})",
                    "", inside)
    rows = []
    for row in re.split(r"\\\\(?:\[[^\]]*\])?", inside):
        if not row.strip():
            continue
        cells = [" ".join(cell.split()).replace("|", r"\|") for cell in split_cells(row)]
        rows.append(cells)
    if not rows:
        return ""
    count = max(len(align), *(len(row) for row in rows))
    align += [":--"] * (count - len(align))
    lines = ["| " + " | ".join(row + [""] * (count - len(row))) + " |" for row in rows]
    lines.insert(1, "|" + "|".join(align[:count]) + "|")
    return "\n".join(lines)


def split_cells(row: str) -> list[str]:
    """A row's cells, cut at & (not \\& nor one inside { })."""
    cells, depth, start, at = [], 0, 0, 0
    while at < len(row):
        letter = row[at]
        if letter == "\\":
            at += 2
            continue
        depth += {"{": 1, "}": -1}.get(letter, 0)
        if letter == "&" and depth == 0:
            cells.append(row[start:at])
            start = at + 1
        at += 1
    cells.append(row[start:])
    return cells
