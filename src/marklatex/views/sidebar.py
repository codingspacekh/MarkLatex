import sys

import customtkinter as ctk
from PIL import Image

from marklatex.config import APP_NAME
from marklatex.views import dialogs
from marklatex.views.dropdown import Dropdown, Popup, Row
from marklatex.views.icon import ICON_PNG
from marklatex.views.icons import icon
from marklatex.views.repaint import quiet_scrollbar
from marklatex.views.search_panel import SearchPanel
from marklatex.views.theme import (
    DANGER,
    HOVER,
    LINE,
    MUTED,
    ON_ACCENT,
    QUIET,
    SELECTED,
    SIDEBAR,
    TEXT,
    brand_font,
    slim,
    ui_font,
)
from marklatex.views.tooltip import tip

KEY = "Cmd" if sys.platform == "darwin" else "Ctrl"
# a button that is only its icon and a thin frame: Open
OUTLINE = {"fg_color": "transparent", "hover_color": HOVER, "text_color": TEXT, "border_width": 1,
           "border_color": LINE, "corner_radius": 8}

ALL_NOTES = "All notes"                        # the first choice in the tag menu


class Sidebar(ctk.CTkFrame):
    """The left side: the list of notes, the search panel, or the samples.
    It tells the presenter when something is clicked."""

    def __init__(self, parent):
        super().__init__(parent, width=250, corner_radius=0, fg_color=SIDEBAR)
        self.pack_propagate(False)                 # keep width=250, whatever is inside
        self.presenter = None                     # set by the app, see app.py
        self.files = None                         # the FilePresenter, for the Open button
        self.projects = None                      # the ProjectsPresenter, for the project button
        self.buttons = {}
        self.rail = None                          # the narrow strip, while the list is hidden
        ctk.CTkFrame(self, width=1, corner_radius=0, fg_color=LINE).pack(side="right", fill="y")

        # the app's name, with its icon; New note and Open beside it
        brand = ctk.CTkFrame(self, fg_color="transparent")
        brand.pack(fill="x", padx=(14, 12), pady=(16, 14))
        picture = Image.open(ICON_PNG)
        self.logo = ctk.CTkImage(picture, picture, size=(30, 30))
        ctk.CTkLabel(brand, text="", image=self.logo).pack(side="left")
        ctk.CTkLabel(brand, text=APP_NAME, font=brand_font(18)).pack(side="left", padx=(8, 0))
        tip(ctk.CTkButton(brand, text="", image=icon("folder", 18), width=32, height=32, **OUTLINE,
                          command=lambda: self.files.open_file()),
            f"Open a Markdown file…  ({KEY}+O)").pack(side="right")
        tip(ctk.CTkButton(brand, text="", image=icon("plus", 18, ON_ACCENT), width=32, height=32,
                          corner_radius=8, command=lambda: self.presenter.new_note()),
            f"New note  ({KEY}+N)").pack(side="right", padx=(0, 6))
        self.mode = ctk.CTkSegmentedButton(self, values=["Notes", "Search", "Samples"], height=32,
                                           command=self.switch_mode)
        self.mode.set("Notes")
        self.mode.pack(fill="x", padx=12)
        self.count = ctk.CTkLabel(self, text="", anchor="w", text_color=MUTED, font=ui_font(12))
        self.count.pack(fill="x", padx=16, pady=(6, 0))

        # Three pages in the same place. Only one is packed at a time.
        self.pages = ctk.CTkFrame(self, fg_color="transparent")
        self.pages.pack(fill="both", expand=True, pady=4)
        self.notes_page = ctk.CTkFrame(self.pages, fg_color="transparent")
        self.tag_labels = {}                       # "#school (2)" -> "school"
        self.tag_menu = Dropdown(self.notes_page, values=[ALL_NOTES], command=self.on_tag_menu)
        self.tag_menu.pack(fill="x", padx=12, pady=(4, 0))
        self.list = ctk.CTkScrollableFrame(self.notes_page, fg_color="transparent")
        slim(quiet_scrollbar(self.list._scrollbar))              # (see views/repaint.py)
        self.list.pack(fill="both", expand=True, padx=6, pady=4)
        self.search = SearchPanel(self.pages)
        self.samples_page = ctk.CTkFrame(self.pages, fg_color="transparent")
        ctk.CTkLabel(self.samples_page, text="Whole documents made with this app. Click one to "
                     "read it or export it; copy it into your project to change it.",
                     text_color=MUTED, anchor="w", justify="left", wraplength=220
                     ).pack(fill="x", padx=12, pady=(4, 0))
        self.samples_list = ctk.CTkScrollableFrame(self.samples_page, fg_color="transparent")
        slim(quiet_scrollbar(self.samples_list._scrollbar))
        self.samples_list.pack(fill="both", expand=True, padx=4, pady=4)
        self.switch_mode("Notes")

        # the note's buttons, and the project: click it to switch to another
        self.actions = actions = ctk.CTkFrame(self.notes_page, fg_color="transparent")
        actions.pack(fill="x", padx=10, pady=(2, 12))
        for name, colour, words, does in (
                ("trash", DANGER, "Delete this note", lambda: self.presenter.delete_note()),
                ("pencil", TEXT, "Rename this note", lambda: self.presenter.rename_note()),
                ("star", TEXT, "Pin it to the top, or unpin it", lambda: self.presenter.toggle_pin())):
            tip(ctk.CTkButton(actions, text="", image=icon(name, 17, colour), width=30, height=30,
                              **dict(QUIET, anchor="center"), corner_radius=8, command=does),
                words).pack(side="right", padx=(2, 0))
        self.folder = ctk.CTkButton(actions, text="", height=30, image=icon("folder", 16, MUTED),
                                    compound="left", **dict(QUIET, text_color=MUTED), corner_radius=8,
                                    font=ui_font(12), command=lambda: self.projects.project_menu())
        tip(self.folder, "This project: click to open another, make a new one, or close it")
        self.project_popup = Popup(self.folder)
        self.folder.pack(side="left", fill="x", expand=True)

    def switch_mode(self, mode):
        self.mode.set(mode)
        for page in (self.notes_page, self.search, self.samples_page):
            page.pack_forget()
        if mode == "Notes":
            self.notes_page.pack(fill="both", expand=True)
        elif mode == "Samples":
            self.samples_page.pack(fill="both", expand=True)
        else:
            self.search.pack(fill="both", expand=True)
            self.search.focus_entry()

    def show_search(self):
        """Ctrl+F"""
        self.switch_mode("Search")

    def set_visible(self, visible):
        """Hidden, the list of notes leaves a narrow strip in its place: the logo, and
        icons to bring the list back, start a note, open a file or search."""
        if self.rail is None:
            self.rail = Rail(self.master, self)
            self.rail.grid(row=0, column=0, rowspan=4, sticky="ns")
            self.rail.grid_remove()
        if visible:
            self.rail.grid_remove()
            self.grid()                       # grid() again remembers the old place
        else:
            self.grid_remove()
            self.rail.grid()

    # ---------- called by the presenter: showing things ----------
    def show_folder(self, name):
        """The project's name, at the foot of the list (None: no project is open)."""
        self.project_open = name is not None
        self.folder.configure(text=f" {name}" if name else " No project",
                              font=ui_font(12, "bold" if name else "normal"))

    def show_project_menu(self, items):
        """items: (label, does, icon) or None for a line, in a list over the project button."""
        self.project_popup.toggle([item and Row(item[0], item[1], icon=item[2]) for item in items],
                                  width=250)

    def on_tag_menu(self, label):
        self.presenter.tag_chosen(self.tag_labels.get(label))   # None for ALL_NOTES

    def show_tags(self, tag_counts, selected):
        self.tag_labels = {f"#{tag}  ({count})": tag for tag, count in tag_counts}
        self.tag_menu.configure(values=[ALL_NOTES, *self.tag_labels])
        label = next((label for label, tag in self.tag_labels.items() if tag == selected),
                     ALL_NOTES)
        self.tag_menu.set(label)

    def show_samples(self, samples):
        for widget in self.samples_list.winfo_children():
            widget.destroy()
        for sample in samples:
            self.add_sample(sample)

    def add_sample(self, sample):
        """One sample: its name, and its own title below (it may be in Khmer).
        The whole row works like a button, like a search result."""
        subtitle = sample.title if sample.title != sample.name else ""
        row = ctk.CTkFrame(self.samples_list, fg_color="transparent", corner_radius=6)
        row.pack(fill="x", pady=1)
        name = ctk.CTkLabel(row, text=sample.name, anchor="w", height=20,
                            font=ctk.CTkFont(weight="bold"))
        name.pack(fill="x", padx=8, pady=(4, 0 if subtitle else 4))
        parts = [row, name]
        if subtitle:
            title = ctk.CTkLabel(row, text=subtitle, anchor="w", justify="left",
                                 text_color=MUTED, wraplength=210)
            title.pack(fill="x", padx=8, pady=(0, 4))
            parts.append(title)
        for widget in parts:
            widget.bind("<Button-1>", lambda event: self.presenter.open_sample(sample.name))
            widget.bind("<Enter>", lambda event: row.configure(fg_color=SELECTED))
            widget.bind("<Leave>", lambda event: row.configure(fg_color="transparent"))

    def show_notes(self, notes, pinned=(), styles=None):
        for widget in self.list.winfo_children():
            widget.destroy()
        self.buttons = {}
        if not getattr(self, "project_open", True):
            self.tag_menu.pack_forget()                # no notes, so no tags to choose
            self.show_no_project()
            return
        if not self.tag_menu.winfo_manager():   # back again: the menu, the list, then the buttons
            self.list.pack_forget()            # (a scrollable frame is packed through its outer frame,
            self.tag_menu.pack(fill="x", padx=12, pady=(4, 0), before=self.actions)   # so it can't
            self.list.pack(fill="both", expand=True, padx=6, pady=4, before=self.actions)  # be a before=)
        for note in notes:
            label = f"★  {note.name}" if note.name in pinned else note.name
            button = ctk.CTkButton(self.list, text=label, height=32, corner_radius=8, **QUIET,
                                   command=lambda name=note.name: self.presenter.open(name))
            button.pack(fill="x", pady=1)
            self.buttons[note.name] = button
        words = f"{len(notes)} note{'' if len(notes) == 1 else 's'}"
        if styles is not None:
            self.show_styles(styles)
            words += f"  ·  {len(styles)} style{'' if len(styles) == 1 else 's'}" if styles else ""
        self.count.configure(text=words)

    def show_styles(self, styles):
        """Under the notes: how they look (.style files, and notes used as one), and a + to make one."""
        row = ctk.CTkFrame(self.list, fg_color="transparent")
        row.pack(fill="x", pady=(12, 2))
        ctk.CTkLabel(row, text="Styles", anchor="w", text_color=MUTED,
                     font=ui_font(12, "bold")).pack(side="left", padx=(10, 0))
        self.style_button = ctk.CTkButton(row, text="", image=icon("plus", 15, MUTED), width=26, height=26,
                                          **dict(QUIET, anchor="center"), corner_radius=8,
                                          command=lambda: self.presenter.new_style())
        tip(self.style_button, "New style: colours, fonts and boxes for your notes").pack(side="right")
        for style in styles:
            button = ctk.CTkButton(self.list, text=style.label, height=32, corner_radius=8, **QUIET,
                                   command=lambda style=style: self.presenter.open_style(style))
            button.pack(fill="x", pady=1)
            self.buttons[style.key] = button

    def show_no_project(self):
        """No project open: say so, with the two ways to get one."""
        self.count.configure(text="")
        ctk.CTkLabel(self.list, text="No project is open. A project is a folder of notes: "
                     "a book, a course, a set of papers.", text_color=MUTED, anchor="w",
                     justify="left", wraplength=210).pack(fill="x", padx=8, pady=(8, 10))
        ctk.CTkButton(self.list, text="New project…", height=32, corner_radius=8,
                      command=lambda: self.projects.new_project()).pack(fill="x", padx=8, pady=2)
        ctk.CTkButton(self.list, text="Open project…", height=32, **OUTLINE,
                      command=lambda: self.projects.open_project()).pack(fill="x", padx=8, pady=2)

    def select(self, name):
        for note_name, button in self.buttons.items():
            chosen = note_name == name
            button.configure(fg_color=SELECTED if chosen else "transparent",
                             hover_color=SELECTED if chosen else HOVER,
                             font=ui_font(14, "bold" if chosen else "normal"))

    # ---------- called by the presenter: asking the user ----------
    def ask_name(self, title, initial, label="Note name:"):
        return dialogs.ask_text(self.winfo_toplevel(), title, label, initial)

    def confirm(self, question, action="Yes"):
        return dialogs.confirm(self.winfo_toplevel(), question, action)

    def show_error(self, message):
        dialogs.show_error(self.winfo_toplevel(), message)

    def ask_folder(self):
        return dialogs.ask_folder(self.winfo_toplevel())


