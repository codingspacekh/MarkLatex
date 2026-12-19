"""Exporters: ways to save a note as another kind of file.

This is the Strategy pattern. Every exporter has the same export() method, so the
presenter can use any of them without knowing which one it has. To add a new kind
of export, write one new class and add it to EXPORTERS. Nothing else changes.
"""
from markdown_notes.exporters.html_exporter import HtmlExporter
from markdown_notes.exporters.latex_exporter import LatexExporter
from markdown_notes.exporters.markdown_exporter import MarkdownExporter
from markdown_notes.exporters.pdf_exporter import PdfExporter

EXPORTERS = {
    "html": HtmlExporter(),
    "pdf": PdfExporter(),
    "md": MarkdownExporter(),
    "tex": LatexExporter(),
}
