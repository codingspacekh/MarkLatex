"""A drop-down list in the app's own look, for the tag filter and the preview font.

CustomTkinter's CTkOptionMenu opens the system's plain menu. This one opens a small
floating list under the box: rounded, a pale highlight under the mouse, a ✓ beside the
chosen one, and a scrollbar when there are many. It closes when one is chosen, on
Escape, or on a click anywhere else.
"""
import sys
import tkinter as tk

import customtkinter as ctk

from marklatex.views.icons import icon
from marklatex.views.repaint import quiet_scrollbar
from marklatex.views.theme import ACCENT_TEXT, HOVER, LINE, MUTED, SELECTED, SURFACE, TEXT, slim, ui_font

ROW = 30                       # each choice's height
MOST = 10                      # more than this many: the list scrolls
CORNER = "#010203"             # Windows: the colour that is see-through (round corners)


class Dropdown(ctk.CTkButton):
    """Like CTkOptionMenu: Dropdown(parent, values, command), .set(), .get(),
    .configure(values=[...])."""

    def __init__(self, parent, values, command=None, height=32, **options):
        self.values = list(values)
        self.chosen = self.values[0] if self.values else ""
        self.on_choose = command
        self.popup = None
        self.watching = False               # the window's clicks and moves, once open() is first used
        super().__init__(parent, text=self.chosen, height=height, anchor="w", corner_radius=8,
                         fg_color=SURFACE, hover_color=HOVER, text_color=TEXT, border_width=1,
                         border_color=LINE, font=ui_font(14), command=self.toggle, **options)
        # the ▾ at the right edge, whatever the words' length; it acts as part of the box
        arrow = ctk.CTkLabel(self, text="", image=icon("chevron", 16, MUTED), fg_color=SURFACE, width=18,
                             height=18)
        arrow.place(relx=1, rely=0.5, x=-12, anchor="e")
        arrow.bind("<Button-1>", lambda event: self.toggle())
        arrow.bind("<Enter>", lambda event: (self._on_enter(), arrow.configure(fg_color=HOVER)))
        arrow.bind("<Leave>", lambda event: (self._on_leave(), arrow.configure(fg_color=SURFACE)))
        self.bind("<Enter>", lambda event: arrow.configure(fg_color=HOVER), add="+")
        self.bind("<Leave>", lambda event: arrow.configure(fg_color=SURFACE), add="+")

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
    def toggle(self):
        if self.popup is not None:
            self.close()
        else:
            self.open()

    def open(self):
        popup = self.popup = tk.Toplevel(self)
        if sys.platform == "darwin":            # no title bar, takes no focus; see-through corners
            popup.tk.call("::tk::unsupported::MacWindowStyle", "style", popup._w, "help", "noActivates")
            popup.configure(background="systemTransparent")
            popup.wm_attributes("-transparent", True)
            back = "transparent"
        else:
            popup.wm_overrideredirect(True)
            if sys.platform == "win32":
                popup.configure(background=CORNER)
                popup.wm_attributes("-transparentcolor", CORNER)
                back = CORNER
            else:
                back = "transparent"
        popup.wm_attributes("-topmost", True)
        frame = ctk.CTkFrame(popup, corner_radius=10, fg_color=SURFACE, border_width=1, border_color=LINE,
                             bg_color=back)
        frame.pack(fill="both", expand=True)
        width = max(self.winfo_width(), 160)
        if len(self.values) > MOST:
            rows = ctk.CTkScrollableFrame(frame, fg_color="transparent", height=MOST * ROW, width=width - 40)
            slim(quiet_scrollbar(rows._scrollbar))
            rows.pack(fill="both", expand=True, padx=4, pady=4)
        else:
            rows = ctk.CTkFrame(frame, fg_color="transparent")
            rows.pack(fill="both", expand=True, padx=5, pady=5)
        tick, blank = icon("check", 16, ACCENT_TEXT), icon("check", 16, SURFACE)
        for value in self.values:
            chosen = value == self.chosen
            ctk.CTkButton(rows, text=value, height=ROW, anchor="w", corner_radius=6,
                          fg_color=SELECTED if chosen else "transparent", hover_color=HOVER,
                          text_color=ACCENT_TEXT if chosen else TEXT, image=tick if chosen else blank,
                          compound="left", font=ui_font(14, "bold" if chosen else "normal"),
                          command=lambda value=value: self.choose(value)).pack(fill="x", pady=1)
        popup.update_idletasks()
        x, y = self.winfo_rootx(), self.winfo_rooty() + self.winfo_height() + 4
        height = popup.winfo_reqheight()
        if y + height > self.winfo_screenheight() - 40:                # no room below: above
            y = self.winfo_rooty() - height - 4
        popup.wm_geometry(f"{width}x{height}+{x}+{y}")
        popup.bind("<Escape>", lambda event: self.close())
        if not self.watching:
            # Bound once and kept: before Python 3.13, unbind() takes away every binding of
            # the event, CustomTkinter's own too. While the list is closed they do nothing.
            self.watching = True
            top = self.winfo_toplevel()
            top.bind("<Button-1>", self.click_elsewhere, add="+")
            top.bind("<Configure>", lambda event: event.widget is top and self.close(), add="+")
            top.bind("<Escape>", lambda event: self.close(), add="+")

    def click_elsewhere(self, event):
        """A click in the window, but not on the box: close the list."""
        if self.popup is None:
            return
        widget = event.widget
        while widget is not None:
            if widget is self:
                return                          # the box: toggle() does it
            widget = getattr(widget, "master", None)
        self.close()

    def choose(self, value):
        self.close()
        self.set(value)
        if self.on_choose is not None:
            self.on_choose(value)

    def close(self):
        if self.popup is None:
            return
        self.popup.destroy()
        self.popup = None
