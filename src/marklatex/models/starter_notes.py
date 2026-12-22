"""The notes that come with the app: the cheat sheets, which show how to write text,
formulas, drawings and documents, and the samples, whole documents made with the app.
They are opened from the app's own folder, read-only, never copied into a project
unless the user asks (Copy into this project)."""
from dataclasses import dataclass
from pathlib import Path

from marklatex.assets import GUIDES, SAMPLES
from marklatex.markup.front_matter import split_front_matter

FIRST_GUIDE = "Cheat sheet - Markdown"     # the one the ? button opens


def guides() -> dict[str, str]:
    """The cheat sheets and example notes that come with the app, by name."""
    return {path.stem: path.read_text(encoding="utf-8") for path in sorted(GUIDES.glob("*.md"))}


SAMPLE_PREFIX = "Sample - "     # a sample's copy in the notes folder, before 1.2


@dataclass(frozen=True)
class Sample:
    name: str                   # its name in the Samples tab, like "Geometry lesson"
    title: str                  # its own title (front matter), which may be in Khmer


def samples() -> list[Sample]:
    """The sample documents that come with the app, A to Z."""
    found = []
    for path in sorted(SAMPLES.glob("*.md")):
        settings, _ = split_front_matter(path.read_text(encoding="utf-8"))
        found.append(Sample(path.stem, settings.get("title", "")))
    return found


def sample_path(name: str) -> Path:
    return SAMPLES / f"{name}.md"


def guide_path(name: str) -> Path | None:
    """The cheat sheet or example of this name (upper or lower case), or None."""
    return next((path for path in GUIDES.glob("*.md") if path.stem.casefold() == name.casefold()), None)


def sample_text(name: str) -> str:
    return sample_path(name).read_text(encoding="utf-8")
