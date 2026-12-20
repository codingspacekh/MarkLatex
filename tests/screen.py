"""One hidden tkinter window for every test that needs a screen. Pictures are made
for the first window there is, so the tests must all share it."""
import tkinter as tk

ROOT = None
try:
    ROOT = tk._default_root or tk.Tk()           # type: ignore[attr-defined]
    ROOT.withdraw()
except tk.TclError:                              # no screen (a server)
    ROOT = None
