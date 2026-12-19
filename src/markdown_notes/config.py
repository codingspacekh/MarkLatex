"""Fixed settings. Things the user can change go in settings.json later."""
import os
from pathlib import Path

APP_NAME = "Markdown Notes"
WINDOW_SIZE = "1200x760"
MIN_SIZE = (900, 560)

# Everything the app saves lives in one folder. Tests and demos can point it somewhere
# else with an environment variable, so they never touch your real notes.
APP_DIR = Path(os.environ.get("MARKDOWN_NOTES_HOME", Path.home() / "MarkdownNotes"))
NOTES_DIR = APP_DIR / "notes"
SETTINGS_FILE = APP_DIR / "settings.json"
FORMULA_CACHE = APP_DIR / "cache" / "formulas"     # drawn formulas, to save drawing them again
