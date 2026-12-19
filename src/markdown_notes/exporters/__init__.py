"""Exporters: ways to save a note as another kind of file.

This is the Strategy pattern. Every exporter has the same export() method, so the
presenter can use any of them without knowing which one it has. To add a new kind
of export, write one new class and add it to EXPORTERS. Nothing else changes.

Each one is loaded the first time it is used (LoadedLater): the PDF library takes
half a second to load, and the app shouldn't wait for it when it opens.
"""
import importlib


class LoadedLater:
    """Stands in for an exporter until it is first used, then loads it and passes
    everything on to it (a "lazy proxy")."""

    def __init__(self, module, name):
        self.module, self.name = module, name
        self.loaded = None

    def load(self):
        """The real exporter (loaded the first time)."""
        if self.loaded is None:
            self.loaded = getattr(importlib.import_module(self.module), self.name)()
        return self.loaded

    def __getattr__(self, attribute):            # (only for what this class doesn't have)
        return getattr(self.load(), attribute)


EXPORTERS = {
    "html": LoadedLater("markdown_notes.exporters.html_exporter", "HtmlExporter"),
    "pdf": LoadedLater("markdown_notes.exporters.pdf.exporter", "PdfExporter"),
    "md": LoadedLater("markdown_notes.exporters.markdown_exporter", "MarkdownExporter"),
    "tex": LoadedLater("markdown_notes.exporters.latex_exporter", "LatexExporter"),
}
