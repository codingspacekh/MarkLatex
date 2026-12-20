import sys
import tkinter as tk

import customtkinter as ctk

from marklatex.views.theme import (
    ACCENT,
    ACCENT_HOVER,
    ACCENT_TEXT,
    HOVER,
    LINE,
    MUTED,
    ON_ACCENT,
    SELECTED,
    SURFACE,
    TEXT,
    ui_font,
)

# The look of some buttons' letters: B in bold, I in italics ...
LETTER_LOOKS = {"B": {"weight": "bold"}, "I": {"slant": "italic"}, "H": {"weight": "bold"}}


class Toolbar(ctk.CTkFrame):
    """A row of buttons above the editor, in groups with a thin line between them. It
    is given what each button does, so it doesn't need to know which presenter does
    the work. A button can be a toggle (on: tinted, like Preview), or open a menu
    (Export ▾)."""

    def __init__(self, parent):
        super().__init__(parent, height=44, corner_radius=0, fg_color=SURFACE)
        ctk.CTkFrame(self, height=1, corner_radius=0, fg_color=LINE).pack(side="bottom", fill="x")
        # Each side's buttons have their own frame. The hint goes in the space between them.
        # pack() gives the two groups their room first, so when the hint's text gets
        # longer or shorter, no button moves. (If the buttons moved, the one under the
        # mouse would slide away, the hint would go, the button would slide back ...
        # and the toolbar would flicker.)
        self.groups = {side: ctk.CTkFrame(self, fg_color="transparent")
                       for side in ("left", "right")}
        self.groups["left"].pack(side="left", padx=(6, 0))
        self.groups["right"].pack(side="right", padx=(0, 8))
        self.hint = ctk.CTkLabel(self, text="", text_color=MUTED, anchor="e", font=ui_font(13))
        self.hint.pack(side="left", fill="x", expand=True, padx=8)
        self.buttons = {}                  # label -> button, for set_on()
        self.toggles = set()               # the labels of the toggle buttons

    def add_button(self, label, tooltip, function, side="left", style="quiet"):
        """style: "quiet" (just its words), "toggle" (tinted while on), or "primary"
        (the accent colour: the main thing to do). With side="right", the first one
        added is the one at the right edge."""
        look = LETTER_LOOKS.get(label, {})
        size = 15 if look or len(label) <= 2 else 14
        if style == "primary":
            colours = dict(fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ON_ACCENT)
        else:
            colours = dict(fg_color="transparent", hover_color=HOVER, text_color=TEXT)
        button = ctk.CTkButton(self.groups[side], text=label, width=34 if len(label) <= 3 else 0,
                               height=30, corner_radius=8, command=function, **colours,
                               font=ui_font(size, look.get("weight", "normal"), look.get("slant", "roman")))
        button.pack(side=side, padx=1, pady=6)
        # a simple "tooltip": the hint label says what the button does
        button.bind("<Enter>", lambda event, text=tooltip: self.hint.configure(text=text))
        button.bind("<Leave>", lambda event: self.hint.configure(text=""))
        self.buttons[label] = button
        if style == "toggle":
            self.toggles.add(label)
        return button

    def add_separator(self, side="left"):
        ctk.CTkFrame(self.groups[side], width=1, height=20, corner_radius=0,
                     fg_color=LINE).pack(side=side, padx=6, pady=12)

    def add_menu_button(self, label, tooltip, items, side="left", style="primary"):
        """A button that opens a menu: items is a list of (label, shortcut, function)."""
        menu = tk.Menu(self, tearoff=0)
        for words, shortcut, function in items:
            menu.add_command(label=words, accelerator=shortcut, command=function)
        button = self.add_button(f"{label}  ▾", tooltip, lambda: None, side=side, style=style)

        def open_menu():
            x, y = button.winfo_rootx(), button.winfo_rooty() + button.winfo_height() + 2
            menu.tk_popup(x, y)
            if sys.platform != "darwin":      # (a Mac's menu lets go by itself)
                menu.grab_release()
        button.configure(command=open_menu)
        self.menus = getattr(self, "menus", {})
        self.menus[label] = menu
        return button

    def set_on(self, label, on):
        """A toggle button: tinted, with the accent's words, while it is on."""
        button = self.buttons.get(label)
        if button is not None and label in self.toggles:
            button.configure(fg_color=SELECTED if on else "transparent",
                             text_color=ACCENT_TEXT if on else TEXT)
