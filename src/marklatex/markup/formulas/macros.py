"""A note's own LaTeX commands, as in LaTeX: written once in a formula, used in any.

    $\\newcommand{\\R}{\\mathbb{R}}$                 then  $x \\in \\R$
    $\\newcommand{\\abs}[1]{\\left|#1\\right|}$       then  $\\abs{x - 1}$
    $\\newcommand{\\pow}[2][2]{#2^{#1}}$            then  $\\pow{x}$ (x²), $\\pow[3]{x}$ (x³)
    $\\DeclareMathOperator{\\tr}{tr}$               then  $\\tr A$
    $\\def\\half{\\frac12}$

The definitions are taken out of the note's formulas (a formula with nothing else in it
goes away), and every use is written out in full, before anything else reads the note:
so the preview, the PDF, the web page and the LaTeX file all get the same formulas. Only
formulas are looked in, never code (`...` and ``` blocks show LaTeX as it is written).
A note may use a command above where it is defined, which LaTeX doesn't allow.
"""
import re
from dataclasses import dataclass

from marklatex.markup.formulas.base import group_end

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
# The places formulas are in, and code, which is passed over.
REGIONS = re.compile(
    r"(?P<code>(?P<ticks>`+).*?(?P=ticks))"
    r"|(?P<math>\$\$.*?\$\$|\\\[.*?\\\]|\\\(.*?\\\)"
    r"|\\begin\{(?P<env>equation|align|alignat|gather|multline|flalign|eqnarray)\*?\}.*?\\end\{(?P=env)\*?\}"
    r"|(?<![\\$])\$(?!\$)[^$\n]+?(?<!\\)\$)", re.DOTALL)
NEW = re.compile(r"\\(?:re)?newcommand\*?\s*")
DECLARE = re.compile(r"\\DeclareMathOperator\*?\s*")
DEF = re.compile(r"\\def\s*(\\[a-zA-Z]+)\s*")
NAME = re.compile(r"\{?\s*(\\[a-zA-Z]+)\s*\}?\s*")
DEPTH = 50           # a command used inside its own definition stops after this many


@dataclass(frozen=True)
class Command:
    arguments: int           # how many: #1 ... #9
    body: str
    default: str | None      # the first argument's, when it may be left out: [2][2]


def with_macros(body: str) -> str:
    """The note's text with its own commands written out in its formulas."""
    if "\\newcommand" not in body and "\\renewcommand" not in body and "\\def" not in body \
            and "\\DeclareMathOperator" not in body:
        return body
    pieces = formula_pieces(body)
    commands: dict[str, Command] = {}
    for kind, text in pieces:
        if kind == "math":
            definitions(text, commands)
    if not commands:
        return body
    out = []
    for kind, text in pieces:
        if kind == "math":
            kept = definitions(text, {})
            if is_empty(kept):
                continue                            # it only defined commands
            text = expand(kept, commands)
        out.append(text)
    return "".join(out)


def formula_pieces(body: str) -> list[tuple[str, str]]:
    """The text in pieces: ("math", a formula with its $ or \\[ ]), ("code", `code` and fenced
    code blocks), ("text", the rest)."""
    pieces: list[tuple[str, str]] = []
    chunk: list[str] = []
    fence = ""

    def flush() -> None:
        text = "".join(chunk)
        chunk.clear()
        at = 0
        for found in REGIONS.finditer(text):
            pieces.append(("text", text[at:found.start()]))
            pieces.append(("math" if found["math"] else "code", found[0]))
            at = found.end()
        pieces.append(("text", text[at:]))

    for line in body.splitlines(keepends=True):
        opening = FENCE.match(line)
        if fence:
            pieces.append(("code", line))
            if opening and opening[1][0] == fence[0] and len(opening[1]) >= len(fence):
                fence = ""
        elif opening:
            flush()
            fence = opening[1]
            pieces.append(("code", line))
        else:
            chunk.append(line)
    flush()
    return [(kind, text) for kind, text in pieces if text]


