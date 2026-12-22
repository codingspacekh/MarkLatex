"""Projects: a project is a folder of notes, like a book, a course or a set of papers.

One project is open at a time, and the sidebar lists only its notes. The ones opened
before are remembered (settings.recent_projects, latest first) for the welcome page,
and the one open last opens again when the app starts. New Project makes a folder
with notes to start from: empty, a book of chapters, an exam paper, a worksheet, or a cheat
sheet (a note for each topic, and a style they share).
"""
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from marklatex.markup.front_matter import split_front_matter
from marklatex.markup.note import style_blocks
from marklatex.models.history import FOLDER as HISTORY
from marklatex.models.note_store import EXTENSION, NoteError, NoteStore, check_name
from marklatex.models.settings import Settings
from marklatex.models.starter_notes import SAMPLE_PREFIX, guides, sample_text, samples

MAX_RECENT = 10
KINDS = ("Empty", "Book", "Exam paper", "Worksheet", "Cheat sheet")


@dataclass(frozen=True)
class Project:
    folder: Path

    @property
    def name(self) -> str:
        return self.folder.name

    @property
    def exists(self) -> bool:
        return self.folder.is_dir()


class Projects:
    def __init__(self, settings: Settings, store: NoteStore, first_folder: Path | None = None) -> None:
        """first_folder: the one notes folder of the app before 1.2 (~/MarkLatex/notes),
        which becomes the first project the first time this version starts."""
        self.settings = settings
        self.store = store
        if not settings.projects_ready:
            self.make_ready(first_folder)
        if not settings.copies_put_away:
            if first_folder is not None and first_folder.is_dir():
                put_away_copies(first_folder)
            settings.copies_put_away = True
            settings.save()

    def make_ready(self, first_folder: Path | None) -> None:
        """Before 1.2 there was one notes folder, with copies of the cheat sheets in it:
        it becomes a project, with its pins, and the copies nobody changed go (the app
        opens the cheat sheets itself now: put_away_copies). A new user starts on the
        welcome page."""
        settings = self.settings
        folder = Path(settings.notes_folder) if settings.notes_folder else first_folder
        if folder is not None and folder.is_dir() and any(folder.glob(f"*{EXTENSION}")):
            settings.notes_folder = str(folder)
            settings.recent_projects = [str(folder)]
            if settings.pinned:
                settings.pins[str(folder)] = list(settings.pinned)
        else:
            settings.notes_folder = ""
        settings.pinned = []
        settings.projects_ready = True
        settings.save()

    # ---------- asking ----------
    @property
    def current(self) -> Project | None:
        return Project(self.store.folder) if self.store.is_open else None

    def last(self) -> Path | None:
        """The project to open when the app starts, if it is still there."""
        folder = self.settings.notes_folder
        return Path(folder) if folder and Path(folder).is_dir() else None

    def recent(self) -> list[Project]:
        return [Project(Path(folder)) for folder in self.settings.recent_projects]

    # ---------- changing ----------
    def open(self, folder: str | Path) -> Project:
        """Open the folder as the project (made if it isn't there). OSError if it
        can't be: then the project open before stays open."""
        folder = Path(folder).expanduser().resolve()
        self.store.use_folder(folder)
        self.settings.notes_folder = str(folder)
        self.remember(folder)
        return Project(folder)

    def remember(self, folder: Path) -> None:
        recent = [path for path in self.settings.recent_projects if Path(path) != folder]
        self.settings.recent_projects = [str(folder), *recent][:MAX_RECENT]
        self.settings.save()

    def forget(self, folder: str | Path) -> None:
        """Take a project off the recent list (its folder stays as it is)."""
        self.settings.recent_projects = [path for path in self.settings.recent_projects
                                         if Path(path) != Path(folder)]
        self.settings.save()

    def close(self) -> None:
        self.store.close()
        self.settings.notes_folder = ""
        self.settings.save()

    def create(self, parent: str | Path, name: str, kind: str) -> tuple[Project, str]:
        """Make the project's folder in parent, with the notes of its kind, and open it.
        Gives the project, and the note to show first. NoteError if the name can't be a
        folder's, or a folder of that name has something in it already."""
        name = check_name(name).rstrip(".")
        folder = Path(parent).expanduser() / name
        if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
            raise NoteError(f'There is already a folder called "{name}" there, with things in it.')
        notes, first = starting_notes(kind, name)
        folder.mkdir(parents=True, exist_ok=True)
        project = self.open(folder)
        for note, text in notes.items():
            self.store.write(note, text)
        if kind == "Cheat sheet":
            self.store.create_style(CHEAT_STYLE, cheat_sheet_parts()[0])
        return project, first


