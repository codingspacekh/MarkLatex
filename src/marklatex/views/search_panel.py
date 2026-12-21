import customtkinter as ctk

from marklatex.views.repaint import quiet_scrollbar
from marklatex.views.theme import MUTED, SELECTED, slim


class SearchPanel(ctk.CTkFrame):
    """A box to type a note's name in, and the notes whose names match it."""

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.presenter = None
        self.entry = ctk.CTkEntry(self, placeholder_text="Find a note by its name")
        self.entry.pack(fill="x", padx=10, pady=(4, 6))
        self.entry.bind("<KeyRelease>", self.key_released)
        self.message = ctk.CTkLabel(self, text="", text_color=MUTED, anchor="w")
        self.message.pack(fill="x", padx=12)
        self.results = ctk.CTkScrollableFrame(self, fg_color="transparent")
        slim(quiet_scrollbar(self.results._scrollbar))              # (see views/repaint.py)
        self.results.pack(fill="both", expand=True, padx=4, pady=4)

    def focus_entry(self):
        self.entry.focus_set()
        self.entry.select_range(0, "end")                 # typing again replaces the old name

    def key_released(self, event):
        if event.keysym in ("Return", "KP_Enter"):        # Enter: open the first one found
            self.presenter.open_first()
        else:
            self.presenter.query_changed()

    # ---------- called by the presenter ----------
    def get_query(self):
        return self.entry.get()

    def show_message(self, text):
        self.message.configure(text=text)

    def show_results(self, notes):
        """notes: (name, when it was edited), the first one is what Enter opens."""
        for widget in self.results.winfo_children():
            widget.destroy()
        for name, when in notes:
            self.add_result(name, when)

    def add_result(self, name, when):
        """One note: its name on top, when it was edited below."""
        row = ctk.CTkFrame(self.results, fg_color="transparent", corner_radius=6)
        row.pack(fill="x", pady=1)
        title = ctk.CTkLabel(row, text=name, anchor="w", justify="left", wraplength=210,
                             font=ctk.CTkFont(weight="bold"))
        title.pack(fill="x", padx=8, pady=(4, 0))
        piece = ctk.CTkLabel(row, text=when, anchor="w", height=18, text_color=MUTED)
        piece.pack(fill="x", padx=8, pady=(0, 4))
        for widget in (row, title, piece):          # the whole row works like a button
            widget.bind("<Button-1>", lambda event: self.presenter.result_clicked(name))
            widget.bind("<Enter>", lambda event: row.configure(fg_color=SELECTED))
            widget.bind("<Leave>", lambda event: row.configure(fg_color="transparent"))

