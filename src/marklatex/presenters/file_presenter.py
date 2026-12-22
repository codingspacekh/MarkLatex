import re
from pathlib import Path

from marklatex.config import short_path
from marklatex.markup.latex.importer import from_latex
from marklatex.models.latex_files import LatexFiles, read_latex
from marklatex.models.note_store import NO_PROJECT, NoteError, check_name, read_text_file

LATEX = (".tex", ".ltx")
MOST_LEFT = 8                          # lines of what to check, in the message after an import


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
        if path.suffix.lower() in LATEX and self.store.is_open and self.window.confirm(
                f"“{path.name}” is a LaTeX file. Make a note of it in this project? "
                "(The LaTeX file stays as it is.)", "Import"):
            self.import_path(path)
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

    def import_latex(self):
        """File ▸ Import LaTeX…: ask which file, then make a note of it."""
        if not self.store.is_open:
            self.window.show_error(NO_PROJECT)
            return
        path = self.window.ask_latex_file()
        if path:
            self.import_path(Path(path).expanduser().resolve())

    def import_path(self, path):
        """A LaTeX file as a new note, its pictures copied into the project; then what to check.
        The LaTeX file, and the notes already there, stay as they are."""
        try:
            made = from_latex(read_latex(path), LatexFiles(path.parent, self.store))
            name = self.store.unique_name(check_name(re.sub(r'[\\/:*?"<>|#\[\]]+', " ", path.stem)))
            self.store.create(name, made.text)
        except (NoteError, OSError) as error:
            self.window.show_error(f"“{path.name}” could not be imported. {error}")
            return
        self.notes.refresh()
        self.notes.open(name)
        self.window.show_status(f"Imported {path.name}")
        if made.left:
            lines = [f"• {line}" for line in made.left[:MOST_LEFT]]
            if len(made.left) > MOST_LEFT:
                lines.append(f"… and {len(made.left) - MOST_LEFT} more.")
            self.window.show_info(f"“{name}” is ready. Please check:", "\n\n".join(lines))
