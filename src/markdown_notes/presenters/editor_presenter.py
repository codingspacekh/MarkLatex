from datetime import datetime
from pathlib import Path

from markdown_notes.markup.format import COMMANDS, insert_image
from markdown_notes.markup.highlighter import find_spans
from markdown_notes.markup.stats import count_words, reading_minutes

AUTOSAVE_DELAY = 2000          # milliseconds after the last key press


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
        self.autosave_job = None
        workspace.subscribe(self.on_workspace_event)

    # ---------- the workspace changed: update the views ----------
    def on_workspace_event(self, event, document):
        if event == "opened":
            self.tabs.add_tab(document.name)
        elif event == "activated":
            if document is None:
                self.tabs.select(None)
                self.editor.clear()
            else:
                self.tabs.select(document.name)
                self.editor.show_text(document.text)
                self.editor.show_highlights(find_spans(document.text))
            self.update_counts()
        elif event == "changed":
            self.tabs.set_dirty(document.name, document.dirty)
            self.editor.show_highlights(find_spans(document.text))
            self.update_counts()
            self.restart_autosave_timer()
        elif event == "saved":
            self.tabs.set_dirty(document.name, False)
        elif event == "renamed":
            self.tabs.rebuild([doc.name for doc in self.workspace.documents],
                              [doc.name for doc in self.workspace.dirty_documents()])
            self.tabs.select(self.workspace.active.name if self.workspace.active else None)
        elif event == "closed":
            self.tabs.remove_tab(document.name)
        self.update_title()

    def update_counts(self):
        document = self.workspace.active
        if document is None:
            self.window.show_counts("")
            return
        words = count_words(document.text)
        self.window.show_counts(f"{words} words  ·  {reading_minutes(words)} min read")

    def update_title(self):
        document = self.workspace.active
        if document is None:
            self.window.show_title("", False)
        else:
            self.window.show_title(document.name, document.dirty)

    # ---------- saving ----------
    def save_document(self, document):
        """Write one note to its file. Returns False if that went wrong."""
        try:
            self.history.keep(document.name, document.saved_text)   # what the file had before
            kept = True
        except OSError:
            kept = False                    # the note itself matters more: save it anyway
        try:
            self.store.write(document.name, document.text)
        except OSError as error:
            self.window.show_error(f'Couldn\'t save "{document.name}": {error}')
            return False
        self.workspace.mark_saved(document.name)
        note = "" if kept else " (but couldn't keep the older version)"
        self.window.show_status(f"Saved {document.name} at {datetime.now():%H:%M}{note}")
        return True

    def save(self):
        """Ctrl+S"""
        if self.workspace.active and self.workspace.active.dirty:
            self.save_document(self.workspace.active)

    def restart_autosave_timer(self):
        """Debounce: every key press pushes the save back, so it happens only
        once you have stopped typing for AUTOSAVE_DELAY milliseconds."""
        if not self.settings.autosave:
            return
        if self.autosave_job is not None:
            self.window.cancel(self.autosave_job)
        self.autosave_job = self.window.schedule(AUTOSAVE_DELAY, self.autosave)

    def autosave(self):
        self.autosave_job = None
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
                answer = self.window.ask_save(document.name)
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
        if self.workspace.active is None:
            return
        text, start, end = self.editor.get_selection()
        change = COMMANDS[command](text, start, end)
        self.editor.apply_change(change)     # the editor then reports the new text as usual

    def replace_text(self, text):
        """Put new text in the open note, as if it had been typed (used by Restore)."""
        self.workspace.edit(text)
        self.editor.show_text(text)
        self.editor.show_highlights(find_spans(text))

    def add_image(self):
        """The picture button: copy a picture into the notes folder and link to it."""
        if self.workspace.active is None:
            return
        path = self.window.ask_image()
        if not path:
            return
        try:
            src = self.store.add_image(path)
        except OSError as error:
            self.window.show_error(f"Couldn't copy the picture: {error}")
            return
        text, start, end = self.editor.get_selection()
        self.editor.apply_change(insert_image(text, start, end, Path(path).stem, src))
