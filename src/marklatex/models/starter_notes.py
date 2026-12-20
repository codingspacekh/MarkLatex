"""A few notes to start with, so the app isn't empty the first time it opens,
the cheat sheets: notes that show how to write text, formulas, drawings and documents,
and the samples: whole documents made with the app, to look at and copy from."""
from dataclasses import dataclass

from marklatex.assets import GUIDES, SAMPLES
from marklatex.markup.front_matter import split_front_matter
from marklatex.models.note_store import NoteStore

FIRST_GUIDE = "Cheat sheet - Markdown"     # the one the ? button opens

STARTER_NOTES = {
    "Welcome": """# Welcome to MarkLatex

Markdown is plain text with a few **simple marks** for formatting.
Your notes are ordinary *.md* files, so any editor can open them.

## Try these

- Put **two stars** around words to make them bold
- Use *one star* for italic
- Start a line with # for a heading
- Write `code` between back-ticks

> Tip: everything saves by itself a moment after you stop typing.

The **?** button opens the cheat sheets: [[Cheat sheet - Markdown]], [[Cheat sheet - Math]],
[[Cheat sheet - LaTeX in Markdown]], [[Cheat sheet - Chemistry]], [[Cheat sheet - Drawings]],
[[Cheat sheet - Graphs of functions]], [[Cheat sheet - Diagrams]], [[Cheat sheet - Geometry]],
[[Cheat sheet - Physics diagrams]], [[Cheat sheet - Worksheets and books]] and
[[Cheat sheet - Document styles]], with example papers to copy.

Links look like [this](https://www.python.org). Links to other notes look like [[Science homework]].

#help
""",
    "Science homework": """# Science homework

Due on **Friday**. Read pages 42 to 47 first.

## Questions

1. What does a plant need for photosynthesis?
2. Where does the oxygen come from?
3. Draw and label a leaf

## Notes from class

- Chlorophyll makes leaves *green*
- Light + water + carbon dioxide -> sugar + oxygen

#school #science
""",
    "Ideas for the app": """# Ideas for the app

- [ ] Dark mode
- [ ] Count the words
- [ ] Search every note

```
print("Hello from a code block")
```

See also [[Welcome]].

#ideas
""",
}


def guides() -> dict[str, str]:
    """The cheat sheets and example notes that come with the app, by name."""
    return {path.stem: path.read_text(encoding="utf-8") for path in sorted(GUIDES.glob("*.md"))}


def add_guides(store: NoteStore) -> list[str]:
    """Put in the cheat sheets the folder doesn't have. A note of the same name is
    never written over: it may be the user's own, or a sheet they changed."""
    added = []
    for name, text in guides().items():
        if not store.exists(name):
            store.write(name, text)
            added.append(name)
    return added


def create_starter_notes(store: NoteStore) -> int:
    """Only when the folder has no notes at all: the welcome notes and the cheat sheets."""
    if store.list_notes():
        return 0
    for name, text in STARTER_NOTES.items():
        store.write(name, text)
    return len(STARTER_NOTES) + len(add_guides(store))


SAMPLE_PREFIX = "Sample - "     # a sample's copy in the notes folder: "Sample - Geometry lesson"


@dataclass(frozen=True)
class Sample:
    name: str                   # its name in the Samples tab, like "Geometry lesson"
    title: str                  # its own title (front matter), which may be in Khmer

    @property
    def note(self) -> str:
        """The name of its copy among the notes."""
        return SAMPLE_PREFIX + self.name


def samples() -> list[Sample]:
    """The sample documents that come with the app, A to Z."""
    found = []
    for path in sorted(SAMPLES.glob("*.md")):
        settings, _ = split_front_matter(path.read_text(encoding="utf-8"))
        found.append(Sample(path.stem, settings.get("title", "")))
    return found


def sample_text(name: str) -> str:
    return (SAMPLES / f"{name}.md").read_text(encoding="utf-8")


def add_sample(store: NoteStore, name: str) -> tuple[str, bool]:
    """Copy a sample into the notes, unless a note of its name is there already (the
    user's copy, perhaps changed: never written over). Gives the note's name, and
    whether it was copied just now."""
    note = SAMPLE_PREFIX + name
    if store.exists(note):
        return note, False
    store.write(note, sample_text(name))
    return note, True
