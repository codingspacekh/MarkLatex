from markdown_notes.exporters import EXPORTERS


class ExportPresenter:
    """Saves the open note as a web page or a PDF."""

    def __init__(self, workspace, store, window, exporters=EXPORTERS):
        self.workspace = workspace
        self.store = store
        self.window = window
        self.exporters = exporters

    def export(self, kind):
        document = self.workspace.active
        if document is None:
            self.window.show_error("Open a note to export first.")
            return
        exporter = self.exporters[kind]          # the strategy: which one doesn't matter below
        title = document.path.stem if document.path else document.name
        folder = document.path.parent if document.path else self.store.folder   # where its pictures are
        path = self.window.ask_export_path(title, exporter.label, exporter.extension)
        if not path:
            return
        try:
            exporter.export(title, document.text, folder, path)
        except Exception as error:               # a PDF library can fail in many ways
            self.window.show_error(f"Couldn't export: {error}")
            return
        self.window.show_status(f"Exported {document.title} to {path}")
