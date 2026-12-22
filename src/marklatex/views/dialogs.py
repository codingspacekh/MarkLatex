"""Small pop-up windows. Presenters never call these directly: they ask a view,
and the view uses one of these. That keeps tkinter out of the presenters."""
import tkinter
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from marklatex.config import short_path
from marklatex.views.icon import set_dialog_icon
from marklatex.views.theme import DANGER_FILL, DANGER_HOVER, HOVER, LINE, MUTED, TEXT, ui_font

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


def center_on_screen(window, over=None, size=None):
    """Put the window in the middle of the screen, or of the window over (the app's),
    and show it. It stays on the screen if over is near an edge. (Tk's own geometry,
    not CustomTkinter's: that one would scale the place as well as the size.)"""
    window.update_idletasks()
    width, height = size or (window.winfo_reqwidth(), window.winfo_reqheight())
    screen_width, screen_height = window.winfo_screenwidth(), window.winfo_screenheight()
    if over is not None and not over.winfo_ismapped():
        over = None          # not on the screen (yet): Tk doesn't know its size, so the screen's middle
    if over is None:
        x, y = (screen_width - width) // 2, (screen_height - height) // 2
    else:
        # From over's outer corner (winfo_x/y: its title bar's top), as geometry places
        # this one: both have a title bar, so the two cancel and it sits in the middle.
        x = over.winfo_x() + (over.winfo_width() - width) // 2
        y = over.winfo_y() + (over.winfo_height() - height) // 2
    x = max(0, min(x, screen_width - width))
    y = max(0, min(y, screen_height - height))
    tkinter.Wm.wm_geometry(window, f"{width}x{height}+{x}+{y}" if size else f"+{x}+{y}")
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


class ChoiceDialog:
    """A question in the middle of the app's window, with a button for each answer:
    buttons is a list of (words, answer, look), the main one last; its look is
    "primary", "danger" (red: Delete) or "second". Escape or closing it answers
    cancel."""

    def __init__(self, parent, title, message, buttons, cancel=None):
        self.window = window = small_window(parent, title)
        self.answer = cancel
        window.bind("<Escape>", lambda event: self.done(cancel))
        window.protocol("WM_DELETE_WINDOW", lambda: self.done(cancel))
        ctk.CTkLabel(window, text=title, font=ui_font(17, "bold"), anchor="w").pack(fill="x", padx=22,
                                                                                    pady=(20, 4))
        ctk.CTkLabel(window, text=message, anchor="w", justify="left", wraplength=340, width=340,
                     text_color=MUTED).pack(fill="x", padx=22)       # as wide as the name box
        row = ctk.CTkFrame(window, fg_color="transparent")
        row.pack(fill="x", padx=22, pady=(20, 20))
        for words, answer, look in reversed(buttons):          # packed from the right edge
            style = {"primary": {"font": ui_font(14, "bold")},
                     "danger": {"font": ui_font(14, "bold"), "fg_color": DANGER_FILL,
                                "hover_color": DANGER_HOVER, "text_color": "#ffffff"},
                     "second": SECOND}[look]
            button = ctk.CTkButton(row, text=words, width=96, height=34,
                                   command=lambda answer=answer: self.done(answer), **style)
            button.pack(side="right", padx=(8, 0))
        window.bind("<Return>", lambda event: self.done(buttons[-1][1]))
        center_on_screen(window, over=parent.winfo_toplevel())

    def done(self, answer):
        self.answer = answer
        self.window.destroy()


def ask_choice(parent, title, message, buttons, cancel=None):
    dialog = ChoiceDialog(parent, title, message, buttons, cancel)
    dialog.window.after(50, dialog.window.grab_set)    # block the main window until it closes
    parent.wait_window(dialog.window)
    return dialog.answer


def confirm(parent, question, action="Yes"):
    """Yes or no. action is the yes button's words: "Delete" makes it red."""
    if action == "Delete":
        return ask_choice(parent, "Delete note", question,
                          [("Cancel", False, "second"), ("Delete", True, "danger")], cancel=False)
    return ask_choice(parent, "Are you sure?", question,
                      [("No", False, "second"), (action, True, "primary")], cancel=False)


