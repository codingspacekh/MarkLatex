"""A note, read once: its settings, its blocks, and what they decide for every export.

Each exporter (web page, PDF, LaTeX) used to split off the settings, parse the text
and work out the fonts by itself, a little differently each time. Now read_note()
does it, and the exporters only write what it found in their own way.
"""
from collections.abc import Callable
from dataclasses import dataclass

from markdown_notes import assets
from markdown_notes.markup.front_matter import is_khmer_digits, note_title, split_front_matter
from markdown_notes.markup.khmer import has_khmer
from markdown_notes.markup.parser import Block, parse_body


@dataclass(frozen=True)
class Note:
    text: str                    # all of it, as written
    title: str                   # title: in its settings, or its name
    settings: dict[str, str]     # the settings at its top
    body: str                    # the text under them
    blocks: list[Block]          # the body, parsed
    khmer: bool                  # Khmer in it, its header or footer, or its page numbers


def read_note(text: str, title: str) -> Note:
    settings, body = split_front_matter(text)
    khmer = has_khmer(body) or has_khmer(" ".join(settings.values())) or is_khmer_digits(settings)
    return Note(text, note_title(settings, title), settings, body, parse_body(settings, body), khmer)


@dataclass(frozen=True)
class NoteFonts:
    """The fonts a note is written in, by name: "Source Sans 3", "Georgia" ..."""
    text: str                    # its words
    heading: str                 # its headings (in bold)
    khmer: str                   # its Khmer letters, when they have a font of their own (split)
    split: bool = False          # True: Khmer letters in khmer, the others in text
    chosen: bool = False         # True: the note chose text (font:); not one of the app's

    def names(self) -> list[str]:
        """The fonts to look along for a letter, the way a browser does (text first)."""
        return [self.text, self.khmer] if self.split else [self.text]

    def heading_names(self) -> list[str]:
        return [self.heading, self.khmer] if self.split else [self.heading]


def note_fonts(settings: dict[str, str], khmer: bool,
               found: Callable[[str], bool] = lambda name: True) -> NoteFonts:
    """The rules for font: and khmer-font: (found(name) says if a font can be used;
    one that can't is left out, as if it wasn't set):
    - no settings: Source Sans 3 and Sora; a note in Khmer: Kantumruy Pro for all;
    - font: Georgia: the words and headings in Georgia. In a Khmer note, the Khmer
      letters keep their own font (split): Kantumruy Pro, or khmer-font:;
    - khmer-font: Moul alone, in a Khmer note: Moul for all, as Kantumruy Pro would be.
    """
    text = settings.get("font", "").strip()
    text = text if text and found(text) else ""
    if not khmer:
        return NoteFonts(text or assets.TEXT, text or assets.HEADING, "", chosen=bool(text))
    letters = settings.get("khmer-font", "").strip()
    letters = letters if letters and found(letters) else assets.KHMER
    if text:
        return NoteFonts(text, text, letters, split=True, chosen=True)
    return NoteFonts(letters, letters, letters)