def starting_notes(kind: str, name: str) -> tuple[dict[str, str], str]:
    """The notes a new project of this kind starts with, and the one to show first."""
    examples = guides()
    if kind == "Book":
        return {name: BOOK.format(title=name), "Chapter 1": CHAPTER.format(number=1),
                "Chapter 2": CHAPTER.format(number=2)}, name
    if kind == "Exam paper":
        return {name: examples["Example - Physics paper"]}, name
    if kind == "Worksheet":
        return {name: examples["Example - Worksheet"]}, name
    if kind == "Cheat sheet":
        return cheat_sheet(name), name
    return {"Untitled": ""}, "Untitled"                    # Empty: one empty note


CHEAT_SHEET, CHEAT_STYLE = "Maths cheat sheet", "maths"     # the sample it is made from, its style's name
NEW_PAGE = "\\newpage"


def cheat_sheet_parts() -> tuple[str, list[str]]:
    """The sample cheat sheet, taken apart: its style, and its topics (each from its # heading)."""
    _, body = split_front_matter(sample_text(CHEAT_SHEET))
    blocks, body = style_blocks(body)
    topics = re.split(r"^(?=# )", body, flags=re.MULTILINE)[1:]        # (before the first: a comment)
    return "\n".join(blocks) + "\n", [topic.strip() for topic in topics]


def cheat_sheet(name: str) -> dict[str, str]:
    """The sample cheat sheet as a project: a note for each topic, and one that joins them. They
    all ask for one style, which is a file."""
    notes, joined = {}, []
    for number, topic in enumerate(cheat_sheet_parts()[1], 1):
        title = re.sub(r":[a-z-]+: *", "", topic.partition("\n")[0].removeprefix("# "))    # (not its icon)
        note = f"{number} {title}"
        joined.append(f"![[{note}]]")
        if topic.endswith(NEW_PAGE):                       # between two topics: the joining note's
            topic = topic.removesuffix(NEW_PAGE).rstrip()
            joined.append(NEW_PAGE)
        notes[note] = f"---\ntitle: {title}\nstyle: {CHEAT_STYLE}\n---\n\n{topic}\n"
    return {name: JOINED.format(title=name, style=CHEAT_STYLE, notes="\n\n".join(joined)), **notes}


OLD_COPIES = "Old copies of the cheat sheets"      # a folder in the old notes folder
FIRST_NOTE = "Welcome"                             # the note the app before 1.2 started with


def put_away_copies(folder: Path) -> None:
    """The cheat sheets, examples and samples that the app before 1.2 copied into the
    notes folder (and its Welcome note) leave the project's list: a copy still word for
    word as the app has it goes, with its older versions; one that differs (changed, or
    from an older version of the app) moves to a folder inside, OLD_COPIES, so nothing
    of the user's is lost."""
    originals: dict[str, str | None] = dict(guides())
    originals.update({SAMPLE_PREFIX + sample.name: sample_text(sample.name) for sample in samples()})
    originals[FIRST_NOTE] = None
    originals.update({path.stem: None for path in folder.glob(f"{SAMPLE_PREFIX}*{EXTENSION}")
                      if path.stem not in originals})      # samples the app has no more
    for name, text in originals.items():
        path = folder / f"{name}{EXTENSION}"
        try:
            if not path.is_file():
                continue
            if path.read_text(encoding="utf-8") == text:
                path.unlink()
                shutil.rmtree(folder / HISTORY / name, ignore_errors=True)
                continue
            old = folder / OLD_COPIES
            old.mkdir(exist_ok=True)
            if not (old / path.name).exists():             # never over one put there before
                path.rename(old / path.name)
                if (folder / HISTORY / name).is_dir():
                    (old / HISTORY).mkdir(exist_ok=True)
                    (folder / HISTORY / name).rename(old / HISTORY / name)
        except (OSError, UnicodeDecodeError):
            pass                                           # leave anything odd as it is


BOOK = """---
title: {title}
header: {title} | |
footer: | {{page}} |
---

\\tableofcontents

\\include{{Chapter 1}}

\\include{{Chapter 2}}
"""

JOINED = """---
title: {title}
style: {style}
---

<!-- This note joins the others: export it for the whole cheat sheet. How they all look is in
{style}.style, under Styles in the list: change a colour there, and every note changes. -->

{notes}
"""

CHAPTER = """# Chapter {number}

Write the chapter here. Every chapter is a note of its own: the book note puts them
together, each on a new page, with the contents at the front. Export the book note
for the whole book, or this note for the chapter alone.

## A section

Words, formulas like $x^2 + 1$, tables and drawings, as in any note.
"""
