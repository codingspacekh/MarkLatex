"""Return and Tab, while writing a list, a quote or a table.

    - milk⏎        - milk          | a | b |⏎      | a | b |
                   - ▮                             |:--|:--|
    2. two⏎        2. two                          | ▮ |  |
                   3. ▮  (and the ones after it count on)

Return on an empty item (or row) ends the list. Tab goes to a table's next cell, and moves an
empty item in, to be a list inside the one before it. Like format.py: the text and the cursor
in, a Change out, or None when the key should do what it always does.
"""
import re

from marklatex.markup.completion import odd_dollars, where
from marklatex.markup.format import Change
from marklatex.markup.numbering import NUMBERED, marker, starts_list, style_and_number
from marklatex.markup.parser import PIPE, RULE, table_alignments

QUOTE = re.compile(r"[ \t]*(?:>[ \t]?)+")
BULLET = re.compile(r"([ \t]*)([-*+][ \t]+)(\[[ xX]\][ \t]+)?")
NUMBER = re.compile(r"([ \t]*)([^\s.)]{1,9})([.)])([ \t]+)(\[[ xX]\][ \t]+)?")


def on_return(text: str, at: int) -> Change | None:
    first, last, line = line_at(text, at)
    if not in_words(text, at) or RULE.match(line):
        return None
    if line.lstrip().startswith("|"):
        return new_row(text, at, first, last, line)
    quote = QUOTE.match(line)
    start = quote[0] if quote else ""
    inside = line[len(start):]
    item = BULLET.match(inside) or (numbered_item(text, first, start, inside))
    if item is not None:
        if at < first + len(start) + item.end():           # before its words: a line above it
            return None
        if not inside[item.end():].strip():                # an empty one: the list ends
            return Change(first, last, start, (first + len(start),) * 2)
        if item.re is BULLET:
            begins = item[1] + item[2] + ("[ ] " if item[3] else "")
            return put(text, at, "\n" + start + begins)
        return next_number(text, at, last, start, item)
    if quote is None or at < first + len(start):
        return None
    if not inside.strip():                                 # an empty line of a quote ends it
        return Change(first, last, "", (first, first))
    return put(text, at, "\n" + start.rstrip() + " ")


def on_tab(text: str, at: int) -> Change | None:
    first, last, line = line_at(text, at)
    if not in_words(text, at):
        return None
    if line.lstrip().startswith("|"):
        if (place := next_cell(text, first, at)) is not None:
            return Change(place, place, "", (place, place))
        end = last                                         # the row's last cell: to the next row
        while end < len(text) and (under := line_at(text, end + 1))[2].lstrip().startswith("|"):
            if table_alignments(under[2]) is None:
                place = next_cell(text, under[0], under[0])
                return None if place is None else Change(place, place, "", (place, place))
            end = under[1]
        if end == last:
            return new_row(text, last, first, last, line) if line.rstrip().endswith("|") else None
        row = "\n| " + " | ".join([""] * (len(PIPE.findall(line)) - 1)) + " |"
        return Change(end, end, row, (end + 3, end + 3))   # (only the |:--| line is under it)
    item = BULLET.fullmatch(line) or NUMBER.fullmatch(line)
    above = line_at(text, first - 1)[2] if first else ""
    outer = BULLET.match(above) or NUMBER.match(above)
    if item is None or outer is None or len(outer[1]) < len(item[1]):
        return None                                        # (only one step in from the one above)
    begins = line.strip() if item.re is BULLET else marker(style_and_number(item[2])[0], 1) + item[3]
    box = outer[3] if outer.re is BULLET else outer[5]
    words = " " * (len(outer[0]) - len(box or "")) + begins + " "
    return Change(first, last, words, (first + len(words),) * 2)


def in_words(text: str, at: int) -> bool:
    """In the note's words, or a $formula$ in them: not in code, the settings or a $$ block."""
    place, line = where(text, at)
    return place == "text" or (place == "math" and odd_dollars(line))


def line_at(text: str, at: int) -> tuple[int, int, str]:
    """Where the line with the cursor starts and ends, and its words."""
    first = text.rfind("\n", 0, max(at, 0)) + 1
    last = text.find("\n", at)
    last = len(text) if last < 0 else last
    return first, last, text[first:last]


