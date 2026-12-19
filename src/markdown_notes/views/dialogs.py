"""Small pop-up windows. Presenters never call these directly: they ask a view,
and the view uses one of these. That keeps tkinter out of the presenters."""
from tkinter import filedialog, messagebox

import customtkinter as ctk

from markdown_notes.views.icon import set_dialog_icon


class TextDialog(ctk.CTkToplevel):
    """Asks for one line of text. answer is None if the user pressed Cancel."""

    def __init__(self, parent, title, label, initial=""):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.transient(parent)                  # stay on top of the main window
        set_dialog_icon(self)
        self.answer = None

        ctk.CTkLabel(self, text=label, anchor="w").pack(fill="x", padx=20, pady=(18, 4))
        self.entry = ctk.CTkEntry(self, width=320)
        self.entry.pack(padx=20)
        self.entry.insert(0, initial)
        self.entry.select_range(0, "end")       # typing replaces the old name

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(fill="x", padx=20, pady=18)
        ctk.CTkButton(buttons, text="OK", width=90, command=self.ok).pack(side="right")
        ctk.CTkButton(buttons, text="Cancel", width=90, fg_color="gray40",
                      command=self.destroy).pack(side="right", padx=8)

        self.bind("<Return>", lambda event: self.ok())
        self.bind("<Escape>", lambda event: self.destroy())
        self.after(100, self.entry.focus_set)

    def ok(self):
        self.answer = self.entry.get()
        self.destroy()


def ask_text(parent, title, label, initial=""):
    dialog = TextDialog(parent, title, label, initial)
    dialog.after(50, dialog.grab_set)           # block the main window until it closes
    parent.wait_window(dialog)
    return dialog.answer


def confirm(parent, question):
    return messagebox.askyesno("Are you sure?", question, parent=parent)


def ask_save(parent, name):
    """Returns "save", "discard" or "cancel"."""
    answer = messagebox.askyesnocancel(
        "Save changes?", f'"{name}" has changes that are not saved.\n\nSave them first?',
        parent=parent)
    return {True: "save", False: "discard", None: "cancel"}[answer]


def show_info(parent, title, message):
    messagebox.showinfo(title, message, parent=parent)


def show_error(parent, message):
    messagebox.showerror("Oops", message, parent=parent)


def ask_folder(parent):
    return filedialog.askdirectory(parent=parent, title="Choose a notes folder") or None


def ask_image(parent):
    return filedialog.askopenfilename(
        parent=parent, title="Choose a picture",
        filetypes=[("Pictures", "*.png *.jpg *.jpeg *.gif"), ("All files", "*.*")]) or None


def ask_markdown_file(parent):
    return filedialog.askopenfilename(
        parent=parent, title="Open a Markdown file",
        filetypes=[("Markdown", "*.md *.markdown"), ("Text", "*.txt"), ("All files", "*.*")]) or None


def ask_export_path(parent, name, label, extension):
    return filedialog.asksaveasfilename(
        parent=parent, title="Export", initialfile=f"{name}{extension}",
        defaultextension=extension, filetypes=[(label, f"*{extension}")]) or None