class Rail(ctk.CTkFrame):
    """The sidebar, collapsed: a narrow strip with the app's logo and its main icons."""

    WIDTH = 56

    def __init__(self, parent, sidebar):
        super().__init__(parent, width=self.WIDTH, corner_radius=0, fg_color=SIDEBAR)
        self.pack_propagate(False)
        self.sidebar = sidebar
        ctk.CTkFrame(self, width=1, corner_radius=0, fg_color=LINE).pack(side="right", fill="y")
        logo = ctk.CTkLabel(self, text="", image=sidebar.logo, cursor="hand2")
        logo.pack(pady=(16, 14))
        logo.bind("<Button-1>", lambda event: self.presenter().toggle_sidebar())
        tip(logo, f"{APP_NAME}: show the list of notes")
        for name, words, does in (
                ("sidebar", f"Show the list of notes  ({KEY}+\\)", lambda: self.presenter().toggle_sidebar()),
                ("plus", f"New note  ({KEY}+N)", lambda: self.presenter().new_note()),
                ("folder", f"Open a Markdown file…  ({KEY}+O)", lambda: sidebar.files.open_file()),
                ("search", f"Find a note  ({KEY}+F)", lambda: self.presenter().search())):
            if name == "plus":                    # the main thing to do: in the accent colour
                button = ctk.CTkButton(self, text="", image=icon(name, 18, ON_ACCENT), width=36, height=36,
                                       corner_radius=8, command=does)
            else:
                button = ctk.CTkButton(self, text="", image=icon(name, 18), width=36, height=36,
                                       **dict(QUIET, anchor="center"), corner_radius=8, command=does)
            tip(button, words).pack(pady=3)

    def presenter(self):
        return self.sidebar.presenter
