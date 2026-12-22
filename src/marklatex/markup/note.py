"""A note, read once: its settings, its blocks, and what they decide for every export.

Each exporter (web page, PDF, LaTeX) used to split off the settings, parse the text
and work out the fonts by itself, a little differently each time. Now read_note()
does it, and the exporters only write what it found in their own way.
"""
import dataclasses
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from marklatex import assets
from marklatex.markup.front_matter import is_khmer_digits, note_title, split_front_matter
from marklatex.markup.khmer import has_khmer
from marklatex.markup.latex.includes import Find, has_includes, with_includes
from marklatex.markup.parser import FENCED_CODE, Block, every_block, in_words, parse_body, with_own_lengths
from marklatex.markup.styled_blocks import dress
from marklatex.markup.styles import Known, Sheet, read_sheet, with_styles


@dataclass(frozen=True)
class Note:
    text: str                    # all of it, as written
    title: str                   # title: in its settings, or its name
    settings: dict[str, str]     # the settings at its top
    body: str                    # the text under them
    blocks: list[Block]          # the body, parsed
    khmer: bool                  # Khmer in it, its header or footer, or its page numbers
    problems: tuple[str, ...] = ()   # what in its style (style: school) couldn't be read or found


def read_note(text: str, title: str, folder: Path | None = None) -> Note:
    """folder: the notes folder, where the notes it puts in (![[Chapter 1]]) and a .bib
    file it names are. title is the note's own name."""
    settings, body = split_front_matter(text)
    if folder is not None and has_includes(body):
        body = with_includes(body, notes_in(folder), (title.casefold(),))
    read = None if folder is None else files_in(folder)
    sheet, body = note_sheet(settings, body, read)         # style: school, or its ```style block
    problems = list(sheet.problems)
    if sheet.used or "{style" in body:
        body = in_words(lambda words: with_styles(words, sheet, problems), body)
    settings = sheet.under(with_own_lengths(settings, body))   # (\\setlength in the note)
    blocks = parse_body(settings, body, read)
    dress(blocks, sheet)
    titles = " ".join(block.title for block in every_block(blocks) if block.kind == "styled")
    khmer = has_khmer(body) or has_khmer(" ".join(settings.values()) + titles) or is_khmer_digits(settings)
    return Note(text, note_title(settings, title), settings, body, blocks, khmer,
                tuple(dict.fromkeys(problems)))


STYLES = ("{name}.style", "styles/{name}.style")          # where in the notes folder a style is


def note_sheet(settings: dict[str, str], body: str, read: Callable[[str], str | None] | None
               ) -> tuple[Sheet, str]:
    """The styles a note asks for: "style: school" (or several: "style: school, exam"), and the
    ```style blocks in it, which are taken out of it. Each goes over the ones before it. The note's
    heading-font: is over a style file's h1 { font: }, but not over one in the note itself."""
    sheet = Sheet()
    for name in filter(None, (part.strip() for part in settings.get("style", "").split(","))):
        sheet = style_called(name.removesuffix(".style"), read).over(sheet)
    sheet = sheet.without_what(settings)
    blocks, body = style_blocks(body)
    for block in blocks:
        sheet = read_sheet(block, "```style").over(sheet)
    return sheet.without_what({"list-indent": settings.get("list-indent", "")}), body


def style_blocks(body: str) -> tuple[list[str], str]:
    """What is in a note's ```style blocks, and the note without them. One inside a longer
    fence (````), or moved in, is an example: it stays."""
    if "```style" not in body:
        return [], body
    found: list[str] = []

    def take(block: re.Match[str]) -> str:
        first, _, rest = block[0].partition("\n")
        if first.rstrip() != "```style":
            return block[0]
        found.append(rest.rstrip("\n").rpartition("\n")[0])      # (without the closing fence)
        return ""
    body = re.sub(FENCED_CODE + r"\n?", take, body.replace("\r\n", "\n"), flags=re.MULTILINE | re.DOTALL)
    return found, body


def style_called(name: str, read: Callable[[str], str | None] | None) -> Sheet:
    """The style school: school.style in the notes folder (or its styles folder), or a note
    called school with ```style blocks in it, or one that comes with the app."""
    for place in STYLES if read else ():
        text = read(place.format(name=name)) if read else None
        if text is not None:
            return read_sheet(text, f"{name}.style")
    note = read(f"{name}.md") if read else None
    if note is not None and (blocks := style_blocks(note)[0]):
        return read_sheet("\n".join(blocks), f"the note {name}")
    own = assets.STYLES / f"{name}.style"
    if own.parent == assets.STYLES and own.is_file():
        return read_sheet(own.read_text(encoding="utf-8"), own.name)
    return Sheet(problems=[f'no style called "{name}": there is no {name}.style in the notes folder'],
                 used=True)


def is_style_note(text: str) -> bool:
    """True if other notes can ask for this one as their style: it has a ```style block."""
    return bool(style_blocks(text)[0])


def known_styles(text: str, folder: Path | None, notes: Iterable[tuple[str, str]] = ()) -> Known:
    """What a note's style: can ask for (the .style files next to it, those of the other notes,
    (name, text), that have a style in them, and the app's own), and the names its styles have."""
    settings, body = split_front_matter(text)
    sheet, _ = note_sheet(settings, body, files_in(folder) if folder else None)
    try:
        files = [path.stem for place in ((folder, folder / "styles") if folder else ())
                 for path in place.glob("*.style")]
    except OSError:
        files = []
    own = sorted(path.stem for path in assets.STYLES.glob("*.style"))
    others = [name for name, words in notes if is_style_note(words)]
    return Known(tuple(dict.fromkeys([*sorted(files), *others, *own])), tuple(sheet.names()))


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
        """The fonts to look along for a letter, the way a browser does (text first; but a font
        with only Khmer letters before one that has them too)."""
        if self.split and self.khmer in assets.NO_LATIN:
            return [self.khmer, self.text]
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
    if text in assets.NO_LATIN:                             # font: Siemreap: only its Khmer letters
        text, letters = "", text
    if text:
        return NoteFonts(text, text, letters, split=True, chosen=True)
    if letters in assets.NO_LATIN:
        return NoteFonts(assets.KHMER, assets.KHMER, letters, split=True, chosen=True)
    return NoteFonts(letters, letters, letters)
