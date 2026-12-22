"""A note, read once: its settings, its blocks, and what they decide for every export.

Each exporter (web page, PDF, LaTeX) used to split off the settings, parse the text
and work out the fonts by itself, a little differently each time. Now read_note()
does it, and the exporters only write what it found in their own way.
"""
import dataclasses
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from marklatex import assets
from marklatex.markup.front_matter import is_khmer_digits, note_title, split_front_matter
from marklatex.markup.khmer import has_khmer
from marklatex.markup.latex.includes import Find, has_includes, with_includes
from marklatex.markup.parser import Block, parse_body, with_own_lengths


@dataclass(frozen=True)
class Note:
    text: str                    # all of it, as written
    title: str                   # title: in its settings, or its name
    settings: dict[str, str]     # the settings at its top
    body: str                    # the text under them
    blocks: list[Block]          # the body, parsed
    khmer: bool                  # Khmer in it, its header or footer, or its page numbers


def read_note(text: str, title: str, folder: Path | None = None) -> Note:
    """folder: the notes folder, where the notes it puts in (![[Chapter 1]]) and a .bib
    file it names are. title is the note's own name."""
    settings, body = split_front_matter(text)
    if folder is not None and has_includes(body):
        body = with_includes(body, notes_in(folder), (title.casefold(),))
    settings = with_own_lengths(settings, body)            # (\\setlength in the note)
    khmer = has_khmer(body) or has_khmer(" ".join(settings.values())) or is_khmer_digits(settings)
    read = None if folder is None else files_in(folder)
    return Note(text, note_title(settings, title), settings, body, parse_body(settings, body, read), khmer)


def notes_in(folder: Path) -> Find:
    """find(name): the note (or .tex file) called name in folder, as (its name, its
    text); upper or lower case alike, like [[links]]. None if there is none."""
    read = files_in(folder)

    def find(name: str) -> tuple[str, str] | None:
        tries = [name] if Path(name).suffix.lower() in (".md", ".tex", ".txt") else \
            [name + ".md", name + ".tex", name]
        wanted = [Path(candidate).name.casefold() for candidate in tries]
        place = (folder / name).parent
        names = {}
        try:                                           # its name as the folder has it
            inside = ".." not in Path(name).parts and place.resolve().is_relative_to(folder.resolve())
            if inside and place.is_dir():
                names = {path.name.casefold(): path for path in place.iterdir()}
        except OSError:
            pass
        for candidate, key in zip(tries, wanted, strict=True):
            path = names.get(key)
            text = read(str(place.relative_to(folder) / path.name)) if path else read(candidate)
            if text is not None:
                return (path.stem if path else Path(candidate).stem), text
        return None
    return find


def files_in(folder: Path) -> Callable[[str], str | None]:
    """read(name): the text of the file called name in folder, or None (no such file, or
    one outside it)."""
    def read(name: str) -> str | None:
        path = (folder / name).resolve()
        if not path.is_relative_to(folder.resolve()) or not path.is_file():
            return None
        try:
            return path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            return None
    return read


@dataclass(frozen=True)
class NoteFonts:
    """The fonts a note is written in, by name: "Source Sans 3", "Georgia" ..."""
    text: str                    # its words
    heading: str                 # its headings (in bold)
    khmer: str                   # its Khmer letters, when they have a font of their own (split)
    split: bool = False          # True: Khmer letters in khmer, the others in text
    chosen: bool = False         # True: the note chose text (font:); not one of the app's
    own_heading: bool = False    # True: the headings have a font of their own (heading-font:)

    def names(self) -> list[str]:
        """The fonts to look along for a letter, the way a browser does (text first)."""
        return [self.text, self.khmer] if self.split else [self.text]

    def heading_names(self) -> list[str]:
        return [self.heading, self.khmer] if self.split or self.own_heading and self.khmer else [self.heading]


def note_fonts(settings: dict[str, str], khmer: bool,
               found: Callable[[str], bool] = lambda name: True) -> NoteFonts:
    """The rules for font: and khmer-font: (found(name) says if a font can be used;
    one that can't is left out, as if it wasn't set):
    - no settings: Source Sans 3 and Sora; a note in Khmer: Kantumruy Pro for all;
    - font: Georgia: the words and headings in Georgia. In a Khmer note, the Khmer
      letters keep their own font (split): Kantumruy Pro, or khmer-font:;
    - khmer-font: Moul alone, in a Khmer note: Moul for all, as Kantumruy Pro would be;
    - heading-font: Moul: the headings, Khmer or not, in Moul, whatever the others say.
    """
    chosen = words_fonts(settings, khmer, found)
    heading = settings.get("heading-font", "").strip()
    if heading and found(heading):
        return dataclasses.replace(chosen, heading=heading, own_heading=True)
    return chosen


def words_fonts(settings: dict[str, str], khmer: bool, found: Callable[[str], bool]) -> NoteFonts:
    """note_fonts, before heading-font:."""
    text = settings.get("font", "").strip()
    text = text if text and found(text) else ""
    if not khmer:
        return NoteFonts(text or assets.TEXT, text or assets.HEADING, "", chosen=bool(text))
    letters = settings.get("khmer-font", "").strip()
    letters = letters if letters and found(letters) else assets.KHMER
    if text:
        return NoteFonts(text, text, letters, split=True, chosen=True)
    return NoteFonts(letters, letters, letters)
