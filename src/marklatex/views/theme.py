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


# MarkLatex's own colour is indigo (its icon too, tools/make_icon.py). The greys around
# it lean a little towards it, so the window looks like one thing.
ACCENT = ("#4f46e5", "#5b55e6")            # buttons that do the main thing (white words on it)
ACCENT_HOVER = ("#4338ca", "#6a65f0")
ACCENT_TEXT = ("#4f46e5", "#a5abfb")       # the accent as words or lines: links, what is on
ON_ACCENT = ("#ffffff", "#ffffff")         # words on the accent
WINDOW = ("#f4f4f8", "#15151b")            # behind everything
SIDEBAR = ("#eeedf5", "#1a1a21")           # the list of notes, the tabs' row, the status bar
SURFACE = ("#ffffff", "#1f1f27")           # where you write: the editor and its toolbar
SELECTED = ("#e2e0fb", "#2f2c52")          # the note, tab or line that is chosen: a pale accent
HOVER = ("#e7e6ef", "#272731")             # under the mouse
LINE = ("#e1e0ea", "#2a2a34")              # thin lines between parts
TEXT = ("#1c1b29", "#e6e6f0")
MUTED = ("#6b6a80", "#9a99ae")
DANGER = ("#c62f3c", "#ff7b84")            # Delete
DANGER_FILL = ("#d92d3a", "#c9303d")       # a Delete button, filled ...
DANGER_HOVER = ("#b81f2c", "#dd4351")      # ... and under the mouse
SCROLL = ("#dcdbe6", "#33323f")            # scrollbars: light, out of the way ...
SCROLL_HOVER = ("#b7b6c9", "#4c4b5e")      # ... and a little darker under the mouse
PILL = ("#ffffff", "#3b3a4c")              # the chosen one of Notes | Search | Samples
DIVIDER = LINE                             # the bar between the editor and the preview
DIVIDER_HOVER = ("#b9b6e8", "#4b4790")
QUIET = {"fg_color": "transparent", "text_color": TEXT, "hover_color": HOVER, "anchor": "w"}
# The app's own fonts (assets/fonts, added for this app by views/fonts.py). If they
# can't be added, "" is the system's font and MONO its typewriter font.
UI_FONT = "Source Sans 3"                  # menus, buttons, lists: easy to read, and the PDF's font
BRAND_FONT = "Sora"                        # the app's name
CODE_FONT = "Source Code Pro"              # the editor, and `code` in the preview
FONTS = {"ui": "", "brand": "", "code": MONO}


def use_app_fonts(added: bool) -> None:
    """After views/fonts.py added the fonts (or couldn't)."""
    FONTS.update(ui=UI_FONT, brand=BRAND_FONT, code=CODE_FONT) if added else FONTS.update(
        ui="", brand="", code=MONO)


def ui_font(size: int = 14, weight: str = "normal", slant: str = "roman") -> ctk.CTkFont:
    return ctk.CTkFont(family=FONTS["ui"], size=size, weight=weight, slant=slant)  # type: ignore[arg-type]


def brand_font(size: int = 18) -> ctk.CTkFont:
    return ctk.CTkFont(family=FONTS["brand"] or FONTS["ui"], size=size, weight="bold")


def slim(scrollbar):  # type: ignore[no-untyped-def]
    """A thinner scrollbar (its bar 6 pixels wide), in the light scrollbar colours."""
    scrollbar.configure(width=12, border_spacing=3, button_color=SCROLL, button_hover_color=SCROLL_HOVER)
    return scrollbar


def code_family() -> str:
    return FONTS["code"]


