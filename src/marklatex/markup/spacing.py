"""Spaces a note sets by numbers and names, not by typing spaces.

    ---
    indent: 1cm                 every paragraph's first line starts this far in
    paragraph-gap: 0.8em        the space after a paragraph
    line-spacing: 1.5           lines this many times as far apart
    list-indent: 2em            how far each list's words are moved in, at least
    answer: 3cm                 a length of your own: any name works
    ---

    Name: {space answer} Class: {space 2*answer}     a space that wide; {space} alone takes
    {vspace answer + 5mm}                            what is left of the line. Down the page
    ::: indent answer                                everything to the ::: moved in

A length is a number and a unit (mm, cm, in, pt, px; em and ex go with the text's size; % is
of the line's width), a name, or a sum with + - * /. When a note is read, with_lengths()
works each one out and writes it as plain numbers ("30mm+2em"), so what draws the note only
needs Length.read(). A name it doesn't know stays as it was written, for the writer to see.

LaTeX's own commands become the same ones: \\hspace{2\\answer}, \\vspace, \\hfill, \\bigskip
(latex/text.py), and \\setlength{\\answer}{3cm} sets a name (lengths_in).
"""
import re
from collections.abc import Mapping
from dataclasses import dataclass

from marklatex.markup.front_matter import UNITS, YES

TEXT_SIZE = 11.5 * 25.4 / 72                            # mm: the size of printed text
ABSOLUTE = {**UNITS, "px": 25.4 / 96}
NUMBER = r"\d+(?:\.\d+)?|\.\d+"
UNIT = r"mm|cm|in|pt|bp|pc|px|em|ex|%"
# A length as with_lengths() writes it (or a simple one, as typed): 30mm+2em, 4cm
WRITTEN = rf"-?(?:{NUMBER})(?:{UNIT})(?:\+-?(?:{NUMBER})(?:{UNIT}))*"
TOKEN = re.compile(rf"\s*(?:(?P<number>{NUMBER})(?:\s*(?P<unit>{UNIT})(?!\w))?"
                   r"|(?P<name>[^\W\d][\w-]*)|(?P<sign>[-+*/]))\s*")


@dataclass(frozen=True)
class Length:
    """So many mm, and so many ems, and a share of the line's width (1 is all of it)."""
    mm: float = 0
    em: float = 0
    share: float = 0

    def plus(self, other: "Length", times: float = 1) -> "Length":
        return Length(self.mm + other.mm * times, self.em + other.em * times,
                      self.share + other.share * times)

    def size(self, em: float, width: float, mm: float = 1) -> float:
        """How long it is, in the units em, width and mm are given in; never less than 0."""
        return max(0.0, self.mm * mm + self.em * em + self.share * width)

    def parts(self) -> list[tuple[float, str]]:
        numbers = ((self.mm, "mm"), (self.em, "em"), (self.share * 100, "%"))
        return [(round(number, 4), unit) for number, unit in numbers if abs(number) > 0.00005]

    def __str__(self) -> str:
        return "+".join(f"{number:.10g}{unit}" for number, unit in self.parts()) or "0mm"

    def css(self) -> str:
        parts = [f"{number:.10g}{unit}" for number, unit in self.parts()] or ["0"]
        return parts[0] if len(parts) == 1 else f"calc({' + '.join(parts)})"

    def latex(self) -> str:
        parts = [rf"{number / 100:.6g}\linewidth" if unit == "%" else f"{number:.10g}{unit}"
                 for number, unit in self.parts()] or ["0pt"]
        return parts[0] if len(parts) == 1 else rf"\dimexpr {'+'.join(parts)}\relax"

    @staticmethod
    def read(text: str) -> "Length":
        """A length as with_lengths() writes it ("30mm+2em")."""
        return evaluate(text.replace("+-", "-"), {}) or Length()


def css_length(text: str) -> str:
    """A length with_lengths() wrote, for a web page: "4cm" is one already."""
    return Length.read(text).css() if "+" in text or not text[-1:].isalpha() else text


def latex_width(text: str) -> str:
    """... and for a LaTeX file."""
    return Length.read(text).latex() if "+" in text or not text[-1:].isalpha() or "px" in text else text


def is_thin(text: str) -> bool:
    """True for \\, \\: and \\;: a line never breaks at them."""
    length = Length.read(text) if text else Length(share=1)
    return not length.mm and not length.share and length.em < 0.35


