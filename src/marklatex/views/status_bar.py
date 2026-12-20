import customtkinter as ctk

from marklatex.views.theme import ACCENT_TEXT, LINE, MUTED, SIDEBAR, ui_font


class StatusBar(ctk.CTkFrame):
    """A thin line of text along the bottom of the window, and a note when a new
    version of MarkLatex is out (with its buttons)."""

    def __init__(self, parent):
        super().__init__(parent, height=28, corner_radius=0, fg_color=SIDEBAR)
        ctk.CTkFrame(self, height=1, corner_radius=0, fg_color=LINE).pack(side="top", fill="x")
        self.message = ctk.CTkLabel(self, text="", text_color=MUTED, anchor="w", font=ui_font(12), height=24)
        self.message.pack(side="left", padx=14)
        self.counts = ctk.CTkLabel(self, text="", text_color=MUTED, font=ui_font(12), height=24)
        self.counts.pack(side="right", padx=14)
        self.update_note = ctk.CTkFrame(self, fg_color="transparent")     # packed when there is one

    def show_message(self, text):
        self.message.configure(text=text)

    def show_counts(self, text):
        self.counts.configure(text=text)

    def show_update(self, text, actions):
        """text: "MarkLatex 1.0.1 is out." ("" hides the note); actions: [(label, command)]."""
        for part in self.update_note.winfo_children():
            part.destroy()
        if not text:
            self.update_note.pack_forget()
            return
        ctk.CTkLabel(self.update_note, text=text, text_color=ACCENT_TEXT,
                     font=ui_font(12, "bold")).pack(side="left", padx=(0, 6))
        for label, command in actions:
            ctk.CTkButton(self.update_note, text=label, command=command, height=22, width=60,
                          font=ui_font(12)).pack(side="left", padx=2, pady=3)
        self.update_note.pack(side="right", padx=6)        # left of the counts
