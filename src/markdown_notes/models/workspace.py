"""The notes that are open in tabs, and which one you are looking at.

The Workspace uses the Observer pattern: anything can subscribe() to it, and it calls
every subscriber when something happens ("opened", "changed", "closed", ...). The
workspace doesn't know who is listening, so it never needs to import a view.
"""
from dataclasses import dataclass


@dataclass
class Document:
    """One open note."""
    name: str
    text: str                  # what is in the editor now
    saved_text: str            # what is in the file

    @property
    def dirty(self):
        """True when there are changes that are not saved yet."""
        return self.text != self.saved_text


class Workspace:
    def __init__(self):
        self.documents = []    # in tab order
        self.active = None     # the Document on screen, or None
        self._listeners = []

    # ---------- the Observer part ----------
    def subscribe(self, listener):
        """listener(event, document) is called after every change."""
        self._listeners.append(listener)

    def _emit(self, event, document):
        for listener in self._listeners:
            listener(event, document)

    # ---------- asking ----------
    def find(self, name):
        for document in self.documents:
            if document.name == name:
                return document
        return None

    def dirty_documents(self):
        return [document for document in self.documents if document.dirty]

    # ---------- changing ----------
    def open(self, name, text):
        """Open a note in a new tab, or just switch to it if it's already open."""
        document = self.find(name)
        if document is None:
            document = Document(name, text, text)
            self.documents.append(document)
            self._emit("opened", document)
        self.activate(name)

    def activate(self, name):
        self.active = self.find(name)
        self._emit("activated", self.active)

    def edit(self, text):
        """The user typed in the editor."""
        if self.active is None or text == self.active.text:
            return
        self.active.text = text
        self._emit("changed", self.active)

    def mark_saved(self, name):
        document = self.find(name)
        document.saved_text = document.text
        self._emit("saved", document)

    def rename(self, old, new):
        document = self.find(old)
        if document:
            document.name = new
            self._emit("renamed", document)

    def close(self, name):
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

    def close_all(self):
        for document in list(self.documents):
            self.close(document.name)
