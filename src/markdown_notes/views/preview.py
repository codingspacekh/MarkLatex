import tkinter as tk
import webbrowser
from tkinter import font as tkfont

import customtkinter as ctk
from PIL import Image, ImageTk

from markdown_notes.markup.rich_text import Table
from markdown_notes.markup.table_layout import lay_out
from markdown_notes.views.theme import MONO, PREVIEW

EMPTY_MESSAGE = "The preview shows up here."
MAX_PICTURE = (480, 360)
PADDING = 24                    # pixels between the preview's edge and its text
RESIZE_DELAY = 120              # ms to wait after a resize before laying tables out again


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
        self.runs = None                     # what is shown now
        self.width = 0                       # how wide the text was last time
        self.job = None                      # a waiting lay_out_again()
        self.text = tk.Text(self, wrap="word", borderwidth=0, highlightthickness=0,
                            padx=PADDING, pady=16, cursor="arrow")
        scrollbar = ctk.CTkScrollbar(self, command=self.text.yview)
        self.text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.make_tags()
        self.apply_colors()
        self.text.tag_bind("link", "<Enter>", lambda e: self.text.configure(cursor="hand2"))
        self.text.tag_bind("link", "<Leave>", lambda e: self.text.configure(cursor="arrow"))
        self.text.tag_bind("link", "<Button-1>", self.on_link_click)
        self.text.bind("<Configure>", self.on_resize)
        self.clear()

    def set_font(self, size=None, family=None):
        """Change the text size (pixels), the font family ("" = the system's), or both."""
        if size is not None:
            self.size = size
        if family is not None:
            self.family = family
        self.make_tags()
        self.lay_out_again()                 # wider letters need wider columns

    def font_family(self):
        return self.family or tkfont.nametofont("TkDefaultFont").actual("family")

    def make_tags(self):
        """tkinter reads a negative font size as pixels, not points."""
        size, family = self.size, self.font_family()
        # Tables are measured in bold: a little too wide is fine, too narrow is not.
        self.table_font = tkfont.Font(family=family, size=-size, weight="bold")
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
            "th": dict(font=font(bold=True)),
            "td": dict(font=font()),
            "row_top": dict(spacing1=5),         # space above a row (its first line)
            "row_bottom": dict(spacing3=5),      # and below it (its last line)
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
        """runs come from markup/rich_text.py: Runs, and Tables still to be laid out."""
        self.runs = runs                         # kept, to lay the tables out again later
        top = self.text.yview()[0]               # keep the scroll position while typing
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.targets = {}
        for number, run in enumerate(runs):
            if isinstance(run, Table):
                self.insert_table(run, f"table-{number}")
            else:
                self.insert_run(run, (), f"target-{number}")
        self.text.configure(state="disabled")
        self.text.yview_moveto(top)

    def insert_run(self, run, extra_tags, name):
        """name: a tag of its own, if the run is a link (to find where it goes)."""
        if "image" in run.tags:
            self.insert_picture(run)
            return
        tags = run.tags + extra_tags
        if run.target:                           # remember where this piece of link goes
            self.targets[name] = run.target
            tags = tags + (name,)
        self.text.insert("end", run.text, tags)

    def insert_table(self, table, tag):
        """Lay the table out as wide as the preview is now (table_layout.py), and give
        its tag a tab stop for each column."""
        room = self.text.winfo_width() - 2 * PADDING - 4
        runs, stops = lay_out(table, room if room > 0 else None, self.table_font.measure)
        # tabular: the 3rd tab always goes to the 3rd stop.  wrap none: tkinter mustn't
        # break a row's line itself; lay_out already made the lines short enough.
        self.text.tag_configure(tag, tabs=stops, tabstyle="tabular", wrap="none")
        for number, run in enumerate(runs):
            self.insert_run(run, (tag,), f"{tag}-{number}")

    def on_resize(self, event):
        """The preview got wider or narrower: lay its tables out again, once the
        resizing stops (dragging the window edge sends lots of these)."""
        if event.width == self.width:
            return
        self.width = event.width
        if self.job is not None:
            self.after_cancel(self.job)
        self.job = self.after(RESIZE_DELAY, self.lay_out_again)

    def lay_out_again(self):
        self.job = None
        if self.runs and any(isinstance(run, Table) for run in self.runs):
            self.show_runs(self.runs)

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
        self.runs = None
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
