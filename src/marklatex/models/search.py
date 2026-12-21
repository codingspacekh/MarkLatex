"""Finding a note by its name: the words typed, in any order, anywhere in the name.

    "khmer phys"   finds   "Khmer physics cheat sheet"
    "sheet"        finds   "Khmer physics cheat sheet", "Cheat sheet - Math" ...

Names that start with what was typed come first, then names with a word that starts
with it, then the rest; each group from A to Z.
"""
from collections.abc import Iterable
from datetime import datetime

from marklatex.models.note_store import NoteInfo


def find_notes(notes: Iterable[NoteInfo], query: str) -> list[NoteInfo]:
    """The notes whose names have every word of the query (any order, any case)."""
    words = query.casefold().split()
    if not words:
        return []
    found = [note for note in notes if all(word in note.name.casefold() for word in words)]
    return sorted(found, key=lambda note: (rank(note.name, words), note.name.casefold()))


def rank(name: str, words: list[str]) -> int:
    """0: the name starts with the first word; 1: a word of the name does; 2: the rest."""
    name = name.casefold()
    if name.startswith(words[0]):
        return 0
    if any(part.startswith(words[0]) for part in name.replace("-", " ").replace("_", " ").split()):
        return 1
    return 2


def edited(modified: datetime, now: datetime) -> str:
    """When a note was last changed, in a few words: "today", "yesterday", "3 Dec", "3 Dec 2025"."""
    days = (now.date() - modified.date()).days
    if days <= 0:
        return f"today, {modified:%H:%M}"
    if days == 1:
        return "yesterday"
    if modified.year == now.year:
        return f"{modified.day} {modified:%b}"
    return f"{modified.day} {modified:%b %Y}"