def definitions(latex: str, commands: dict[str, Command]) -> str:
    """Puts the definitions in latex into commands; gives latex without them."""
    out: list[str] = []
    at = 0
    while True:
        found = min((match for match in (pattern.search(latex, at) for pattern in (NEW, DECLARE, DEF))
                     if match), key=lambda match: match.start(), default=None)
        if found is None:
            return "".join(out) + latex[at:]
        out.append(latex[at:found.start()])
        at = read_definition(latex, found, commands)


def read_definition(latex: str, found: re.Match[str], commands: dict[str, Command]) -> int:
    """Reads one definition that starts at found; gives where it ends."""
    at = found.end()
    if found.re is DEF:
        name = found[1]
        arguments = 0
        while (parameter := re.match(r"#(\d)", latex[at:])) is not None:     # \def\f#1#2{...}
            arguments, at = int(parameter[1]), at + 2
    else:
        named = NAME.match(latex, at)
        if named is None:
            return at
        name, at = named[1], named.end()
        arguments = 0
    default = None
    if found.re is NEW:
        if (count := re.match(r"\[\s*(\d)\s*\]\s*", latex[at:])) is not None:
            arguments, at = int(count[1]), at + count.end()
            if latex[at:at + 1] == "[":                                       # [2][default]
                end = group_end(latex, at, "[", "]")
                default, at = latex[at + 1:end - 1], end
                at += len(latex[at:]) - len(latex[at:].lstrip())
    if latex[at:at + 1] != "{":
        return at
    end = group_end(latex, at)
    body = latex[at + 1:end - 1]
    if found.re is DECLARE:                                      # \DeclareMathOperator{\tr}{tr}
        body = r"\operatorname{" + body + "}"                   # (the * kind: limits below, not kept)
    commands[name] = Command(arguments, body, default)
    return end


def is_empty(formula: str) -> bool:
    """A formula with nothing in it but its $ $, \\[ \\] or environment."""
    inside = re.sub(r"^(\$\$|\$|\\\[|\\\(|\\begin\{[a-z]+\*?\})|(\$\$|\$|\\\]|\\\)|\\end\{[a-z]+\*?\})$",
                    "", formula.strip())
    return not inside.strip()


def expand(latex: str, commands: dict[str, Command]) -> str:
    """latex with each use of a command written out (and the commands in those too)."""
    if not commands:
        return latex
    used = re.compile(r"(" + "|".join(re.escape(name) for name in sorted(commands, key=len, reverse=True))
                      + r")(?![a-zA-Z])")
    for _ in range(DEPTH):
        found = used.search(latex)
        if found is None:
            return latex
        out, at = [], 0
        while found is not None:
            out.append(latex[at:found.start()])
            written, at = written_out(latex, found.end(), commands[found[1]])
            out.append(written)
            found = used.search(latex, at)
        latex = "".join(out) + latex[at:]
    return latex


def written_out(latex: str, at: int, command: Command) -> tuple[str, int]:
    """The command's body with its arguments in, and where its use ends."""
    values = []
    for number in range(command.arguments):
        if number == 0 and command.default is not None:
            rest = latex[at:].lstrip()
            if rest.startswith("["):
                start = at + len(latex[at:]) - len(rest)
                end = group_end(latex, start, "[", "]")
                values.append(latex[start + 1:end - 1])
                at = end
            else:
                values.append(command.default)
            continue
        value, at = argument(latex, at)
        values.append(value)
    body = command.body
    for number, value in enumerate(values, start=1):
        body = body.replace(f"#{number}", value)
    # braces keep a body from running into what follows, but not around a lone command
    # (\R) or a word, where they'd change nothing; an \operatorname stays as it is
    if command.arguments:
        return "{" + body + "}", at
    return body + " " if re.search(r"\\[a-zA-Z]+$", body) else body, at   # \alpha x, not \alphax


def argument(latex: str, at: int) -> tuple[str, int]:
    """One argument: a {group}, a \\command or one letter (\\abs x, like LaTeX)."""
    while at < len(latex) and latex[at] == " ":
        at += 1
    if at >= len(latex):
        return "", at
    if latex[at] == "{":
        end = group_end(latex, at)
        return latex[at + 1:end - 1], end
    if latex[at] == "\\":
        named = re.match(r"\\(?:[a-zA-Z]+|.)", latex[at:])
        assert named is not None
        return named[0], at + named.end()
    return latex[at], at + 1
