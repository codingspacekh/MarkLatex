"""The editor and the preview scroll together: scroll one and the other shows the same
part of the note.

They are lined up by their headings, which both have: the editor knows each heading's
line, the preview where each is drawn. Between two headings the place is spread evenly,
like a ruler stretched between them. The one you scroll leads (the one under the mouse;
the editor when you type), so the other moving back never pulls the first.
"""
import re
import unicodedata
from bisect import bisect_right

FENCE = re.compile(r"^\s{0,3}(```|~~~)")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$")
LATEX_HEADING = re.compile(r"^\s*\\(?:chapter|section|subsection|subsubsection)\*?\{(.+)\}")
ATTRIBUTES = re.compile(r"\{[#.][^}]*\}\s*$")              # ## Lesson {.band .blue}, {#label}
LOOK_AHEAD = 6                       # a source heading is looked for this far on in the preview's


def words(text):
    """A heading's letters and digits, small, so "**Bold** `x`" and "Bold x" match."""
    return "".join(c for c in unicodedata.normalize("NFC", text).casefold() if c.isalnum())


def source_headings(text):
    """(line, words) of each heading in the note's text: # Markdown ones and \\section{}
    ones, not in the settings at the top or in a ``` block. Lines count from 1."""
    lines = text.split("\n")
    found, inside, start = [], False, 0
    if lines and lines[0].strip() == "---":                # the settings: --- ... ---
        end = next((i for i in range(1, len(lines)) if lines[i].strip() in ("---", "...")), None)
        start = 0 if end is None else end + 1
    for number in range(start, len(lines)):
        line = lines[number]
        if FENCE.match(line):
            inside = not inside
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
    """Anchors (line, y) from the note's headings (line, words) and the preview's (y,
    words), both in order. Each source heading takes the next preview heading that has
    its words, looking a few on (the preview may have more: a title, an included
    note's); one not found is left out."""
    anchors, at = [], 0
    for line, name in source:
        for index in range(at, min(at + LOOK_AHEAD, len(preview))):
            y, shown = preview[index]
            if same(name, shown):
                if not anchors or y >= anchors[-1][1]:
                    anchors.append((line, y))
                at = index + 1
                break
    return anchors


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


class ScrollLink:
    """Keeps the preview where the editor is, and the editor where the preview is."""

    def __init__(self, editor, preview):
        self.editor, self.preview = editor, preview
        self.waiting = None                    # a sync() to come, after the scrolling settles
        self.leader = None
        self.on = True
        self.kept_key, self.kept = None, []
        editor.on_scroll.append(lambda: self.scrolled(editor))
        preview.on_scroll.append(lambda: self.scrolled(preview))

    def scrolled(self, pane):
        if not self.on or self.lead() is not pane:
            return                             # the other moved it: nothing to do
        self.leader = pane
        if self.waiting is None:
            self.waiting = pane.after(15, self.sync)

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
        """(y, words) of each heading in the preview, top to bottom."""
        text = self.preview.text
        starts = []
        for tag in ("h1", "h2", "h3"):
            ranges = text.tag_ranges(tag)
            for start, end in zip(ranges[0::2], ranges[1::2], strict=True):
                at = str(start)
                for part in text.get(start, end).split("\n"):   # headings one under another
                    if name := words(part):
                        line, column = map(int, text.index(at).split("."))
                        starts.append(((line, column), name))
                    at = text.index(f"{at} +1 lines linestart")
        found, y, last = [], 0, "1.0"
        for (line, column), name in sorted(starts):      # measured one after another
            at = f"{line}.{column}"
            y += count_pixels(text, last, at)
            found.append((y, name))
            last = at
        return found

    def anchors(self):
        """pair()'s anchors, kept until the note, the preview or its width changes."""
        source, shown = self.editor.inner, self.preview.text
        note = source.get("1.0", "end-1c")
        key = (hash(note), shown.index("end"), shown.winfo_width(), id(self.preview.runs))
        if key != self.kept_key:
            self.kept_key, self.kept = key, pair(source_headings(note), self.preview_headings())
        return self.kept
