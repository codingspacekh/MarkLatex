"""The editor and the preview scroll together: scroll one and the other shows the same
part of the note.

They are lined up by what both have: their headings, and the lines that start with the
same words (a question, a list item, a paragraph). The editor knows each one's line, the
preview where each is drawn. Between two of them the place is spread evenly, like a ruler
stretched between them. The one you scroll leads (the one under the mouse;
the editor when you type), so the other moving back never pulls the first.

Showing a change on the screen is what takes the time (25 ms and more for a big window on
a Mac), not working out where to go (1 ms). So both sides, and the line numbers, are moved
in the same step, before anything is drawn: one change to show, not one after the other.
"""
import re
import tkinter as tk
import unicodedata
from bisect import bisect_left, bisect_right
from collections import Counter
from operator import itemgetter

from marklatex.views.repaint import draw_again

FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$")
LATEX_HEADING = re.compile(r"^\s*\\(?:chapter|section|subsection|subsubsection)\*?\{(.+)\}")
ATTRIBUTES = re.compile(r"\{[#.][^}]*\}\s*$")              # ## Lesson {.band .blue}, {#label}
NOT_WORDS = re.compile(r"[$`\[\\<{|]")
SHORTEST, LONGEST = 5, 24            # letters a line is known by
LOOK_AHEAD = 6                       # a source heading is looked for this far on in the preview's


def words(text):
    """A heading's letters and digits, small, so "**Bold** `x`" and "Bold x" match."""
    return "".join(c for c in unicodedata.normalize("NFC", text).casefold() if c.isalnum())


def body_start(lines):
    """The number of the first line after the settings at the top (--- ... ---), from 0."""
    if lines and lines[0].strip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].strip() in ("---", "...")), None)
        return 0 if end is None else end + 1
    return 0


def source_headings(text):
    """(line, words) of each heading in the note's text: # Markdown ones and \\section{}
    ones, not in the settings at the top or in a ``` block. Lines count from 1."""
    lines = text.split("\n")
    found, inside = [], ""
    for number in range(body_start(lines), len(lines)):
        line = lines[number]
        if (fence := FENCE.match(line)) and fence[1].startswith(inside):    # (```` holds ``` as words)
            inside = "" if inside else fence[1]
            continue
        if inside:
            continue
        match = HEADING.match(line) or LATEX_HEADING.match(line)
        if match and (name := words(ATTRIBUTES.sub("", match[1]))):
            found.append((number + 1, name))
    return found


def same(source, shown):
    """A preview heading may have more: its number (1.2), a Contents mark."""
    return source == shown or (len(source) >= 3 and source in shown)


def pair(source, preview):
    """Anchors (line, preview line) from the note's headings and the preview's (line,
    words), both in order. Each source heading takes the next preview heading that has
    its words, looking a few on (the preview may have more: a title, an included
    note's); one not found is left out."""
    anchors, at = [], 0
    for line, name in source:
        for index in range(at, min(at + LOOK_AHEAD, len(preview))):
            place, shown = preview[index]
            if same(name, shown):
                if not anchors or place >= anchors[-1][1]:
                    anchors.append((line, place))
                at = index + 1
                break
    return anchors


def line_starts(text):
    """(line, words) of the lines of the note that start with enough words to know them by,
    up to the first formula, `code` or link: the preview shows those in another way."""
    lines = text.split("\n")
    return [(number + 1, name) for number in range(body_start(lines), len(lines))
            if len(name := words(NOT_WORDS.split(lines[number], maxsplit=1)[0])[:LONGEST]) >= SHORTEST]


def same_lines(source, preview):
    """(line, preview line) for each of the source's line_starts that starts one line of the
    preview, and only one, and no other line of the note. preview: (line, words) too."""
    pairs = []
    sizes = {len(name) for _, name in source}
    here = Counter(name for _, name in source)
    there = {size: Counter(name[:size] for _, name in preview) for size in sizes}
    where = {size: {name[:size]: line for line, name in preview} for size in sizes}
    for line, name in source:
        if here[name] == 1 and there[len(name)][name] == 1:
            pairs.append((line, where[len(name)][name]))
    return pairs


def between(lines, first, last):
    """The (line, words) after line first and before line last."""
    return lines[bisect_right(lines, first, key=itemgetter(0)):bisect_left(lines, last, key=itemgetter(0))]


