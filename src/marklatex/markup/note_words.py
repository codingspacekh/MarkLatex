"""What a note already has, for the suggestions (completion.py): the names \\ref can point at,
the sources \\cite can, the commands and boxes of its own, its footnotes; and what is near it
(Nearby): the other notes, the pictures, the .bib files and the tags.

    labels(text)   {"laws": "Newton's laws", "fig:cart": "A cart on a slope"}

It is read as it is typed, so a half-written note must do: nothing here is parsed, only found.
"""
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from marklatex.markup.front_matter import split_front_matter
from marklatex.markup.latex.citations import Entry, definitions, read_bibtex

PICTURES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp")
MOST_FILES = 500                        # of pictures: a folder with more isn't looked through
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
# {#laws}, {#laws .band} after a space, or \label{laws}. (Not {#1}, an argument of a command.)
LABEL = re.compile(r"(?:^|(?<=\s))\{(?:[^{}\n]*\s)?#([^\W\d][^\s{}]*)[^{}\n]*\}|\\label\{([^{}\n]+)\}")
OWN_COMMAND = re.compile(r"\\(?:(?:re|provide)?(?:new)?command|DeclareMathOperator)\*?\s*\{?"
                         r"\s*\\([a-zA-Z]+)\s*\}?\s*(?:\[(\d)\])?(\[[^\]\n]*\])?|\\def\s*\\([a-zA-Z]+)")
OWN_BOX = re.compile(r"\\new(?:theorem|environment)\*?\s*\{\s*([a-zA-Z]+)\s*\}")
BEGIN_OR_END = re.compile(r"\\(begin|end)\{([a-zA-Z]+\*?)\}")
FOOTNOTE = re.compile(r"\[\^([^\]\s]+)\](:?)")


@dataclass(frozen=True)
class Nearby:
    """What is around the note, in its folder."""
    notes: tuple[str, ...] = ()              # the other notes' names
    pictures: tuple[str, ...] = ()           # images/cat.png
    sources: tuple[str, ...] = ()            # refs.bib
    tags: tuple[str, ...] = ()
    read: Callable[[str], str | None] | None = None     # a file's text, by its name


def files_near(folder: Path) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """The pictures in a notes folder and its images folder, and the .bib files."""
    pictures: list[str] = []
    sources: list[str] = []
    for place, start in ((folder / "images", "images/"), (folder, "")):
        try:
            for number, path in enumerate(place.iterdir()):
                if number >= MOST_FILES:
                    break
                if path.suffix.lower() in PICTURES:
                    pictures.append(start + path.name)
                elif path.suffix.lower() == ".bib" and not start:
                    sources.append(path.name)
        except OSError:                                    # there is no such folder
            continue
    return tuple(sorted(pictures, key=str.casefold)), tuple(sorted(sources, key=str.casefold))


def without_code(text: str) -> str:
    """The text with the lines of its ``` blocks left empty (its places stay the same lines)."""
    out, fence = [], ""
    for line in text.split("\n"):
        opening = FENCE.match(line)
        if fence:
            if opening and opening[1][0] == fence[0] and len(opening[1]) >= len(fence):
                fence = ""
            line = ""
        elif opening:
            fence, line = opening[1], ""
        out.append(line)
    return "\n".join(out)


def labels(text: str) -> dict[str, str]:
    """Each name in the note, and the words it is on: a heading's, a caption's, an equation."""
    lines = without_code(text).split("\n")
    found: dict[str, str] = {}
    for number, line in enumerate(lines):
        for name in LABEL.finditer(line):
            words = LABEL.sub("", line)
            if not re.search(r"\w", words) and number:      # alone on its line: the one above
                words = lines[number - 1]
            words = re.sub(r"^\s*(?:#+|>\s*\[!\w+\]|>)\s*|\\\\\s*$", "", words)
            found.setdefault((name[1] or name[2]).strip(), " ".join(words.split())[:40])
    return found


def sources(text: str, nearby: Nearby) -> dict[str, str]:
    """Each source the note can cite, and how it is listed."""
    settings, body = split_front_matter(text)
    entries: dict[str, Entry] = {}
    files = [name.strip() for name in re.split("[,;]", settings.get("bibliography", "")) if name.strip()]
    definitions(body, entries, files)
    read = nearby.read or (lambda name: None)
    for name in files:
        written = read(name if name.lower().endswith(".bib") else name + ".bib")
        for key, entry in read_bibtex(written or "").items():
            entries.setdefault(key, entry)
    return {key: entry.text.replace("*", "")[:60] for key, entry in entries.items()}


def own_commands(text: str) -> dict[str, int]:
    """The note's \\newcommand's, without their \\, and how many { } each needs."""
    found: dict[str, int] = {}
    for one in OWN_COMMAND.finditer(without_code(text)):
        found[one[1] or one[4]] = max(int(one[2] or 0) - bool(one[3]), 0)
    return found


def own_boxes(text: str) -> list[str]:
    """The names of its \\newtheorem's and \\newenvironment's."""
    return list(dict.fromkeys(OWN_BOX.findall(without_code(text))))


def open_environment(text: str, offset: int) -> str:
    """The \\begin{name} before the cursor that has no \\end{name}, the nearest one, or ""."""
    waiting: list[tuple[str, int]] = []
    for one in BEGIN_OR_END.finditer(without_code(text[:offset]) + "\n" + text[offset:]):
        if one[1] == "begin":
            waiting.append((one[2], one.start()))
        elif waiting and waiting[-1][0] == one[2]:
            waiting.pop()
    before = len(without_code(text[:offset]))
    return next((name for name, start in reversed(waiting) if start < before), "")


def footnotes(text: str) -> tuple[list[str], list[str]]:
    """The footnotes' marks: those that have their words ([^1]: ...), and those that don't yet."""
    marks: list[str] = []
    written: list[str] = []
    for line in without_code(text).split("\n"):
        for one in FOOTNOTE.finditer(line):
            (written if one[2] and not line[:one.start()].strip() else marks).append(one[1])
    return list(dict.fromkeys(written)), [mark for mark in dict.fromkeys(marks) if mark not in written]