def put(text: str, at: int, words: str) -> Change:
    """words at the cursor; a space that was after it isn't kept at the new line's start."""
    end = at + len(text[at:]) - len(text[at:].lstrip(" "))
    return Change(at, end, words, (at + len(words),) * 2)


# ---------- numbered lists

def numbered_item(text: str, first: int, start: str, inside: str) -> re.Match[str] | None:
    """The line's number, if it is in a numbered list ("B. Russell wrote" alone isn't)."""
    item = NUMBER.match(inside)
    if item is None or NUMBERED.match(inside) is None:
        return None
    return item if starts_list(inside) or above_it(text, first, start, item) else None


def above_it(text: str, first: int, start: str, item: re.Match[str]) -> list[str]:
    """The numbers of the items above this one in its list, the first one first."""
    found: list[str] = []
    for line in reversed(text[:first].split("\n")[:-1]):
        other = NUMBER.match(line[len(start):]) if line.startswith(start) else None
        words = line[len(start):] if line.startswith(start) else line
        if other is not None and other[1] == item[1] and NUMBERED.match(words):
            found.append(other[2])
        elif words.strip() and len(words) - len(words.lstrip()) <= len(item[1]):
            break                                          # not in the list, nor inside an item
    return found[::-1]


def kind_of(numbers: list[str]) -> tuple[str, int]:
    """The last one's kind and what it stands for: after H., I. is the letter, not Roman 1."""
    kind, number = "", 0
    for each in numbers:
        kind, number = style_and_number(each, kind)
    return kind, number


def next_number(text: str, at: int, last: int, start: str, item: re.Match[str]) -> Change:
    """The item after this one; those that follow it in the list count on from there."""
    first = line_at(text, at)[0]
    kind, number = kind_of([*above_it(text, first, start, item), item[2]])
    begins = ("\n" + start + item[1] + marker(kind, number + 1) + item[3] + item[4]
              + ("[ ] " if item[5] else ""))
    change = put(text, at, begins)
    lines = text[last:].split("\n")
    expected, changed = number + 1, 0
    for place, line in enumerate(lines[1:], 1):
        words = line[len(start):] if line.startswith(start) else line
        other = NUMBER.match(words)
        if other is not None and other[1] == item[1] and other[2] == marker(kind, expected):
            expected += 1
            lines[place] = line[:len(start)] + item[1] + marker(kind, expected) + words[other.end(2):]
            changed = place
        elif words.strip() and len(words) - len(words.lstrip()) <= len(item[1]):
            break
    if not changed:
        return change
    end = last + len("\n".join(text[last:].split("\n")[:changed + 1]))
    rest = text[change.end:last] + "\n".join(lines[:changed + 1])
    return Change(at, end, begins + rest, change.select)


# ---------- tables

def next_cell(text: str, first: int, at: int) -> int | None:
    """The end of the words of the cell after the next | in the line that starts at first."""
    line = line_at(text, first)[2]
    bars = [first + bar.start() for bar in PIPE.finditer(line) if first + bar.start() >= at]
    if len(bars) < 2:
        return None
    cell = text[bars[0] + 1:bars[1]]
    return bars[0] + 1 + (len(cell.rstrip()) if cell.strip() else min(1, len(cell)))


def new_row(text: str, at: int, first: int, last: int, line: str) -> Change | None:
    """Return at a row's end: a new row under it (and the |:--| line, under a table's first)."""
    if text[at:last].strip() or not line.rstrip().endswith("|") or len(PIPE.findall(line)) < 2:
        return None
    before = line[:len(line) - len(line.lstrip())]
    cells = len(PIPE.findall(line)) - 1
    above = line_at(text, first - 1)[2] if first else ""
    under = line_at(text, last + 1)[2] if last < len(text) else ""
    if table_alignments(under) is not None:                # the header of a table that is there
        return None
    row = "\n" + before + "| " + " | ".join([""] * cells) + " |"
    if not above.lstrip().startswith("|"):                 # the table's first row: its header
        if table_alignments(line) is not None or not line.strip(" \t|"):
            return None
        words = "\n" + before + "|" + ":--|" * cells + row
        cursor = at + len(words) - len(row) + len(before) + 3
        return Change(at, last, words, (cursor, cursor))
    if not line.strip(" \t|"):                             # an empty row: the table ends
        return Change(first, last, "", (first, first))
    cursor = at + len(before) + 3
    return Change(at, last, row, (cursor, cursor))
