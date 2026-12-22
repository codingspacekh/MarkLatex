import re
from abc import ABC, abstractmethod
from collections.abc import Callable
from html import escape, unescape
from pathlib import Path

from marklatex.markup.note import Note, read_note
from marklatex.markup.parser import is_web_address

IMAGE_TAG = re.compile(r'<img alt="([^"]*)" src="([^"]+)"( style="[^"]*")? />')   # as html_renderer writes it


class Exporter(ABC):
    """What every exporter must have. ABC means you can't make a plain Exporter():
    only a subclass that fills in export()."""

    label = ""            # shown in the Save dialog, like "Web page"
    extension = ""        # like ".html"

    def export(self, title: str, text: str, notes_folder: str | Path, path: str | Path) -> None:
        """Turn the note's Markdown text into a file at path. The note is read once
        here (its settings, its blocks ...), and write() writes it: a "template method",
        the steps every exporter takes, with the last one each exporter's own."""
        self.write(read_note(text, title, Path(notes_folder)), Path(notes_folder), Path(path))

    @abstractmethod
    def write(self, note: Note, notes_folder: Path, path: Path) -> None:
        """Write the note into a file at path. Its pictures are next to notes_folder."""

    @staticmethod
    def fix_image_paths(html: str, notes_folder: str | Path,
                        change: Callable[[Path], str | None]) -> str:
        """A note says src="images/cat.png". That only works next to the notes folder,
        so change(full_path) decides what to write instead. If it gives back None,
        the picture is left out and its alt text is shown in [brackets]."""
        def replace(match: re.Match[str]) -> str:
            alt, src = match[1], match[2]
            if is_web_address(src):
                return match[0]                          # a web address: leave it alone
            # src is HTML here ("a&amp;b.png"): unescape it to get the real file name
            new_src = change(Path(notes_folder) / unescape(src))
            if new_src is None:
                return f"[{alt}]"
            return f'<img alt="{alt}" src="{escape(new_src)}"{match[3] or ""} />'
        return IMAGE_TAG.sub(replace, html)
