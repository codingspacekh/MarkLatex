"""The PDF export, in parts: style (sizes, colours) -> fonts -> page -> words ->
tables, margins -> blocks -> exporter. Each part uses only the ones before it."""
from marklatex.exporters.pdf.exporter import PdfExporter

__all__ = ["PdfExporter"]
