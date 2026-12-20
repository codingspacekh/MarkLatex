"""The installed app starts here (PyInstaller needs a script, not a module)."""
import os
import sys
import tempfile

from marklatex.config import APP_DIR, move_old_folder

# PyInstaller gives matplotlib a new empty folder each time, so it would look through
# every font again at each start. A folder that stays makes that once. (First the old
# ~/MarkdownNotes becomes ~/MarkLatex, before anything is put there. The self-check,
# run on the computer that builds the installer, leaves the home folder alone.)
if sys.argv[1:] == ["--self-check"]:
    os.environ["MPLCONFIGDIR"] = tempfile.mkdtemp(prefix="marklatex-check-")
else:
    move_old_folder()
    os.environ["MPLCONFIGDIR"] = str(APP_DIR / "cache" / "matplotlib")

from marklatex.__main__ import main  # noqa: E402

main()
