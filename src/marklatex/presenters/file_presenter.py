from pathlib import Path

from marklatex.config import short_path
from marklatex.models.note_store import NoteError, read_text_file


class FilePresenter:
    """Opens any Markdown file on the computer, not only the notes in the notes folder.

    The file opens in a tab like a note. You can read it, edit it, and Ctrl+S (or
    autosave) writes it back where it came from: the EditorPresenter knows how.
    """

    def __init__(self, store, workspace, notes, window):
        self.store = store
        self.workspace = workspace
        self.notes = notes                     # the NotesPresenter opens files that are notes
        self.window = window

    def open_file(self):
        """The Open button and Ctrl+O: ask which file, then open it."""
        path = self.window.ask_markdown_file()
        if path:
            self.open_path(path)

    def open_path(self, path):
        """Open one file. Also used for files given on the command line:
            python -m marklatex ~/Desktop/plan.md
        """
        path = Path(path).expanduser().resolve()   # resolve(): a shortcut saves to the real file
        if self.store.contains(path):
            self.notes.open(path.stem)               # it's one of our notes: open it as a note
            return
        name = str(path)                             # the full path: never the name of a note
        if self.workspace.find(name) is None:
            try:
                text = read_text_file(path, path.name)
            except NoteError as error:
                self.window.show_error(str(error))
                return
            self.workspace.open(name, text, path)
        else:
            self.workspace.activate(name)            # already open: keep what is in the tab
        self.window.show_status(f"Opened {path.name}  ·  {short_path(path.parent)}")
