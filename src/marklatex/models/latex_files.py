"""The files next to a LaTeX file that is being imported: read, or copied into the project.
(What is done with them is markup/latex/importer.py's work.)"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from marklatex.models.note_store import IMAGES, NoteStore


def read_latex(path: Path) -> str:
    """A text file's words. An old LaTeX file is often not in UTF-8: then Windows's letters."""
    data = path.read_bytes()
    for encoding in ("utf-16", "utf-8-sig", "cp1252") if data[:2] in (b"\xff\xfe", b"\xfe\xff") \
            else ("utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1")


PIXELS = 1600                          # how wide (or high) a PDF picture is drawn
MOST_SECONDS = 8                       # a damaged PDF can keep Quick Look waiting


def pdf_as_png(source: Path, folder: Path) -> Path | None:
    """The first page of a PDF as a PNG in this folder: by Quick Look on a Mac, or by Poppler's
    pdftoppm, which many have who have LaTeX."""
    if sys.platform == "darwin":
        command = ["/usr/bin/qlmanage", "-t", "-s", str(PIXELS), "-o", str(folder), str(source)]
    elif program := shutil.which("pdftoppm"):
        command = [program, "-png", "-singlefile", "-scale-to", str(PIXELS), str(source),
                   str(folder / "page")]
    else:
        return None
    try:
        subprocess.run(command, capture_output=True, timeout=MOST_SECONDS, check=True)
    except (OSError, subprocess.SubprocessError):
        return None
    return next(iter(folder.glob("*.png")), None)


def pdf_width(data: bytes) -> float:
    """How wide a PDF's page is (cm), 0 if it can't be told."""
    box = re.search(rb"/(?:CropBox|MediaBox)\s*\[\s*(-?[\d.]+)\s+-?[\d.]+\s+(-?[\d.]+)", data)
    return max(0.0, float(box[2]) - float(box[1])) / 72 * 2.54 if box else 0.0


class LatexFiles:
    """Implements importer.Files: the files in the LaTeX file's folder, for one note store."""

    def __init__(self, folder: Path, store: NoteStore):
        self.folder, self.store = folder, store
        self.can_draw = True                               # till a PDF can't be drawn: one wait is enough

    def has(self, name: str) -> bool:
        try:
            return (self.folder / name).is_file()
        except (OSError, ValueError):                      # not a name a file can have
            return False

    def read(self, name: str) -> str | None:
        try:
            return read_latex(self.folder / name) if self.has(name) else None
        except OSError:
            return None

    def add_picture(self, name: str) -> str:
        """The picture in the project's images folder; one that is there already isn't copied again."""
        return self.picture_in(self.folder / name)

    def add_drawing(self, name: str) -> tuple[str, float] | None:
        """A PDF picture as a PNG in the images folder, and its own width (cm; 0: not known).
        None if this computer has nothing to draw it with."""
        source = self.folder / name
        if source.suffix.lower() != ".pdf" or not self.can_draw:
            return None
        if b"%%EOF" not in source.read_bytes()[-2048:]:    # cut off
            return None
        with tempfile.TemporaryDirectory() as folder:
            drawn = pdf_as_png(source, Path(folder))
            if drawn is None:
                self.can_draw = False
                return None
            named = drawn.with_name(source.stem + ".png")
            return self.picture_in(drawn.replace(named)), pdf_width(source.read_bytes())

    def picture_in(self, source: Path) -> str:
        images = self.store.folder / IMAGES
        if images.is_dir():
            data = source.read_bytes()
            for there in sorted(images.glob("*" + source.suffix)):
                if there.stat().st_size == len(data) and there.read_bytes() == data:
                    return f"{IMAGES}/{there.name}"
        return self.store.add_image(source)

    def add_bibliography(self, name: str) -> str:
        """The .bib file next to the notes, under a free name (refs-2.bib) if that one is another's."""
        source = self.folder / name
        target, number = self.store.folder / source.name, 1
        while target.exists() and target.read_bytes() != source.read_bytes():
            number += 1
            target = target.with_name(f"{source.stem}-{number}{source.suffix}")
        if not target.exists():
            shutil.copyfile(source, target)
        return target.name
