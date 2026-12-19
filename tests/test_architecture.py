"""Checks the rule the whole design depends on: only views (and app.py, which builds
them) may use tkinter. Everything else is plain Python, so it can be tested without
a window. If someone moves logic into a view, or a view into a presenter, this fails.
"""
import subprocess
import sys
import unittest
from pathlib import Path

import markdown_notes

ALLOWED = ("views", "app", "__main__")              # the only parts that may draw windows
FORBIDDEN = ("tkinter", "customtkinter", "PIL.ImageTk")


def plain_modules():
    """Every module of the app outside ALLOWED, like "markdown_notes.models.search"."""
    package = Path(markdown_notes.__file__).parent
    for path in sorted(package.rglob("*.py")):
        parts = path.relative_to(package).with_suffix("").parts
        if parts[0] in ALLOWED:
            continue
        if parts[-1] == "__init__":
            parts = parts[:-1]
        yield ".".join(("markdown_notes", *parts))


class ArchitectureTest(unittest.TestCase):

    def test_found_the_modules(self):
        modules = list(plain_modules())
        self.assertIn("markdown_notes.models.note_store", modules)
        self.assertIn("markdown_notes.presenters.editor_presenter", modules)
        self.assertNotIn("markdown_notes.views.editor", modules)

    def test_no_tkinter_outside_the_views(self):
        # A fresh Python, because another test may already have imported tkinter here.
        # It imports the modules one by one and names the first one that brings tkinter in.
        script = (
            "import importlib, sys\n"
            f"for module in {list(plain_modules())!r}:\n"
            "    importlib.import_module(module)\n"
            f"    found = [name for name in {FORBIDDEN!r} if name in sys.modules]\n"
            "    if found:\n"
            "        print(module, 'imports', *found)\n"
            "        break\n"
        )
        result = subprocess.run([sys.executable, "-c", script],
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()