def install_theme() -> None:
    """CustomTkinter's colours and font for every widget, before the first window is
    made: its blue theme, in MarkLatex's indigo and greys."""
    ctk.set_default_color_theme("blue")
    theme = ctk.ThemeManager.theme
    for name in ("CTk", "CTkToplevel"):
        theme[name]["fg_color"] = list(WINDOW)
    theme["CTkFrame"].update(fg_color=list(SIDEBAR), top_fg_color=list(HOVER), border_color=list(LINE))
    theme["CTkButton"].update(fg_color=list(ACCENT), hover_color=list(ACCENT_HOVER),
                              text_color=list(ON_ACCENT), corner_radius=8, border_color=list(LINE))
    for name in ("CTkCheckBox", "CTkRadioButton"):
        theme[name].update(fg_color=list(ACCENT), hover_color=list(ACCENT_HOVER))
    theme["CTkSwitch"]["progress_color"] = list(ACCENT)
    theme["CTkProgressBar"]["progress_color"] = list(ACCENT)
    theme["CTkSlider"].update(button_color=list(ACCENT), button_hover_color=list(ACCENT_HOVER))
    for name in ("CTkEntry", "CTkComboBox"):
        theme[name].update(fg_color=list(SURFACE), border_color=list(LINE), border_width=1, corner_radius=8)
    theme["CTkTextbox"].update(fg_color=list(SURFACE), text_color=list(TEXT))
    theme["CTkLabel"]["text_color"] = list(TEXT)
    theme["CTkScrollbar"].update(button_color=list(SCROLL), button_hover_color=list(SCROLL_HOVER))
    theme["CTkTextbox"].update(scrollbar_button_color=list(SCROLL),
                               scrollbar_button_hover_color=list(SCROLL_HOVER))
    # Notes | Search | Samples: the chosen one is a white pill on a grey track
    theme["CTkSegmentedButton"].update(
        fg_color=list(LINE), selected_color=list(PILL), selected_hover_color=list(PILL),
        unselected_color=list(LINE), unselected_hover_color=list(HOVER), text_color=list(TEXT),
        corner_radius=8, border_width=3)
    if FONTS["ui"]:                        # (CustomTkinter has already picked this system's entry)
        theme["CTkFont"].update(family=FONTS["ui"], size=14)

# Colours for the Markdown highlighter. tkinter text tags take one colour, not a
# (light, dark) pair, so there is one table for each mode.
SYNTAX = {
    "Dark": {"heading": "#a5abfb", "bold": "#ffb86c", "italic": "#f1fa8c", "code": "#7ee787",
             "codeblock": "#7ee787", "link": "#d2a8ff", "list": "#ff7b72", "quote": "#8b949e",
             "tag": "#39c5cf", "wikilink": "#d2a8ff", "math": "#79c0ff",
             "comment": "#6e7681"},
    "Light": {"heading": "#4338ca", "bold": "#953800", "italic": "#7d4e00", "code": "#116329",
              "codeblock": "#116329", "link": "#8250df", "list": "#cf222e", "quote": "#57606a",
              "tag": "#1b7c83", "wikilink": "#8250df", "math": "#0a3069",
              "comment": "#8c959f"},
}

PREVIEW = {
    "Dark": {"background": "#1c1c23", "text": "#e3e3ec", "muted": "#9a99ae",
             "link": "#8f95fa", "accent": "#ff7b72", "code_background": "#2a2a34",
             "tag": "#39c5cf", "tag_background": "#1c3b3e", "wikilink": "#d2a8ff",
             "stripe": "#23232c"},
    "Light": {"background": "#fbfbfd", "text": "#1c1b29", "muted": "#5d5c70",
              "link": "#4f46e5", "accent": "#cf222e", "code_background": "#efeef6",
              "tag": "#1b7c83", "tag_background": "#d8f3f1", "wikilink": "#8250df",
              "stripe": "#f3f2f8"},
}

# Fonts offered for the preview. Settings shows only the ones this computer has.
PREVIEW_FONTS = (
    "Georgia", "Charter", "Iowan Old Style", "Palatino", "Cambria", "Noto Serif",
    "DejaVu Serif", "Times New Roman",                                   # with serifs, like a book
    "Helvetica Neue", "Avenir Next", "Optima", "Segoe UI", "Calibri", "Noto Sans",
    "DejaVu Sans", "Ubuntu", "Verdana", "Arial",                         # without serifs
)
SYSTEM_FONT = "Source Sans 3 (as in the PDF)"   # what Settings shows for "": the app's own font
