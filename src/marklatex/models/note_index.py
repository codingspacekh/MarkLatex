"""#tags and [[links]]: which notes have which tag, and which notes link to which.

    "Read this for #school, see [[Science homework]]"
        tags_in(...)  -> {"school"}
        links_in(...) -> ["Science homework"]
"""
import re
from collections import defaultdict
from collections.abc import Iterable, Iterator
from functools import lru_cache

from marklatex.markup import parser
from marklatex.markup.front_matter import split_front_matter
from marklatex.models.note_store import NoteError, NoteStore
from marklatex.models.workspace import Workspace

# The same patterns the parser uses. Each has one group: the tag or the note name.
TAG = re.compile(parser.TAG)
WIKILINK = re.compile(parser.WIKILINK)


def tags_in(text: str) -> set[str]:
    """Tags are not case sensitive: #School and #school are the same tag."""
    return {tag.casefold() for tag in TAG.findall(text)}


def links_in(text: str) -> list[str]:
    return [name.strip() for name in WIKILINK.findall(text)]


@lru_cache(maxsize=10_000)
def tags_and_links(text: str) -> tuple[frozenset[str], tuple[str, ...]]:
    """Both at once, remembered for each text: the index is built again after every
    save, but only the notes that changed need looking through again."""
    return frozenset(tags_in(text)), tuple(links_in(text))


@lru_cache(maxsize=10_000)
def styles_asked(text: str) -> tuple[str, ...]:
    """The styles a note asks for: "style: school, exam" at its top -> school, exam."""
    asked = split_front_matter(text)[0].get("style", "") if text.startswith("---") else ""
    return tuple(name for part in asked.split(",") if (name := part.strip().removesuffix(".style")))


def current_texts(store: NoteStore, workspace: Workspace) -> Iterator[tuple[str, str]]:
    """(name, text) for every note. An open tab may have newer text than its file,
    so we use the tab's text for those."""
    for info in store.list_notes():
        document = workspace.find(info.name)
        if document is not None:
            yield info.name, document.text
        else:
            try:
                yield info.name, store.read(info.name)
            except NoteError:
                continue                            # deleted while we looked, or unreadable


class NoteIndex:
    """Built from (name, text) pairs. Answers questions about tags and links."""

    def __init__(self, notes: Iterable[tuple[str, str]]) -> None:
        self.tags: defaultdict[str, set[str]] = defaultdict(set)      # tag -> notes with it
        self.links_to: defaultdict[str, set[str]] = defaultdict(set)  # name -> notes linking to it
        self.asking: defaultdict[str, set[str]] = defaultdict(set)    # style -> notes asking for it
        for name, text in notes:
            tags, links = tags_and_links(text)
            for style in styles_asked(text):
                self.asking[style.casefold()].add(name)
            for tag in tags:
                self.tags[tag].add(name)
            for target in links:
                self.links_to[target.casefold()].add(name)

    def tag_counts(self) -> list[tuple[str, int]]:
        """[("school", 2), ("science", 1), ...] sorted by tag."""
        return sorted((tag, len(names)) for tag, names in self.tags.items())

    def notes_with_tag(self, tag: str) -> set[str]:
        return self.tags.get(tag, set())

    def notes_with_style(self, style: str) -> set[str]:
        """The notes that ask for it, with style: at their top."""
        return self.asking.get(style.casefold(), set())

    def backlinks(self, name: str) -> list[str]:
        """The notes that link to this one, sorted."""
        return sorted(self.links_to.get(name.casefold(), set()) - {name}, key=str.casefold)