def ask_save(parent, name):
    """Returns "save", "discard" or "cancel"."""
    return ask_choice(parent, "Save changes?", f'"{name}" has changes that are not saved. Save them first?',
                      [("Don't save", "discard", "second"), ("Cancel", "cancel", "second"),
                       ("Save", "save", "primary")], cancel="cancel")


def show_info(parent, title, message):
    """A message to read, with OK: in the app's look, not the system's plain box."""
    ask_choice(parent, title, message, [("OK", True, "primary")], cancel=True)


def show_error(parent, message):
    ask_choice(parent, "Something went wrong", message, [("OK", True, "primary")], cancel=True)


class ShortcutsDialog:
    """Help ▸ Keyboard Shortcuts: each key in a little box, and what it does, in two
    columns. shortcuts: (key, what it does), like ("Cmd+B", "Bold")."""

    def __init__(self, parent, shortcuts):
        self.window = window = small_window(parent, "Keyboard shortcuts")
        ctk.CTkLabel(window, text="Keyboard shortcuts", font=ui_font(17, "bold"), anchor="w").pack(
            fill="x", padx=22, pady=(20, 2))
        ctk.CTkLabel(window, text="They are also in the menus, and in each button's tooltip.",
                     text_color=MUTED, anchor="w").pack(fill="x", padx=22, pady=(0, 12))
        columns = ctk.CTkFrame(window, fg_color="transparent")
        columns.pack(fill="x", padx=22)
        half = (len(shortcuts) + 1) // 2
        for number, part in enumerate((shortcuts[:half], shortcuts[half:])):
            column = ctk.CTkFrame(columns, fg_color="transparent")
            column.grid(row=0, column=number, sticky="n", padx=(0, 28) if number == 0 else 0)
            for row, (key, does) in enumerate(part):
                ctk.CTkLabel(column, text=key_words(key), font=ui_font(13, "bold"), fg_color=HOVER,
                             corner_radius=6, height=24, width=64).grid(row=row, column=0, sticky="w", pady=3)
                ctk.CTkLabel(column, text=does, anchor="w", font=ui_font(14)).grid(
                    row=row, column=1, sticky="w", padx=(12, 0))
        row = ctk.CTkFrame(window, fg_color="transparent")
        row.pack(fill="x", padx=22, pady=(18, 20))
        ctk.CTkButton(row, text="Close", width=96, height=34, font=ui_font(14, "bold"),
                      command=window.destroy).pack(side="right")
        window.bind("<Return>", lambda event: window.destroy())
        center_on_screen(window, over=parent.winfo_toplevel())


def key_words(key):
    """ "Cmd+B" as a Mac writes it, ⌘B; "Ctrl+B" stays."""
    return "⌘" + key[4:] if key.startswith("Cmd+") else key


def show_shortcuts(parent, shortcuts):
    dialog = ShortcutsDialog(parent, shortcuts)
    dialog.window.after(50, dialog.window.grab_set)
    parent.wait_window(dialog.window)


def ask_folder(parent, title="Open a project: choose its folder"):
    return filedialog.askdirectory(parent=parent, title=title) or None


KIND_WORDS = {"Empty": "One empty note to start from.",
              "Book": "A book note with the contents, and two chapter notes it puts together.",
              "Exam paper": "An exam paper: a front page with a box for the candidate, and questions.",
              "Worksheet": "A worksheet: name and class boxes, and questions with space to answer.",
              "Cheat sheet": "A maths cheat sheet to change: a note for each topic, and a style they share."}


