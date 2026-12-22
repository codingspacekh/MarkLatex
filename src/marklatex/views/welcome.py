"""The welcome page, where no note is open: start a project, open one, or one of the
recent ones, like VS Code's. The ProjectsPresenter says what is on it (a WelcomePage)."""
import sys

import customtkinter as ctk
from PIL import Image

from marklatex.config import APP_NAME
from marklatex.views.icon import ICON_PNG
from marklatex.views.icons import icon
from marklatex.views.repaint import quiet_scrollbar
from marklatex.views.theme import ACCENT_TEXT, HOVER, MUTED, SURFACE, TEXT, brand_font, slim, ui_font
from marklatex.views.tooltip import tip

KEY = "⌘" if sys.platform == "darwin" else "Ctrl+"
LINK = {"fg_color": "transparent", "hover_color": HOVER, "text_color": ACCENT_TEXT, "anchor": "w",
        "height": 30, "corner_radius": 6}


class Welcome(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, corner_radius=0, fg_color=SURFACE)
        self.presenter = None                    # the ProjectsPresenter, given with each page
        self.actions = {}                        # "new note", "open file", "cheat sheets", "samples"
        picture = Image.open(ICON_PNG)
        self.logo = ctk.CTkImage(picture, picture, size=(56, 56))
        self.page = ctk.CTkScrollableFrame(self, fg_color="transparent")
        slim(quiet_scrollbar(self.page._scrollbar))
        self.page.pack(fill="both", expand=True)

    def show(self, page, presenter):
        """Draw the page again: the project and the recent list may have changed."""
        self.presenter = presenter
        for widget in self.page.winfo_children():
            widget.destroy()
        column = ctk.CTkFrame(self.page, fg_color="transparent", width=560)
        column.pack(padx=40, pady=(56, 30))

        top = ctk.CTkFrame(column, fg_color="transparent")
        top.pack(fill="x")
        ctk.CTkLabel(top, text="", image=self.logo).pack(side="left")
        names = ctk.CTkFrame(top, fg_color="transparent")
        names.pack(side="left", padx=(14, 0))
        ctk.CTkLabel(names, text=APP_NAME, font=brand_font(30), anchor="w").pack(fill="x")
        ctk.CTkLabel(names, text="Notes, formulas, drawings and printed documents", text_color=MUTED,
                     font=ui_font(15), anchor="w").pack(fill="x")
        if page.project:
            ctk.CTkLabel(column, text=f"{page.project} is open: choose a note on the left, or",
                         text_color=MUTED, font=ui_font(14), anchor="w").pack(fill="x", pady=(26, 0))

        row = ctk.CTkFrame(column, fg_color="transparent")
        row.pack(fill="x", pady=(18 if page.project else 30, 0))
        start = self.part(row, "Start")
        start.pack(side="left", anchor="n", fill="x", expand=True)
        if page.project:
            self.link(start, "plus", f"New note  ({KEY}N)", self.actions.get("new note"))
        self.link(start, "plus", "New project…", presenter.new_project)
        self.link(start, "folder", "Open project…", presenter.open_project)
        self.link(start, "markdown", f"Open a Markdown file…  ({KEY}O)", self.actions.get("open file"))
        if page.project:
            self.link(start, "close", f"Close {page.project}", presenter.close_project)
        learn = self.part(row, "Learn")
        learn.pack(side="left", anchor="n", fill="x", expand=True, padx=(30, 0))
        self.link(learn, "help", "Cheat sheets", self.actions.get("cheat sheets"))
        self.link(learn, "pdf", "Samples: whole documents", self.actions.get("samples"))

        recent = self.part(column, "Recent")
        recent.pack(fill="x", pady=(28, 0))
        if not page.recent:
            ctk.CTkLabel(recent, text="No other projects opened lately." if page.project
                         else "Projects you open will be listed here.", text_color=MUTED,
                         anchor="w").pack(fill="x", padx=6)
        for project in page.recent:
            self.recent_row(recent, project)

    def part(self, parent, title):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        ctk.CTkLabel(frame, text=title, font=ui_font(17, "bold"), anchor="w").pack(fill="x", padx=6,
                                                                                    pady=(0, 6))
        return frame

    def link(self, parent, picture, words, does):
        if does is None:
            return
        ctk.CTkButton(parent, text=f" {words}", image=icon(picture, 17, ACCENT_TEXT), compound="left",
                      font=ui_font(15), command=does, **LINK).pack(fill="x")

    def recent_row(self, parent, project):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x")
        name = ctk.CTkButton(row, text=project.name, font=ui_font(15), width=10,
                             command=lambda: self.presenter.open_recent(project.folder),
                             **dict(LINK, text_color=ACCENT_TEXT if project.exists else TEXT))
        name.pack(side="left")
        where = project.where if project.exists else f"{project.where}  (not found)"
        ctk.CTkLabel(row, text=where, text_color=MUTED, font=ui_font(13), anchor="w").pack(
            side="left", padx=(8, 0))
        forget = ctk.CTkButton(row, text="×", width=26, height=26, font=ui_font(16), corner_radius=6,
                               fg_color="transparent", hover_color=HOVER, text_color=MUTED,
                               command=lambda: self.presenter.forget(project.folder))
        forget.pack(side="right")
        tip(forget, "Take it off the list (its folder stays)")
