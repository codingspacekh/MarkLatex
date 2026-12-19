import customtkinter as ctk

from markdown_notes.views.theme import MUTED, SIDEBAR


class StatusBar(ctk.CTkFrame):
    """A thin line of text along the bottom of the window."""

    def __init__(self, parent):
        super().__init__(parent, height=28, corner_radius=0, fg_color=SIDEBAR)
        self.message = ctk.CTkLabel(self, text="", text_color=MUTED, anchor="w")
        self.message.pack(side="left", padx=12)
        self.counts = ctk.CTkLabel(self, text="", text_color=MUTED)
        self.counts.pack(side="right", padx=12)

    def show_message(self, text):
        self.message.configure(text=text)

    def show_counts(self, text):
        self.counts.configure(text=text)