def line_up(source, preview, anchors):
    """The anchors (line, preview line), and more between them: the lines that are the same.
    Between two anchors, it looks again: a question written again in the answers is there
    twice in the note, but once in each part."""
    found = in_order(anchors + same_lines(source, preview))
    while True:
        more = list(found)
        edges = [(0, 0), *found, (float("inf"), float("inf"))]
        for (line, shown), (next_line, next_shown) in zip(edges, edges[1:], strict=False):
            more += same_lines(between(source, line, next_line), between(preview, shown, next_shown))
        more = in_order(more)
        if len(more) <= len(found):
            return found
        found = more


def in_order(anchors):
    """The most of the anchors (line, preview line) that go down both sides together: one
    that would go back up is a mistake (the same words in another place)."""
    anchors = sorted(set(anchors))
    ends: list[int] = []                                   # the best chain of each length: its last,
    before: list[int | None] = []                          # and each anchor's one before it in its chain
    for number, (_, shown) in enumerate(anchors):
        at = bisect_right([anchors[end][1] for end in ends], shown)
        before.append(ends[at - 1] if at else None)
        ends[at:at + 1] = [number]
    chain, at = [], ends[-1] if ends else None
    while at is not None:
        chain.append(anchors[at])
        at = before[at]
    return chain[::-1]


def stretch(points, x):
    """Along a line through points (x, y), in order of x: y at x, spread evenly between
    the two around it (and before the first and after the last: from (start, 0) and to
    the end, which the caller puts in points)."""
    xs = [point[0] for point in points]
    i = max(1, min(bisect_right(xs, x), len(points) - 1))
    (x0, y0), (x1, y1) = points[i - 1], points[i]
    if x1 == x0:
        return y1
    return y0 + (x - x0) * (y1 - y0) / (x1 - x0)


def line_to_y(anchors, line, lines, height):
    """Where the preview is at this line of the note (lines: how many; height: the
    preview's, in pixels)."""
    return stretch([(1, 0), *anchors, (lines + 1, height)], line)


def y_to_line(anchors, y, lines, height):
    return stretch([(0, 1), *[(y_, line) for line, y_ in anchors], (height, lines + 1)], y)


def count_pixels(text, start, end):
    """How many pixels high the text from start to end is (Tk's count -ypixels)."""
    found = text.count(start, end, "update", "ypixels")
    if isinstance(found, tuple):
        found = found[-1]
    return found or 0


# What scrolls a Text: a wheel, two fingers on a trackpad (Tk 9), a wheel on Linux.
WHEELS = ("<MouseWheel>", "<Option-MouseWheel>", "<TouchpadScroll>", "<Button-4>", "<Button-5>")


