"""Older versions of each note, so a mistake can be undone even after saving.

They live in a hidden folder inside the notes folder:
    notes/.history/Science homework/2026-12-19 10-42-05.md
Only the newest KEEP versions are kept, and at most one every GAP, otherwise
autosave would fill the list with versions a few seconds apart.
"""
import shutil
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from markdown_notes.models.note_store import NoteStore

FOLDER = ".history"
KEEP = 5
GAP = timedelta(minutes=5)
STAMP = "%Y-%m-%d %H-%M-%S"              # no ":" because Windows doesn't allow it in names


@dataclass(frozen=True)
class Version:
    saved_at: datetime
    path: Path

    @property
    def label(self) -> str:
        return f"{self.saved_at:%d %b %Y, %H:%M}"


class VersionHistory:
    def __init__(self, store: NoteStore) -> None:
        self.store = store                 # follows the store when it changes folder

    def folder_for(self, name: str) -> Path:
        return self.store.folder / FOLDER / name

    def versions(self, name: str) -> list[Version]:
        """Newest first."""
        found = []
        for path in self.folder_for(name).glob("*.md"):
            try:
                found.append(Version(datetime.strptime(path.stem, STAMP), path))
            except ValueError:
                continue                    # not one of ours
        return sorted(found, key=lambda version: version.saved_at, reverse=True)

    def keep(self, name: str, text: str, now: datetime | None = None) -> bool:
        """Keep text as a version of the note. Returns True if it was kept."""
        if not text.strip():
            return False                    # nothing worth keeping
        now = now or datetime.now()
        versions = self.versions(name)
        if versions and (now - versions[0].saved_at < GAP
                         or versions[0].path.read_text(encoding="utf-8") == text):
            return False
        folder = self.folder_for(name)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{now.strftime(STAMP)}.md").write_text(text, encoding="utf-8")
        for old in self.versions(name)[KEEP:]:          # throw away the oldest ones
            old.path.unlink()
        return True

    def read(self, version: Version) -> str:
        return version.path.read_text(encoding="utf-8")

    def rename(self, old: str, new: str) -> None:
        source, target = self.folder_for(old), self.folder_for(new)
        if not source.is_dir():
            return
        # A folder for the new name can be left over from a note deleted outside the app.
        # (When only upper/lower case changes, target is the same folder on Windows and macOS.)
        if target.exists() and old.casefold() != new.casefold():
            shutil.rmtree(target)
        source.rename(target)

    def delete(self, name: str) -> None:
        shutil.rmtree(self.folder_for(name), ignore_errors=True)
