import sys
import tkinter as tk

import customtkinter as ctk

from marklatex.views.icons import icon
from marklatex.views.theme import ACCENT_TEXT, HOVER, MUTED, SIDEBAR, SURFACE, TEXT, ui_font
from marklatex.views.tooltip import tip

MAX_LABEL = 24
NAME_WIDTH = 112      # a tab's name takes at least this much room: short names make tabs
                      # as wide as others, with × at their right edge
HEIGHT = 40
STEP = 24             # pixels one step of the mouse wheel moves the tabs
PAGE = 200            # pixels a click on ‹ or › moves them
WHEEL = ("<MouseWheel>", "<Shift-MouseWheel>", "<Button-4>", "<Button-5>")


class TabBar(ctk.CTkFrame):
    """A row of tabs, one per open note: its name on the left, and at its right edge a
    close button that turns into a dot (●) when the note has changes that are not saved.
    The chosen tab has the editor's colour, so it joins the toolbar under it, and an
    accent line on top.

    When there are more tabs than room, the row scrolls sideways: with the mouse wheel
    or the trackpad over the tabs, or with the ‹ › buttons that then show at its right.
    The chosen tab is always scrolled into view."""

    def __init__(self, parent):
        super().__init__(parent, height=HEIGHT, corner_radius=0, fg_color=SIDEBAR)
        self.presenter = None
        self.tabs = {}                     # name -> (frame, label button, close button, top line)
        self.chosen = None

        # ‹ › at the right, shown only when the tabs don't all fit
        self.arrows = ctk.CTkFrame(self, fg_color="transparent")
        for name, words, step in (("forward", "Later tabs", PAGE), ("back", "Earlier tabs", -PAGE)):
            button = ctk.CTkButton(self.arrows, text="", image=icon(name, 16, MUTED), width=26, height=26,
                                   corner_radius=6, fg_color="transparent", hover_color=HOVER,
                                   command=lambda step=step: self.scroll_by(step))
            button.pack(side="right", padx=(0, 2), pady=(6, 0))
            tip(button, words)
        # the tabs, on a canvas that moves sideways under the row
        self.canvas = tk.Canvas(self, height=HEIGHT, highlightthickness=0, borderwidth=0,
                                xscrollincrement=1, background=self._apply_appearance_mode(SIDEBAR))
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = ctk.CTkFrame(self.canvas, height=HEIGHT, corner_radius=0, fg_color=SIDEBAR)
        self.window = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda event: self.after_idle(self.fit))
        self.canvas.bind("<Configure>", lambda event: self.after_idle(self.fit))
        self.wheel(self.canvas)
        self.wheel(self.inner)

    # ---------- scrolling ----------
    def _set_appearance_mode(self, mode_string):
        super()._set_appearance_mode(mode_string)
        self.canvas.configure(background=self._apply_appearance_mode(SIDEBAR))   # (a plain tk canvas)

    def wheel(self, widget):
        """The mouse wheel (or two fingers on a trackpad) over the widget scrolls the tabs."""
        for sequence in WHEEL:
            widget.bind(sequence, self.on_wheel, add="+")

    def on_wheel(self, event):
        if event.num in (4, 5):                                # Linux: a button for each step
            self.scroll_by(-STEP if event.num == 4 else STEP)
        elif sys.platform == "darwin":                         # a Mac: small steps, the trackpad's own
            self.scroll_by(-event.delta * 4)
        else:                                                  # Windows: 120 a notch
            self.scroll_by(-event.delta // 120 * STEP * 2)
        return "break"

    def overflow(self):
        """How many pixels of tabs don't fit (0 if they all do)."""
        return max(0, self.inner.winfo_reqwidth() - self.canvas.winfo_width())

    def scroll_by(self, pixels):
        if self.overflow():
            self.canvas.xview_scroll(int(pixels), "units")

    def fit(self):
        """After a tab comes or goes, or the window is resized: the room to scroll in,
        and the ‹ › buttons only when they are needed."""
        if not self.winfo_exists():
            return
        self.canvas.itemconfigure(self.window, height=self.canvas.winfo_height())
        self.canvas.configure(scrollregion=(0, 0, self.inner.winfo_reqwidth(), HEIGHT))
        if self.overflow():
            if not self.arrows.winfo_ismapped():
                self.arrows.pack(side="right", fill="y", before=self.canvas)
        else:
            self.arrows.pack_forget()
            self.canvas.xview_moveto(0)

    def show(self, name):
        """Scroll the tab called name into view, if it isn't."""
        if name not in self.tabs:
            return
        self.update_idletasks()
        frame = self.tabs[name][0]
        width = max(1, self.inner.winfo_reqwidth())
        left, right = frame.winfo_x(), frame.winfo_x() + frame.winfo_width()
        seen_from = self.canvas.canvasx(0)
        seen_to = seen_from + self.canvas.winfo_width()
        if left < seen_from:
            self.canvas.xview_moveto(max(0, left - 6) / width)
        elif right > seen_to:
            self.canvas.xview_moveto((right + 6 - self.canvas.winfo_width()) / width)

    # ---------- the tabs ----------
    def add_tab(self, name, label=None):
        """name tells tabs apart. label is what the tab shows (a file's name, not its path)."""
        label = label or name
        frame = ctk.CTkFrame(self.inner, corner_radius=0, fg_color="transparent")
        frame.pack(side="left", padx=(6, 0), pady=(6, 0), fill="y")
        line = ctk.CTkFrame(frame, width=1, height=2, corner_radius=0, fg_color="transparent")  # (as wide as
        line.pack(side="top", fill="x")                     # the tab: its fill; not CustomTkinter's 200)
        short = label if len(label) <= MAX_LABEL else label[:MAX_LABEL - 1] + "…"
        button = ctk.CTkButton(frame, text=short, width=NAME_WIDTH, height=30, corner_radius=6, anchor="w",
                               fg_color="transparent", text_color=MUTED, hover_color=HOVER,
                               font=ui_font(14), command=lambda: self.presenter.tab_clicked(name))
        button.pack(side="left", padx=(4, 0))
        close = ctk.CTkButton(frame, text="×", width=24, height=24, corner_radius=6, fg_color="transparent",
                              text_color=MUTED, hover_color=HOVER, font=ui_font(15),
                              command=lambda: self.presenter.tab_close_clicked(name))
        close.pack(side="right", padx=(14, 6))
        for widget in (frame, line, button, close):
            self.wheel(widget)
        self.tabs[name] = (frame, button, close, line)

    def remove_tab(self, name):
        frame, *_ = self.tabs.pop(name)
        frame.destroy()

    def rebuild(self, tabs, dirty_names):
        """Start again from a list of (name, label) (used after a rename)."""
        for frame, *_ in self.tabs.values():
            frame.destroy()
        self.tabs = {}
        for name, label in tabs:
            self.add_tab(name, label)
            self.set_dirty(name, name in dirty_names)
        if self.chosen in self.tabs:
            self.select(self.chosen)

    def select(self, name):
        self.chosen = name
        for tab_name, (frame, button, _, line) in self.tabs.items():
            chosen = tab_name == name
            frame.configure(fg_color=SURFACE if chosen else "transparent")
            line.configure(fg_color=ACCENT_TEXT if chosen else "transparent")
            button.configure(text_color=TEXT if chosen else MUTED,
                             hover_color=SURFACE if chosen else HOVER)
        if name in self.tabs:
            self.after_idle(lambda: self.show(name))

    def set_dirty(self, name, dirty):
        _, _, close, _ = self.tabs[name]
        close.configure(text="●" if dirty else "×")
