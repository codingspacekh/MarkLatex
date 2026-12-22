from marklatex.models.history import GAP


class HistoryPresenter:
    """The History window: look at older versions of the open note and bring one back."""

    def __init__(self, history, workspace, editor, window):
        self.history = history
        self.workspace = workspace
        self.editor = editor                 # the EditorPresenter puts the text back
        self.window = window
        self.document = None                 # the note the History window is about

    def show(self):
        document = self.workspace.active
        if document is None:
            self.window.show_error("Open a note first.")
            return
        if document.is_file:
            self.window.show_info("No older versions for files",
                                  "Older versions are kept for the notes of the project that is open.")
            return
        versions = self.history.versions(document.name)
        if not versions:
            minutes = int(GAP.total_seconds() // 60)
            self.window.show_info("No older versions yet",
                                  f"A version is kept when you save, at most one every {minutes} minutes.")
            return
        self.document = document
        self.window.show_history(document.name, versions, self)

    def text_of(self, version):
        try:
            return self.history.read(version)
        except OSError as error:                       # deleted or moved while we looked
            return f"(This version can't be read: {error.strerror})"

    def restore(self, version):
        """The History window doesn't block the main window, so another tab may be
        showing by now. Put the version back into its own note, not that one."""
        document = self.document
        if not any(open_document is document for open_document in self.workspace.documents):
            self.window.show_error("That note was closed, so this version can't be brought back.")
            return
        try:
            text = self.history.read(version)
        except OSError as error:
            self.window.show_error(f"Couldn't read that version: {error.strerror}")
            return
        self.workspace.activate(document.name)       # the name may have changed: the object hasn't
        self.editor.replace_text(text)
        self.window.show_status(f"Brought back the version from {version.label}")
