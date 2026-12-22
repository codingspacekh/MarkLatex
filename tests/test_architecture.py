"""Checks the rule the whole design depends on: only views (and app.py, which builds
them) may use tkinter. Everything else is plain Python, so it can be tested without
a window. If someone moves logic into a view, or a view into a presenter, this fails.
"""
import subprocess
import sys
import unittest
from pathlib import Path

import marklatex

ALLOWED = ("views", "app", "__main__")              # the only parts that may draw windows
FORBIDDEN = ("tkinter", "customtkinter", "PIL.ImageTk")


def plain_modules():
    """Every module of the app outside ALLOWED, like "marklatex.models.search"."""
    package = Path(marklatex.__file__).parent
    for path in sorted(package.rglob("*.py")):
        parts = path.relative_to(package).with_suffix("").parts
        if parts[0] in ALLOWED:
            continue
        if parts[-1] == "__init__":
            parts = parts[:-1]
        yield ".".join(("marklatex", *parts))


class ArchitectureTest(unittest.TestCase):

    def test_found_the_modules(self):
        modules = list(plain_modules())
        self.assertIn("marklatex.models.note_store", modules)
        self.assertIn("marklatex.presenters.editor_presenter", modules)
        self.assertNotIn("marklatex.views.editor", modules)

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
                                capture_output=True, encoding="utf-8", check=True)
        self.assertEqual(result.stdout.strip(), "")


class LayersTest(unittest.TestCase):
    """The parts of a big package each use only the ones before them, so a part can
    be read (and changed) knowing only what comes before it, and no import goes
    round in a circle."""
    PACKAGES = {
        "exporters.pdf": ["style", "fonts", "searchable", "page", "contents", "words", "tables", "boxes",
                          "margins", "blocks", "watermark", "page_border", "exporter"],
        "markup.plot": ["expressions", "parts", "geometry", "charts", "solids", "reader", "measure", "canvas",
                        "circuits", "painter", "drawing"],
        "markup.formulas": ["base", "forms", "grid", "chemistry", "macros", "units", "packages", "equations",
                            "formula", "batch"],
        "markup.latex": ["blocks", "text", "table_spans", "captions", "references", "citations", "index",
                         "includes", "importer"],
    }

    def test_parts_use_only_earlier_ones(self):
        import ast
        for package, parts in self.PACKAGES.items():
            folder = Path(marklatex.__file__).parent.joinpath(*package.split("."))
            self.assertEqual(sorted(parts + ["__init__"]), sorted(p.stem for p in folder.glob("*.py")))
            prefix = f"marklatex.{package}."
            for number, part in enumerate(parts):
                tree = ast.parse((folder / f"{part}.py").read_text(encoding="utf-8"))
                for node in ast.walk(tree):
                    module = node.module or "" if isinstance(node, ast.ImportFrom) else ""
                    if module.startswith(prefix):
                        used = module.removeprefix(prefix)
                        with self.subTest(part=f"{package}.{part}", uses=used):
                            self.assertLess(parts.index(used), number)


class PortsTest(unittest.TestCase):
    """presenters/ports.py lists what each view must do. The real view and the test's
    fake must both do all of it, or a presenter tested with the fake would break in
    the app."""

    def test_views_and_fakes_have_every_method(self):
        import importlib
        import inspect

        from marklatex.presenters.ports import VIEWS
        from tests import fakes
        for protocol, (real, fake) in VIEWS.items():
            module, name = real.rsplit(".", 1)
            classes = [getattr(importlib.import_module(module), name), getattr(fakes, fake)]
            wanted = [name for name, _ in inspect.getmembers(protocol, inspect.isfunction)
                      if not name.startswith("_")]
            for cls in classes:
                for method in wanted:
                    with self.subTest(view=cls.__name__, method=method):
                        self.assertTrue(callable(getattr(cls, method, None)))
                        mine = inspect.signature(getattr(cls, method))
                        theirs = inspect.signature(getattr(protocol, method))
                        self.assertEqual(len(mine.parameters), len(theirs.parameters))


if __name__ == "__main__":
    unittest.main()
