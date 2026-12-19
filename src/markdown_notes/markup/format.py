"""Formatting commands: bold, italic, heading, list, link ...

Each command is a plain function. It gets the whole text and the selection (as
character positions) and returns a Change: what to replace, and what to select
afterwards. It doesn't touch any widget, so the same command could work in a
different editor, and every one of them can be tested with plain strings.
"""
import re
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

from markdown_notes.markup.front_matter import FRONT_MATTER, SETTING

# The #s at the start of a heading line. They need a space after them (or nothing),
# so a line of tags like "#school #science" isn't mistaken for a heading.
HEADING_MARKS = re.compile(r"(#{1,6})(?:[ \t]+|$)")


@dataclass(frozen=True)
class Change:
    start: int            # replace text[start:end] ...
    end: int
    new_text: str         # ... with this
    select: tuple[int, int]     # then select (from, to) in the new text


def toggle_wrap(text: str, start: int, end: int, mark: str) -> Change:
    """**bold**, *italic* and `code`: add the marks, or take them off again."""
    size = len(mark)
    selected = text[start:end]
    # The marks are just outside the selection:  **[word]**
    if text[max(start - size, 0):start] == mark and text[end:end + size] == mark:
        return Change(start - size, end + size, selected, (start - size, end - size))
    # The marks are inside the selection:  [**word**]
    if len(selected) >= 2 * size and selected.startswith(mark) and selected.endswith(mark):
        inner = selected[size:-size]
        return Change(start, end, inner, (start, start + len(inner)))
    # Nothing selected: put two marks and leave the cursor between them.
    if not selected:
        return Change(start, end, mark * 2, (start + size, start + size))
    return Change(start, end, mark + selected + mark, (start + size, end + size))


def line_range(text: str, start: int, end: int) -> tuple[int, int]:
    """Stretch a selection out to whole lines."""
    first = text.rfind("\n", 0, start) + 1             # rfind gives -1 when there is none
    last = text.find("\n", end)
    if end > start and text[end - 1:end] == "\n":      # selection ends just after a line
        last = end - 1
    return first, len(text) if last == -1 else last


def toggle_prefix(text: str, start: int, end: int, prefix: str) -> Change:
    """"- " for a list, "> " for a quote: on every selected line, or off again."""
    first, last = line_range(text, start, end)
    lines = text[first:last].split("\n")
    if all(line.startswith(prefix) for line in lines):
        lines = [line[len(prefix):] for line in lines]
    else:
        lines = [prefix + line for line in lines]
    new_text = "\n".join(lines)
    return Change(first, last, new_text, (first, first + len(new_text)))


def cycle_heading(text: str, start: int, end: int) -> Change:
    """No heading -> # -> ## -> ### -> no heading again."""
    first, last = line_range(text, start, start)        # just the line with the cursor
    line = text[first:last]
    marks = HEADING_MARKS.match(line)
    level = len(marks[1]) if marks else 0
    words = line[marks.end():] if marks else line
    level = 0 if level >= 3 else level + 1
    new_line = ("#" * level + " " + words) if level else words
    cursor = first + len(new_line)
    return Change(first, last, new_line, (cursor, cursor))


def insert_link(text: str, start: int, end: int, url: str = "https://") -> Change:
    """[selected words](https://) with the address selected, ready to type over."""
    words = text[start:end] or "link text"
    new_text = f"[{words}]({url})"
    url_start = start + len(words) + 3                  # after "[", words, "]("
    if not text[start:end]:                             # nothing was selected
        return Change(start, end, new_text, (start + 1, start + 1 + len(words)))
    return Change(start, end, new_text, (url_start, url_start + len(url)))


def insert_image(text: str, start: int, end: int, alt: str, src: str) -> Change:
    """![alt](src) on a line of its own, where the cursor is."""
    before = "" if start == 0 or text[start - 1] == "\n" else "\n"
    alt = alt.replace("[", "").replace("]", "")          # a ] would end the alt text early
    new_text = f"{before}![{alt}]({src})\n"
    cursor = start + len(new_text)
    return Change(start, end, new_text, (cursor, cursor))


def set_setting(text: str, start: int, end: int, name: str, value: str) -> Change:
    """name: value in the note's settings at its top (between --- lines): the line
    is changed if it is there, added if not, and the settings made if the note has
    none. The cursor stays where it was, moved on by what was added before it."""
    line = f"{name}: {value}\n"
    found = FRONT_MATTER.match(text)
    if found is None:                                      # no settings yet: make them
        at, old_end, line = 0, 0, f"---\n{line}---\n\n"
    else:
        same = next((setting for setting in SETTING.finditer(found[1]) if setting[1].lower() == name), None)
        if same is not None:                               # its line: changed
            at, old_end = found.start(1) + same.start(), found.start(1) + same.end() + 1
        else:                                              # a new line, last in the settings
            at = old_end = found.start(1) + len(found[1])
    moved = len(line) - (old_end - at)
    keep = (start + moved, end + moved) if start >= old_end else (start, end)
    return Change(at, old_end, line, keep)


# Every command takes (text, start, end) and gives back a Change.
COMMANDS: dict[str, Callable[[str, int, int], Change]] = {
    "bold": partial(toggle_wrap, mark="**"),
    "italic": partial(toggle_wrap, mark="*"),
    "code": partial(toggle_wrap, mark="`"),
    "heading": cycle_heading,
    "list": partial(toggle_prefix, prefix="- "),
    "quote": partial(toggle_prefix, prefix="> "),
    "link": insert_link,
}
