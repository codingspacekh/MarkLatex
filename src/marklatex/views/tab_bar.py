import customtkinter as ctk

from marklatex.views.theme import ACCENT_TEXT, HOVER, MUTED, SIDEBAR, SURFACE, TEXT, ui_font

MAX_LABEL = 24
NAME_WIDTH = 112      # a tab's name takes at least this much room: short names make tabs
                      # as wide as others, with × at their right edge


class TabBar(ctk.CTkFrame):
    """A row of tabs, one per open note: its name on the left, and at its right edge a
    close button that turns into a dot (●) when the note has changes that are not saved.
    The chosen tab has the editor's colour, so it joins the toolbar under it, and an
    accent line on top."""

    def __init__(self, parent):
        super().__init__(parent, height=40, corner_radius=0, fg_color=SIDEBAR)
        self.presenter = None
        self.tabs = {}                     # name -> (frame, label button, close button, top line)
        self.chosen = None

    def add_tab(self, name, label=None):
        """name tells tabs apart. label is what the tab shows (a file's name, not its path)."""
        label = label or name
        frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        frame.pack(side="left", padx=(6, 0), pady=(6, 0), fill="y")
        line = ctk.CTkFrame(frame, width=1, height=2, corner_radius=0, fg_color="transparent")  # (as wide as
        #                                                  the tab: its fill; not CustomTkinter's 200)
        line.pack(side="top", fill="x")
        short = label if len(label) <= MAX_LABEL else label[:MAX_LABEL - 1] + "…"
        button = ctk.CTkButton(frame, text=short, width=NAME_WIDTH, height=30, corner_radius=6, anchor="w",
                               fg_color="transparent", text_color=MUTED, hover_color=HOVER,
                               font=ui_font(14), command=lambda: self.presenter.tab_clicked(name))
        button.pack(side="left", padx=(4, 0))
        close = ctk.CTkButton(frame, text="×", width=24, height=24, corner_radius=6, fg_color="transparent",
                              text_color=MUTED, hover_color=HOVER, font=ui_font(15),
                              command=lambda: self.presenter.tab_close_clicked(name))
        close.pack(side="right", padx=(14, 6))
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

    def set_dirty(self, name, dirty):
        _, _, close, _ = self.tabs[name]
        close.configure(text="●" if dirty else "×")
