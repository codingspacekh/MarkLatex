import io
import math
import re
import time
import tkinter as tk
import webbrowser
from collections import deque
from tkinter import font as tkfont

import customtkinter as ctk
from PIL import Image, ImageTk

from marklatex.assets import EMOJI_FONT, ICON_FONT, NO_LATIN, TEXT, font_file
from marklatex.assets import KHMER as KHMER_FONT
from marklatex.markup import plot
from marklatex.markup.alerts import (
    ALERT_COLORS,
    BADGE_COLORS,
    BAND_COLORS,
    alert_colors,
    badge_colors,
    band_colors,
    pale_band_colors,
    word_color,
)
from marklatex.markup.font_finder import writes_khmer
from marklatex.markup.formulas import formula
from marklatex.markup.icons import FAMILY as ICONS
from marklatex.markup.icons import ICON, PICTURED
from marklatex.markup.khmer import KHMER_RUN, has_khmer, word_breaks
from marklatex.markup.list_layout import EDGE, GAP, column
from marklatex.markup.parser import parse_inline
from marklatex.markup.rich_text import (
    BLOCK_LOOK,
    BOX,
    COLOR,
    DOWN,
    FIRST,
    FONT,
    INSIDE,
    ITEM_GAP,
    LISTS,
    LOOK,
    MARKERS_APART,
    PICTURE,
    ROW,
    SHAPE,
    SPACE,
    SPREAD,
    STEP_OF,
    Run,
    Table,
)
from marklatex.markup.shapes import BOX as BOXED
from marklatex.markup.shapes import Shape, corners, shape_of
from marklatex.markup.shapes import size as shape_size
from marklatex.markup.spacing import TEXT_SIZE, Length, Spacing, is_thin, line_gaps, scaled
from marklatex.markup.styles import Look, look_of, paint
from marklatex.markup.table_layout import FITTED, STOPS, lay_out
from marklatex.views.fonts import add_app_fonts, tk_family
from marklatex.views.repaint import quiet_scrollbar
from marklatex.views.theme import FONTS, PREVIEW, code_family, is_dark, mode, slim

