"""Things the user can change, kept in settings.json so they survive a restart."""
import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

APPEARANCES = ("Light", "Dark", "System")
MIN_FONT_SIZE, MAX_FONT_SIZE = 10, 28
MIN_SPLIT, MAX_SPLIT = 0.2, 0.8


@dataclass
class Settings:
    notes_folder: str = ""             # the project open last ("" = none: the welcome page)
    recent_projects: list[str] = field(default_factory=list)   # project folders, latest first
    projects_ready: bool = False       # the notes folder of before 1.2 is a project by now
    copies_put_away: bool = False      # ... and the cheat sheets copied into it are out of its list
    autosave: bool = True              # save by itself a moment after you stop typing
    show_sidebar: bool = True          # the list of notes on the left
    split: float = 0.5                 # how much of the width the editor gets; the preview has the rest
    appearance: str = "Dark"           # one of APPEARANCES
    font_size: int = 15
    preview_font: str = ""             # a font family like "Georgia"; "" means the system's font
    line_numbers: bool = True          # numbers beside the editor's lines
    suggestions: bool = True           # a list of what could come next, while typing
    pins: dict[str, list[str]] = field(default_factory=dict)   # project folder -> its pinned notes
    pinned: list[str] = field(default_factory=list)     # (before 1.2: one folder's pins)
    update_by_itself: bool = False     # download a new version without asking first
    last_version: str = ""             # the version that ran last: "Updated to ..." once
    # Where load() found the file. It isn't a setting, so it is never written into it.
    path: Path | None = field(default=None, repr=False, compare=False)

    @classmethod
    def saved_fields(cls) -> list[str]:
        """The names of the settings that go into the file: every field but path."""
        return [setting.name for setting in fields(cls) if setting.name != "path"]

    @classmethod
    def load(cls, path: str | Path) -> "Settings":
        """Read the file. A missing or broken file just gives the defaults, and so
        does any value of the wrong kind (like "font_size": "big")."""
        settings = cls()
        settings.path = Path(path)
        try:
            data = json.loads(settings.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):               # missing, unreadable, or not JSON
            return settings
        if not isinstance(data, dict):
            return settings
        for name in cls.saved_fields():             # unknown keys (older or newer versions) are ignored
            default = getattr(settings, name)
            value = data.get(name)
            if isinstance(value, type(default)):
                setattr(settings, name, value)
        if settings.appearance not in APPEARANCES:
            settings.appearance = cls.appearance
        settings.recent_projects = [path for path in settings.recent_projects if isinstance(path, str)]
        settings.pins = {folder: [name for name in names if isinstance(name, str)]
                         for folder, names in settings.pins.items() if isinstance(names, list)}
        settings.font_size = clamp_font_size(settings.font_size)
        settings.split = clamp_split(settings.split)
        return settings

    def pins_of(self, folder: str | Path) -> list[str]:
        """The pinned notes of one project: a list to change in place (then save())."""
        return self.pins.setdefault(str(folder), [])

    def save(self) -> bool:
        """Write the file. Returns False if that wasn't possible.

        A setting that can't be saved still works until the app closes, so a read-only
        file is no reason to stop. Settings() made without load() only live in memory."""
        if self.path is None:
            return False
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            data = {name: value for name, value in asdict(self).items()
                    if name in self.saved_fields()}
            self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError:
            return False
        return True


def clamp_split(split: float) -> float:
    """From MIN_SPLIT to MAX_SPLIT, so neither the editor nor the preview gets too thin."""
    return max(MIN_SPLIT, min(float(split), MAX_SPLIT))


def clamp_font_size(size: float) -> int:
    """A whole number from MIN_FONT_SIZE to MAX_FONT_SIZE (a slider gives 19.6)."""
    return max(MIN_FONT_SIZE, min(int(size), MAX_FONT_SIZE))
