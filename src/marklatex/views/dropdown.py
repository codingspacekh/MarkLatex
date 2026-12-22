"""Drop-down lists in the app's own look: the tag filter, the preview font, Export ▾.

CustomTkinter's CTkOptionMenu, and tkinter's Menu, open the system's plain menu. A
Popup is a small floating list under its button: rounded, a pale highlight under the
mouse, a ✓ beside the chosen one (or an icon beside each), shortcuts at the right, and
a scrollbar when there are many. It closes when one is chosen, on Escape, or on a click
anywhere else.
"""
import sys
import tkinter as tk
from dataclasses import dataclass
from typing import Any, Callable, Optional

import customtkinter as ctk

from marklatex.views.icons import icon
from marklatex.views.repaint import quiet_scrollbar
from marklatex.views.theme import ACCENT_TEXT, HOVER, LINE, MUTED, SELECTED, SURFACE, TEXT, slim, ui_font

ROW = 30                       # each choice's height
MOST = 10                      # more than this many: the list scrolls
CORNER = "#010203"             # Windows: the colour that is see-through (round corners)


@dataclass
class Row:
    words: str
    run: Callable[[], Any]
    shortcut: str = ""
    icon: str = ""                       # an icon before the words ...
    chosen: Optional[bool] = None        # ... or, in a list to choose from, a ✓ (or room for one)


def right_label(button, text="", image=None, colour=MUTED, back=SURFACE, hover=HOVER, size=None):
    """A label at the button's right edge (its ▾, a shortcut) that acts as part of it:
    it takes the button's clicks, and its colour follows the mouse with the button's."""
    label = ctk.CTkLabel(button, text=text, image=image, text_color=colour, fg_color=back, height=18,
                         width=size or 0, font=ui_font(13))
    label.place(relx=1, rely=0.5, x=-12, anchor="e")
    label.bind("<Button-1>", lambda event: button.invoke())
    label.bind("<Enter>", lambda event: (button._on_enter(), label.configure(fg_color=hover)))
    label.bind("<Leave>", lambda event: (button._on_leave(), label.configure(fg_color=back)))
    button.bind("<Enter>", lambda event: label.configure(fg_color=hover), add="+")
    button.bind("<Leave>", lambda event: label.configure(fg_color=back), add="+")
    return label