EMPTY_MESSAGE = "The preview shows up here."
MAX_PICTURE = (480, 360)
PICTURE_ROOM = 4                             # pixels at each side of a picture
HEADING_TAGS = ("h1", "h2", "h3")
EM_SPACE = "\u2003"
BOX_EDGE = 16                   # pixels from the side of a quote or a box to its words (scaled)
SMALL = 0.85                    # ::: small
MARGINS = (LISTS, FIRST, INSIDE, SPREAD)    # tags that say where a line starts, or its tab stops
PADDING = 24                    # pixels between the preview's edge and its text
RESIZE_DELAY = 120              # ms to wait after a resize before laying tables out again
FILL = "fill"                   # a mark: where the next piece goes in (it moves along after it)
FIRST_PIECE = 0.25              # seconds: the top of a long note is drawn before anything else ...
PIECE = 0.05                    # ... then the rest a little at a time, so the window stays usable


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
        self.formulas = {}                   # (latex, size, colour, display) -> PhotoImage
        self.badges = {}                     # (words, size, colours) -> PhotoImage (Khmer notes)
        self.shapes = {}                     # (words, look, size, dark) -> PhotoImage: [1]{.circle}
        self.widest = 0                      # the widest formula on a line of its own, in pixels
        self.plots = {}                      # (source, dpi, dark) -> PhotoImage
        self.line_width = 600                # for numbered equations (show_runs)
        self.size = 15                       # text size in pixels
        self.family = ""                     # font family; "" means the system's font
        self.khmer = False                   # True while the note has Khmer in it: then its font
                                             # is Kantumruy Pro, which has Khmer letters
        self.note_fonts = ("", "", "")       # the note's own font:, khmer-font: and heading-font:, if any
        self.notes_folder = None             # where its fonts folder may be
        self.spacing = Spacing()             # the note's indent:, paragraph-gap:, line-spacing: ...
        self.font_tags = {}                  # (family, font) -> a tag with that font
        self.marker_widths = {}              # (marker, size) -> pixels
        self.places_kept = {}                # (lists, size) -> where the words of each list start
        self.margin_tags = set()             # tags that say where a list's lines start
        self.look_tags = {}                  # (a style's look, font ...) -> a tag that shows it
        self.own_fonts = {}                  # ... the ones with a font for Khmer letters -> that font
        self.text_color = ""                 # text-color: the note's own colour for its words
        self.color_tags = set()              # [words]{color=red}: "color:red", a tag of that colour
        self.runs = None                     # what is shown now (while filling: the part done)
        self.wanted = None                   # what is to be shown: runs, once filling is done
        self.waiting = deque()               # the runs still to go in at FILL ...
        self.at = 0                          # ... the first of them is runs[at] when it is in
        self.filling = None                  # the after() job that puts the next piece in
        self.lengths = []                    # how many places in the Text each of the runs takes
        self.made = []                       # the tags made for each of the runs (links, tables ...)
        self.making = []                     # ... for the one being put in now
        self.numbered = 0                    # for names of tags: each is new
        self.width = 0                       # how wide the text was last time
        self.job = None                      # a waiting lay_out_again()
        self.text = tk.Text(self, wrap="word", borderwidth=0, highlightthickness=0,
                            padx=PADDING, pady=16, cursor="arrow")
        self.scrollbar = scrollbar = slim(quiet_scrollbar(ctk.CTkScrollbar(self, command=self.text.yview)))
        self.on_scroll = []                  # told when it scrolls: the editor, to follow
        self.text.configure(yscrollcommand=self.scrolled)
        scrollbar.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.make_tags()
        self.apply_colors()
        self.text.tag_bind("link", "<Enter>", lambda e: self.text.configure(cursor="hand2"))
        self.text.tag_bind("link", "<Leave>", lambda e: self.text.configure(cursor="arrow"))
        self.text.tag_bind("link", "<Button-1>", self.on_link_click)
        self.text.bind("<Configure>", self.on_resize)
        self.text.bind("<<Copy>>", self.copy_words)
        self.clear()

    def scrolled(self, first, last):
        self.scrollbar.set(first, last)
        for told in self.on_scroll:
            told()

    def set_font(self, size=None, family=None):
        """Change the text size (pixels), the font family ("" = the system's), or both."""
        if size is not None:
            self.size = size
        if family is not None:
            self.family = family
        self.make_tags()
        self.redraw()                        # wider letters need wider columns, bigger formulas

    def set_note_fonts(self, font, khmer_font, folder, heading_font=""):
        """The fonts a note chooses in its settings (font: Georgia, khmer-font: Moul).
        They win over the Settings window's preview font, for this note."""
        if (font, khmer_font, heading_font) != self.note_fonts or folder != self.notes_folder:
            self.note_fonts, self.notes_folder = (font, khmer_font, heading_font), folder
            self.make_tags()
            self.stop_filling()
            self.runs = None                 # all of it goes in again: lists and tables were measured

    def set_spacing(self, spacing):
        """The spaces a note sets at its top (paragraph-gap: 1em, line-spacing: 1.5 ...)."""
        if spacing != self.spacing:
            self.spacing = spacing
            self.make_tags()
            self.stop_filling()
            self.runs = None                 # all of it goes in again

    def set_text_color(self, color):
        """The colour a note's words have (text-color: blue), or "" for the usual one."""
        if color != self.text_color:
            self.text_color = color
            self.text.configure(foreground=self.ink())
            self.stop_filling()
            self.runs = None                 # all of it goes in again: formulas are pictures

    def ink(self):
        return word_color(self.text_color, is_dark()) or PREVIEW[mode()]["text"]

    def pixels(self, length, width=0.0, scale=1.0):
        """A length ("10mm+2em") in pixels: 1 cm is as many letters wide as it is in print."""
        length = length if isinstance(length, Length) else Length.read(length)
        return round(length.size(self.size * scale, width, self.size / TEXT_SIZE))

    def usable(self, name):
        """Tk's name for the font called name, or None if it can't be found (fonts.py)."""
        return tk_family(name, self.notes_folder)

    def khmer_family(self):
        """The font for Khmer letters: khmer-font:, or Kantumruy Pro."""
        first, second = self.note_fonts[:2]
        chosen = self.usable(second or (first if first in NO_LATIN else ""))
        if chosen:
            return chosen
        return KHMER_FONT if add_app_fonts() else None

    def font_family(self):
        note_font = self.usable(self.note_fonts[0])
        if note_font and self.note_fonts[0] not in NO_LATIN:
            return note_font                 # (its Khmer letters: khmer_family, insert_words)
        if self.khmer and self.khmer_family():
            return self.khmer_family() if self.khmer_family() not in NO_LATIN else KHMER_FONT
        # "": the app's own font, Source Sans 3, as in the PDF (or the system's, without it)
        return self.family or FONTS["ui"] or tkfont.nametofont("TkDefaultFont").actual("family")

    def font_tag(self, tags, family):
        """A tag with the font the tags give, in another family: Moul at a heading's size
        and boldness. It is raised over the others, so its font wins."""
        order = self.text.tag_names()        # the weakest first
        font = ""
        for tag in sorted((tag for tag in tags if tag in order), key=order.index):
            font = self.text.tag_cget(tag, "font") or font
        look = tkfont.Font(font=font or self.text.cget("font")).actual()
        key = (family, look["size"], look["weight"], look["slant"])
        if key not in self.font_tags:
            name = f"family_{len(self.font_tags)}"
            self.text.tag_configure(name, font=(family, look["size"], look["weight"], look["slant"]))
            self.font_tags[key] = name
        self.text.tag_raise(self.font_tags[key])
        self.text.tag_raise("word_break")       # the tiny space between Khmer words stays tiny
        return self.font_tags[key]

    def insert_words(self, text, tags):
        """Insert words. If the note's Khmer letters have a font of their own (its text is
        in Georgia, its Khmer in Kantumruy Pro), each Khmer piece gets a tag with it."""
        if ICON.search(text):                    # :book: in the icons' font
            for number, part in enumerate(re.split(f"({ICON.pattern})", text)):
                if number % 2:
                    self.text.insert(FILL, part, (*tags, self.font_tag(tags, ICONS)))
                elif part:
                    self.insert_words(part, tags)
            return
        khmer, now = self.khmer_family() if self.khmer else None, self.font_family()
        own = next((self.own_fonts[tag] for tag in tags if tag in self.own_fonts), None)
        if own and has_khmer(text):              # a style's font for them (styles.py)
            khmer, now = own, None
        elif self.heading_family and tags and tags[0] in HEADING_TAGS:
            now = None                           # heading-font: is for all the letters it has
            if writes_khmer(self.heading_family, self.notes_folder):
                khmer = self.heading_family
        if not khmer or khmer == now or not has_khmer(text) or any(tag.startswith("family_") for tag in tags):
            self.text.insert(FILL, text, tags)
            return
        at = 0
        for found in KHMER_RUN.finditer(text):
            if found.start() > at:
                self.text.insert(FILL, text[at:found.start()], tags)
            self.text.insert(FILL, found[0], (*tags, self.font_tag(tags, khmer)))
            at = found.end()
        if at < len(text):
            self.text.insert(FILL, text[at:], tags)

    def make_tags(self):
        """tkinter reads a negative font size as pixels, not points."""
        size, family = self.size, self.font_family()
        for name in self.font_tags.values():             # sizes may have changed: made again
            self.text.tag_delete(name)
        self.font_tags = {}
        self.marker_widths, self.places_kept = {}, {}
        for name in self.look_tags.values():
            self.text.tag_delete(name)
        self.look_tags, self.own_fonts = {}, {}
        # Tables are measured in bold: a little too wide is fine, too narrow is not.
        self.table_font = tkfont.Font(family=family, size=-size, weight="bold")
        def font(scale=1.0, **style):
            return (family, -round(size * scale), *[k for k, v in style.items() if v])
        def px(pixels):                      # a gap that goes with the text's size
            return scaled(pixels, size)
        tall = max(tkfont.Font(family=name, size=-size).metrics("linespace")
                   for name in {family, (self.khmer and self.khmer_family()) or family})
        between, apart = line_gaps(size, self.spacing.line, tall)      # line-spacing:
        gap = px(10) if self.spacing.paragraph_gap is None else self.pixels(self.spacing.paragraph_gap)
        slanted = not self.khmer             # Khmer isn't written slanted: a quote stays upright
        self.heading_family = self.usable(self.note_fonts[2])           # heading-font: Moul
        def heading(scale):
            return (self.heading_family or family, *font(scale, bold=True)[1:])
        tags = {
            "p": dict(font=font(), spacing3=gap),
            "h1": dict(font=heading(1.7), spacing1=px(6), spacing3=px(10)),
            "h2": dict(font=heading(1.35), spacing1=px(6), spacing3=px(8)),
            "h3": dict(font=heading(1.15), spacing1=px(4), spacing3=px(6)),
            "li": dict(font=font(), lmargin1=px(12), lmargin2=px(34), spacing3=px(4)),
            "quote": dict(font=font(italic=slanted), lmargin1=px(BOX_EDGE), lmargin2=px(BOX_EDGE),
                          spacing1=px(6), spacing3=px(10)),
            "quote_li": dict(font=font(italic=slanted), lmargin1=px(28), lmargin2=px(50), spacing3=px(4)),
            # An alert (> [!TIP]): a coloured box. Its colours come from alert_tip ... (apply_colors)
            "alert_title": dict(font=font(bold=True), lmargin1=px(BOX_EDGE), lmargin2=px(BOX_EDGE),
                                spacing1=px(8), spacing3=px(4)),
            "alert": dict(font=font(), lmargin1=px(BOX_EDGE), lmargin2=px(BOX_EDGE), rmargin=px(8),
                          spacing3=px(6)),
            "alert_li": dict(font=font(), lmargin1=px(28), lmargin2=px(50), rmargin=px(8), spacing3=px(4)),
            "codeblock": dict(font=(code_family(), -(size - 1)), lmargin1=px(12), lmargin2=px(12),
                              spacing1=px(1), spacing3=px(1)),
            "rule": dict(font=font(), justify="center", spacing3=px(10)),
            "caption": dict(font=font(0.85), spacing1=px(6)),
            "figure_caption": dict(justify="center", spacing1=px(2), spacing3=px(10)),   # Figure 1: words
            "th": dict(font=font(bold=True)),
            "td": dict(font=font()),
            "row_top": dict(spacing1=px(5)),         # space above a row (its first line)
            "row_bottom": dict(spacing3=px(5)),      # and below it (its last line)
            "stripe": dict(),
            "gap": dict(font=font(0.4)),         # a short empty line
            "gap_above": dict(spacing1=px(8)),       # made after the others, so these win
            "gap_below": dict(spacing3=px(12)),
            "bold": dict(font=font(bold=True)),
            "italic": dict(font=font(italic=True)),
            "bold_italic": dict(font=font(bold=True, italic=True)),
            # [words]{.box}, too long for a picture: a grey behind them (Tk draws a line round
            # words that go on over two lines right across the page)
            "boxed": dict(background=badge_colors("grey", is_dark())[1]),
            "strike": dict(overstrike=True),              # ~~gone~~
            "underline": dict(underline=True),            # [words]{.underline}
            "sub": dict(font=font(0.7), offset=-round(size * 0.25)),     # H~2~O
            "sup": dict(font=font(0.7), offset=round(size * 0.45)),      # x^2^, a footnote's number
            "mark": dict(),                               # ==marked== (yellow: apply_colors)
            "kbd": dict(font=(code_family(), -(size - 2))),        # <kbd>Ctrl</kbd>
            "footnote": dict(), "footnote_rule": dict(spacing1=px(18)),
            "dt": dict(font=font(bold=True), spacing1=px(4)),  # a definition list's word,
            "dd": dict(font=font(), lmargin1=px(24), lmargin2=px(24), spacing3=px(6)),   # and its meaning
            "small": dict(font=font(SMALL)),             # ::: small (grey: apply_colors)
            "small_bold": dict(font=font(SMALL, bold=True)),
            "small_italic": dict(font=font(SMALL, italic=True)),
            "code": dict(font=(code_family(), -(size - 1))),
            "h1_code": dict(font=(code_family(), -round(size * 1.5))),     # `code` in a heading
            "h2_code": dict(font=(code_family(), -round(size * 1.2))),
            "h3_code": dict(font=(code_family(), -round(size * 1.05))),
            "link": dict(underline=True),
            "marker": dict(),
            "tag": dict(),
            "wikilink": dict(),
            "backlinks": dict(font=font(0.9), spacing1=px(24)),
            "math_block": dict(justify="center", spacing1=px(8), spacing3=px(12)),
            # A numbered equation: its number goes to a tab stop at the right side (show_runs).
            "equation": dict(font=font(), spacing1=px(8), spacing3=px(12), wrap="none"),
            # Lines of equations: a line for each row, with no gaps between them (they are cut
            # out of one picture, with the room between the rows in it)
            "row_first": dict(spacing3=0), "row_middle": dict(spacing1=0, spacing3=0),
            "row_last": dict(spacing1=0),
            "math_error": dict(font=(code_family(), -(size - 1))),
            "math_left": dict(justify="left", lmargin1=px(30)),    # formulas: left (wins: made later)
            "plot": dict(justify="center", spacing1=px(8), spacing3=px(12)),
            "plot_left": dict(justify="left"), "plot_right": dict(justify="right"),   # align: left
            "plot_problem": dict(font=font(0.85), justify="center", spacing3=px(2)),
            "style_problem": dict(font=font(0.85), spacing3=px(2)),            # style: school has mistakes
            "image": dict(),
            "muted": dict(),
            # ## Lesson {.band}: a heading in a coloured band, as wide as the preview (its
            # colours come from band_ink ... in apply_colors). Then [EASY]{.green} badges,
            # made after the bands, so a badge in a band keeps its own colours.
            "band": dict(lmargin1=px(10), lmargin2=px(10), rmargin=0),
            **{f"band_{name}": dict() for name in BAND_COLORS},
            **{f"band_pale_{name}": dict() for name in BAND_COLORS},
            **{f"heading_{name}": dict() for name in BADGE_COLORS},       # ## Title {.blue}
            "centered": dict(justify="center"),                            # ## Title {.center}
            "at_right": dict(justify="right"),                             # ::: right
            "underlined": dict(underline=True),                            # ## Title {.underline}
            "badge": dict(font=font(0.8, bold=True)),
            **{f"badge_{name}": dict() for name in BADGE_COLORS},
            **{f"frame_{name}": dict() for name in (*BADGE_COLORS, "plain")},     # ::: frame blue
        }
        tags["word_break"] = dict(font=(family, -1))     # made last: its tiny font wins
        tags["line_break"] = dict(spacing3=px(2))            # a line ending in \: the next one close under
        for name in ("p", "li", "quote", "quote_li", "alert", "alert_li", "dt", "dd", "line_break"):
            tags[name].update(spacing2=between, spacing3=max(0, tags[name].get("spacing3", 0) + apart))
        for name, options in tags.items():
            self.text.tag_configure(name, **options)
        self.text.tag_raise("link")               # links win over the block's colour
        self.text.tag_raise("wikilink")           # and note links win over web links
        # Tk paints the left margin of a wrapped line in its first letter's background:
        # `code` starting a line would put a grey bar in the margin. This tag keeps it
        # the page's colour; it is the lowest, so a tips box's own margin colour wins.
        self.text.tag_configure("code_margin")
        self.text.tag_lower("code_margin")

    def apply_colors(self):
        colors = PREVIEW[mode()]
        for tag in self.color_tags:                      # [words]{color=red}
            self.text.tag_configure(tag, foreground=word_color(tag[len(COLOR):], is_dark()) or colors["text"])
        self.text.configure(background=colors["background"], foreground=self.ink())
        self.text.tag_configure("link", foreground=colors["link"])
        self.text.tag_configure("marker", foreground=colors["accent"])
        self.text.tag_configure("quote", foreground=colors["muted"])
        self.text.tag_configure("muted", foreground=colors["muted"])
        self.text.tag_configure("small", foreground=colors["muted"])
        self.text.tag_configure("rule", foreground=colors["muted"])
        self.text.tag_configure("caption", foreground=colors["muted"])
        self.text.tag_configure("th", background=colors["code_background"])
        self.text.tag_configure("stripe", background=colors["stripe"])
        self.text.tag_configure("tag", foreground=colors["tag"], background=colors["tag_background"])
        self.text.tag_configure("wikilink", foreground=colors["wikilink"])
        self.text.tag_configure("quote_li", foreground=colors["muted"])
        for kind in ALERT_COLORS:
            strong, pale = alert_colors(kind, dark=is_dark())
            self.text.tag_configure(f"alert_{kind}", background=pale, lmargincolor=pale)
            self.text.tag_configure(f"alert_title_{kind}", foreground=strong)
        for tag in ("code", "codeblock", "h1_code", "h2_code", "h3_code"):
            self.text.tag_configure(tag, background=colors["code_background"])
        self.text.tag_configure("code_margin", lmargincolor=colors["background"])
        self.text.tag_configure("mark", background="#5c4d00" if is_dark() else "#fff3a3")
        self.text.tag_configure("kbd", background=colors["code_background"])
        self.text.tag_configure("footnote", foreground=colors["link"])
        dark = is_dark()
        for name in BAND_COLORS:
            for tag, (back, words) in ((f"band_{name}", band_colors(name, dark)),
                                       (f"band_pale_{name}", pale_band_colors(name, dark))):
                self.text.tag_configure(tag, background=back, foreground=words, lmargincolor=back,
                                        rmargincolor=back)
        plain = badge_colors("grey", dark)[1]            # ::: frame plain
        self.text.tag_configure("frame_plain", background=plain, lmargincolor=plain)
        for name in BADGE_COLORS:
            self.text.tag_configure(f"heading_{name}", foreground=badge_colors(name, dark)[0])
            pale = badge_colors(name, dark)[1]
            self.text.tag_configure(f"frame_{name}", background=pale, lmargincolor=pale)
        for name in BADGE_COLORS:
            words, back = badge_colors(name, dark)
            self.text.tag_configure(f"badge_{name}", background=back, foreground=words)
            self.text.tag_raise(f"badge_{name}")         # over a box's colours (made above)
        self.text.tag_configure("math_error", foreground=colors["accent"])
        self.redraw()                        # formulas are pictures: draw them in the new colour

    # ---------- called by the presenter ----------
    def show_runs(self, runs):
        """runs come from markup/rich_text.py: Runs, and Tables still to be laid out."""
        self.put_in(runs)

    def put_in(self, runs, everything=False):
        """While you type, most runs are the same as last time. Only the ones from the
        first change to the last are taken out and put in again: a long note isn't
        built again for each pause in typing. everything=True puts every run in again:
        after the font, the colours or the width changed, which change them all.

        A long note with many formulas and drawings takes seconds to draw, so it goes
        in a piece at a time (fill): the top first, and the window keeps working in
        between. If the note changes before that is done, self.runs is the part that
        is in, so this carries on from there."""
        self.stop_filling()
        khmer = any(has_khmer(run.text) for run in all_runs(runs))
        if khmer != self.khmer:                  # a note in Khmer, or no longer: its font changes
            self.khmer = khmer
            self.make_tags()
            everything = True
        old = [] if everything or self.runs is None else self.runs
        same_start, same_end = unchanged_ends(old, runs)
        self.wanted = runs                       # kept, to lay the tables out again later
        if old and same_start == len(old) == len(runs):
            return                               # nothing changed
        top = self.text.yview()[0]
        self.text.configure(state="normal")
        if not old:
            self.text.delete("1.0", "end")
            self.forget_tags(self.made)
            self.lengths, self.made = [], []
        width = self.text.winfo_width() - 2 * PADDING - 4
        self.line_width = width if width > 100 else 600          # not on screen yet
        self.text.tag_configure("equation", tabs=(self.line_width, "right"))
        gone = slice(same_start, len(old) - same_end)            # the old runs that changed
        start, end = self.place(sum(self.lengths[:gone.start])), self.place(sum(self.lengths[:gone.stop]))
        self.text.delete(start, end)
        self.forget_tags(self.made[gone])
        self.text.mark_set(FILL, start)
        self.text.mark_gravity(FILL, "right")
        del self.lengths[gone], self.made[gone]
        self.runs = old[:gone.start] + old[gone.stop:]           # what is in the Text now
        self.waiting = deque(runs[same_start:len(runs) - same_end])
        self.at = same_start
        if old or top == 0:
            self.fill(FIRST_PIECE)               # the rest comes a piece at a time
        else:
            self.finish()                        # all again, scrolled down: keep the place
            self.text.yview_moveto(top)

    def fill(self, seconds=PIECE):
        """Put runs in at FILL for about this long; the rest after the window has had a turn."""
        self.filling = None
        until = time.perf_counter() + seconds
        self.text.configure(state="normal")
        while self.waiting:
            run = self.waiting.popleft()
            length = self.insert_one(run)
            self.runs.insert(self.at, run)
            self.lengths.insert(self.at, length)
            self.made.insert(self.at, self.making)
            self.at += 1
            if time.perf_counter() > until:
                break
        self.text.configure(state="disabled")
        if self.waiting:
            self.filling = self.after(1, self.fill)

    def finish(self):
        """Put every waiting run in now."""
        self.stop_filling(keep=True)
        self.fill(float("inf"))

    def stop_filling(self, keep=False):
        if self.filling is not None:
            self.after_cancel(self.filling)
            self.filling = None
        if not keep:
            self.waiting = deque()

    def insert_one(self, run):
        """Put one run in at FILL. Gives how many places in the Text it took."""
        before = self.text.index(FILL)
        self.making = []
        self.numbered += 1
        run = run.map_runs(self.with_wide_spaces) if isinstance(run, Table) else self.with_wide_spaces(run)
        if isinstance(run, Table):
            tag = f"table-{self.numbered}"
            self.making.append(tag)
            self.insert_table(run, tag)
        else:
            self.insert_run(run, (), f"target-{self.numbered}")
        counted = self.text.count(before, FILL, "indices")
        if isinstance(counted, tuple):           # (older Pythons give a tuple, or None for 0)
            counted = counted[0]
        return counted or 0

    def with_wide_spaces(self, run):
        """{space 2cm}: as many spaces as are that wide. \\quad is an em space, which few fonts
        have (Tk then takes a narrow one from another font), so it is made of spaces too."""
        length = next((tag[len(SPACE):] for tag in run.tags if tag.startswith(SPACE)), None)
        if length is not None:
            space = "\u00a0" if is_thin(length) else " "      # (a line doesn't break at \\,)
            count = max(1, round(self.pixels(length, self.line_width) / max(1, self.marker_width(" ", 1.0))))
            return Run(space * count, tuple(tag for tag in run.tags if not tag.startswith(SPACE)))
        if EM_SPACE not in run.text or "code" in run.tags or "codeblock" in run.tags:
            return run
        spaces = max(1, round(self.size / max(1, self.marker_width("\u00a0", 1.0))))
        return Run(run.text.replace(EM_SPACE, "\u00a0" * spaces), run.tags, run.target)

    def place(self, places):
        """The index this many places from the start (a picture takes one place)."""
        return self.text.index(f"1.0 + {places} indices")

    def forget_tags(self, made):
        """Delete the tags made for runs that are gone, and where their links went."""
        for names in made:
            for name in names:
                self.targets.pop(name, None)
            if names:
                self.text.tag_delete(*names)

    def insert_run(self, run, extra_tags, name):
        """name: a tag of its own, if the run is a link (to find where it goes)."""
        run = self.with_margins(run)
        if any(tag.startswith((LOOK, BLOCK_LOOK)) for tag in run.tags):    # [words]{.key}, ::: theorem
            run = Run(run.text, self.with_looks(run.tags), run.target)
        if down := next((tag for tag in run.tags if tag.startswith(DOWN)), None):   # {vspace 1cm}
            self.text.tag_configure(down, font=(self.font_family(), -1),
                                    spacing1=max(0, self.pixels(down[len(DOWN):], self.line_width) - 1))
        if gap := next((tag for tag in run.tags if tag.startswith(ITEM_GAP)), None):   # list { gap: 2mm }
            usual = round(float(self.text.tag_cget(run.tags[0], "spacing1") or 0))
            self.text.tag_configure(gap, spacing1=usual + self.pixels(gap[len(ITEM_GAP):], self.line_width))
        if "image" in run.tags:
            self.insert_picture(run)
            return
        if "plot" in run.tags and run.text != "\n":
            self.insert_plot(run)
            return
        if ("math" in run.tags or "math_block" in run.tags) and run.text != "\n":
            self.insert_formula(run)          # not the table's tag: a picture with tab
                                              # stops of its own starts a new line (Tk)
            return
        shape = next((tag for tag in run.tags if tag.startswith(SHAPE)), None)
        if shape is not None:                    # [1]{.circle .blue}
            self.insert_shape(run, shape[len(SHAPE):], extra_tags)
            return
        if "marker" in run.tags and "]{" in run.text:    # a list's number in a shape, or a colour
            self.insert_markers(run, extra_tags)
            return
        if self.khmer and any(tag.startswith("badge_") for tag in run.tags) and not has_khmer(run.text) \
                and "badge_piece" not in run.tags:
            self.insert_badge(run, extra_tags)
            return
        tags = run.tags + extra_tags
        chosen = next((tag for tag in tags if tag.startswith(FONT)), None)
        if chosen is not None:                   # [words]{font="Moul"}
            tags = tuple(tag for tag in tags if tag != chosen)
            family = self.usable(chosen[len(FONT):])
            if family:
                tags = tags + (self.font_tag(tags, family),)
        for tag in tags:
            if tag.startswith(COLOR) and tag not in self.color_tags:    # [words]{color=red}
                self.color_tags.add(tag)
                self.text.tag_configure(tag, foreground=word_color(tag[len(COLOR):], is_dark()) or None)
            if tag.startswith(COLOR):
                self.text.tag_raise(tag)
        if {"code", "kbd", "mark", "boxed"} & set(run.tags) or \
                any(tag.endswith("_code") or tag.startswith("badge_") for tag in run.tags):
            tags = tags + ("code_margin",)
        if run.target:                           # remember where this piece of link goes
            self.targets[name] = run.target
            self.making.append(name)
            tags = tags + (name,)
        if self.khmer and not extra_tags and "code" not in tags and has_khmer(run.text):
            self.insert_khmer(run.text, tags)
            return
        self.insert_words(run.text, tags)

    # ---------- a style of the note's own (styles.py) ----------
    def with_looks(self, tags):
        """The tags, with one of our own in place of those that say a look: "look:color: red"
        for words, "block:background: #fff8e1" for a heading or a ::: block. It is one tag for
        them all: Tk only shows the highest of two, and which one is higher is the same for
        the whole note."""
        rest = tuple(tag for tag in tags if not tag.startswith((LOOK, BLOCK_LOOK)))
        block = words = Look()
        for tag in tags:                         # (a block's own, then the ones it is in)
            if tag.startswith(BLOCK_LOOK):
                block = look_of(tag[len(BLOCK_LOOK):]).around(block)
            elif tag.startswith(LOOK):
                words = words.over(look_of(tag[len(LOOK):]))
        family, size, weight, slant = self.font_of(rest)
        heading, cell = rest[0] in HEADING_TAGS, rest[0] in ("th", "td")
        code = any(tag.endswith("code") or tag == "codeblock" for tag in rest)
        own = khmer = ""
        for look in (block, words):
            if times := look.times(TEXT_POINTS):      # (1.2em: of the words around it)
                near = -size if look is words else self.size
                size = -round(times * (near if look.get("size").endswith("em") else self.size))
            weight = {True: "bold", False: "normal", None: weight}[look.yes("bold")]
            slant = {True: "italic", False: "roman", None: slant}[look.yes("italic")]
            if chosen := self.usable(look.get("font")):
                own, khmer = chosen, "" if writes_khmer(chosen, self.notes_folder) else khmer
            khmer = self.usable(look.get("khmer-font")) or khmer
        font = (family if code else own or family, size, weight, slant)
        key = (block, words, font, heading, cell, is_dark())
        if key not in self.look_tags:
            name = self.look_tags[key] = f"styled_{len(self.look_tags)}_{self.numbered}"
            self.text.tag_configure(name, font=font, **self.look_options(block, words, heading, cell))
            if khmer or own and writes_khmer(own, self.notes_folder):
                self.own_fonts[name] = khmer or own
            self.text.tag_raise("word_break")       # the tiny space between Khmer words stays tiny
        return (*rest, self.look_tags[key])

    def look_options(self, block, words, heading, cell=False):
        """How Tk shows a block's look, and one of some words in it. It has no borders: a block
        with a line at its side is a pale box."""
        dark, options = is_dark(), {}
        back, lines = block.back(dark), block.borders()
        if not back and (side := lines.get("left") or lines.get("right")):
            back = paint_pale(side.colour, dark)
        if back:
            options.update(background=back)
            if not cell:                         # (a table's rows are only as wide as it is)
                options.update(lmargincolor=back, rmargincolor=back)
            if heading:
                options.update(lmargin1=scaled(10, self.size), lmargin2=scaled(10, self.size))
        if colour := words.colour(dark) or block.colour(dark):
            options["foreground"] = colour
        if words.back(dark):
            options["background"] = words.back(dark)
        for look in (block, words):
            if look.yes("underline") is not None:
                options["underline"] = look.yes("underline")
        for length, space in (("space-above", "spacing1"), ("space-below", "spacing3")):
            if heading and block.get(length) and not back:       # (it would be in its colour)
                options[space] = self.pixels(block.get(length))
        return options

    def font_of(self, tags):
        """The font words with these tags have: (family, size in pixels, below 0, weight, slant)."""
        order, font = self.text.tag_names(), ""
        for tag in sorted((tag for tag in tags if tag in order), key=order.index):
            font = self.text.tag_cget(tag, "font") or font
        family, size, *looks = self.tk.splitlist(font or self.text.tag_cget("p", "font"))
        return (family, int(size), "bold" if "bold" in looks else "normal",
                "italic" if "italic" in looks else "roman")

    # ---------- lists ----------
    def with_margins(self, run):
        """A run whose tags say where its line starts (MARGINS), with one tag for that instead.
        In a list, its words and their other lines start where all of the list's words do. A
        marker ends a gap before that, and a tab goes on from it to the words."""
        said = {kind: tag[len(kind):] for tag in run.tags for kind in MARGINS if tag.startswith(kind)}
        if not said:
            return run
        scale = SMALL if "small" in run.tags else 1.0
        moved = self.pixels(said.get(INSIDE, ""), self.line_width, scale)
        first = self.pixels(said.get(FIRST, ""), self.line_width, scale)
        ends = self.spread_stops(run, int(said.get(SPREAD, 0)))
        rest = tuple(tag for tag in run.tags if not tag.startswith(MARGINS))
        base = run.tags[0]
        own = 0 if base.endswith("li") else round(float(self.text.tag_cget(base, "lmargin1") or 0))
        if LISTS not in said:
            own = max((round(float(self.text.tag_cget(tag, "lmargin1") or 0)) for tag in ("band", "math_left")
                       if tag in run.tags), default=own) + moved
            return Run(run.text, (*rest, self.margin_tag(own + first, own, ends)), run.target)
        places = [moved + place for place in self.words_places(LISTS + said[LISTS], scale)]
        words, text = places[-1], run.text
        if "marker" in run.tags:
            markers = text.removesuffix(MARKERS_APART).split(MARKERS_APART)    # VI. ក.: two lists'
            text = "\t".join(markers) + "\t"
            starts = [place - round(GAP * self.size * scale) - self.marker_width(marker, scale)
                      for marker, place in zip(markers, places[-len(markers):], strict=True)]
            margins = self.margin_tag(starts[0], words, (*starts[1:], words, *ends))
        else:                                    # (code or a quote in the item: its own margin too)
            margins = self.margin_tag(words + own + first, words + own, ends)
        return Run(text, (*rest, margins), run.target)

    def spread_stops(self, run, count):
        """The tab stops of a line with this many {space}s that take what is left of it: the
        words after the last end at its right side, and others are in the middle between."""
        if not count:
            return ()
        right = self.line_width - round(float(self.text.tag_cget(run.tags[0], "rmargin") or 0))
        stops = []
        for number in range(1, count):
            stops += [right * number // count, "center"]
        return (*stops, right, "right")

    def words_places(self, lists, scale):
        """Where the words of each list start (pixels), the outer list first (list_layout.py)."""
        if (lists, scale) not in self.places_kept:
            em, at, places = self.size * scale, 0.0, []
            step = self.spacing.list_indent
            step = None if step is None else self.pixels(step, self.line_width, scale)
            for level in lists.removeprefix(LISTS).split("/"):
                if level == BOX:
                    at += scaled(BOX_EDGE, self.size)
                    continue
                length, own, markers = level.rpartition(STEP_OF)      # (list 2 { indent: 1cm })
                said = self.pixels(length.removeprefix(STEP_OF), self.line_width, scale) if own else step
                at += 0 if places or said is not None else EDGE * em
                at += column([self.marker_width(marker, scale) for marker in markers.split("|")], em, said)
                places.append(round(at))
            self.places_kept[lists, scale] = places
        return self.places_kept[lists, scale]

    def marker_width(self, marker, scale):
        """How wide a marker (or a space) is, in the font it is shown in."""
        if "]{" in marker or "**" in marker:     # [IV]{.square .pink}: the shape too
            return sum(self.shape_picture(span.text, span.target, self.size * scale).width()
                       if span.kind == "shape" else self.marker_width(span.text, scale)
                       for span in parse_inline(marker))
        if (marker, scale) not in self.marker_widths:
            family = (self.khmer_family() if has_khmer(marker) else None) or self.font_family()
            self.marker_widths[marker, scale] = \
                tkfont.Font(family=family, size=-round(self.size * scale)).measure(marker)
        return self.marker_widths[marker, scale]

    def margin_tag(self, first, others, stops=()):
        """A tag for lines that start at first, and after they wrap at others (pixels)."""
        name = f"margin_{first}_{others}_{'_'.join(map(str, stops))}"
        if name not in self.margin_tags:         # (a new tag is over the others: its margins win)
            self.margin_tags.add(name)
            self.text.tag_configure(name, lmargin1=first, lmargin2=others, tabs=stops)
        return name

    def copy_words(self, event=None):
        """Copy the chosen words, without the one-pixel spaces between Khmer words."""
        if not self.text.tag_ranges("sel"):
            return "break"
        at, end = self.text.index("sel.first"), self.text.index("sel.last")
        words = []
        while found := self.text.tag_nextrange("word_break", at, end):
            words.append(self.text.get(at, found[0]))
            at = found[1]
        words.append(self.text.get(at, end))
        self.clipboard_clear()
        self.clipboard_append("".join(words))
        return "break"

    def insert_khmer(self, text, tags):
        """Khmer words, with a space one pixel wide between each two (word_break). Tk only
        breaks a line at a space: without them it would break inside a word, as Khmer
        writes no spaces between words (khmer.word_breaks finds them)."""
        for number, chunk in enumerate(re.split(r"(\s+)", text)):
            if number % 2:                       # the spaces that were there
                self.text.insert(FILL, chunk, tags)
                continue
            for count, word in enumerate(word_breaks(chunk) if has_khmer(chunk) else [chunk]):
                if count:
                    self.text.insert(FILL, " ", (*tags, "word_break"))
                self.insert_words(word, tags)

    def insert_table(self, table, tag):
        """Lay the table out as wide as the preview is now (table_layout.py), and give
        its tag a tab stop for each column."""
        room = self.text.winfo_width() - 2 * PADDING - 4
        runs, stops = lay_out(table, room if room > 0 else None, self.table_measure(table.look),
                              self.formula_width, self.picture_width)
        start = self.table_start(table, room, stops)
        stops = shifted(stops, start)
        # tabular: the 3rd tab always goes to the 3rd stop.  wrap none: tkinter mustn't
        # break a row's line itself; lay_out already made the lines short enough.
        # But with wrap none, Tk starts a new line before a picture that comes after a
        # tab, so a table with formulas or [1]{.circle} uses wrap word (its lines fit anyway).
        pictures = any(name in ("math", "image") or name.startswith((SHAPE, "badge_"))
                       for run in runs for name in run.tags)
        self.text.tag_configure(tag, tabs=stops, tabstyle="tabular", wrap="word" if pictures else "none",
                                lmargin1=start, lmargin2=start,
                                lmargincolor=PREVIEW[mode()]["background"] if start else "")
        for own in {name for run in runs for name in run.tags if name.startswith(STOPS)}:
            places = [int(stop) if stop.isdigit() else stop for stop in own[len(STOPS):].split(",")]
            self.text.tag_configure(own, tabs=shifted(places, start), tabstyle="tabular")
            self.text.tag_raise(own)             # a row with cells across columns: its own stops
        for number, run in enumerate(runs):
            self.insert_run(run, (tag,), f"{tag}-{number}")

    def table_start(self, table, room, stops):
        """Where the table's left side is: moved in (::: indent), or in the middle (::: center)."""
        moved = self.pixels(table.inside, self.line_width)
        spare = max(0, room - moved - stops[-2]) if table.align_all and room > 0 else 0
        return moved + (spare // 2 if table.align_all == "center" else spare)

    def table_measure(self, look):
        """How wide words are in a table: in its style's fonts and size, if it has some."""
        fonts = [self.table_font]
        if look and any(map(look.get, ("font", "khmer-font", "size"))):
            size = -round(self.size * (look.times(TEXT_POINTS) or 1))
            families = [self.usable(look.get("font")) or self.font_family(),
                        self.usable(look.get("khmer-font"))]
            fonts = [tkfont.Font(family=family, size=size, weight="bold") for family in families if family]
        return lambda words: max(font.measure(words) for font in fonts)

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
        # Tables, numbered equations, drawings and {space} depend on how wide the preview is.
        too_wide = self.widest and (self.widest > self.width - 2 * PADDING - 50)
        self.widest = 0                      # (formulas made smaller to fit: again)
        if self.wanted and any(isinstance(run, Table) or "equation" in run.tags or "plot" in run.tags
                               or too_wide and ("math" in run.tags or "math_block" in run.tags)
                               or any(tag.startswith(SPREAD) or tag.endswith("%") for tag in run.tags)
                               for run in self.wanted):
            self.put_in(self.wanted, everything=True)

    def redraw(self):
        """Show the same runs again, after the colours or the font changed."""
        if self.wanted:
            self.put_in(self.wanted, everything=True)

    # ---------- formulas ----------
    def picture_for(self, run):
        """The picture of a math run, drawn the size and colour of the words around it,
        or None if mathtext can't draw it."""
        display = "math_block" in run.tags
        base = run.tags[0]                       # p, li, h1, quote, td, math_block, equation ...
        colors = PREVIEW[mode()]
        color = colors["muted"] if base in ("quote", "quote_li") else self.ink()
        for tag in run.tags:                     # in a style of the note's own: its colour
            if tag.startswith("styled_"):
                color = self.text.tag_cget(tag, "foreground") or color
        band = next((tag for tag in run.tags if tag.startswith(("band_", "heading_"))), None)
        if band:                                 # in a heading's band, or a coloured heading: its colour
            color = self.text.tag_cget(band, "foreground") or color
        if base == "alert_title":                # in an alert's title: the title's colour
            kind = next(tag for tag in run.tags if tag.startswith("alert_title_"))
            color = self.text.tag_cget(kind, "foreground") or color
        dressed = next((tag for tag in run.tags if tag.startswith(COLOR)), None)
        if dressed:                              # in [words]{color=red}
            color = word_color(dressed[len(COLOR):], is_dark()) or color
        badge = next((tag for tag in run.tags if tag.startswith("badge_") and tag != "badge_piece"), None)
        if badge:                                # in a badge: its colour, and its size
            color = self.text.tag_cget(badge, "foreground") or color
        font = tkfont.Font(font=self.text.tag_cget(base, "font") or self.text.tag_cget("p", "font"))
        # LaTeX's letters are smaller than most fonts' at the same size, so formulas are
        # drawn 1.2 times bigger to match the words (GitHub's KaTeX uses 1.21).
        size = self.size * (1.35 if display else 1.2) * self.font_scale(base)
        if styled := next((tag for tag in run.tags if tag.startswith("styled_")), None):    # as big as
            letters = abs(int(self.tk.splitlist(self.text.tag_cget(styled, "font"))[1]))     # it says
            size = letters * (1.35 if display else 1.2)
        if "badge" in run.tags:
            size *= 0.8
        row = next((int(tag[len(ROW):]) for tag in run.tags                 # a row of an align
                    if tag.startswith(ROW) and tag[len(ROW):].isdigit()), None)
        picture = self.formula_picture(run.text, size, color, display, font, row)
        room = self.formula_room(run)
        if picture is not None and picture.width() > room and not base.startswith("t"):
            self.widest = max(self.widest, picture.width())     # wider than the preview: made to fit
            smaller = max(size * room / picture.width() - 0.5, 5)
            picture = self.formula_picture(run.text, smaller, color, display, font, row)
        return picture

    def formula_room(self, run):
        """How wide a formula may be: the line, from where the words of its block start."""
        margin = next((tag for tag in run.tags if tag.startswith("margin_")), None)
        inside = float(self.text.tag_cget(margin, "lmargin2") or 0) if margin else 0
        return max(60, self.line_width - inside - (40 if "equation" in run.tags else 4))

    def formula_width(self, latex):
        """How wide a formula in a table cell will be drawn, so the table can make room."""
        picture = self.picture_for(Run(latex, ("td", "math")))
        if picture is None:                      # it will be shown as its LaTeX, in red
            return self.table_font.measure(f"${latex}$")
        return picture.width() + 2               # + padx on both sides

    def insert_formula(self, run):
        """Draw the LaTeX as a picture (markup/formulas/formula.py). In a sentence its baseline
        sits on the text's baseline; a formula on its own line is centred."""
        display = "math_block" in run.tags
        base = run.tags[0]
        picture = self.picture_for(run)
        if picture is None:                  # LaTeX mathtext can't draw: show it, in red
            marks = "$$" if display else "$"
            self.text.insert(FILL, f"{marks}{run.text}{marks}", (base, "math_error"))
            return
        start = self.text.index(FILL)
        self.text.image_create(FILL, image=picture, align="center", padx=1)
        # Its block's style: centred on its own line, an alert's colour behind it ...
        # (Not a numbered equation's math_block: that one is placed by its margin, below.)
        for tag in (run.tags if base != "equation" else
                    (base, *(tag for tag in run.tags if tag.startswith("styled_")
                             or tag.startswith("row_") and not tag[4:].isdigit()))):
            self.text.tag_add(tag, start)
        if base == "equation":
            # Centring would also centre its number, so the line gets a left margin
            # instead, just big enough to put the picture in the middle.
            self.numbered += 1
            tag = f"equation-{self.numbered}"
            self.making.append(tag)
            middle = max(0, (self.line_width - picture.width()) // 2)
            margin = next((tag for tag in run.tags if tag.startswith("margin_")), "math_left")
            left = self.text.tag_cget(margin, "lmargin1")          # formulas: left, or a list item's
            self.text.tag_configure(tag, lmargin1=left if "math_left" in run.tags else middle)
            self.text.tag_add(tag, start)

    def insert_markers(self, run, extra_tags):
        """A list's marker with a look of its own (or two: VI. ក.), each before its tab."""
        plain = tuple(tag for tag in run.tags if tag != "marker")
        for piece in re.split("(\t)", run.text):
            for span in parse_inline(piece) if "{" in piece or "*" in piece else ():
                look = {"shape": (SHAPE + span.target,), "color": (COLOR + span.target,)}.get(span.kind, ())
                if span.kind == "bold":
                    look = ("bold",) + ((COLOR + span.color,) if span.color else ())
                self.insert_run(Run(span.text, (*plain, *look)), extra_tags, "")
            if piece == "\t" or "{" not in piece and "*" not in piece:
                self.text.insert(FILL, piece, run.tags + extra_tags)

    def insert_shape(self, run, look, extra_tags):
        """[1]{.circle .blue}: a number in a shape, as a small picture (shapes.py)."""
        scale = self.font_scale(run.tags[0]) * (SMALL if "small" in run.tags else 1.0)
        start = self.text.index(FILL)
        self.text.image_create(FILL, image=self.shape_picture(run.text, look, self.size * scale),
                               align="center", pady=1)
        for tag in (*(tag for tag in run.tags if not tag.startswith(SHAPE)), *extra_tags):
            self.text.tag_add(tag, start)

    def shape_picture(self, words, look, size):
        key = (words, look, round(size), is_dark())
        if key not in self.shapes:
            shape = shape_of(look) or Shape("square")
            self.shapes[key] = ImageTk.PhotoImage(shape_image(words, shape, round(size), is_dark()))
        return self.shapes[key]

    def insert_badge(self, run, extra_tags):
        """A badge in a Khmer note, [EASY]{.green}, as a small picture. Tk paints a tag's
        background over the whole height of its line, and Khmer lines are tall (the
        letters reach far above and below), so a badge would be a tall coloured block."""
        colour = next(tag for tag in run.tags if tag.startswith("badge_"))
        words, back = self.text.tag_cget(colour, "foreground"), self.text.tag_cget(colour, "background")
        size = round(self.size * 0.8 * self.font_scale(run.tags[0]))
        key = (run.text.strip(), size, words, back)
        if key not in self.badges:
            self.badges[key] = ImageTk.PhotoImage(badge_image(*key))
        start = self.text.index(FILL)
        self.text.image_create(FILL, image=self.badges[key], align="center", padx=2)
        own = tuple(tag for tag in run.tags[1:] if tag != "badge" and not tag.startswith("badge_"))
        for tag in run.tags[:1] + own + extra_tags:        # its block's style (a heading's ...), and
                                                           # where it goes: in the middle, moved in
            self.text.tag_add(tag, start)

    def font_scale(self, tag):
        """1.7 for h1, 1.0 for normal text ..."""
        scales = {"h1": 1.7, "h2": 1.35, "h3": 1.15, "caption": 0.85, "backlinks": 0.9}
        return scales.get(tag, 1.0)

    def formula_picture(self, latex, size, color, display, font, row=None):
        """The formula's picture; for row (a number), only that row of lines of equations."""
        key = (latex, round(size), color, display, row)
        if key not in self.formulas:
            drawn = formula.draw(latex, round(size), color, display=display)
            if drawn is not None and row is not None:
                drawn = formula.row_of(drawn, row)
            self.formulas[key] = None if drawn is None else self.on_baseline(drawn, font)
        return self.formulas[key]

    def on_baseline(self, drawn, font):
        """tkinter can only centre a picture on the line, not put it on the baseline.
        So add see-through space above or below the formula until "centred" and
        "on the baseline" are the same place: the formula then reaches as far above
        and below the line's middle as the text does."""
        above, below = drawn.height - drawn.depth, drawn.depth
        text_above, text_below = font.metrics("ascent"), font.metrics("descent")
        extra = (above - below) - (text_above - text_below)
        with Image.open(io.BytesIO(drawn.png)) as image:
            padded = Image.new("RGBA", (image.width, image.height + abs(extra)), (0, 0, 0, 0))
            padded.paste(image, (0, 0 if extra > 0 else -extra))   # extra > 0: space below
            return ImageTk.PhotoImage(padded)

    def insert_plot(self, run):
        """A ```plot block, drawn (markup/plot/): its words the size of the text,
        and never wider than the preview. Lines it couldn't read are listed under it."""
        colors = PREVIEW[mode()]
        dark = is_dark()
        dpi = round(self.size * 7.2)                 # its 9 pt words come out about 0.9 x the text
        drawn = plot.draw(run.text, dpi, dark, colors["background"])
        if drawn is not None and drawn.width > self.line_width:
            dpi = max(30, dpi * self.line_width // drawn.width)
            drawn = plot.draw(run.text, dpi, dark, colors["background"])
        if drawn is None:                            # nothing could be drawn: show its text
            self.text.insert(FILL, run.text + "\n", ("codeblock",))
            problems = plot.read(run.text)[1] or ["nothing to draw"]
        else:
            key = (run.text, dpi, dark)
            if key not in self.plots:
                with Image.open(io.BytesIO(drawn.data)) as image:
                    self.plots[key] = ImageTk.PhotoImage(image)
            start = self.text.index(FILL)
            self.text.image_create(FILL, image=self.plots[key])
            self.text.tag_add("plot", start)
            problems = drawn.problems
        for problem in problems:
            self.text.insert(FILL, f"\nplot: {problem}", ("plot_problem", "math_error"))

    def insert_picture(self, run):
        picture = self.load_picture(run.target, self.asked_width(run))
        if picture is None:
            self.text.insert(FILL, f"[missing picture: {run.text}]", ("muted",) + run.tags)
        else:
            start = self.text.index(FILL)
            self.text.image_create(FILL, image=picture, padx=PICTURE_ROOM, pady=4)
            for tag in run.tags:
                # in a list item: under its words; in a table: on its row's colour
                if tag.startswith(("margin_", "centered", "at_right", BLOCK_LOOK)) or tag in ("th", "stripe"):
                    self.text.tag_add(tag, start)

    def asked_width(self, run):
        """How wide a picture's {width=4cm} says it is (or its table's column), in pixels; None if
        nothing does."""
        said = next((tag for tag in run.tags if tag.startswith(PICTURE)), None)
        if said is None:
            return None
        if said.startswith(FITTED):
            return max(1, int(said[len(FITTED):]) - 2 * PICTURE_ROOM)
        return max(1, self.pixels(said[len(PICTURE):], self.line_width) - 2 * PICTURE_ROOM)

    def picture_width(self, run):
        """How wide a picture in a table's cell is, so the table can make room."""
        picture = self.load_picture(run.target, self.asked_width(run))
        if picture is None:
            return self.table_font.measure(f"[missing picture: {run.text}]")
        return picture.width() + 2 * PICTURE_ROOM

    def load_picture(self, path, width=None):
        """The picture this many pixels wide, or its own size, if that isn't too big."""
        key = (path, width)
        if key not in self.pictures:
            try:
                with Image.open(path) as image:
                    if width is None:
                        image.thumbnail(MAX_PICTURE)        # shrink big photos, keep the shape
                    else:
                        height = max(1, round(image.height * width / image.width))
                        image.draft("RGB", (width, height))   # (a big photo: read only as sharp)
                        image = image.resize((width, height), Image.Resampling.LANCZOS)
                    # Keep a reference! tkinter forgets a picture nobody points to.
                    self.pictures[key] = ImageTk.PhotoImage(image)
            except OSError:                                  # missing or not a picture
                return None
        return self.pictures[key]

    def clear(self):
        self.stop_filling()
        self.runs = self.wanted = None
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


def unchanged_ends(old, new):
    """How many runs at the start, and how many at the end, are the same in both
    lists (never counting one run twice)."""
    most = min(len(old), len(new))
    start = 0
    while start < most and old[start] == new[start]:
        start += 1
    end = 0
    while end < most - start and old[-1 - end] == new[-1 - end]:
        end += 1
    return start, end


def all_runs(runs):
    """Every Run, the ones in the tables' cells too."""
    for run in runs:
        if isinstance(run, Table):
            yield from (piece for row in run.rows for cell in row for piece in cell)
        else:
            yield run


BADGE_FONT = font_file(TEXT, "B")


TEXT_POINTS = 11.5              # points: how big the text is in print


def paint_pale(colour, dark):
    """A pale colour for a box that only has lines round it, in the colour of its lines."""
    name = colour.removeprefix("pale ")
    if name in BADGE_COLORS:
        return badge_colors(name, dark)[1]
    if name.startswith("#"):
        light = [round(255 - (255 - int(name[at:at + 2], 16)) * 0.08) for at in (1, 3, 5)]
        return paint("#%02x%02x%02x" % tuple(light), dark, behind=True)
    return badge_colors("grey", dark)[1]


def shifted(stops, start):
    """Tab stops, each this much further in (a stop is a number, or how words line up at it)."""
    return [stop + start if isinstance(stop, int) else stop for stop in stops]


def shape_image(words: str, shape: Shape, size: int, dark: bool) -> Image.Image:
    """A number in a shape (shapes.py), drawn four times as big, then made smaller: Pillow's
    own round corners are jagged."""
    from PIL import ImageDraw, ImageFont
    times = 4
    try:
        style = "" if shape.name == BOXED else "B"          # (a box's words are as they were)
        file = font_file(KHMER_FONT if has_khmer(words) else TEXT, style)
        font = ImageFont.truetype(str(file), size * times)
    except OSError:
        font = ImageFont.load_default(size * times)
    left, _, right, _ = font.getbbox(words or " ")
    if PICTURED.search(words):
        left, right = 0, mixed_width(words, font)
    width, height = (round(side) for side in shape_size(shape.name, right - left, size * times))
    inside, edge, ink = shape.colors(dark)
    line = times + times // 2
    image = Image.new("RGBA", (width + 2 * times, height + 2 * times), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    box = (times, times, width + times, height + times)
    if shape.name == "diamond":
        points = [(x + times, y + times) for x, y in corners(width, height)]
        draw.polygon(points, fill=inside or None)
        draw.line([*points, *points[:2]], fill=edge, width=line, joint="curve")
    else:
        radius = {"circle": height / 2, "rounded": height / 4}.get(shape.name, 0)
        draw.rounded_rectangle(box, radius=radius, fill=inside or None, outline=edge, width=line)
    # level with the middle of a capital letter, or of ក: not each word's own
    _, high, _, low = font.getbbox("ក" if has_khmer(words) else "H")
    at = (times + (width - right + left) / 2 - left, times + (height - low - high) / 2)
    draw_mixed(draw, at, words, font, ink)
    return image.resize((image.width // times, image.height // times), Image.Resampling.LANCZOS)


def mixed_parts(words, font):
    """The words cut into (words, their font): :book: is in the icons' font, 📚 in the emoji's."""
    from PIL import ImageFont
    parts, at = [], 0
    for found in PICTURED.finditer(words):
        parts += [(words[at:found.start()], font)] if found.start() > at else []
        file = ICON_FONT if found["icon"] else EMOJI_FONT
        parts.append((found[0].replace("\ufe0f", ""), ImageFont.truetype(str(file), font.size)))
        at = found.end()
    return parts + ([(words[at:], font)] if at < len(words) or not parts else [])


def mixed_width(words, font):
    return math.ceil(sum(of.getlength(part) for part, of in mixed_parts(words, font)))


def draw_mixed(draw, at, words, font, colour):
    """Draw the words, all of them on one line (at: where the top left of their font goes)."""
    if not PICTURED.search(words):
        draw.text(at, words, font=font, fill=colour)
        return
    x, baseline = at[0], at[1] + font.getmetrics()[0]
    for part, of in mixed_parts(words, font):
        draw.text((x, baseline), part, font=of, fill=colour, anchor="ls", embedded_color=True)
        x += of.getlength(part)


def badge_image(words: str, size: int, colour: str, back: str) -> Image.Image:
    """The badge's words in bold, on a rounded box of its colour (size: pixels)."""
    from PIL import ImageDraw, ImageFont
    try:
        font = ImageFont.truetype(str(BADGE_FONT), size)
    except OSError:
        font = ImageFont.load_default(size)
    left, _, right, _ = (0, 0, mixed_width(words, font), 0) if PICTURED.search(words) else font.getbbox(words)
    across, down = round(size * 0.45), round(size * 0.18)       # room around the words
    ascent, descent = font.getmetrics()
    image = Image.new("RGBA", (right - left + 2 * across, ascent + descent + 2 * down), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, image.width - 1, image.height - 1), radius=max(2, size // 4), fill=back)
    draw_mixed(draw, (across - left, down), words, font, colour)
    return image
