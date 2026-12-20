"""The numbers of a numbered list: 1. 2. 3., or the kinds Pandoc knows, I. II. III.
(Roman), A. B. C. and a. b. c. (letters), i. ii. iii., and two Khmer ones: ក. ខ. គ.
(Khmer letters) and ១. ២. ៣. (Khmer digits).

    I. Limits                  style "I", the list starts at 1
    II. Derivatives
    ...
    3. Third                   style "1", the list starts at 3 (a list can start anywhere)

A list's first marker says its style, and where it starts: "II." starts a Roman list at
2. A list of capital letters starts at A. (or B) with a bracket), so a paragraph that
starts "B. Russell wrote ..." stays a paragraph. A lone I, V or X starts a Roman list.
"""
import re
from typing import Protocol

KHMER_DIGITS = "០១២៣៤៥៦៧៨៩"
# The 33 Khmer consonants, in order (without ឝ and ឞ, which are no longer used).
KHMER_LETTERS = "កខគឃងចឆជឈញដឋឌឍណតថទធនបផពភមយរលវសហឡអ"
ROMAN = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
         (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]

# A numbered item: its marker, then . or ), then a space and its words (or nothing).
MARKER = (r"\d{1,9}|[០-៩]{1,9}|[IVXLCDM]{1,8}|[ivxlcdm]{1,8}|[A-Za-z]"
          rf"|[{KHMER_LETTERS}]")
NUMBERED = re.compile(rf"^\s*({MARKER})([.)])(?:\s+|$)(.*)$")       # ("A." alone: an empty item)
# The names CSS has for each kind of number (khmer-letters is the HTML page's own).
CSS_KINDS = {"1": "decimal", "A": "upper-alpha", "a": "lower-alpha", "I": "upper-roman",
             "i": "lower-roman", "១": "khmer", "ក": "khmer-letters"}


def roman(number: int) -> str:
    """4 -> "IV", 1990 -> "MCMXC"."""
    out = []
    for size, letters in ROMAN:
        count, number = divmod(number, size)
        out.append(letters * count)
    return "".join(out)


def from_roman(text: str) -> int | None:
    """ "IV" -> 4; None if it isn't Roman, as Roman is written ("IIII", "IC")."""
    value, at = 0, 0
    for size, letters in ROMAN:
        while text.upper().startswith(letters, at):
            value += size
            at += len(letters)
    return value if at == len(text) and value and roman(value) == text.upper() else None


def style_and_number(mark: str, style: str = "") -> tuple[str, int]:
    """The style of a marker and the number it stands for: "3" -> ("1", 3), "C" -> ("A", 3),
    "ii" -> ("i", 2), "ខ" -> ("ក", 2), "១២" -> ("១", 12). style is the list's style so far:
    in a list of letters "I" is the 9th letter; a list's first "I" is Roman 1."""
    if mark.isdigit() and mark.isascii():
        return "1", int(mark)
    if all(letter in KHMER_DIGITS for letter in mark):
        return "១", int("".join(str(KHMER_DIGITS.index(letter)) for letter in mark))
    if mark in KHMER_LETTERS:
        return "ក", KHMER_LETTERS.index(mark) + 1
    upper = mark.isupper()
    if style in ("I", "i") or (style not in ("A", "a") and (len(mark) > 1 or mark in "IVXivx")):
        value = from_roman(mark)
        if value is not None:
            return ("I" if upper else "i"), value
    if len(mark) == 1:
        return ("A" if upper else "a"), ord(mark.upper()) - ord("A") + 1
    return ("I" if upper else "i"), from_roman(mark) or 1


def starts_list(line: str) -> bool:
    """True if the line starts a numbered list. Most kinds can start anywhere (II., ខ.,
    3.), as in an exam whose questions have formulas between them. A capital letter
    only as A. (or with a bracket, B)): "B. Russell wrote" stays a paragraph."""
    found = NUMBERED.match(line)
    if found is None:
        return False
    style, number = style_and_number(found[1])
    return style != "A" or number == 1 or found[2] == ")"


def interrupts(line: str) -> bool:
    """True if the line starts a list straight under a paragraph's line, with no empty
    line between. Numbers do (1. or 7.); letters only at their first (a. I. ក.), so
    a sentence that goes on to a line starting "c. 1990" stays one paragraph."""
    if not starts_list(line):
        return False
    style, number = style_and_number(NUMBERED.match(line)[1])      # type: ignore[index]
    return style in ("1", "១") or number == 1


def marker(style: str, number: int) -> str:
    """The marker of item number in a list of this style, without its dot: ("I", 4) -> "IV"."""
    if style == "I":
        return roman(number)
    if style == "i":
        return roman(number).lower()
    if style in ("A", "a"):
        letters = ""
        while number > 0:                           # 27 -> AA, like a spreadsheet's columns
            number, left = divmod(number - 1, 26)
            letters = chr(ord(style) + left) + letters
        return letters
    if style == "ក":
        return KHMER_LETTERS[(number - 1) % len(KHMER_LETTERS)]
    if style == "១":
        return "".join(KHMER_DIGITS[int(digit)] for digit in str(number))
    return str(number)


class NumberedList(Protocol):                       # a parser Block: its style and start
    style: str
    start: int
    numbers: list[int]                              # its items' own numbers, if they skip


def list_marker(block: NumberedList, number: int) -> str:
    """The marker of a numbered list's item number (1 for its first), with its dot or
    bracket: "IV.", "ខ.", "3)". A block's style is its kind, then ")" for a bracket:
    "a)" is a) b) c); "" is 1. 2. 3."""
    kind, bracket = style_parts(block.style)
    own = block.numbers[number - 1] if number <= len(block.numbers) else block.start + number - 1
    return marker(kind, own) + (")" if bracket else ".")


def style_parts(style: str) -> tuple[str, bool]:
    """ "a)" -> ("a", True); "" -> ("1", False)."""
    return (style.removesuffix(")") or "1"), style.endswith(")")