def evaluate(text: str, names: Mapping[str, str], depth: int = 0) -> Length | None:
    """The length a note writes: "3cm", "2*answer + 5mm", "50%"; None if it isn't one. names:
    the note's settings, whose values are lengths too. A number alone is in cm, as in margin:."""
    tokens, at = [], 0
    while at < len(text):
        found = TOKEN.match(text, at)
        if found is None:
            return None
        tokens.append(found)
        at = found.end()
    if not tokens or depth > 8:                           # (a name that means itself: no end)
        return None
    total, sign, starting = Length(), 1.0, True
    while tokens:
        while tokens and tokens[0]["sign"] in ("+", "-"):
            sign *= -1 if tokens.pop(0)["sign"] == "-" else 1
            starting = True
        if not starting or not tokens:
            return None
        term, tokens = product(tokens, names, depth)
        if term is None:
            return None
        total, sign, starting = total.plus(term, sign), 1.0, False
    return total


def product(tokens: list[re.Match[str]], names: Mapping[str, str],
            depth: int) -> tuple[Length | None, list[re.Match[str]]]:
    """2*answer, answer/2, 2 answer: up to the next + or -. Gives it, and the tokens left."""
    factor, found, operator = 1.0, None, "*"
    while tokens and tokens[0]["sign"] not in ("+", "-"):
        token, tokens = tokens[0], tokens[1:]
        if token["sign"]:
            if not operator:
                operator = token["sign"]
                continue
            return None, []                                # two signs together
        if token["number"] and not token["unit"]:
            number = float(token["number"])
            if operator == "/" and not number:
                return None, []
            factor = factor / number if operator == "/" else factor * number
        elif found is not None or operator == "/":         # a length times a length
            return None, []
        else:
            found = one(token, names, depth)
            if found is None:
                return None, []
        operator = ""
    if operator:                                           # it ends with * or /
        return None, []
    return Length().plus(found or Length(mm=10), factor), tokens


def one(token: re.Match[str], names: Mapping[str, str], depth: int) -> Length | None:
    if token["name"]:
        name = token["name"].lower()
        if name in names:
            return evaluate(names[name], names, depth + 1)
        return Length(share=1) if name == "line" else None
    number, unit = float(token["number"]), token["unit"]
    if unit == "%":
        return Length(share=number / 100)
    if unit in ("em", "ex"):
        return Length(em=number * (1 if unit == "em" else 0.45))
    return Length(mm=number * ABSOLUTE[unit])


PREVIEW_SIZE = 15                                       # pixels: the text the preview's gaps were made for
LINE_EMS = 1.53                                         # from one line to the next, as in the PDF


def scaled(pixels: float, size: float) -> int:
    """A gap in the preview, as much bigger or smaller as its text is (at least 1 pixel)."""
    return max(1, round(pixels * size / PREVIEW_SIZE)) if pixels else 0


def line_gaps(size: float, line: float, tall: float) -> tuple[int, int]:
    """In the preview, for text of this size with line-spacing: line, in a font whose lines are
    tall pixels: (the pixels between two lines, and how many more or fewer to put under a block).
    Tk can't put lines nearer than the font's own height."""
    return max(0, round(LINE_EMS * size * line - tall)), round(LINE_EMS * size * (line - 1))


@dataclass(frozen=True)
class Spacing:
    """What a note's settings say about spaces (None: as usual)."""
    indent: Length | None = None                          # indent: 1cm
    paragraph_gap: Length | None = None                   # paragraph-gap: 0.8em
    line: float = 1.0                                     # line-spacing: 1.5
    list_indent: Length | None = None                     # list-indent: 2em


def spacing(settings: Mapping[str, str]) -> Spacing:
    def length(name: str) -> Length | None:
        said = settings.get(name, "").strip()
        if name == "indent" and said.lower() in YES[:3]:
            return Length(em=1.5)
        return evaluate(said, {other: value for other, value in settings.items() if other != name})
    try:
        line = min(max(float(settings.get("line-spacing", "1")), 0.8), 4.0)
    except ValueError:
        line = 1.0
    indent = length("indent")
    return Spacing(indent if indent and indent.parts() else None, length("paragraph-gap"), line,
                   length("list-indent"))


