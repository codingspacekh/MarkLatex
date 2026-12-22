"""A note's own LaTeX commands, as in LaTeX: written once, used anywhere after or before it.

    $\\newcommand{\\R}{\\mathbb{R}}$                 then  $x \\in \\R$
    $\\newcommand{\\abs}[1]{\\left|#1\\right|}$       then  $\\abs{x - 1}$
    $\\newcommand{\\pow}[2][2]{#2^{#1}}$            then  $\\pow{x}$ (x²), $\\pow[3]{x}$ (x³)
    $\\DeclareMathOperator{\\tr}{tr}$               then  $\\tr A$
    $\\def\\half{\\frac12}$

and in the words, with no $, as at the top of a LaTeX file:

    \\newcommand{\\school}{Sisowath High}           then  Welcome to \\school.
    \\newcommand{\\R}{\\ensuremath{\\mathbb{R}}}      then  \\R, or $x \\in \\R$
    \\newenvironment{rule}{\\begin{quote}}{\\end{quote}}    then  \\begin{rule} ... \\end{rule}
    \\definecolor{brand}{HTML}{1A7F37}            then  \\textcolor{brand}{words}

The definitions are taken out of the note (a formula with nothing else in it goes away),
and every use is written out in full, before anything else reads the note: so the preview,
the PDF, the web page and the LaTeX file all get the same. Code is never looked in (`...`
and ``` blocks show LaTeX as it is written).
A note may use a command above where it is defined, which LaTeX doesn't allow.
"""
import re
from dataclasses import dataclass

from marklatex.markup.formulas.base import group_end, plain_colour

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
# The places formulas are in, and code, which is passed over.
REGIONS = re.compile(
    r"(?P<code>(?P<ticks>`+).*?(?P=ticks))"
    r"|(?P<math>\$\$.*?\$\$|\\\[.*?\\\]|\\\(.*?\\\)"
    r"|\\begin\{(?P<env>equation|align|alignat|gather|multline|flalign|eqnarray)\*?\}.*?\\end\{(?P=env)\*?\}"
    r"|(?<![\\$])\$(?!\$)[^$\n]+?(?<!\\)\$)", re.DOTALL)
NEW = re.compile(r"\\(?:re|provide)?(?:new)?command\*?\s*")
DECLARE = re.compile(r"\\DeclareMathOperator\*?\s*")
DEF = re.compile(r"\\def\s*(\\[a-zA-Z]+)\s*")
NAME = re.compile(r"\{?\s*(\\[a-zA-Z]+)\s*\}?\s*")
ENVIRONMENT = re.compile(r"\\(?:re)?newenvironment\*?\s*\{\s*([a-zA-Z]+)\s*\}\s*")
OWN_COLOUR = re.compile(r"\\definecolor\s*\{([^{}]*)\}\s*\{(\w+)\}\s*\{([^{}]*)\}")
COLOURED = re.compile(r"(\\(?:textcolor|color|colorbox|cellcolor|rowcolor)\s*)\{([^{}]*)\}")
DEFINES = re.compile(r"\\(?:(?:newcommand|renewcommand|providecommand|DeclareMathOperator|newenvironment"
                     r"|renewenvironment|definecolor)(?![a-zA-Z])|def\s*\\)")
DEPTH = 50           # a command used inside its own definition stops after this many
MOST_GROWN = 100_000    # letters: one used twice in its own ({\\a\\a}) would double each time


@dataclass(frozen=True)
class Command:
    arguments: int           # how many: #1 ... #9
    body: str
    default: str | None      # the first argument's, when it may be left out: [2][2]


def defines(body: str) -> bool:
    """True if the note makes a command, an environment or a colour of its own."""
    return DEFINES.search(body) is not None


def with_macros(body: str) -> str:
    """The note's text with its own commands written out, in its formulas and its words."""
    if not defines(body):
        return body
    commands: dict[str, Command] = {}
    environments: dict[str, tuple[Command, str]] = {}
    colours: dict[str, str] = {}
    chunks: list[tuple[str, str]] = []             # ("code", ..), or ("words", text and formulas)
    for kind, text in formula_pieces(body):
        if kind == "math" and defines(text):
            text = definitions(text, commands)
            if is_empty(text):
                continue                            # it only defined commands
        if kind != "code" and chunks and chunks[-1][0] == "words":
            chunks[-1] = ("words", chunks[-1][1] + text)
        else:
            chunks.append(("code" if kind == "code" else "words", text))
    chunks = [(kind, text if kind == "code" else word_definitions(text, commands, environments, colours))
              for kind, text in chunks]
    if not commands and not environments and not colours:
        return body
    return "".join(text if kind == "code" else used(text, commands, environments, colours)
                   for kind, text in chunks)


def word_definitions(text: str, commands: dict[str, Command], environments: dict[str, tuple[Command, str]],
                     colours: dict[str, str]) -> str:
    """The definitions in the words put where they belong; gives the words without them (a
    line with nothing else on it goes away)."""
    while (found := ENVIRONMENT.search(text)) is not None:
        arguments, default, at = signature(text, found.end())
        if text[at:at + 1] != "{":
            break
        middle = group_end(text, at)
        after = middle + len(text[middle:]) - len(text[middle:].lstrip())
        end = group_end(text, after) if text[after:after + 1] == "{" else middle
        begin = Command(arguments, text[at + 1:middle - 1], default)
        environments[found[1]] = (begin, text[after + 1:end - 1])
        text = without(text, found.start(), end)
    for found in reversed(list(OWN_COLOUR.finditer(text))):
        colours.setdefault(found[1].strip(), plain_colour(found[3], found[2]))
        text = without(text, found.start(), found.end())
    return definitions(text, commands, lines=True)


