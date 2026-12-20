"""Small pop-up windows. Presenters never call these directly: they ask a view,
and the view uses one of these. That keeps tkinter out of the presenters."""
import tkinter
from tkinter import filedialog, messagebox

import customtkinter as ctk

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
