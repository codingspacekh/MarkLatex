"""#tags and [[links]]: which notes have which tag, and which notes link to which.

    "Read this for #school, see [[Science homework]]"
        tags_in(...)  -> {"school"}
        links_in(...) -> ["Science homework"]
"""
import re
from collections import defaultdict
from functools import lru_cache

from markdown_notes.markup import parser
from markdown_notes.models.note_store import NoteError

# The same patterns the parser uses. Each has one group: the tag or the note name.
TAG = re.compile(parser.TAG)
WIKILINK = re.compile(parser.WIKILINK)


def tags_in(text):
    """Tags are not case sensitive: #School and #school are the same tag."""
    return {tag.casefold() for tag in TAG.findall(text)}


def links_in(text):
    return [name.strip() for name in WIKILINK.findall(text)]


@lru_cache(maxsize=10_000)
def tags_and_links(text):
    """Both at once, remembered for each text: the index is built again after every
    save, but only the notes that changed need looking through again."""
    return frozenset(tags_in(text)), tuple(links_in(text))


def current_texts(store, workspace):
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

    def __init__(self, notes):
        self.tags = defaultdict(set)                 # tag -> names of notes with it
        self.links_to = defaultdict(set)             # name -> names of notes linking to it
        for name, text in notes:
            tags, links = tags_and_links(text)
            for tag in tags:
                self.tags[tag].add(name)
            for target in links:
                self.links_to[target.casefold()].add(name)

    def tag_counts(self):
        """[("school", 2), ("science", 1), ...] sorted by tag."""
        return sorted((tag, len(names)) for tag, names in self.tags.items())

    def notes_with_tag(self, tag):
        return self.tags.get(tag, set())

    def backlinks(self, name):
        """The notes that link to this one, sorted."""
        return sorted(self.links_to.get(name.casefold(), set()) - {name}, key=str.casefold)
