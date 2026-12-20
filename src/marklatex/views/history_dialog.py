import customtkinter as ctk

from marklatex.views.dialogs import SECOND, center_on_screen
from marklatex.views.icon import set_dialog_icon
from marklatex.views.repaint import quiet_scrollbar
from marklatex.views.theme import (
    ACCENT_TEXT,
    HOVER,
    LINE,
    MUTED,
    SELECTED,
    SIDEBAR,
    SURFACE,
    TEXT,
    code_family,
    slim,
    ui_font,
)

SIZE = (820, 540)


class HistoryDialog(ctk.CTkToplevel):
    """Older versions on the left, the chosen one on the right, and Restore. It opens
    in the middle of the app's window."""

    def __init__(self, parent, name, versions, presenter):
        super().__init__(parent)
        self.withdraw()                         # shown by center_on_screen, in its place
        self.title(f"History of {name}")
        self.minsize(560, 360)
        self.transient(parent)
        self.configure(fg_color=SURFACE)
        set_dialog_icon(self)
        self.presenter = presenter
        self.chosen = None
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.bind("<Escape>", lambda event: self.destroy())

        # the versions, like the list of notes
        column = ctk.CTkFrame(self, width=230, corner_radius=0, fg_color=SIDEBAR)
        column.grid(row=0, column=0, rowspan=2, sticky="ns")
        column.pack_propagate(False)
        ctk.CTkFrame(column, width=1, corner_radius=0, fg_color=LINE).pack(side="right", fill="y")
        ctk.CTkLabel(column, text="History", font=ui_font(17, "bold"), anchor="w").pack(fill="x", padx=16,
                                                                                         pady=(18, 0))
        ctk.CTkLabel(column, text=name, text_color=MUTED, anchor="w", font=ui_font(13)).pack(fill="x",
                                                                                             padx=16)
        count = f"{len(versions)} saved version" + ("" if len(versions) == 1 else "s")
        ctk.CTkLabel(column, text=count, text_color=MUTED, anchor="w", font=ui_font(12)).pack(
            fill="x", padx=16, pady=(10, 4))
        scroller = ctk.CTkScrollableFrame(column, fg_color="transparent")
        slim(quiet_scrollbar(scroller._scrollbar))
        scroller.pack(fill="both", expand=True, padx=6, pady=(0, 10))
        self.buttons = []
        for version in versions:
            button = ctk.CTkButton(scroller, text=version.label, height=32, corner_radius=8, anchor="w",
                                   fg_color="transparent", hover_color=HOVER, text_color=TEXT,
                                   command=lambda v=version: self.choose(v))
            button.pack(fill="x", pady=1)
            self.buttons.append((version, button))

        # the chosen version's text, and the buttons under it
        self.text = ctk.CTkTextbox(self, wrap="word", corner_radius=10, border_width=1, border_color=LINE,
                                   fg_color=SURFACE, border_spacing=12,
                                   font=ctk.CTkFont(family=code_family(), size=14))
        slim(quiet_scrollbar(self.text._y_scrollbar))
        self.text.grid(row=0, column=1, sticky="nsew", padx=18, pady=(18, 10))
        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.grid(row=1, column=1, sticky="ew", padx=18, pady=(0, 18))
        self.note = ctk.CTkLabel(bottom, text="", text_color=MUTED, font=ui_font(13), anchor="w")
        self.note.pack(side="left")
        ctk.CTkButton(bottom, text="Restore this version", height=34, font=ui_font(14, "bold"),
                      command=self.restore).pack(side="right")
        ctk.CTkButton(bottom, text="Close", width=96, height=34, **SECOND,
                      command=self.destroy).pack(side="right", padx=8)
        self.choose(versions[0])
        center_on_screen(self, over=parent.winfo_toplevel(), size=SIZE)

    def choose(self, version):
        self.chosen = version
        for other, button in self.buttons:
            chosen = other == version
            button.configure(fg_color=SELECTED if chosen else "transparent",
                             text_color=ACCENT_TEXT if chosen else TEXT,
                             font=ui_font(14, "bold" if chosen else "normal"))
        self.note.configure(text=f"Showing: {version.label}")
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", self.presenter.text_of(version))
        self.text.configure(state="disabled")

    def restore(self):
        self.presenter.restore(self.chosen)
        self.destroy()
