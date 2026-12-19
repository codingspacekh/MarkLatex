"""Settings at the very top of a note, for its web page and PDF ("front matter"):

    ---
    title: 9709 Cheat sheet
    header: 9709 Mathematics | | {date}
    footer: Formulas, tips and tricks | | Page {page} of {pages}
    ---

Each line is "name: value". Other Markdown apps (Obsidian, Pandoc, Jekyll) write
settings the same way, in a language called YAML; we only read these simple lines.
The block is not part of the text: the preview and the exports leave it out.
"""
import datetime
import re

# --- on the first line, then "name: value" lines (or blank ones), then --- again.
FRONT_MATTER = re.compile(r"\A---[ \t]*\n((?:[ \t]*[\w-]+[ \t]*:.*\n|[ \t]*\n)*)---[ \t]*(?:\n|\Z)")
SETTING = re.compile(r"^[ \t]*([\w-]+)[ \t]*:[ \t]*(.*?)[ \t]*$", re.MULTILINE)
PLACE = re.compile(r"\{([\w-]+)\}")                     # {page}, {date}, {title} ...


def split_front_matter(text: str) -> tuple[dict[str, str], str]:
    """The settings, and the note without them. A note without settings gives {}."""
    text = text.replace("\r\n", "\n")
    found = FRONT_MATTER.match(text)
    if not found:
        return {}, text
    settings = {}
    for name, value in SETTING.findall(found[1]):
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]                         # title: "A: B" -> A: B
        settings[name.lower()] = value
    return settings, text[found.end():]


def today() -> str:
    day = datetime.date.today()
    return f"{day.day} {day:%B %Y}"                     # 19 December 2026


def fill_in(template: str, values: dict[str, str]) -> str:
    """Put the values in place of {name}. A name we don't know stays as it is."""
    return PLACE.sub(lambda found: values.get(found[1].lower(), found[0]), template)


def three_parts(line: str) -> tuple[str, str, str]:
    """A header or footer line: "left | centre | right". Without a |, it is centred."""
    parts = [part.strip() for part in line.split("|")]
    if len(parts) == 1:
        return "", parts[0], ""
    if len(parts) == 2:
        return parts[0], "", parts[1]
    return parts[0], parts[1], " | ".join(parts[2:])
