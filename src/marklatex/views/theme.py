"""Colours and fonts shared by every view. A pair means (light mode, dark mode)."""
import sys

import customtkinter as ctk

if sys.platform == "win32":
    MONO = "Consolas"
elif sys.platform == "darwin":
    MONO = "Menlo"
else:
    MONO = "DejaVu Sans Mono"



def mode() -> str:
    """ "Light" or "Dark": the mode the app is in now (System picks one of them)."""
    return ctk.get_appearance_mode()


def is_dark() -> bool:
    return mode() == "Dark"


SIDEBAR = ("gray90", "gray14")
SELECTED = ("gray78", "gray26")
TEXT = ("gray10", "gray90")
MUTED = ("gray40", "gray60")
ACCENT = "#3b8ed0"
DIVIDER = ("gray82", "gray18")             # the bar between the editor and the preview
DIVIDER_HOVER = ("gray65", "gray35")
QUIET = {"fg_color": "transparent", "text_color": TEXT, "hover_color": SELECTED, "anchor": "w"}
# A drop-down menu (CTkOptionMenu) that looks like a quiet box, not a bright blue button.
# dynamic_resizing=False keeps it the same width whatever is chosen.
DROPDOWN = {
    "fg_color": ("gray84", "gray21"), "text_color": TEXT,
    "button_color": ("gray78", "gray26"), "button_hover_color": ("gray72", "gray31"),
    "dropdown_fg_color": ("gray96", "gray17"), "dropdown_hover_color": SELECTED,
    "dropdown_text_color": TEXT, "corner_radius": 6, "dynamic_resizing": False,
}

# Colours for the Markdown highlighter. tkinter text tags take one colour, not a
# (light, dark) pair, so there is one table for each mode.
SYNTAX = {
    "Dark": {"heading": "#5eb1ff", "bold": "#ffb86c", "italic": "#f1fa8c", "code": "#7ee787",
             "codeblock": "#7ee787", "link": "#d2a8ff", "list": "#ff7b72", "quote": "#8b949e",
             "tag": "#39c5cf", "wikilink": "#d2a8ff", "math": "#79c0ff",
             "comment": "#6e7681"},
    "Light": {"heading": "#0550ae", "bold": "#953800", "italic": "#7d4e00", "code": "#116329",
              "codeblock": "#116329", "link": "#8250df", "list": "#cf222e", "quote": "#57606a",
              "tag": "#1b7c83", "wikilink": "#8250df", "math": "#0a3069",
              "comment": "#8c959f"},
}

PREVIEW = {
    "Dark": {"background": "#1d1e1e", "text": "#dce4ee", "muted": "#8b949e",
             "link": "#58a6ff", "accent": "#ff7b72", "code_background": "#2b2d30",
             "tag": "#39c5cf", "tag_background": "#1c3b3e", "wikilink": "#d2a8ff",
             "stripe": "#252628"},
    "Light": {"background": "#f9f9fa", "text": "#1f2328", "muted": "#57606a",
              "link": "#0969da", "accent": "#cf222e", "code_background": "#eaeef2",
              "tag": "#1b7c83", "tag_background": "#d8f3f1", "wikilink": "#8250df",
              "stripe": "#f0f2f4"},
}

# Fonts offered for the preview. Settings shows only the ones this computer has.
PREVIEW_FONTS = (
    "Georgia", "Charter", "Iowan Old Style", "Palatino", "Cambria", "Noto Serif",
    "DejaVu Serif", "Times New Roman",                                   # with serifs, like a book
    "Helvetica Neue", "Avenir Next", "Optima", "Segoe UI", "Calibri", "Noto Sans",
    "DejaVu Sans", "Ubuntu", "Verdana", "Arial",                         # without serifs
)
SYSTEM_FONT = "System font"     # what Settings shows for "" (the font every other window uses)
