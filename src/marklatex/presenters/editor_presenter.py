from datetime import datetime
from pathlib import Path

from marklatex.config import short_path
from marklatex.markup.format import COMMANDS, insert_image, set_setting
from marklatex.markup.highlighter import find_spans, style_spans
from marklatex.markup.note import files_in, known_styles
from marklatex.markup.note_words import Nearby, files_near
from marklatex.markup.stats import count_words, reading_minutes
from marklatex.markup.styles import Known
from marklatex.models.note_index import NoteIndex, current_texts
from marklatex.models.note_store import NO_PROJECT, NoteError, write_text_file
from marklatex.presenters.later import Later

AUTOSAVE_DELAY = 2000          # milliseconds after the last key press
COLOUR_DELAY = 120             # colours and word counts: after a short pause in typing


class EditorPresenter:
    """Connects the workspace (open notes) to the tab bar and the editor.

    The views tell it what the user did (typed, clicked a tab, pressed Ctrl+S).
    The workspace tells it what changed, and it updates the views to match.
    """

    def __init__(self, workspace, store, history, settings, tabs, editor, window):
        self.workspace = workspace
        self.store = store
        self.history = history
        self.settings = settings
        self.tabs = tabs
        self.editor = editor
        self.window = window
        self.autosaving = Later(window, AUTOSAVE_DELAY, self.autosave)
        self.colouring = Later(window, COLOUR_DELAY, self.show_colours)
        workspace.subscribe(self.on_workspace_event)

    # ---------- the workspace changed: update the views ----------
    def on_workspace_event(self, event, document):
        if event == "opened":
            self.tabs.add_tab(document.name, document.title)
        elif event == "activated":
            if document is None:
                self.tabs.select(None)
                self.editor.clear()
            else:
                self.tabs.select(document.name)
                self.editor.show_text(document.text)
                self.editor.set_read_only(document.read_only)
            self.window.show_read_only(document is not None and document.read_only, self.store.is_open)
            self.colouring.now()                       # a new tab: straight away
        elif event == "changed":
            self.tabs.set_dirty(document.name, document.dirty)
            self.colouring.start()                     # typing: once it stops for a moment
            self.restart_autosave_timer()
        elif event == "saved":
            self.tabs.set_dirty(document.name, False)
        elif event == "renamed":
            self.tabs.rebuild([(doc.name, doc.title) for doc in self.workspace.documents],
                              [doc.name for doc in self.workspace.dirty_documents()])
            self.tabs.select(self.workspace.active.name if self.workspace.active else None)
        elif event == "closed":
            self.tabs.remove_tab(document.name)
        self.update_title()

    def show_colours(self):
        """Colour the Markdown in the editor, and count the words."""
        document = self.workspace.active
        if document is not None:
            spans = style_spans if document.is_style else find_spans
            self.editor.show_highlights(spans(document.text))
        self.update_counts()

    def update_counts(self):
        document = self.workspace.active
        if document is None or document.is_style:      # (a style has no words to read)
            self.window.show_counts("")
            return
        words = count_words(document.text)
        self.window.show_counts(f"{words} words  ·  {reading_minutes(words)} min read")

    def update_title(self):
        document = self.workspace.active
        if document is None:
            self.window.show_title("", False)
        else:
            # a file shows its folder too: there may be several README.md files
            title = document.title
            if document.read_only:
                title += "  (read-only)"
            elif document.path:
                title += f"  ({short_path(document.path.parent)})"
            self.window.show_title(title, document.dirty)

    def known_styles(self):
        """The styles the note can ask for and use, for the editor's suggestions."""
        document = self.workspace.active
        if document is None:
            return Known()
        if document.path:
            return known_styles(document.text, document.path.parent)
        others = ((name, text) for name, text in current_texts(self.store, self.workspace)
                  if name != document.name)
        return known_styles(document.text, self.store.folder, others)

    def nearby(self):
        """The other notes, the pictures, the .bib files and the tags, for the editor's suggestions."""
        document = self.workspace.active
        if document is None or not (document.path or self.store.is_open):
            return Nearby()
        folder = document.path.parent if document.path else self.store.folder
        pictures, sources = files_near(folder)
        if document.path:                              # a file from somewhere else: what is beside it
            names, tags = sorted(path.stem for path in folder.glob("*.md") if path != document.path), []
        else:
            names = [note.name for note in self.store.list_notes() if note.name != document.name]
            others = ((name, text) for name, text in current_texts(self.store, self.workspace)
                      if name != document.name)
            tags = [tag for tag, _ in NoteIndex(others).tag_counts()]
        return Nearby(tuple(names), pictures, sources, tuple(tags), files_in(folder))

    def is_style(self):
        """True if a style file is on screen: the suggestions are a style's from its first line."""
        return self.workspace.active is not None and self.workspace.active.is_style

    def can_format(self):
        """Whether Markdown can be put in what is on screen (not in a style, or the app's own notes)."""
        document = self.workspace.active
        return document is not None and not document.read_only and not document.is_style

    # ---------- saving ----------
    def save_document(self, document):
        """Write one note (or file) to disk. Returns False if that went wrong."""
        if document.read_only:
            return True                     # the app's own: never written (nor changed)
        kept = True
        if document.path is None:           # older versions are kept for notes only
            try:
                self.history.keep(document.name, document.saved_text)   # what the file had before
            except OSError:
                kept = False                # the note itself matters more: save it anyway
        try:
            if document.path is None:
                self.store.write(document.name, document.text)
            else:
                write_text_file(document.path, document.text)           # back where it came from
        except OSError as error:
            self.window.show_error(f'Couldn\'t save "{document.title}": {error}')
            return False
        self.workspace.mark_saved(document.name)
        note = "" if kept else " (but couldn't keep the older version)"
        self.window.show_status(f"Saved {document.title} at {datetime.now():%H:%M}{note}")
        return True

    def save(self):
        """Ctrl+S"""
        if self.workspace.active and self.workspace.active.dirty:
            self.save_document(self.workspace.active)

    def restart_autosave_timer(self):
        """Debounce: every key press pushes the save back, so it happens only
        once you have stopped typing for AUTOSAVE_DELAY milliseconds."""
        if self.settings.autosave:
            self.autosaving.start()

    def autosave(self):
        if not self.settings.autosave:                 # switched off while we waited
            return
        for document in self.workspace.dirty_documents():
            self.save_document(document)

    # ---------- closing ----------
    def ready_to_close(self, documents):
        """Deal with unsaved changes before closing these notes.

        Returns True if it is fine to close them, False if the user pressed Cancel.
        """
        for document in documents:
            if not document.dirty:
                continue
            if self.settings.autosave:
                answer = "save"                        # autosave is on: just save it
            else:
                self.workspace.activate(document.name)  # show which note we're asking about
                answer = self.window.ask_save(document.title)
            if answer == "cancel":
                return False
            if answer == "save" and not self.save_document(document):
                return False                           # saving failed: don't lose the text
        return True

    def close_all(self):
        if not self.ready_to_close(list(self.workspace.documents)):
            return False
        self.workspace.close_all()
        return True

    def quit(self):
        """The window's X button."""
        if self.ready_to_close(list(self.workspace.documents)):
            self.window.close()

    # ---------- the user did something ----------
    def text_changed(self, text):
        self.workspace.edit(text)

    def tab_clicked(self, name):
        self.workspace.activate(name)

    def tab_close_clicked(self, name):
        document = self.workspace.find(name)
        if self.ready_to_close([document]):
            self.workspace.close(name)

    def close_active(self):
        """Ctrl+W"""
        if self.workspace.active:
            self.tab_close_clicked(self.workspace.active.name)

    def format(self, command):
        """Ctrl+B, Ctrl+I ... : run a formatting command on the selection."""
        if not self.can_format():
            return
        text, start, end = self.editor.get_selection()
        change = COMMANDS[command](text, start, end)
        self.editor.apply_change(change)     # the editor then reports the new text as usual

    def replace_text(self, text):
        """Put new text in the open note, as if it had been typed (used by Restore)."""
        self.workspace.edit(text)
        self.editor.show_text(text)
        self.colouring.now()

    def add_image(self):
        """The picture button: copy a picture into the project's images folder and link to it."""
        if not self.can_format():
            return
        if not self.store.is_open:
            self.window.show_error(NO_PROJECT)
            return
        path = self.window.ask_image()
        if not path:
            return
        try:
            src = self.store.add_image(path)
        except (NoteError, OSError) as error:
            self.window.show_error(f"Couldn't copy the picture: {error}")
            return
        text, start, end = self.editor.get_selection()
        self.editor.apply_change(insert_image(text, start, end, Path(path).stem, src))

    def add_logo(self):
        """The logo button: copy a picture into the project's images folder, and put it at the left
        of the PDF's header on every page (logo: images/... in the note's settings)."""
        if not self.can_format():
            return
        if not self.store.is_open:
            self.window.show_error(NO_PROJECT)
            return
        path = self.window.ask_image()
        if not path:
            return
        try:
            src = self.store.add_image(path)
        except (NoteError, OSError) as error:
            self.window.show_error(f"Couldn't copy the picture: {error}")
            return
        text, start, end = self.editor.get_selection()
        self.editor.apply_change(set_setting(text, start, end, "logo", src))
