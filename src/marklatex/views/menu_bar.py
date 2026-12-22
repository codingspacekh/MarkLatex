"""The menu bar: File, Edit, Format, View and Help, made from the app's Commands (so a
menu shows the same shortcut as the toolbar's tooltip).

On a Mac the first menu has the app's name, MarkLatex, with About, Check for Updates…
and Settings… (⌘,) in it, where Mac apps keep them; ⌘Q asks to save first, like the
window's close button. Elsewhere they are in the Help and Edit menus.

A menu's shortcut is only written beside it: the key itself is bound once, by the
window (main_window.bind_shortcuts), so it never runs twice.
"""
import sys
import tkinter

MAC = sys.platform == "darwin"
SEPARATOR = "-"

# Each menu: (its label, the Command's does) in order; "-" is a line between groups.
MENUS = {
    "File": [("New Project…", "New project"), ("Open Project…", "Open a project"),
             ("Close Project", "Close the project"), SEPARATOR,
             ("New Note", "New note"), ("New Style…", "New style"),
             ("Open File…", "Open a Markdown file"), ("Import LaTeX…", "Import a LaTeX file"), SEPARATOR,
             ("Save", "Save"), ("Close Tab", "Close tab"), SEPARATOR,
             ("Export as PDF…", "Export as a PDF"), ("Export as Web Page…", "Export as a web page"),
             ("Export as LaTeX…", "Export as a LaTeX document (for XeLaTeX)"),
             ("Save a Copy as Markdown…", "Save a copy as a Markdown file")],
    "Format": [("Heading", "Heading"), ("Bold", "Bold"), ("Italic", "Italic"), SEPARATOR,
               ("List", "List"), ("Quote", "Quote"), ("Code", "Code"), ("Link", "Link"), SEPARATOR,
               ("Picture…", "Add a picture"),
               ("Logo in the PDF Header…", "Add a logo to the header of every PDF page")],
    "View": [("Notes List", "Show or hide the list of notes"), ("Preview", "Show or hide the preview"),
             SEPARATOR, ("Older Versions of This Note…", "Older versions of this note")],
    "Help": [("Cheat Sheets and Examples", "Cheat sheets and examples"),
             ("Keyboard Shortcuts", "Show shortcuts")],
}
EDIT = [("Undo", "<<Undo>>", "z"), ("Redo", "<<Redo>>", "Z" if MAC else "y"), SEPARATOR,
        ("Cut", "<<Cut>>", "x"), ("Copy", "<<Copy>>", "c"), ("Paste", "<<Paste>>", "v"),
        ("Select All", "<<SelectAll>>", "a")]


def accelerator(key):
    """How Tk writes a shortcut beside a menu item: ⌘B on a Mac, Ctrl+B elsewhere."""
    if not key:
        return ""
    names = {"slash": "/", "comma": ",", "backslash": "\\"}
    letter = names.get(key, key)
    shift = "Shift-" if letter.isalpha() and letter.isupper() else ""      # Redo: ⇧⌘Z
    return f"Command-{shift}{letter.upper()}" if MAC else f"Ctrl+{shift.replace('-', '+')}{letter.upper()}"


def add_menu_bar(window, commands, about, check_updates, settings, search, quit_app):
    """Put the menu bar on the window. commands are the app's Commands."""
    by_name = {command.does: command for command in commands}
    bar = tkinter.Menu(window)
    if MAC:                                         # the app's own menu: its name is the app's
        app_menu = tkinter.Menu(bar, name="apple", tearoff=False)
        bar.add_cascade(menu=app_menu)
        app_menu.add_command(label="About MarkLatex", command=about)
        app_menu.add_command(label="Check for Updates…", command=check_updates)
        app_menu.add_separator()
        window.createcommand("tk::mac::ShowPreferences", settings)    # Settings… ⌘,
        window.createcommand("tk::mac::Quit", quit_app)                # ⌘Q, and Quit in the Dock

    for title in ("File", "Edit", "Format", "View", "Help"):
        menu = tkinter.Menu(bar, tearoff=False, name=title.lower() if title == "Help" and MAC else None)
        bar.add_cascade(label=title, menu=menu)
        if title == "Edit":
            for item in EDIT:
                if item == SEPARATOR:
                    menu.add_separator()
                    continue
                label, event, key = item
                menu.add_command(label=label, accelerator=accelerator(key),
                                 command=lambda event=event: send_to_focus(window, event))
            menu.add_separator()
            menu.add_command(label="Find a Note…", accelerator=accelerator("f"), command=search)
            if not MAC:
                menu.add_separator()
                menu.add_command(label="Settings…", accelerator=accelerator("comma"), command=settings)
            continue
        for item in MENUS[title]:
            if item == SEPARATOR:
                menu.add_separator()
                continue
            label, does = item
            command = by_name[does]
            menu.add_command(label=label, accelerator=accelerator(command.key), command=command.run)
        if title == "File" and not MAC:
            menu.add_separator()
            menu.add_command(label="Exit", command=quit_app)
        if title == "Help" and not MAC:
            menu.add_separator()
            menu.add_command(label="Check for Updates…", command=check_updates)
            menu.add_command(label="About MarkLatex", command=about)
    tkinter.Tk.configure(window, menu=bar)          # (CustomTkinter's configure leaves menu out)
    return bar


def send_to_focus(window, event):
    """Edit ▸ Copy and the rest: the same as the keys, in whichever box has the cursor."""
    widget = window.focus_get()
    if widget is not None:
        widget.event_generate(event)
