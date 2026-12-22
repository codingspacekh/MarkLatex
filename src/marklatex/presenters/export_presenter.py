from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.markup.font_finder import missing_fonts
from marklatex.markup.note import read_note
from marklatex.markup.style_page import named_problems

MOST = 8                                       # problems in a style told at once
NEEDS_FILES = (".pdf", ".tex")                 # these put the fonts' files in: they must be found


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
            exporter.export(title, document.page, folder, path)
        except Exception as error:               # a PDF library can fail in many ways
            self.window.show_error(f"Couldn't export: {error}")
            return
        self.window.show_status(f"Exported {document.title} to {path}")
        if exporter.extension in NEEDS_FILES:
            self.tell_missing_fonts(document.page, folder)
        self.tell_style_problems(document, folder)

    def tell_style_problems(self, document, folder):
        """What the note's style (style: school) says that can't be read, or isn't there."""
        problems = read_note(document.page, document.name, Path(folder)).problems
        if document.is_style:
            problems = named_problems(problems, document.title)
        if problems:
            more = f"\n... and {len(problems) - MOST} more" if len(problems) > MOST else ""
            self.window.show_info("Style problems", "The note was exported, but some of its style was "
                                  "left out:\n\n" + "\n".join(problems[:MOST]) + more)

    def tell_missing_fonts(self, text, folder):
        """A font the note chooses (font: Moul) that isn't on the computer or in the
        notes' fonts folder: its words were written in the usual font instead."""
        missing = missing_fonts(text, folder)
        if missing:
            names = ", ".join(missing)
            self.window.show_info("Fonts not found",
                                  f"These fonts weren't found, so their words use the usual font: "
                                  f"{names}.\n\n"
                                  f"Install them, or put their .ttf files in {Path(folder) / 'fonts'}")
