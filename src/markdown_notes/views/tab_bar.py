import customtkinter as ctk

from markdown_notes.views.theme import MUTED, SELECTED, SIDEBAR, TEXT

MAX_LABEL = 22


class TabBar(ctk.CTkFrame):
    """A row of tabs, one per open note. Each tab has a close button that turns
    into a dot (●) when the note has changes that are not saved."""

    def __init__(self, parent):
        super().__init__(parent, height=40, corner_radius=0, fg_color=SIDEBAR)
        self.presenter = None
        self.tabs = {}                     # name -> (frame, label button, close button)

    def add_tab(self, name):
        frame = ctk.CTkFrame(self, corner_radius=6, fg_color="transparent")
        frame.pack(side="left", padx=(4, 0), pady=4)
        short = name if len(name) <= MAX_LABEL else name[:MAX_LABEL - 1] + "…"
        label = ctk.CTkButton(frame, text=short, width=40, height=28, fg_color="transparent",
                              text_color=TEXT, hover_color=SELECTED,
                              command=lambda: self.presenter.tab_clicked(name))
        label.pack(side="left")
        close = ctk.CTkButton(frame, text="×", width=26, height=26, fg_color="transparent",
                              text_color=MUTED, hover_color=SELECTED,
                              command=lambda: self.presenter.tab_close_clicked(name))
        close.pack(side="left", padx=(0, 4))
        self.tabs[name] = (frame, label, close)

    def remove_tab(self, name):
        frame, _, _ = self.tabs.pop(name)
        frame.destroy()

    def rebuild(self, names, dirty_names):
        """Start again from a list of names (used after a rename)."""
        for frame, _, _ in self.tabs.values():
            frame.destroy()
        self.tabs = {}
        for name in names:
            self.add_tab(name)
            self.set_dirty(name, name in dirty_names)

    def select(self, name):
        for tab_name, (frame, _, _) in self.tabs.items():
            frame.configure(fg_color=SELECTED if tab_name == name else "transparent")

    def set_dirty(self, name, dirty):
        _, _, close = self.tabs[name]
        close.configure(text="●" if dirty else "×")
