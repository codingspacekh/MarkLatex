import customtkinter as ctk

from markdown_notes.views.theme import MONO, SYNTAX

EMPTY_MESSAGE = "Open a note from the list, or press + New."


class Editor(ctk.CTkFrame):
    """The box you type in. It tells the presenter every time the text changes."""

    def __init__(self, parent):
        super().__init__(parent, corner_radius=0, fg_color="transparent")
        self.presenter = None
        self.textbox = ctk.CTkTextbox(self, wrap="word", undo=True, border_spacing=12,
                                      font=ctk.CTkFont(family=MONO, size=15))
        self.textbox.pack(fill="both", expand=True)
        # tkinter sets a "modified" flag when the text changes and sends <<Modified>>.
        self.textbox.bind("<<Modified>>", self.on_modified)
        self.apply_colors()
        self.clear()

    def apply_colors(self):
        """Give each highlighter tag its colour for light or dark mode.
        (CTkTextbox doesn't allow a different font in a tag, so we only use colour.)"""
        for tag, color in SYNTAX[ctk.get_appearance_mode()].items():
            self.textbox.tag_config(tag, foreground=color)

    def on_modified(self, event):
        inner = self.textbox._textbox                  # the tkinter Text inside CTkTextbox
        if inner.edit_modified():
            inner.edit_modified(False)                 # reset, so the next change sends it again
            if self.presenter and self.textbox.cget("state") == "normal":
                self.presenter.text_changed(self.get_text())

    # ---------- called by the presenter ----------
    def get_text(self):
        return self.textbox.get("1.0", "end-1c")       # end-1c: without tkinter's extra newline

    def show_text(self, text):
        self.textbox.configure(state="normal")
        self.textbox.delete("1.0", "end")
        self.textbox.insert("1.0", text)
        self.textbox.edit_reset()                      # Ctrl+Z can't undo back into another note
        self.textbox.mark_set("insert", "1.0")
        self.textbox.see("1.0")
        self.textbox.focus_set()

    def set_font_size(self, size):
        self.textbox.configure(font=ctk.CTkFont(family=MONO, size=size))

    def show_highlights(self, spans):
        """spans is a list of (tag, start, end) from markup/highlighter.py."""
        for tag in SYNTAX["Dark"]:
            self.textbox.tag_remove(tag, "1.0", "end")
        for tag, start, end in spans:
            self.textbox.tag_add(tag, f"1.0 + {start} chars", f"1.0 + {end} chars")

    def show_match(self, line_number, start, end):
        """Select a search result and scroll to it."""
        inner = self.textbox._textbox
        first, last = f"{line_number}.{start}", f"{line_number}.{end}"
        inner.tag_remove("sel", "1.0", "end")
        inner.tag_add("sel", first, last)
        inner.mark_set("insert", last)
        inner.see(first)
        inner.focus_set()

    def get_selection(self):
        """(all the text, start, end). With nothing selected, start == end == the cursor."""
        inner = self.textbox._textbox
        if inner.tag_ranges("sel"):
            first, last = "sel.first", "sel.last"
        else:
            first = last = "insert"
        return self.get_text(), self.offset(first), self.offset(last)

    def offset(self, index):
        """Turn a tkinter index like "3.5" (line 3, column 5) into a character count."""
        return len(self.textbox.get("1.0", index))

    def apply_change(self, change):
        """Do a Change from markup/format.py: replace some text, then select."""
        def index(offset):
            return f"1.0 + {offset} chars"
        inner = self.textbox._textbox
        inner.edit_separator()                          # Ctrl+Z undoes the whole change at once
        inner.delete(index(change.start), index(change.end))
        inner.insert(index(change.start), change.new_text)
        inner.edit_separator()
        inner.tag_remove("sel", "1.0", "end")
        first, last = change.select
        if first != last:
            inner.tag_add("sel", index(first), index(last))
        inner.mark_set("insert", index(last))
        inner.see("insert")
        inner.focus_set()

    def clear(self):
        self.show_text(EMPTY_MESSAGE)
        self.textbox.configure(state="disabled")
