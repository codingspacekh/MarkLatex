"""Small pop-up windows. Presenters never call these directly: they ask a view,
and the view uses one of these. That keeps tkinter out of the presenters."""
import tkinter
from tkinter import filedialog, messagebox

import customtkinter as ctk

from marklatex.views.icon import set_dialog_icon
from marklatex.views.theme import HOVER, LINE, MUTED, TEXT, ui_font

SECOND = {"fg_color": "transparent", "hover_color": HOVER, "text_color": TEXT, "border_width": 1,
          "border_color": LINE}        # a button beside the main one: only its frame


def small_window(parent, title):
    """A dialog, hidden until center_on_screen() shows it, so it doesn't jump there."""
    window = ctk.CTkToplevel(parent)
    window.withdraw()
    window.title(title)
    window.resizable(False, False)
    window.transient(parent)
    set_dialog_icon(window)
    window.bind("<Escape>", lambda event: window.destroy())
    return window


def center_on_screen(window, over=None):
    """Put the window in the middle of the screen, or of the window over (the app's),
    and show it. It stays on the screen if over is near an edge. (Tk's own geometry,
    not CustomTkinter's: that one would scale the place as well as the size.)"""
    window.update_idletasks()
    width, height = window.winfo_reqwidth(), window.winfo_reqheight()
    screen_width, screen_height = window.winfo_screenwidth(), window.winfo_screenheight()
    if over is None:
        x, y = (screen_width - width) // 2, (screen_height - height) // 2
    else:
        # From over's outer corner (winfo_x/y: its title bar's top), as geometry places
        # this one: both have a title bar, so the two cancel and it sits in the middle.
        x = over.winfo_x() + (over.winfo_width() - width) // 2
        y = over.winfo_y() + (over.winfo_height() - height) // 2
    x = max(0, min(x, screen_width - width))
    y = max(0, min(y, screen_height - height))
    tkinter.Wm.wm_geometry(window, f"+{x}+{y}")
    window.deiconify()
    window.lift()
    window.focus_force()
    return x, y


class TextDialog:
    """Asks for one line of text (a new note's name, a new name), in the middle of the
    app's window. answer is None if the user pressed Cancel."""

    def __init__(self, parent, title, label, initial=""):
        self.window = window = small_window(parent, title)
        self.answer = None
        ctk.CTkLabel(window, text=title, font=ui_font(17, "bold"), anchor="w").pack(fill="x", padx=22,
                                                                                    pady=(20, 2))
        ctk.CTkLabel(window, text=label, text_color=MUTED, anchor="w").pack(fill="x", padx=22, pady=(0, 8))
        self.entry = ctk.CTkEntry(window, width=340, height=36, corner_radius=8, border_width=1,
                                  border_color=LINE, font=ui_font(15))
        self.entry.pack(padx=22)
        self.entry.insert(0, initial)
        self.entry.select_range(0, "end")       # typing replaces the old name

        buttons = ctk.CTkFrame(window, fg_color="transparent")
        buttons.pack(fill="x", padx=22, pady=(18, 20))
        ctk.CTkButton(buttons, text="OK", width=96, height=34, font=ui_font(14, "bold"),
                      command=self.ok).pack(side="right")
        ctk.CTkButton(buttons, text="Cancel", width=96, height=34, **SECOND,
                      command=window.destroy).pack(side="right", padx=8)

        window.bind("<Return>", lambda event: self.ok())
        center_on_screen(window, over=parent.winfo_toplevel())
        window.after(100, self.entry.focus_set)

    def ok(self):
        self.answer = self.entry.get()
        self.window.destroy()


def ask_text(parent, title, label, initial=""):
    dialog = TextDialog(parent, title, label, initial)
    dialog.window.after(50, dialog.window.grab_set)    # block the main window until it closes
    parent.wait_window(dialog.window)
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
