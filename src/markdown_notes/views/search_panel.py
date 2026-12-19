import customtkinter as ctk

from markdown_notes.models.search import snippet
from markdown_notes.views.repaint import quiet_scrollbar
from markdown_notes.views.theme import MUTED, SELECTED


class SearchPanel(ctk.CTkFrame):
    """A search box, a Regex switch, and the list of results."""

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.presenter = None
        self.entry = ctk.CTkEntry(self, placeholder_text="Search all notes")
        self.entry.pack(fill="x", padx=10, pady=(4, 6))
        self.entry.bind("<KeyRelease>", lambda event: self.presenter.query_changed())
        self.regex = ctk.CTkCheckBox(self, text="Regex", checkbox_width=18, checkbox_height=18,
                                     command=lambda: self.presenter.query_changed())
        self.regex.pack(anchor="w", padx=12)
        self.message = ctk.CTkLabel(self, text="", text_color=MUTED, anchor="w")
        self.message.pack(fill="x", padx=12)
        self.results = ctk.CTkScrollableFrame(self, fg_color="transparent")
        quiet_scrollbar(self.results._scrollbar)              # (see views/repaint.py)
        self.results.pack(fill="both", expand=True, padx=4, pady=4)

    def focus_entry(self):
        self.entry.focus_set()

    # ---------- called by the presenter ----------
    def get_query(self):
        return self.entry.get(), bool(self.regex.get())

    def show_message(self, text):
        self.message.configure(text=text)

    def show_results(self, matches):
        for widget in self.results.winfo_children():
            widget.destroy()
        for match in matches:
            self.add_result(match)

    def add_result(self, match):
        """One result: the note and line on top, a piece of the line below."""
        row = ctk.CTkFrame(self.results, fg_color="transparent", corner_radius=6)
        row.pack(fill="x", pady=1)
        title = ctk.CTkLabel(row, text=f"{match.note}  ·  line {match.line_number}",
                             anchor="w", height=20, font=ctk.CTkFont(weight="bold"))
        title.pack(fill="x", padx=8, pady=(4, 0))
        piece = ctk.CTkLabel(row, text=snippet(match), anchor="w", height=20, text_color=MUTED)
        piece.pack(fill="x", padx=8, pady=(0, 4))
        for widget in (row, title, piece):          # the whole row works like a button
            widget.bind("<Button-1>", lambda event: self.presenter.result_clicked(match))
            widget.bind("<Enter>", lambda event: row.configure(fg_color=SELECTED))
            widget.bind("<Leave>", lambda event: row.configure(fg_color="transparent"))

