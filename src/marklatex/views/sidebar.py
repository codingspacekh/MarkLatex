import customtkinter as ctk
from PIL import Image

from marklatex.config import APP_NAME
from marklatex.views import dialogs
from marklatex.views.icon import ICON_PNG
from marklatex.views.repaint import quiet_scrollbar
from marklatex.views.search_panel import SearchPanel
from marklatex.views.theme import (
    DANGER,
    DROPDOWN,
    HOVER,
    LINE,
    MUTED,
    QUIET,
    SELECTED,
    SIDEBAR,
    TEXT,
    brand_font,
    ui_font,
)

# a button that is only its words and a thin frame: Open, Pin, Rename ...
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
        self.buttons = {}
        ctk.CTkFrame(self, width=1, corner_radius=0, fg_color=LINE).pack(side="right", fill="y")

        # the app's name, with its icon
        brand = ctk.CTkFrame(self, fg_color="transparent")
        brand.pack(fill="x", padx=16, pady=(16, 12))
        picture = Image.open(ICON_PNG)
        self.logo = ctk.CTkImage(picture, picture, size=(30, 30))
        ctk.CTkLabel(brand, text="", image=self.logo).pack(side="left")
        ctk.CTkLabel(brand, text=APP_NAME, font=brand_font(19)).pack(side="left", padx=(9, 0))
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=12)
        ctk.CTkButton(top, text="+  New note", height=34, font=ui_font(14, "bold"),
                      command=lambda: self.presenter.new_note()).pack(side="left", fill="x", expand=True)
        ctk.CTkButton(top, text="Open…", width=72, height=34, **OUTLINE,
                      command=lambda: self.files.open_file()).pack(side="left", padx=(8, 0))
        self.mode = ctk.CTkSegmentedButton(self, values=["Notes", "Search", "Samples"], height=32,
                                           command=self.switch_mode)
        self.mode.set("Notes")
        self.mode.pack(fill="x", padx=12, pady=(14, 0))
        self.count = ctk.CTkLabel(self, text="", anchor="w", text_color=MUTED, font=ui_font(12))
        self.count.pack(fill="x", padx=16, pady=(6, 0))

        # Three pages in the same place. Only one is packed at a time.
        self.pages = ctk.CTkFrame(self, fg_color="transparent")
        self.pages.pack(fill="both", expand=True, pady=4)
        self.notes_page = ctk.CTkFrame(self.pages, fg_color="transparent")
        self.tag_labels = {}                       # "#school (2)" -> "school"
        self.tag_menu = ctk.CTkOptionMenu(self.notes_page, values=[ALL_NOTES], height=30,
                                          **DROPDOWN, command=self.on_tag_menu)
        self.tag_menu.pack(fill="x", padx=12, pady=(4, 0))
        self.list = ctk.CTkScrollableFrame(self.notes_page, fg_color="transparent")
        quiet_scrollbar(self.list._scrollbar)              # (see views/repaint.py)
        self.list.pack(fill="both", expand=True, padx=6, pady=4)
        self.search = SearchPanel(self.pages)
        self.samples_page = ctk.CTkFrame(self.pages, fg_color="transparent")
        ctk.CTkLabel(self.samples_page, text="Whole documents made with this app. Click one to "
                     "open a copy among your notes, to read, change or export.",
                     text_color=MUTED, anchor="w", justify="left", wraplength=220
                     ).pack(fill="x", padx=12, pady=(4, 0))
        self.samples_list = ctk.CTkScrollableFrame(self.samples_page, fg_color="transparent")
        quiet_scrollbar(self.samples_list._scrollbar)
        self.samples_list.pack(fill="both", expand=True, padx=4, pady=4)
        self.switch_mode("Notes")

        actions = ctk.CTkFrame(self.notes_page, fg_color="transparent")
        actions.pack(fill="x", padx=12)
        ctk.CTkButton(actions, text="★ Pin", width=64, height=30, **OUTLINE,
                      command=lambda: self.presenter.toggle_pin()).pack(side="left")
        ctk.CTkButton(actions, text="Rename", width=74, height=30, **OUTLINE,
                      command=lambda: self.presenter.rename_note()).pack(side="left", padx=6)
        ctk.CTkButton(actions, text="Delete", width=64, height=30, **dict(OUTLINE, text_color=DANGER),
                      command=lambda: self.presenter.delete_note()).pack(side="right")
        self.folder = ctk.CTkButton(self.notes_page, text="", height=28, **dict(QUIET, text_color=MUTED),
                                    font=ui_font(12), command=lambda: self.presenter.change_folder())
        self.folder.pack(fill="x", padx=10, pady=(6, 12))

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
        if visible:
            self.grid()                       # grid() again remembers the old place
        else:
            self.grid_remove()

    # ---------- called by the presenter: showing things ----------
    def show_folder(self, name):
        self.folder.configure(text=f"Folder: {name}   ·   change")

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

    def show_notes(self, notes, pinned=()):
        for widget in self.list.winfo_children():
            widget.destroy()
        self.buttons = {}
        for note in notes:
            label = f"★  {note.name}" if note.name in pinned else note.name
            button = ctk.CTkButton(self.list, text=label, height=32, corner_radius=8, **QUIET,
                                   command=lambda name=note.name: self.presenter.open(name))
            button.pack(fill="x", pady=1)
            self.buttons[note.name] = button
        self.count.configure(text=f"{len(notes)} note{'' if len(notes) == 1 else 's'}")

    def select(self, name):
        for note_name, button in self.buttons.items():
            chosen = note_name == name
            button.configure(fg_color=SELECTED if chosen else "transparent",
                             hover_color=SELECTED if chosen else HOVER,
                             font=ui_font(14, "bold" if chosen else "normal"))

    # ---------- called by the presenter: asking the user ----------
    def ask_name(self, title, initial):
        return dialogs.ask_text(self.winfo_toplevel(), title, "Note name:", initial)

    def confirm(self, question):
        return dialogs.confirm(self.winfo_toplevel(), question)

    def show_error(self, message):
        dialogs.show_error(self.winfo_toplevel(), message)

    def ask_folder(self):
        return dialogs.ask_folder(self.winfo_toplevel())
