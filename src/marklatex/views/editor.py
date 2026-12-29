import tkinter as tk
from tkinter import font as tkfont

import customtkinter as ctk

from marklatex.assets import KHMER as KHMER_FONT
from marklatex.markup import completion, typing_help
from marklatex.markup.icons import FAMILY
from marklatex.views.fonts import add_app_fonts
from marklatex.views.repaint import quiet_scrollbar
from marklatex.views.text_places import Places
from marklatex.views.theme import ACCENT_TEXT, MUTED, SELECTED, SYNTAX, TEXT, code_family, mode, slim

EMPTY_MESSAGE = "Open a note from the list, or press + New."
LIST_KEYS = {"Up", "Down", "Return", "Tab", "Escape", "Shift_L", "Shift_R", "Control_L", "Control_R",
             "Meta_L", "Meta_R", "Alt_L", "Alt_R", "Left", "Right", "Home", "End", "Prior", "Next"}


class Editor(ctk.CTkFrame):
    """The box you type in. It tells the presenter every time the text changes.

    At its left are the line numbers (a Canvas, drawn again when the text scrolls or
    changes). While you type, a list of suggestions can open under the cursor: what
    goes there comes from markup/completion.py; this only shows it. Up and Down move
    in the list, Tab or Return puts the chosen one in, Escape closes it, and
    Ctrl+Space opens it without typing first.

    Once one is in, Tab goes to its next empty place: these are Tk marks, which move with
    the text (self.stops). With no list open, Return goes on with a list or a table and Tab
    goes to a table's next cell (markup/typing_help.py)."""

    def __init__(self, parent):
        super().__init__(parent, corner_radius=0, fg_color="transparent")
        self.presenter = None
        self.on_scroll = []                  # told when the text scrolls
        self.show_numbers, self.suggesting = True, True
        self.numbers = tk.Canvas(self, width=40, highlightthickness=0, borderwidth=0)
        self.numbers.pack(side="left", fill="y")
        self.textbox = ctk.CTkTextbox(self, wrap="word", undo=True, border_spacing=14, corner_radius=0,
                                      font=ctk.CTkFont(family=code_family(), size=15))
        self.textbox.pack(side="left", fill="both", expand=True)
        # tkinter sets a "modified" flag when the text changes and sends <<Modified>>.
        self.textbox.bind("<<Modified>>", self.on_modified)
        # The scrollbar is told where the text is when it scrolls: tell the numbers too.
        # (CTkTextbox keeps its tkinter Text and scrollbar in _textbox and _y_scrollbar.)
        self.inner = self.textbox._textbox
        slim(quiet_scrollbar(self.textbox._y_scrollbar))          # (see views/repaint.py)
        quiet_scrollbar(self.textbox._x_scrollbar)          # (there even when lines wrap)
        self.inner.configure(yscrollcommand=self.scrolled)
        self.inner.configure(spacing1=2, spacing3=2)        # a little air between the lines
        self.textbox.bind("<Configure>", lambda event: self.draw_numbers_soon())
        self.drawing = None                                # a waiting draw_numbers (after_idle)
        self.numbered_at = None                            # where the text was when they were drawn
        self.found: completion.Found | None = None         # the suggestions being shown
        self.stops: list[str] = []                         # marks: where Tab goes next
        self.list = tk.Listbox(self, activestyle="none", borderwidth=1, relief="solid", height=8,
                               exportselection=False, font=(code_family(), 13))
        self.list.bind("<Button-1>", self.clicked)        # (not the Listbox's own click: it would
                                                           # take the focus, which closes the list)
        for key, handler in (("<KeyRelease>", self.typed), ("<Down>", lambda e: self.move(1)),
                             ("<Up>", lambda e: self.move(-1)), ("<Tab>", self.take),
                             ("<Return>", self.take), ("<Escape>", self.escape),
                             ("<Control-space>", lambda e: self.open_list(forced=True)),
                             ("<Button-1>", self.leave), ("<FocusOut>", self.close_list)):
            self.textbox.bind(key, handler)
        self.set_font_size(15)
        self.apply_colors()
        self.clear()

    def apply_colors(self):
        """Give each highlighter tag its colour for light or dark mode, and the line
        numbers and the list theirs. (CTkTextbox doesn't allow a different font in a
        tag, so we only use colour.)"""
        for tag, color in SYNTAX[mode()].items():
            self.textbox.tag_config(tag, foreground=color)
        paper = self.textbox._apply_appearance_mode(self.textbox.cget("fg_color"))
        self.numbers.configure(background=paper)
        self.list.configure(background=paper, foreground=self.colour(TEXT),
                            selectbackground=self.colour(SELECTED), selectforeground=self.colour(TEXT),
                            highlightbackground=self.colour(MUTED))
        self.draw_numbers_soon()

    def colour(self, pair):
        return self.textbox._apply_appearance_mode(pair)

    def on_modified(self, event):
        if self.textbox.edit_modified():
            self.textbox.edit_modified(False)          # reset, so the next change sends it again
            self.draw_numbers_soon()
            if self.presenter and self.textbox.cget("state") == "normal":
                self.presenter.text_changed(self.get_text())

    # ---------- line numbers ----------
    def scrolled(self, first, last):
        self.textbox._y_scrollbar.set(first, last)      # what the scrollbar did before
        if (float(first), float(last)) != self.numbered_at:     # (scroll_link.py may have drawn them)
            self.draw_numbers_soon()
        for told in self.on_scroll:                     # the preview, to follow (scroll_link.py)
            told()

    def draw_numbers_soon(self):
        """Draw the numbers once things are quiet: typing fast draws them once, not each key."""
        if self.drawing is None:
            self.drawing = self.after_idle(self.draw_numbers)

    def draw_numbers(self):
        """A number beside the first line of each line of the note (a long line wraps
        to more lines on the screen: only its first gets one). The cursor's is brighter."""
        if self.drawing is not None:
            self.after_cancel(self.drawing)
            self.drawing = None
        canvas, inner = self.numbers, self.inner
        self.numbered_at = inner.yview()
        canvas.delete("all")
        if not self.show_numbers:
            canvas.pack_forget()
            return
        if not canvas.winfo_ismapped():
            canvas.pack(side="left", fill="y", before=self.textbox)
        last_line = int(inner.index("end-1c").split(".")[0])
        size = int(self.textbox.cget("font").cget("size"))
        font = (code_family(), max(size - 3, 8))
        width = len(str(last_line)) * (size * 0.62) + 14
        canvas.configure(width=width)
        current = inner.index("insert").split(".")[0]
        lift = inner.winfo_rooty() - canvas.winfo_rooty()      # the Text is a little lower
        index = inner.index("@0,0 linestart")
        bottom = inner.winfo_height()
        shown = False
        while True:
            place = inner.dlineinfo(index)          # None: not on the screen
            if place is None and shown:
                break                               # below the screen: stop (not at the note's end)
            if place is not None:
                shown = True
                x, y, _, height, _ = place
                if y > bottom:
                    break
                line = index.split(".")[0]
                canvas.create_text(width - 6, lift + y + height / 2, anchor="e", text=line, font=font,
                                   fill=self.colour(ACCENT_TEXT if line == current else MUTED))
            following = inner.index(f"{index} +1 lines linestart")
            if following == index or int(following.split(".")[0]) > last_line:
                break
            index = following

    def set_line_numbers(self, on):
        self.show_numbers = bool(on)
        self.draw_numbers_soon()

    def set_suggestions(self, on):
        self.suggesting = bool(on)
        if not on:
            self.close_list()

    # ---------- suggestions ----------
    def typed(self, event):
        """After a key: open, change or close the list of suggestions."""
        self.draw_numbers_soon()                       # (the cursor's line may have changed)
        if event.keysym in LIST_KEYS:
            return
        self.open_list()

    def open_list(self, forced=False):
        if not self.suggesting or self.textbox.cget("state") != "normal":
            return "break"
        text, start, end = self.get_selection()
        known = self.presenter.known_styles if self.presenter else completion.Known
        sheet = self.presenter is not None and self.presenter.is_style()
        found = None
        if start == end:                                # (nothing is selected)
            nearby = self.presenter.nearby if self.presenter else completion.Nearby
            found = completion.suggest(text, end, forced, self.font_names(), known, sheet, nearby)
        if found is None:
            self.close_list()
            return "break"
        self.found = found
        self.list.delete(0, "end")
        width = max(len(item.label) + (len(item.detail) + 3 if item.detail else 0) for item in found.items)
        for item in found.items:
            self.list.insert("end", f" {item.label}" + (f"   {item.detail}" if item.detail else ""))
        self.list.configure(height=min(len(found.items), 8), width=min(width + 2, 48))
        self.list.selection_clear(0, "end")
        self.list.selection_set(0)
        self.place_list()
        return "break"

    def font_names(self):
        """The fonts the computer has (and the app's own), for font: and {font="..."}."""
        if not hasattr(self, "families"):
            names = {name for name in tkfont.families(self) if not name.startswith((".", "@", FAMILY))}
            self.families = tuple(sorted(names, key=str.lower))
        return self.families

    def place_list(self):
        """Under the cursor, or over it if there is no room below."""
        box = self.inner.bbox("insert")
        if box is None:
            return
        x, y, _, height = box
        x += self.inner.winfo_rootx() - self.winfo_rootx()
        y += self.inner.winfo_rooty() - self.winfo_rooty()
        self.list.update_idletasks()
        tall = self.list.winfo_reqheight()
        below = y + height + 2
        top = below if below + tall < self.winfo_height() else max(0, y - tall - 2)
        self.list.place(x=min(x, max(0, self.winfo_width() - self.list.winfo_reqwidth())), y=top)
        self.list.lift()

    def is_open(self):
        return self.found is not None

    def move(self, step):
        if not self.is_open():
            self.forget_stops()
            return None                                 # the arrow keys move the cursor as usual
        chosen = self.list.curselection()
        at = (chosen[0] if chosen else 0) + step
        at = max(0, min(at, self.list.size() - 1))
        self.list.selection_clear(0, "end")
        self.list.selection_set(at)
        self.list.see(at)
        return "break"

    def take(self, event):
        """Tab or Return with the list open: put in the chosen suggestion. Return goes
        on to start a new line if the chosen one is just what was typed already."""
        found = self.found
        if found is None:
            return self.own_work(event)
        chosen = self.list.curselection()
        item = found.items[chosen[0] if chosen else 0]
        typed = self.get_text()[found.start:found.end]
        if item.text.replace(completion.CURSOR, "") == typed:       # there already: the key's own work
            self.close_list()
            return self.own_work(event) or ("break" if event.keysym == "Tab" else None)
        self.choose(item)
        return "break"

    def clicked(self, event):
        """A click on a suggestion puts it in."""
        if self.found is not None and self.list.size():
            self.choose(self.found.items[self.list.nearest(event.y)])
        return "break"

    def choose(self, item):
        if self.found is None:
            return
        found = self.found
        self.close_list()
        self.apply_change(completion.accept(found, item))
        self.add_stops(completion.stops(found, item))
        if completion.asks_for_more(item):                  # \ref{ }, font: ... the names it can have
            self.open_list(forced=item.text.endswith(": " + completion.CURSOR))

    def own_work(self, event):
        """Tab or Return with no list open. None: what the key always does."""
        return (event.keysym == "Tab" and self.next_stop()) or self.help_typing(event)

    # ---------- after a suggestion: Tab goes to its next empty place ----------
    def add_stops(self, places):
        """places: characters from the start. The new ones come before those that wait already
        (a fraction put in another's top is filled in first)."""
        self.stop_number = getattr(self, "stop_number", 0)
        added = []
        for place in places:
            self.stop_number += 1
            added.append(f"stop{self.stop_number}")
            self.inner.mark_set(added[-1], f"1.0 + {place} chars")
        self.stops = added + self.stops

    def next_stop(self):
        """Go to the next empty place, if one waits after the cursor. (In a table, only if it is
        in this row: else Tab goes to the next cell.)"""
        in_table = self.inner.get("insert linestart", "insert").lstrip().startswith("|")
        while self.stops:
            if in_table and self.inner.compare(self.stops[0], ">", "insert lineend"):
                return None
            mark = self.stops.pop(0)
            after = self.inner.compare(mark, ">", "insert")
            if after:
                self.inner.mark_set("insert", mark)
                self.inner.see("insert")
            self.inner.mark_unset(mark)
            if after:
                self.open_list()                        # in \ref{ }: the names there are
                return "break"
        return None

    def forget_stops(self):
        for mark in self.stops:
            self.inner.mark_unset(mark)
        self.stops = []

    def leave(self, event=None):
        """A click somewhere else: the list closes, and Tab is Tab again."""
        self.close_list()
        self.forget_stops()

    def help_typing(self, event):
        """Return in a list or a table goes on with it; Tab goes to a table's next cell."""
        if not self.suggesting or self.textbox.cget("state") != "normal":
            return None
        text, start, end = self.get_selection()
        if start != end:
            return None
        change = (typing_help.on_return if event.keysym == "Return" else typing_help.on_tab)(text, end)
        if change is None:
            return None
        self.apply_change(change)
        return "break"

    def escape(self, event):
        """Escape closes the suggestions. Only that: "break" keeps it from the window."""
        self.forget_stops()
        if self.found is None:
            return None                                # not ours: the window may use it
        self.close_list()
        return "break"

    def close_list(self, event=None):
        self.found = None
        self.list.place_forget()

    # ---------- called by the presenter ----------
    def get_text(self):
        return self.textbox.get("1.0", "end-1c")       # end-1c: without tkinter's extra newline

    def show_text(self, text):
        self.leave()
        self.textbox.configure(state="normal")
        self.textbox.delete("1.0", "end")
        self.textbox.insert("1.0", text)
        self.textbox.edit_reset()                      # Ctrl+Z can't undo back into another note
        self.textbox.mark_set("insert", "1.0")
        self.textbox.see("1.0")
        self.textbox.focus_set()
        self.draw_numbers_soon()

    def set_font_size(self, size):
        """The text's size. Khmer gets Kantumruy Pro at the same size: a typewriter font
        has no Khmer letters, so the system would pick one of its own. (CTkTextbox
        doesn't allow a font in a tag, so the tag is set on its tkinter Text.)"""
        self.textbox.configure(font=ctk.CTkFont(family=code_family(), size=size))
        if add_app_fonts():
            self.inner.tag_configure("khmer", font=(KHMER_FONT, size))
        self.draw_numbers_soon()

    def show_highlights(self, spans):
        """spans is a list of (tag, start, end) from markup/highlighter.py.
        Each tag gets all its places in one call ("tag add" takes many start, end pairs)."""
        places = Places(self.get_text())
        ranges: dict[str, list[str]] = {}
        for tag, start, end in spans:
            ranges.setdefault(tag, []).extend((places.index(start), places.index(end)))
        for tag in (*SYNTAX["Dark"], "khmer"):
            self.inner.tag_remove(tag, "1.0", "end")
            if ranges.get(tag):
                self.inner.tk.call(self.inner._w, "tag", "add", tag, *ranges[tag])

    def take_key(self, sequence, handler):
        """Let the window's shortcut have this key first: the text box has its own
        meanings for some (Ctrl+K deletes a line)."""
        self.textbox.bind(sequence, handler)

    def get_selection(self):
        """(all the text, start, end). With nothing selected, start == end == the cursor."""
        if self.textbox.tag_ranges("sel"):
            first, last = "sel.first", "sel.last"
        else:
            first = last = "insert"
        return self.get_text(), self.offset(first), self.offset(last)

    def offset(self, index):
        """Turn a tkinter index like "3.5" (line 3, column 5) into a character count
        (Tk counts them, without copying the text out)."""
        counted = self.inner.count("1.0", index, "chars")
        if isinstance(counted, tuple):                  # (older Pythons give a tuple ...
            counted = counted[0]
        return counted or 0                             # ... or None for 0)

    def apply_change(self, change):
        """Do a Change from markup/format.py: replace some text, then select."""
        def index(offset):
            return f"1.0 + {offset} chars"
        box = self.textbox
        box.edit_separator()                            # Ctrl+Z undoes the whole change at once
        box.delete(index(change.start), index(change.end))
        box.insert(index(change.start), change.new_text)
        box.edit_separator()
        box.tag_remove("sel", "1.0", "end")
        first, last = change.select
        if first != last:
            box.tag_add("sel", index(first), index(last))
        box.mark_set("insert", index(last))
        box.see("insert")
        box.focus_set()

    def set_read_only(self, read_only):
        """A cheat sheet or a sample: it can be read, selected and copied, not changed."""
        self.textbox.configure(state="disabled" if read_only else "normal")

    def clear(self):
        self.show_text(EMPTY_MESSAGE)
        self.textbox.configure(state="disabled")