class NewProjectDialog:
    """New Project: its name, the folder it goes in, and what kind of notes it starts
    with. answer is (name, folder, kind), or None for Cancel."""

    def __init__(self, parent, folder, kinds):
        self.window = window = small_window(parent, "New project")
        self.answer = None
        self.folder = str(folder)
        ctk.CTkLabel(window, text="New project", font=ui_font(17, "bold"), anchor="w").pack(
            fill="x", padx=22, pady=(20, 2))
        ctk.CTkLabel(window, text="A project is a folder of notes: a book, a course, a set of papers.",
                     text_color=MUTED, anchor="w").pack(fill="x", padx=22, pady=(0, 12))
        ctk.CTkLabel(window, text="Name", anchor="w", font=ui_font(13, "bold")).pack(fill="x", padx=22)
        self.entry = ctk.CTkEntry(window, width=380, height=36, corner_radius=8, border_width=1,
                                  border_color=LINE, font=ui_font(15))
        self.entry.pack(fill="x", padx=22, pady=(2, 12))

        ctk.CTkLabel(window, text="Where", anchor="w", font=ui_font(13, "bold")).pack(fill="x", padx=22)
        where = ctk.CTkFrame(window, fg_color="transparent")
        where.pack(fill="x", padx=22, pady=(2, 12))
        self.where = ctk.CTkLabel(where, text="", anchor="w", text_color=MUTED)
        self.where.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(where, text="Change…", width=86, height=30, **SECOND,
                      command=self.choose_folder).pack(side="right")

        ctk.CTkLabel(window, text="Start with", anchor="w", font=ui_font(13, "bold")).pack(fill="x", padx=22)
        self.kind = ctk.CTkSegmentedButton(window, values=list(kinds), height=32, command=self.show_kind)
        self.kind.pack(fill="x", padx=22, pady=(4, 4))
        self.kind_words = ctk.CTkLabel(window, text="", text_color=MUTED, anchor="w", justify="left",
                                       wraplength=380)
        self.kind_words.pack(fill="x", padx=22)
        self.kind.set(kinds[0])
        self.show_kind(kinds[0])

        buttons = ctk.CTkFrame(window, fg_color="transparent")
        buttons.pack(fill="x", padx=22, pady=(18, 20))
        ctk.CTkButton(buttons, text="Make It", width=96, height=34, font=ui_font(14, "bold"),
                      command=self.ok).pack(side="right")
        ctk.CTkButton(buttons, text="Cancel", width=96, height=34, **SECOND,
                      command=window.destroy).pack(side="right", padx=8)
        self.entry.bind("<KeyRelease>", lambda event: self.show_where())
        self.show_where()
        window.bind("<Return>", lambda event: self.ok())
        center_on_screen(window, over=parent.winfo_toplevel())
        window.after(100, self.entry.focus_set)

    def show_kind(self, kind):
        self.kind_words.configure(text=KIND_WORDS.get(kind, ""))

    def show_where(self):
        name = " ".join(self.entry.get().split())
        self.where.configure(text=short_path(Path(self.folder) / name))      # where it will be made

    def choose_folder(self):
        folder = ask_folder(self.window, "Where to make the project")
        if folder:
            self.folder = folder
            self.show_where()

    def ok(self):
        name = self.entry.get().strip()
        if not name:
            self.entry.focus_set()
            return
        self.answer = (name, self.folder, self.kind.get())
        self.window.destroy()


def ask_new_project(parent, folder, kinds):
    dialog = NewProjectDialog(parent, folder, kinds)
    dialog.window.after(50, dialog.window.grab_set)
    parent.wait_window(dialog.window)
    return dialog.answer


def ask_image(parent):
    return filedialog.askopenfilename(
        parent=parent, title="Choose a picture",
        filetypes=[("Pictures", "*.png *.jpg *.jpeg *.gif"), ("All files", "*.*")]) or None


def ask_markdown_file(parent):
    return filedialog.askopenfilename(
        parent=parent, title="Open a Markdown file",
        filetypes=[("Markdown", "*.md *.markdown"), ("Styles", "*.style"), ("Text", "*.txt"),
                   ("All files", "*.*")]) or None


def ask_latex_file(parent):
    return filedialog.askopenfilename(
        parent=parent, title="Import a LaTeX file",
        filetypes=[("LaTeX", "*.tex *.ltx"), ("All files", "*.*")]) or None


def ask_export_path(parent, name, label, extension):
    return filedialog.asksaveasfilename(
        parent=parent, title="Export", initialfile=f"{name}{extension}",
        defaultextension=extension, filetypes=[(label, f"*{extension}")]) or None
