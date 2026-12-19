import tkinter as tk
import webbrowser
from tkinter import font as tkfont

import customtkinter as ctk
from PIL import Image, ImageTk

from markdown_notes.markup.rich_text import TABLE, tab_stops
from markdown_notes.views.theme import MONO, PREVIEW

EMPTY_MESSAGE = "The preview shows up here."
MAX_PICTURE = (480, 360)


class Preview(ctk.CTkFrame):
    """Shows a note the way it will look.

    It uses a plain tkinter Text, not a CTkTextbox, because only plain Text lets
    a tag have its own font (bigger headings, bold, italic).
    """

    def __init__(self, parent):
        super().__init__(parent, corner_radius=0)
        self.presenter = None
        self.targets = {}                    # tag name -> link address
        self.pictures = {}                   # path -> PhotoImage, so they load only once
        self.size = 15                       # text size in pixels
        self.family = ""                     # font family; "" means the system's font
        self.text = tk.Text(self, wrap="word", borderwidth=0, highlightthickness=0,
                            padx=24, pady=16, cursor="arrow")
        scrollbar = ctk.CTkScrollbar(self, command=self.text.yview)
        self.text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.make_tags()
        self.apply_colors()
        self.text.tag_bind("link", "<Enter>", lambda e: self.text.configure(cursor="hand2"))
        self.text.tag_bind("link", "<Leave>", lambda e: self.text.configure(cursor="arrow"))
        self.text.tag_bind("link", "<Button-1>", self.on_link_click)
        self.clear()

    def set_font(self, size=None, family=None):
        """Change the text size (pixels), the font family ("" = the system's), or both."""
        if size is not None:
            self.size = size
        if family is not None:
            self.family = family
        self.make_tags()
        self.layout_tables()                 # wider letters need wider columns

    def font_family(self):
        return self.family or tkfont.nametofont("TkDefaultFont").actual("family")

    def make_tags(self):
        """tkinter reads a negative font size as pixels, not points."""
        size, family = self.size, self.font_family()
        def font(scale=1.0, **style):
            return (family, -round(size * scale), *[k for k, v in style.items() if v])
        tags = {
            "p": dict(font=font(), spacing3=10),
            "h1": dict(font=font(1.7, bold=True), spacing1=6, spacing3=10),
            "h2": dict(font=font(1.35, bold=True), spacing1=6, spacing3=8),
            "h3": dict(font=font(1.15, bold=True), spacing1=4, spacing3=6),
            "li": dict(font=font(), lmargin1=12, lmargin2=34, spacing3=4),
            "quote": dict(font=font(italic=True), lmargin1=16, lmargin2=16,
                          spacing1=6, spacing3=10),
            "codeblock": dict(font=(MONO, -(size - 1)), lmargin1=12, lmargin2=12,
                              spacing1=1, spacing3=1),
            "rule": dict(font=font(), justify="center", spacing3=10),
            "caption": dict(font=font(0.85), spacing1=6),
            "th": dict(font=font(bold=True), spacing1=4, spacing3=4),
            "td": dict(font=font(), spacing1=4, spacing3=4),
            "stripe": dict(),
            "gap": dict(font=font(0.4)),         # a short empty line
            "gap_above": dict(spacing1=8),       # made after the others, so these win
            "gap_below": dict(spacing3=12),
            "bold": dict(font=font(bold=True)),
            "italic": dict(font=font(italic=True)),
            "code": dict(font=(MONO, -(size - 1))),
            "link": dict(underline=True),
            "marker": dict(),
            "tag": dict(),
            "wikilink": dict(),
            "backlinks": dict(font=font(0.9), spacing1=24),
            "image": dict(),
            "muted": dict(),
        }
        for name, options in tags.items():
            self.text.tag_configure(name, **options)
        self.text.tag_raise("link")               # links win over the block's colour
        self.text.tag_raise("wikilink")           # and note links win over web links

    def apply_colors(self):
        colors = PREVIEW[ctk.get_appearance_mode()]
        self.text.configure(background=colors["background"], foreground=colors["text"])
        self.text.tag_configure("link", foreground=colors["link"])
        self.text.tag_configure("marker", foreground=colors["accent"])
        self.text.tag_configure("quote", foreground=colors["muted"])
        self.text.tag_configure("muted", foreground=colors["muted"])
        self.text.tag_configure("rule", foreground=colors["muted"])
        self.text.tag_configure("caption", foreground=colors["muted"])
        self.text.tag_configure("th", background=colors["code_background"])
        self.text.tag_configure("stripe", background=colors["stripe"])
        self.text.tag_configure("tag", foreground=colors["tag"], background=colors["tag_background"])
        self.text.tag_configure("wikilink", foreground=colors["wikilink"])
        for tag in ("code", "codeblock"):
            self.text.tag_configure(tag, background=colors["code_background"])

    # ---------- called by the presenter ----------
    def show_runs(self, runs):
        """runs come from markup/rich_text.py."""
        top = self.text.yview()[0]               # keep the scroll position while typing
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.targets = {}
        for number, run in enumerate(runs):
            if "image" in run.tags:
                self.insert_picture(run)
                continue
            tags = run.tags
            if run.target:                       # remember where this piece of link goes
                name = f"target-{number}"
                self.targets[name] = run.target
                tags = tags + (name,)
            self.text.insert("end", run.text, tags)
        self.layout_tables()
        self.text.configure(state="disabled")
        self.text.yview_moveto(top)

    def layout_tables(self):
        """Line up each table's columns: measure its widest cell, then give its tag
        one tab stop per column (rich_text.tab_stops works out where)."""
        measure = tkfont.Font(family=self.font_family(), size=-self.size, weight="bold").measure
        for tag in self.text.tag_names():
            if not tag.startswith(TABLE) or not self.text.tag_ranges(tag):
                continue                     # not a table, or one from an older note
            align = tag.split(":")[1].split(",")         # "table:left,right:0"
            start, end = self.text.tag_ranges(tag)[:2]
            lines = self.text.get(start, end).splitlines()
            rows = [line.split("\t")[1:-1] for line in lines]   # cells sit between the tabs
            stops = tab_stops(rows, align, measure)
            # tabular: the 3rd tab always goes to the 3rd stop, even after a long cell.
            # wrap none: a row never breaks onto two lines.
            self.text.tag_configure(tag, tabs=stops, tabstyle="tabular", wrap="none")
            self.text.tag_raise(tag)

    def insert_picture(self, run):
        picture = self.load_picture(run.target)
        if picture is None:
            self.text.insert("end", f"[missing picture: {run.text}]", ("muted",) + run.tags)
        else:
            self.text.image_create("end", image=picture, padx=4, pady=4)

    def load_picture(self, path):
        if path not in self.pictures:
            try:
                with Image.open(path) as image:
                    image.thumbnail(MAX_PICTURE)            # shrink big photos, keep the shape
                    # Keep a reference! tkinter forgets a picture nobody points to.
                    self.pictures[path] = ImageTk.PhotoImage(image)
            except OSError:                                  # missing or not a picture
                return None
        return self.pictures[path]

    def clear(self):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", EMPTY_MESSAGE, ("p", "muted"))
        self.text.configure(state="disabled")

    def open_url(self, url):
        webbrowser.open(url)

    # ---------- the user clicked ----------
    def on_link_click(self, event):
        index = self.text.index(f"@{event.x},{event.y}")
        for name in self.text.tag_names(index):
            if name in self.targets:
                self.presenter.link_clicked(self.targets[name])
                return