class ScrollLink:
    """Keeps the preview where the editor is, and the editor where the preview is."""

    def __init__(self, editor, preview):
        self.editor, self.preview = editor, preview
        self.waiting = None                    # a sync() to come, after the scrolling settles
        self.leader = None
        self.on = True
        self.kept_key, self.kept = None, []
        self.placed = {}                       # where each pane was after the last move()
        self.moving = False                    # True in a move()
        for pane, text, bar in ((editor, editor.inner, editor.textbox._y_scrollbar),
                                (preview, preview.text, preview.scrollbar)):
            self.follow(pane, text, bar)
        editor.on_scroll.append(lambda: self.scrolled(editor))
        preview.on_scroll.append(lambda: self.scrolled(preview))

    def text_of(self, pane):
        return self.editor.inner if pane is self.editor else self.preview.text

    def place(self, pane):
        """What is at the pane's top, and how much of it is above (pixels). Not its yview():
        that is a share of the whole height, which changes by itself as Tk measures more lines."""
        text = self.text_of(pane)
        shown = text.dlineinfo("@0,0")
        return text.index("@0,0"), shown and shown[1]

    def follow(self, pane, text, bar):
        """Call step() after each scroll of the pane by its wheel or its scrollbar."""
        name = f"ScrollLink{text}"             # a bind tag after Text's own: it has scrolled by then
        tags = text.bindtags()
        after = tags.index("Text") + 1
        text.bindtags((*tags[:after], name, *tags[after:]))
        for event in WHEELS:
            try:
                text.bind_class(name, event, lambda event: self.step(pane))
            except tk.TclError:                # (Tk 8 has no <TouchpadScroll>)
                continue
        def dragged(*where):
            text.yview(*where)
            self.step(pane)
        bar.configure(command=dragged)

    def step(self, pane):
        """The pane was just scrolled by hand, and isn't drawn yet: move the other too, so
        both are drawn at once."""
        if self.on and self.place(pane) == self.placed.get(pane):
            return                             # already at its end: nothing moved
        if self.on:
            if self.waiting is not None:
                self.editor.after_cancel(self.waiting)
            self.leader = pane
            self.move()
        self.editor.draw_numbers()
        for text in (self.editor.inner, self.preview.text):
            draw_again(text)

    def move(self):
        """sync(), and remember where both are then: Tk tells scrolled() of these moves too,
        some while they are being measured, some when they are drawn."""
        self.moving = True
        try:
            self.sync()
        finally:
            self.moving = False
        self.placed = {pane: self.place(pane) for pane in (self.editor, self.preview)}

    def scrolled(self, pane):
        """The pane shows another place: by keys, typing, a search ... (or by step(), which
        has done everything then)."""
        if not self.on or self.moving or self.place(pane) == self.placed.get(pane):
            return                             # move() did it
        if self.lead() is not pane:
            return                             # the other moved it: nothing to do
        self.leader = pane
        if self.waiting is None:
            self.waiting = self.editor.after(15, self.move)

    def lead(self):
        """The pane under the mouse leads; otherwise the editor (you are typing)."""
        try:
            under = self.editor.winfo_containing(*self.editor.winfo_pointerxy())
        except (KeyError, RuntimeError):      # (a menu or another app's window is there)
            under = None
        while under is not None:
            if under is self.preview:
                return self.preview
            under = getattr(under, "master", None)
        return self.editor

    def sync(self):
        """Move the other pane to where the leader is."""
        self.waiting = None
        source, shown = self.editor.inner, self.preview.text
        if not (self.preview.winfo_ismapped() and self.editor.winfo_ismapped()):
            return
        anchors = self.anchors()
        lines = int(source.index("end-1c").split(".")[0])
        height = count_pixels(shown, "1.0", "end")
        if self.leader is self.editor:
            first, last = source.yview()
            if first <= 0 or last >= 1:        # at the top or the bottom: the other too
                shown.yview_moveto(0 if first <= 0 else 1)
                return
            y = line_to_y(anchors, self.top_line(), lines, height)
            shown.yview_moveto(y / height if height else 0)
        else:
            first, last = shown.yview()
            if first <= 0 or last >= 1:
                source.yview_moveto(0 if first <= 0 else 1)
                self.editor.draw_numbers_soon()
                return
            self.show_line(y_to_line(anchors, first * height, lines, height))

    def top_line(self):
        """The line at the editor's top, with how much of it is above the top: 12.5 is
        line 12, half of it scrolled past."""
        text = self.editor.inner
        line = int(text.index("@0,0").split(".")[0])
        shown = text.dlineinfo(f"{line}.0")
        tall = count_pixels(text, f"{line}.0", f"{line + 1}.0")
        if shown is None or not tall:
            return line
        return line + max(0.0, min(1.0, -shown[1] / tall))

    def show_line(self, line):
        """Scroll the editor so this line (12.5: half of line 12) is at its top."""
        text = self.editor.inner
        whole = int(line)
        above = count_pixels(text, "1.0", f"{whole}.0")
        tall = count_pixels(text, f"{whole}.0", f"{whole + 1}.0")
        total = count_pixels(text, "1.0", "end")
        if total:
            text.yview_moveto((above + (line - whole) * tall) / total)
            self.editor.draw_numbers_soon()

    def preview_headings(self):
        """(line, words) of each heading in the preview, top to bottom."""
        text = self.preview.text
        starts = []
        for tag in ("h1", "h2", "h3"):
            ranges = text.tag_ranges(tag)
            for start, end in zip(ranges[0::2], ranges[1::2], strict=True):
                at = str(start)
                for part in text.get(start, end).split("\n"):   # headings one under another
                    if name := words(part):
                        starts.append((int(at.split(".")[0]), name))
                    at = text.index(f"{at} +1 lines linestart")
        return sorted(starts)

    def heights(self, lines):
        """How far down each of these lines of the preview is (pixels), top to bottom."""
        text = self.preview.text
        found, y, last = [], 0, 1
        for line in lines:                               # measured one after another
            y += count_pixels(text, f"{last}.0", f"{line}.0")
            found.append(y)
            last = line
        return found

    def anchors(self):
        """Where both sides are at the same place (line, y), kept until the note, the
        preview or its width changes."""
        source, shown = self.editor.inner, self.preview.text
        note = source.get("1.0", "end-1c")
        key = (hash(note), shown.index("end"), shown.winfo_width(), id(self.preview.runs))
        if key != self.kept_key:
            lines = [(number, words(line)) for number, line in
                     enumerate(shown.get("1.0", "end-1c").split("\n"), start=1)]
            found = line_up(line_starts(note), lines, pair(source_headings(note), self.preview_headings()))
            heights = self.heights([place for _, place in found])
            self.kept_key = key
            self.kept = [(line, y) for (line, _), y in zip(found, heights, strict=True)]
        return self.kept
