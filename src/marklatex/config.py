"""Fixed settings. Things the user can change go in settings.json later."""
import os
from pathlib import Path

APP_NAME = "MarkLatex"
WINDOW_SIZE = "1200x760"
MIN_SIZE = (900, 560)

# Everything the app saves lives in one folder. Tests and demos can point it somewhere
# else with an environment variable, so they never touch your real notes.
APP_DIR = Path(os.environ.get("MARKLATEX_HOME", Path.home() / "MarkLatex"))
NOTES_DIR = APP_DIR / "notes"
SETTINGS_FILE = APP_DIR / "settings.json"
FORMULA_CACHE = APP_DIR / "cache" / "formulas"     # drawn formulas, to save drawing them again


OLD_APP_DIR = Path.home() / "MarkdownNotes"         # the folder before 1.0, when the app was
                                                    # called Markdown Notes


def move_old_folder(new: Path = APP_DIR, old: Path = OLD_APP_DIR) -> None:
    """The first time MarkLatex starts, the old ~/MarkdownNotes becomes ~/MarkLatex: renamed,
    so nothing is copied or lost. Not when there is a MarkLatex folder already, or when
    MARKLATEX_HOME points somewhere else (tests and demos)."""
    if new == old.parent / "MarkLatex" and not new.exists() and old.is_dir():
        try:
            old.rename(new)
        except OSError:                                 # in use, or not allowed: start afresh,
            pass                                        # and the old folder is still there


def short_path(path: Path) -> str:
    """A path to show people: ~/Documents/notes, not /Users/sok/Documents/notes."""
    home = Path.home()
    try:
        return str(Path("~") / Path(path).relative_to(home))
    except ValueError:                                   # not in the home folder
        return str(path)
