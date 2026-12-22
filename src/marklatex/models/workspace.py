"""The notes that are open in tabs, and which one you are looking at.

The Workspace uses the Observer pattern: anything can subscribe() to it, and it calls
every subscriber when something happens ("opened", "changed", "closed", ...). The
workspace doesn't know who is listening, so it never needs to import a view.
"""
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from marklatex.markup.style_page import style_page


@dataclass
class Document:
    """One open note, or one .md file from outside the project, or one of the app's
    cheat sheets and samples (read_only: shown, never changed or saved)."""
    name: str                  # a note's name, or a file's full path: unique either way
    text: str                  # what is in the editor now
    saved_text: str            # what is in the file
    path: Path | None = None   # None for a note; where the file is for anything else
    previewing: bool = False   # its preview is shown: off when it opens (the Preview button)
    read_only: bool = False    # the app's own: a cheat sheet or a sample

    @property
    def is_file(self) -> bool:
        """True for a .md file opened from outside the notes folder."""
        return self.path is not None

    @property
    def is_style(self) -> bool:
        """True for a style file (school.style): not Markdown, but how notes look."""
        return self.path is not None and self.path.suffix.lower() == ".style"

    @property
    def page(self) -> str:
        """What its preview and its PDF show: its text, or for a style examples of what it does."""
        return style_page(self.text) if self.is_style else self.text

    @property
    def title(self) -> str:
        """What the tab shows: "Plan" for a note, "README.md" for a file, and
        "Cheat sheet - Math" for one of the app's."""
        if self.path is None:
            return self.name
        return self.path.stem if self.read_only else self.path.name

    @property
    def dirty(self) -> bool:
        """True when there are changes that are not saved yet."""
        return self.text != self.saved_text


# listener(event, document): event is "opened", "activated", "changed", "saved",
# "renamed" or "closed". document is None when "activated" leaves no tab open.
Listener = Callable[[str, Document | None], None]


class Workspace:
    def __init__(self) -> None:
        self.documents: list[Document] = []           # in tab order
        self.active: Document | None = None           # the Document on screen
        self._listeners: list[Listener] = []

    # ---------- the Observer part ----------
    def subscribe(self, listener: Listener) -> None:
        """listener(event, document) is called after every change."""
        self._listeners.append(listener)

    def _emit(self, event: str, document: Document | None) -> None:
        for listener in self._listeners:
            listener(event, document)

    # ---------- asking ----------
    def find(self, name: str | None) -> Document | None:
        for document in self.documents:
            if document.name == name:
                return document
        return None

    def dirty_documents(self) -> list[Document]:
        return [document for document in self.documents if document.dirty]

    # ---------- changing ----------
    def open(self, name: str, text: str, path: Path | None = None, read_only: bool = False,
             previewing: bool = False) -> None:
        """Open a note in a new tab, or just switch to it if it's already open
        (then text is not used: the tab may have changes that aren't saved yet).
        For a file from outside the project, give its path too."""
        document = self.find(name)
        if document is None:
            document = Document(name, text, text, path, previewing, read_only)
            self.documents.append(document)
            self._emit("opened", document)
        self.activate(name)

    def activate(self, name: str | None) -> None:
        self.active = self.find(name)
        self._emit("activated", self.active)

    def edit(self, text: str) -> None:
        """The user typed in the editor."""
        if self.active is None or self.active.read_only or text == self.active.text:
            return
        self.active.text = text
        self._emit("changed", self.active)

    def mark_saved(self, name: str) -> None:
        document = self.find(name)
        if document is None:
            return                          # closed in the meantime
        document.saved_text = document.text
        self._emit("saved", document)

    def rename(self, old: str, new: str, path: Path | None = None) -> None:
        """path: where a file is now (a note has none)."""
        document = self.find(old)
        if document:
            document.name = new
            document.path = path or document.path
            self._emit("renamed", document)

    def close(self, name: str) -> None:
        document = self.find(name)
        if document is None:
            return
        index = self.documents.index(document)
        self.documents.remove(document)
        self._emit("closed", document)
        if document is self.active:
            # show the tab next to it, like a web browser does
            neighbour = self.documents[min(index, len(self.documents) - 1)] if self.documents else None
            self.activate(neighbour.name if neighbour else None)

    def close_all(self) -> None:
        for document in list(self.documents):
            self.close(document.name)
