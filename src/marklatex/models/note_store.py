"""The notes folder. Every other part of the app reads and writes notes through this class.

This is the Repository pattern: one class knows where notes are kept and how. If notes
moved into a database one day, only this file would change.
"""
import os
import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

EXTENSION = ".md"
STYLE = ".style"                       # how notes look: school.style, for "style: school"
STYLES = "styles"                      # they can be in notes/styles/ too
IMAGES = "images"                      # pictures are copied into notes/images/
BAD_CHARACTERS = '/\\:*?"<>|'          # not allowed in file names on Windows
MAX_NAME = 60
NO_PROJECT = "Open a project first, or make a new one (File ▸ New Project…)."
# A picture's file name goes into the note as ![alt](images/name.png), and a space or a
# bracket would end that address too early. So anything but letters, digits, . - _ becomes "-".
UNSAFE_IN_ADDRESS = re.compile(r"[^\w.-]+")


class NoteError(Exception):
    """Something that went wrong with a note. The message is safe to show the user."""


@dataclass(frozen=True)
class NoteInfo:
    """What the sidebar needs to know about one note."""
    name: str                          # "Shopping list", without .md
    modified: datetime


@dataclass(frozen=True)
class StyleInfo:
    """A style in the sidebar: a school.style file, or a note other notes use as their style."""
    name: str                          # what style: asks for: "school"
    path: Path | None = None           # the file; None for a note

    @property
    def key(self) -> str:
        """Its tab's name (see Document.name)."""
        return self.name if self.path is None else str(self.path)

    @property
    def label(self) -> str:
        return self.name if self.path is None else self.path.name


class NoteStore:
    def __init__(self, folder: str | Path) -> None:
        # path -> (stamp, text). The sidebar, search and backlinks read every note, often:
        # this way a file is only read again after it changes, by this app or another one.
        self._texts: dict[Path, tuple[tuple[int, int, int], str]] = {}
        self.use_folder(folder)

    @classmethod
    def closed(cls) -> "NoteStore":
        """A store with no project open: no notes, and nothing can be written."""
        store = cls.__new__(cls)
        store._texts, store.folder, store.is_open = {}, Path.home(), False
        return store

    def use_folder(self, folder: str | Path) -> None:
        """Work with a different folder (it is made if it doesn't exist).
        If it can't be made, OSError is raised and the store keeps its old folder."""
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        self.folder = folder
        self.is_open = True
        self._texts.clear()

    def close(self) -> None:
        """No project open any more (the folder is left as it is)."""
        self.is_open = False
        self._texts.clear()

    def check_open(self) -> None:
        if not self.is_open:
            raise NoteError(NO_PROJECT)

    def path_for(self, name: str) -> Path:
        return self.folder / f"{name}{EXTENSION}"

    def list_notes(self) -> list[NoteInfo]:
        """Every .md file in the folder, sorted by name (A and a together)."""
        if not self.is_open:
            return []
        notes = [NoteInfo(path.stem, datetime.fromtimestamp(path.stat().st_mtime))
                 for path in self.folder.glob(f"*{EXTENSION}") if path.is_file()]
        return sorted(notes, key=lambda note: note.name.casefold())

    def exists(self, name: str) -> bool:
        return self.path_for(name).is_file()

    def find_name(self, name: str) -> str | None:
        """The real name of a note, ignoring upper/lower case, or None.
        [[science homework]] should still find "Science homework"."""
        for note in self.list_notes():
            if note.name.casefold() == name.casefold():
                return note.name
        return None

    def is_taken(self, name: str, ignore: str | None = None) -> bool:
        """True if another note has this name. "apple" and "Apple" count as the same,
        because Windows and macOS treat them as the same file."""
        return any(note.name.casefold() == name.casefold() and note.name != ignore
                   for note in self.list_notes())

    def read(self, name: str) -> str:
        """The note's text. Anything that goes wrong becomes a NoteError, so one bad
        file can't stop the sidebar, search or backlinks from reading all the others."""
        self.check_open()
        path = self.path_for(name)
        try:
            stamp = file_stamp(path)
        except FileNotFoundError:
            raise NoteError(f'There is no note called "{name}".') from None
        except OSError as error:
            raise NoteError(f'Couldn\'t read "{name}": {error.strerror}') from None
        cached = self._texts.get(path)
        if cached is not None and cached[0] == stamp:
            return cached[1]                          # not changed since we last read it
        text = read_text_file(path, name)
        self._texts[path] = (stamp, text)
        return text

    def write(self, name: str, text: str) -> None:
        self.check_open()
        path = self.path_for(name)
        write_text_file(path, text)
        self._texts[path] = (file_stamp(path), text)

    def contains(self, path: str | Path) -> bool:
        """True if path is one of the notes in the folder, like notes/Welcome.md."""
        path = Path(path).resolve()
        return self.is_open and path.suffix == EXTENSION and path.parent == self.folder.resolve()

    def create(self, name: str, text: str = "") -> str:
        name = check_name(name)
        if self.is_taken(name):
            raise NoteError(f'There is already a note called "{name}".')
        self.write(name, text)
        return name

    def rename(self, old: str, new: str) -> str:
        new = check_name(new)
        if new == old:
            return new
        if self.is_taken(new, ignore=old):           # "notes" -> "Notes" is fine
            raise NoteError(f'There is already a note called "{new}".')
        try:
            os.replace(self.path_for(old), self.path_for(new))
        except FileNotFoundError:                     # deleted outside the app
            raise NoteError(f'There is no note called "{old}".') from None
        self._texts.pop(self.path_for(old), None)
        return new

    def delete(self, name: str) -> None:
        self._texts.pop(self.path_for(name), None)
        try:
            self.path_for(name).unlink()
        except FileNotFoundError:
            raise NoteError(f'There is no note called "{name}".') from None

    # ---------- style files ----------
    def list_styles(self) -> list[StyleInfo]:
        """The .style files in the folder and its styles folder, sorted by name."""
        if not self.is_open:
            return []
        folder = self.folder.resolve()
        found = [StyleInfo(path.stem, path) for place in (folder, folder / STYLES)
                 for path in place.glob(f"*{STYLE}") if path.is_file()]
        return sorted(found, key=lambda style: style.name.casefold())

    def has_style(self, path: str | Path | None) -> bool:
        """True if path is one of the project's own style files."""
        return path is not None and any(style.path == Path(path) for style in self.list_styles())

    def create_style(self, name: str, text: str) -> Path:
        self.check_open()
        path = self.folder.resolve() / f"{self.free_style_name(name)}{STYLE}"
        write_text_file(path, text)
        return path

    def rename_style(self, path: Path, new: str) -> Path:
        """Rename a style file, where it is. Returns its new path."""
        target = path.with_name(f"{self.free_style_name(new, ignore=path)}{STYLE}")
        try:
            os.replace(path, target)
        except FileNotFoundError:                     # deleted outside the app
            raise NoteError(f'There is no style called "{path.stem}".') from None
        return target

    def delete_style(self, path: Path) -> None:
        try:
            path.unlink()
        except FileNotFoundError:
            raise NoteError(f'There is no style called "{path.stem}".') from None

    def free_style_name(self, name: str, ignore: Path | None = None) -> str:
        """The name, tidied, or NoteError if a style can't have it."""
        name = check_name(name.strip().removesuffix(STYLE), "style")
        if "," in name:                               # "style: school, exam" asks for two
            raise NoteError("A style name can't contain a comma.")
        if any(style.name.casefold() == name.casefold() and style.path != ignore
               for style in self.list_styles()):
            raise NoteError(f'There is already a style called "{name}".')
        return name

    def add_image(self, source: str | Path) -> str:
        """Copy a picture into the images folder. Returns the path to write in the
        note, like "images/cat.png". A path inside the notes folder keeps working
        if you move the whole folder to another computer."""
        self.check_open()
        source = Path(source)
        folder = self.folder / IMAGES
        folder.mkdir(exist_ok=True)
        stem = UNSAFE_IN_ADDRESS.sub("-", source.stem).strip("-") or "picture"
        suffix = UNSAFE_IN_ADDRESS.sub("", source.suffix)     # "my cat (1).png" -> my-cat-1.png
        target = folder / f"{stem}{suffix}"
        number = 1
        while target.exists():                    # cat.png, cat-2.png, cat-3.png ...
            number += 1
            target = folder / f"{stem}-{number}{suffix}"
        shutil.copyfile(source, target)
        return f"{IMAGES}/{target.name}"

    def unique_name(self, base: str = "Untitled") -> str:
        """Untitled, Untitled 2, Untitled 3, ... whichever is free first."""
        name, number = base, 1
        while self.is_taken(name):
            number += 1
            name = f"{base} {number}"
        return name


