"""One hidden tkinter window for every test that needs a screen. Pictures are made
for the first window there is, so the tests must all share it.

    MARKLATEX_NO_WINDOWS=1 python -m unittest

skips those tests, so no window comes up while you work on this computer."""
import os
import tkinter as tk

ROOT = None
if not os.environ.get("MARKLATEX_NO_WINDOWS"):
    try:
        ROOT = tk._default_root or tk.Tk()       # type: ignore[attr-defined]
        ROOT.withdraw()
    except tk.TclError:                          # no screen (a server)
        ROOT = None
