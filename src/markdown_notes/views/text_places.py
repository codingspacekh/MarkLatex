"""Turning character counts into places in a tkinter Text.

Tk finds "12.5" (line 12, column 5) at once, but "1.0 + 900 chars" by counting from
the start every time. The editor colours thousands of places in a long note, and that
counting made colouring take more than a second. Here Python finds the lines once.
"""
import re
from bisect import bisect_right


class Places:
    def __init__(self, text):
        self.starts = [0] + [newline.end() for newline in re.finditer("\n", text)]   # where lines start

    def index(self, offset):
        """The Tk index of the character offset characters into the text: "line.column"."""
        line = bisect_right(self.starts, offset) - 1
        return f"{line + 1}.{offset - self.starts[line]}"