def read_text_file(path: Path, name: str) -> str:
    """Read any text file: a note, or a .md file from somewhere else.
    Anything that goes wrong becomes a NoteError with a message for the user."""
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise NoteError(f'"{name}" isn\'t there any more.') from None
    except UnicodeDecodeError:
        # Not opened rather than opened with "?" for some letters: saving that would
        # change the file for good. (Another editor can save it as UTF-8.)
        raise NoteError(f'"{name}" isn\'t saved as UTF-8 text, so it can\'t be opened safely.') from None
    except OSError as error:                          # no permission, a folder called x.md ...
        raise NoteError(f'Couldn\'t read "{name}": {error.strerror}') from None


def write_text_file(path: Path, text: str) -> None:
    """Save safely: write a temporary file first, then swap it in.

    If the computer crashes halfway, the old file is still there in one piece.
    The new file gets the old one's permissions, so saving doesn't change who may read it.
    """
    temporary = path.with_name(f"{path.name}.tmp")
    try:
        temporary.write_text(text, encoding="utf-8")
        if path.exists():
            shutil.copymode(path, temporary)
        os.replace(temporary, path)                   # one quick step, never half-done
    except OSError:
        temporary.unlink(missing_ok=True)             # don't leave a half-written file behind
        raise


def file_stamp(path: Path) -> tuple[int, int, int]:
    """Changes whenever the file does. ctime also changes when only its permissions do
    (on Windows it is the time the file was made, so there mtime and size do the work)."""
    stat = path.stat()
    return stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size


def check_name(name: str, what: str = "note") -> str:
    """Tidy the name of a note (or of what), or raise NoteError if it can't be a file name."""
    name = " ".join(name.split())                     # trim and squash spaces
    if not name:
        raise NoteError(f"Give the {what} a name.")
    if len(name) > MAX_NAME:
        raise NoteError(f"Keep the name under {MAX_NAME} characters.")
    bad = [c for c in BAD_CHARACTERS if c in name]
    if bad or name.startswith("."):
        raise NoteError(f"A {what} name can't contain {' '.join(BAD_CHARACTERS)} or start with a dot.")
    return name
