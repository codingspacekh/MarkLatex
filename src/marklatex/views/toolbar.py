import sys
import tkinter as tk

import customtkinter as ctk

from marklatex.views.icons import icon
from marklatex.views.theme import (
    ACCENT,
    ACCENT_HOVER,
    ACCENT_TEXT,
    HOVER,
    LINE,
    ON_ACCENT,
    SELECTED,
    SURFACE,
    TEXT,
    ui_font,
)
from marklatex.views.tooltip import tip

# The look of some buttons' letters: B in bold, I in italics ...
LETTER_LOOKS = {"B": {"weight": "bold"}, "I": {"slant": "italic"}, "H": {"weight": "bold"}}


class Toolbar(ctk.CTkFrame):
    """A row of buttons above the editor, in groups with a thin line between them. It
    is given what each button does, so it doesn't need to know which presenter does
    the work. Most buttons are an icon (what they do shows under the mouse); a button
    can be a toggle (on: tinted, like Preview), or open a menu (Export ▾)."""

    def __init__(self, parent):
        super().__init__(parent, height=44, corner_radius=0, fg_color=SURFACE)
        ctk.CTkFrame(self, height=1, corner_radius=0, fg_color=LINE).pack(side="bottom", fill="x")
        self.groups = {side: ctk.CTkFrame(self, fg_color="transparent")
                       for side in ("left", "right")}
        self.groups["left"].pack(side="left", padx=(6, 0))
        self.groups["right"].pack(side="right", padx=(0, 8))
        self.buttons = {}                  # label -> button, for set_on()
        self.icons = {}                    # label -> its icon's name
        self.toggles = set()               # the labels of the toggle buttons
        self.menus = {}

    def add_button(self, label, tooltip, function, side="left", style="quiet", icon_name=""):
        """style: "quiet" (just its icon or letters), "toggle" (tinted while on), or
        "primary" (the accent colour: the main thing to do). A quiet button with an
        icon shows only the icon; the others show their words beside it. With
        side="right", the first one added is the one at the right edge."""
        look = LETTER_LOOKS.get(label, {})
        if style == "primary":
            colours = dict(fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ON_ACCENT)
        else:
            colours = dict(fg_color="transparent", hover_color=HOVER, text_color=TEXT)
        words = label if not icon_name or style != "quiet" else ""
        picture = icon(icon_name, 18, ON_ACCENT if style == "primary" else TEXT) if icon_name else None
        button = ctk.CTkButton(self.groups[side], text=words, image=picture, compound="left",
                               width=32 if not words or len(words) <= 3 else 0, height=32, corner_radius=8,
                               command=function, **colours,
                               font=ui_font(15 if look else 14, look.get("weight", "normal"),
                                            look.get("slant", "roman")))
        button.pack(side=side, padx=1, pady=6)
        tip(button, tooltip)
        self.buttons[label] = button
        self.icons[label] = icon_name
        if style == "toggle":
            self.toggles.add(label)
        return button

    def add_separator(self, side="left"):
        ctk.CTkFrame(self.groups[side], width=1, height=20, corner_radius=0,
                     fg_color=LINE).pack(side=side, padx=6, pady=12)

    def add_menu_button(self, label, tooltip, items, side="left", style="primary", icon_name=""):
        """A button that opens a menu: items is a list of (label, shortcut, function)."""
        menu = tk.Menu(self, tearoff=0)
        for words, shortcut, function in items:
            menu.add_command(label=words, accelerator=shortcut, command=function)
        button = self.add_button(f"{label}  ▾", tooltip, lambda: None, side=side, style=style,
                                 icon_name=icon_name)

        def open_menu():
            x, y = button.winfo_rootx(), button.winfo_rooty() + button.winfo_height() + 2
            menu.tk_popup(x, y)
            if sys.platform != "darwin":      # (a Mac's menu lets go by itself)
                menu.grab_release()
        button.configure(command=open_menu)
        self.menus[label] = menu
        return button

    def set_on(self, label, on):
        """A toggle button: tinted, with the accent's colour, while it is on."""
        button = self.buttons.get(label)
        if button is not None and label in self.toggles:
            colour = ACCENT_TEXT if on else TEXT
            button.configure(fg_color=SELECTED if on else "transparent", text_color=colour,
                             hover_color=SELECTED if on else HOVER)
            if self.icons[label]:
                button.configure(image=icon(self.icons[label], 18, colour))
