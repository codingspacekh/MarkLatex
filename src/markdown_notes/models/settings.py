"""Things the user can change, kept in settings.json so they survive a restart."""
import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

APPEARANCES = ("Light", "Dark", "System")
MIN_FONT_SIZE, MAX_FONT_SIZE = 10, 28


@dataclass
class Settings:
    notes_folder: str = ""             # "" means the default folder in config.py
    autosave: bool = True              # save by itself a moment after you stop typing
    show_preview: bool = True
    appearance: str = "Dark"           # one of APPEARANCES
    font_size: int = 15
    pinned: list = field(default_factory=list)      # names of pinned notes

    # Where load() found the file. It has no type annotation, so it is not a dataclass
    # field: asdict() leaves it out and it is never written into the file itself.
    path = None

    @classmethod
    def load(cls, path):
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
        for setting in fields(cls):                 # unknown keys (older or newer versions) are ignored
            default = getattr(settings, setting.name)
            value = data.get(setting.name)
            if isinstance(value, type(default)):
                setattr(settings, setting.name, value)
        if settings.appearance not in APPEARANCES:
            settings.appearance = cls.appearance
        settings.font_size = clamp_font_size(settings.font_size)
        return settings

    def save(self):
        """Write the file. Returns False if that wasn't possible.

        A setting that can't be saved still works until the app closes, so a read-only
        file is no reason to stop. Settings() made without load() only live in memory."""
        if self.path is None:
            return False
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        except OSError:
            return False
        return True


def clamp_font_size(size):
    """A whole number from MIN_FONT_SIZE to MAX_FONT_SIZE (a slider gives 19.6)."""
    return max(MIN_FONT_SIZE, min(int(size), MAX_FONT_SIZE))
