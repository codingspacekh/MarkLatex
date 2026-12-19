import shutil
from pathlib import Path

from markdown_notes.exporters.base import Exporter
from markdown_notes.markup.note import Note
from markdown_notes.markup.parser import is_web_address, spans_of
from markdown_notes.models.note_store import write_text_file


class MarkdownExporter(Exporter):
    """Saves the note as a .md file anywhere you like, for another app or computer.

    A note's pictures are at addresses like "images/cat.png", next to the note. So
    they are copied next to the new file too, into its own images/ folder: then the
    file shows its pictures wherever it goes.
    """

    label = "Markdown file"
    extension = ".md"

    def write(self, note: Note, notes_folder: Path, path: Path) -> None:
        write_text_file(path, note.text)
        for span in spans_of(note.blocks, "image"):
            if not is_web_address(span.target):
                copy_picture(notes_folder / span.target, path.parent / span.target)


def copy_picture(source: Path, target: Path) -> None:
    """Copy one picture, unless it is missing or already there."""
    if not source.is_file() or target.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
