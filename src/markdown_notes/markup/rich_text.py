"""Turns Markdown into "runs" for the preview: pieces of text, each with the
names of the styles (tags) it should be drawn with.

    "# Hi\\n\\nA **big** cat"  ->  [Run("Hi\\n", ("h1",)),
                                  Run("A ", ("p",)), Run("big", ("p", "bold")),
                                  Run(" cat", ("p",)), Run("\\n", ("p",))]

The preview view only has to insert the runs. All the deciding happens here,
in plain Python, so it can be tested without a window.
"""
from dataclasses import dataclass

from markdown_notes.markup.parser import parse, parse_inline

NOTE_LINK = "note:"             # a target like "note:Welcome" means a note, not a web page


@dataclass(frozen=True)
class Run:
    text: str
    tags: tuple[str, ...]
    target: str = ""            # for links and images: where it points


def inline_runs(text: str, base: str) -> list[Run]:
    """Runs for one block's words. base is the block's own tag, like "p" or "li"."""
    runs = []
    for span in parse_inline(text.replace("\n", " ")):   # one paragraph = one long line
        if span.kind == "text":
            runs.append(Run(span.text, (base,)))
        elif span.kind == "image":
            runs.append(Run(span.text, (base, "image"), span.target))
        elif span.kind == "wikilink":                    # a link to a note: "note:" in front
            runs.append(Run(span.text, (base, "link", "wikilink"), NOTE_LINK + span.target))
        elif span.kind == "tag":
            runs.append(Run(span.text, (base, "tag")))
        else:                                            # bold, italic, code, link
            runs.append(Run(span.text, (base, span.kind), span.target))
    return runs


def to_runs(text: str) -> list[Run]:
    runs = []
    for block in parse(text):
        if block.kind == "heading":
            level = min(block.level, 3)                  # h4, h5, h6 look like h3
            words = "".join(span.text for span in parse_inline(block.text))
            runs.append(Run(words + "\n", (f"h{level}",)))
        elif block.kind == "code":
            runs.append(Run(block.text + "\n", ("codeblock",)))
        elif block.kind == "rule":
            runs.append(Run("* * *\n", ("rule",)))
        elif block.kind in ("list", "numbered"):
            for number, item in enumerate(block.items, start=1):
                marker = "•  " if block.kind == "list" else f"{number}.  "
                runs.append(Run(marker, ("li", "marker")))
                runs += inline_runs(item, "li")
                runs.append(Run("\n", ("li",)))
        else:                                            # paragraph or quote
            base = "quote" if block.kind == "quote" else "p"
            runs += inline_runs(block.text, base)
            runs.append(Run("\n", (base,)))
    return runs


def backlink_runs(names: list[str]) -> list[Run]:
    """The "Linked from" line at the bottom of the preview."""
    if not names:
        return []
    runs = [Run("Linked from:  ", ("backlinks", "muted"))]
    for number, name in enumerate(names):
        if number:
            runs.append(Run(",  ", ("backlinks", "muted")))
        runs.append(Run(name, ("backlinks", "link", "wikilink"), NOTE_LINK + name))
    runs.append(Run("\n", ("backlinks",)))
    return runs