def without(text: str, start: int, end: int) -> str:
    """The text without this part of it, nor its line if there is nothing else on it."""
    line = re.compile(r"[ \t]*\n").match(text, end)
    if line and not text[text.rfind("\n", 0, start) + 1:start].strip():
        start, end = text.rfind("\n", 0, start) + 1, line.end()
    return text[:start] + text[end:]


def used(text: str, commands: dict[str, Command], environments: dict[str, tuple[Command, str]],
         colours: dict[str, str]) -> str:
    """The words and formulas with the note's own commands, environments and colours written out."""
    for name, (begin, end) in environments.items():
        opening = rf"\begin{{{name}}}"
        for _ in range(text.count(opening)):
            at = text.index(opening)
            start, after = written_out(text, at + len(opening), begin, words=True)
            text = text[:at] + start + text[after:]
        text = text.replace(rf"\end{{{name}}}", end)
    if commands:
        text = "".join(expand(piece, commands, words=kind == "text") if kind != "code" else piece
                       for kind, piece in formula_pieces(text))
    if colours:
        text = COLOURED.sub(lambda found: f"{found[1]}{{{colours.get(found[2].strip(), found[2])}}}", text)
    return text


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


def definitions(latex: str, commands: dict[str, Command], lines: bool = False) -> str:
    """Puts the definitions in latex into commands; gives latex without them (lines: and
    without the lines they were alone on)."""
    out: list[str] = []
    at = 0
    while True:
        found = min((match for match in (pattern.search(latex, at) for pattern in (NEW, DECLARE, DEF))
                     if match), key=lambda match: match.start(), default=None)
        if found is None:
            return "".join(out) + latex[at:]
        out.append(latex[at:found.start()])
        at = read_definition(latex, found, commands)
        alone = re.compile(r"[ \t]*\n").match(latex, at) if lines else None
        if alone and not latex[latex.rfind("\n", 0, found.start()) + 1:found.start()].strip():
            at = alone.end()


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
        arguments, default, at = signature(latex, at)
    if latex[at:at + 1] != "{":
        return at
    end = group_end(latex, at)
    body = latex[at + 1:end - 1]
    if found.re is DECLARE:                                      # \DeclareMathOperator{\tr}{tr}
        body = r"\operatorname{" + body + "}"                   # (the * kind: limits below, not kept)
    commands[name] = Command(arguments, body, default)
    return end


def signature(latex: str, at: int) -> tuple[int, str | None, int]:
    """[2][default]: how many arguments, the first one's default, and where its body starts."""
    arguments, default = 0, None
    if (count := re.match(r"\[\s*(\d)\s*\]\s*", latex[at:])) is not None:
        arguments, at = int(count[1]), at + count.end()
        if latex[at:at + 1] == "[":
            end = group_end(latex, at, "[", "]")
            default, at = latex[at + 1:end - 1], end
            at += len(latex[at:]) - len(latex[at:].lstrip())
    return arguments, default, at


def is_empty(formula: str) -> bool:
    """A formula with nothing in it but its $ $, \\[ \\] or environment."""
    inside = re.sub(r"^(\$\$|\$|\\\[|\\\(|\\begin\{[a-z]+\*?\})|(\$\$|\$|\\\]|\\\)|\\end\{[a-z]+\*?\})$",
                    "", formula.strip())
    return not inside.strip()


def expand(latex: str, commands: dict[str, Command], words: bool = False) -> str:
    """latex with each use of a command written out (and the commands in those too). words:
    it is the note's words, not a formula."""
    if not commands:
        return latex
    used = re.compile(r"(" + "|".join(re.escape(name) for name in sorted(commands, key=len, reverse=True))
                      + r")(?![a-zA-Z])")
    asked = latex
    for _ in range(DEPTH):
        found = used.search(latex)
        if found is None:
            return latex
        if len(latex) > len(asked) + MOST_GROWN:           # never ends: as it was written
            return asked
        out, at = [], 0
        while found is not None:
            out.append(latex[at:found.start()])
            written, at = written_out(latex, found.end(), commands[found[1]], words)
            out.append(written)
            found = used.search(latex, at)
        latex = "".join(out) + latex[at:]
    return latex


ENSURED = re.compile(r"\\ensuremath\s*\{")


def written_out(latex: str, at: int, command: Command, words: bool = False) -> tuple[str, int]:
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
    if words:
        while (ensured := ENSURED.search(body)) is not None:     # \ensuremath{x}: $x$, in the words
            close = group_end(body, ensured.end() - 1)
            body = f"{body[:ensured.start()]}${body[ensured.end():close - 1].strip()}${body[close:]}"
        at += 2 * (not command.arguments and latex.startswith("{}", at))        # \school{} is
        return body.replace(r"\xspace", ""), at
    body = body.replace(r"\ensuremath", "").replace(r"\xspace", "")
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
