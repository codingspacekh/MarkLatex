"""A few notes to start with, so the app isn't empty the first time it opens."""
from markdown_notes.models.note_store import NoteStore

STARTER_NOTES = {
    "Welcome": """# Welcome to Markdown Notes

Markdown is plain text with a few **simple marks** for formatting.
Your notes are ordinary *.md* files, so any editor can open them.

## Try these

- Put **two stars** around words to make them bold
- Use *one star* for italic
- Start a line with # for a heading
- Write `code` between back-ticks

> Tip: everything saves by itself a moment after you stop typing.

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


def create_starter_notes(store: NoteStore) -> int:
    """Only when the folder has no notes at all."""
    if store.list_notes():
        return 0
    for name, text in STARTER_NOTES.items():
        store.write(name, text)
    return len(STARTER_NOTES)