# {space ...}, {fill ...} and {vspace ...} with a length, wherever they are in the words.
COMMAND = re.compile(r"\{(space|fill(?:[ \t]+solid)?|vspace)[ \t]+([^{}\n|]+?)[ \t]*\}")
INDENT_BLOCK = re.compile(r"^([ \t]*:::+[ \t]*indent)[ \t]+(.+?)[ \t]*$", re.MULTILINE)
NO_INDENT = "{noindent}"
VERTICAL = re.compile(rf"[ \t]*(\{{vspace (?:{WRITTEN})\}})[ \t]*")
# What a line starts with that the lines under it need too: a quote's >, room as wide as a marker.
LINE_START = re.compile(r"((?:[ \t]*>)*[ \t]*)((?:[-*+]|\w{1,9}[.)])[ \t]+)?")


def with_lengths(text: str, settings: Mapping[str, str]) -> str:
    """The note with its lengths worked out (the parser takes its code and formulas out first)."""
    if "{" not in text and ":::" not in text:
        return text

    def worked_out(found: re.Match[str]) -> str:
        length = evaluate(found[2], settings)
        if length is None:
            return found[0]
        if length.size(1, 100) <= 0:
            return ""
        simple = re.fullmatch(rf"(?:{NUMBER})(?:{UNIT})", found[2])
        return f"{{{found[1]} {found[2] if simple else length}}}"

    def moved_in(found: re.Match[str]) -> str:
        length = evaluate(found[2], settings)
        return found[0] if length is None else f"{found[1]} {length}"

    indented = spacing(settings).indent is not None
    text = text.replace("{indent}", "" if indented else "{space 1.5em}")
    text = re.sub(re.escape(NO_INDENT) + r"[ \t]*", lambda found: NO_INDENT if indented and
                  not text[text.rfind("\n", 0, found.start()) + 1:found.start()].strip() else "", text)
    text = INDENT_BLOCK.sub(moved_in, COMMAND.sub(worked_out, text))
    return "\n".join(map(on_its_own_line, text.split("\n"))) if "{vspace " in text else text


def on_its_own_line(line: str) -> str:
    """A {vspace 1cm} among words goes on a line of its own, still in their list item or
    quote (it needs no empty line around it). In a table's row there is no room for one."""
    pieces = VERTICAL.split(line)
    if len(pieces) == 1:
        return line
    if line.lstrip().startswith("|"):
        return "".join(pieces[::2])
    start = LINE_START.match(line)
    assert start is not None
    under = start[1] + " " * len(start[2] or "")
    lines = [pieces[0]] if pieces[0].strip(" \t>") else []
    for piece in pieces[1:]:
        if piece.strip():
            lines.append(under + piece)
    return "\n".join(lines)


# ---------- LaTeX's ways to say them

LATEX_NAMES = {"parindent": "indent", "parskip": "paragraph-gap"}
SET_LENGTH = re.compile(r"\\setlength\s*\{?\s*\\([a-zA-Z]+)\s*\}?\s*\{([^{}]*)\}")
LINE_STRETCH = re.compile(r"\\(?:linespread|renewcommand\s*\{?\s*\\baselinestretch\s*\}?)\s*\{([\d.]+)\}")
LINE_WORDS = {r"\onehalfspacing": "1.25", r"\doublespacing": "1.65"}      # (as the setspace package)


def latex_length(text: str) -> str:
    """The length in \\hspace{..} the way a note writes it: 2\\answer -> 2*answer,
    0.5\\linewidth -> 0.5*line, 1cm plus 2mm -> 1cm."""
    text = re.split(r"\s(?:plus|minus)\s", text.strip())[0]
    text = re.sub(r"\\(?:linewidth|textwidth|columnwidth|hsize)(?![a-zA-Z])", r"\\line", text)
    text = re.sub(r"\\([a-zA-Z]+)", lambda found: "\\" + LATEX_NAMES.get(found[1], found[1]), text)
    return re.sub(r"\\", "", re.sub(r"(?<=[\d.])\s*\\", "*", text))


def lengths_in(text: str) -> dict[str, str]:
    """The settings \\setlength{\\parindent}{1cm} and the like give a note."""
    found = {}
    if "\\" in text:
        for name, value in SET_LENGTH.findall(text):
            found[LATEX_NAMES.get(name, name.lower())] = latex_length(value)
        for word, times in LINE_WORDS.items():
            if re.search(re.escape(word) + r"(?![a-zA-Z])", text):
                found["line-spacing"] = times
        for times in LINE_STRETCH.findall(text):
            found["line-spacing"] = times
    return found