class Popup:
    """The floating list under its owner, a button: Popup(owner).toggle(rows)."""

    def __init__(self, owner):
        self.owner = owner
        self.window = None
        self.watching = False               # the window's clicks and moves, once open() is first used

    def toggle(self, rows, width=0):
        """rows: Row, or None for a line."""
        if self.window is not None:
            self.close()
        else:
            self.open(rows, width)

    def open(self, rows, width=0):
        owner = self.owner
        window = self.window = tk.Toplevel(owner)
        # Under the owner from the start, so it never shows at the screen's corner first.
        # (Not hidden till then: withdraw() or -alpha makes a Mac's round corners black.)
        window.wm_geometry(f"+{owner.winfo_rootx()}+{owner.winfo_rooty() + owner.winfo_height() + 4}")
        window.wm_overrideredirect(True)        # no title bar
        if sys.platform == "darwin":            # see-through round corners (a Mac "help"
            window.configure(background="systemTransparent")      # window draws them black)
            window.wm_attributes("-transparent", True)
            back = "systemTransparent"
        elif sys.platform == "win32":
            window.configure(background=CORNER)
            window.wm_attributes("-transparentcolor", CORNER)
            back = CORNER
        else:
            back = "transparent"
        window.wm_attributes("-topmost", True)
        frame = ctk.CTkFrame(window, corner_radius=10, fg_color=SURFACE, border_width=1, border_color=LINE,
                             bg_color=back)
        frame.pack(fill="both", expand=True)
        width = max(width, owner.winfo_width(), 160)
        if len(rows) > MOST:
            inside = ctk.CTkScrollableFrame(frame, fg_color="transparent", height=MOST * ROW,
                                            width=width - 40)
            slim(quiet_scrollbar(inside._scrollbar))
            inside.pack(fill="both", expand=True, padx=4, pady=4)
        else:
            inside = ctk.CTkFrame(frame, fg_color="transparent")
            inside.pack(fill="both", expand=True, padx=5, pady=5)
        for row in rows:
            if row is None:                     # a line between groups
                ctk.CTkFrame(inside, height=1, fg_color=LINE).pack(fill="x", padx=6, pady=4)
            else:
                self.add_row(inside, row)

        window.update_idletasks()
        height = window.winfo_reqheight()
        x, y = owner.winfo_rootx(), owner.winfo_rooty() + owner.winfo_height() + 4
        top = owner.winfo_toplevel()
        right = top.winfo_rootx() + top.winfo_width() - 8      # inside the window, at the right
        x = max(0, min(x, right - width, owner.winfo_screenwidth() - width))
        bottom = min(top.winfo_rooty() + top.winfo_height(), owner.winfo_screenheight() - 40)
        if y + height > bottom:                  # no room below, in the window: above
            y = max(0, owner.winfo_rooty() - height - 4)
        window.wm_geometry(f"{width}x{height}+{x}+{y}")
        window.bind("<Escape>", lambda event: self.close())
        if not self.watching:
            # Bound once and kept: before Python 3.13, unbind() takes away every binding of
            # the event, CustomTkinter's own too. While the list is closed they do nothing.
            self.watching = True
            top.bind("<Button-1>", self.click_elsewhere, add="+")
            top.bind("<Configure>", lambda event: event.widget is top and self.close(), add="+")
            top.bind("<Escape>", lambda event: self.close(), add="+")

    def add_row(self, inside, row):
        chosen = bool(row.chosen)
        if row.chosen is not None:              # a list to choose from: ✓, or room for one
            picture = icon("check", 16, ACCENT_TEXT if chosen else SURFACE)
        else:
            picture = icon(row.icon, 16) if row.icon else None
        back = SELECTED if chosen else SURFACE
        button = ctk.CTkButton(inside, text=row.words, height=ROW, anchor="w", corner_radius=6,
                               fg_color=back, hover_color=HOVER, image=picture, compound="left",
                               text_color=ACCENT_TEXT if chosen else TEXT,
                               font=ui_font(14, "bold" if chosen else "normal"),
                               command=lambda: self.choose(row))
        button.pack(fill="x", pady=1)
        if row.shortcut:
            right_label(button, text=row.shortcut, back=back)

    def choose(self, row):
        self.close()
        row.run()

    def click_elsewhere(self, event):
        """A click in the window, but not on the owner: close the list."""
        if self.window is None:
            return
        widget = event.widget
        while widget is not None:
            if widget is self.owner:
                return                          # the owner: its toggle() does it
            widget = getattr(widget, "master", None)
        self.close()

    def close(self):
        if self.window is None:
            return
        self.window.destroy()
        self.window = None


class Dropdown(ctk.CTkButton):
    """A box showing the chosen value; a click lists the others. Like CTkOptionMenu:
    Dropdown(parent, values, command), .set(), .get(), .configure(values=[...])."""

    def __init__(self, parent, values, command=None, height=32, **options):
        self.values = list(values)
        self.chosen = self.values[0] if self.values else ""
        self.on_choose = command
        super().__init__(parent, text=self.chosen, height=height, anchor="w", corner_radius=8,
                         fg_color=SURFACE, hover_color=HOVER, text_color=TEXT, border_width=1,
                         border_color=LINE, font=ui_font(14), command=self.toggle, **options)
        self.list = Popup(self)
        right_label(self, image=icon("chevron", 16, MUTED), size=18)   # the ▾, at the right edge

    @property
    def popup(self):
        return self.list.window

    # ---------- like CTkOptionMenu ----------
    def set(self, value):
        self.chosen = value
        super().configure(text=value)

    def get(self):
        return self.chosen

    def configure(self, require_redraw=False, **options):
        if "values" in options:
            self.values = list(options.pop("values"))
        if options:
            super().configure(require_redraw, **options)

    # ---------- the list ----------
    def rows(self):
        return [Row(value, lambda value=value: self.choose(value), chosen=value == self.chosen)
                for value in self.values]

    def toggle(self):
        self.list.toggle(self.rows())

    def open(self):
        self.list.open(self.rows())

    def close(self):
        self.list.close()

    def choose(self, value):
        self.close()
        self.set(value)
        if self.on_choose is not None:
            self.on_choose(value)
