"""The pages: NotesPDF (columns, room beside a drawing, the compact layout) and
the rules for where a page or column ends."""
import unicodedata
from collections.abc import Callable
from pathlib import Path
from typing import cast

from fpdf import FPDF
from fpdf.enums import TextDirection

from marklatex.exporters.pdf.fonts import BUILT_IN
from marklatex.exporters.pdf.style import SIZE, TEXT_COLOR
from marklatex.markup.front_matter import (
    columns,
    font_size,
)
from marklatex.markup.spacing import Spacing


def layout(settings: dict[str, str]) -> tuple[int, float]:
    """columns: 2 and font-size: 9 (points) in a note's settings: (columns, scale).
    A smaller font shrinks everything with it: the page is laid out at our own size
    (SIZE), then shrunk (NotesPDF.shrink)."""
    size = font_size(settings) or SIZE
    return columns(settings), round(min(max(size / SIZE, 0.5), 1.5), 3)


RIGHT_TO_LEFT = {"R", "AL", "AN", "RLE", "RLO", "RLI", "LRE", "LRO", "LRI", "FSI", "PDF", "PDI"}


def left_to_right(text: str) -> bool:
    """True if the text has no right-to-left letters (Arabic, Hebrew ...) and no bidi
    controls: all of it goes left to right."""
    return text.isascii() or not any(unicodedata.bidirectional(letter) in RIGHT_TO_LEFT
                                     for letter in set(text))


class NotesPDF(FPDF):
    """An FPDF with columns, that remembers how far down each column its words
    went, for the boxes of quotes that go on over a break (BlockWriter.boxed).

    A compact PDF (scale below 1) is laid out on a bigger page, then each page is
    shrunk to its paper's size at the end (shrink): smaller text, without changing every size."""
    GAP = 8.0                                   # mm between two columns

    def __init__(self, columns: int = 1, scale: float = 1.0, size: tuple[float, float] | None = None) -> None:
        width, height = size or A4                  # paper: a5 landscape ... (mm)
        super().__init__(format=(width / scale, height / scale))
        self.columns, self.column, self.scale = columns, 0, scale
        self.page_left, self.page_right = self.l_margin, self.r_margin
        self.margins_set = (self.l_margin, self.r_margin)   # page 1's (inside and outside)
        self.margin_shift = 0.0                 # mm: header and footer moved in, inside a page border
        self.text_top = self.text_bottom = 0.0  # mm: the margins a page border goes round
        self.inset = 0.0                        # mm: a box's words stop this far short of the right side
        self.facing = False                     # margin-inside: the left and right margins swap
        self.first_number = 1                   # page-start: 2: the first page is a left-hand one
        self.numbering: Callable[[int], str] = str   # how page 1, 2 ... is written (page-start: ...)
        self.ends: dict[tuple[int, int], float] = {}   # (page, column) -> how far down it went
        self.typefaces = BUILT_IN               # (FPDF has a .fonts of its own)
        # Under a table or a box: (page, how far down, how much more gap than under a paragraph)
        self.wide_gap = (0, -1.0, 0.0)
        self.label_pages: dict[str, int] = {}   # a \\label's name -> the page it is on
        self.known_pages: dict[str, int] = {}   # the same, from the time before (\\pageref: exporter.py)
        self.index_pages: dict[int, int] = {}   # an \\index{} mark's number -> the page it is on
        self.ink = TEXT_COLOR                   # the words' colour (text-color:)
        self.justify = False                    # align: justify (paragraphs and list items)
        self.hyphenate = False                  # hyphenate: yes (or align: justify)
        self.spacing: Spacing | None = None     # indent:, paragraph-gap:, line-spacing: ...
        self.notes_folder: str | Path | None = None  # where a note's own fonts may be
        # A drawing with words beside it: (page, column, its bottom, the margins before)
        self.beside: tuple[int, int, float, float, float] | None = None

    def _preload_bidirectional_text(self, text, markdown, _initial_emphasis=None):  # type: ignore[no-untyped-def]
        """fpdf2's own (with text shaping on, for Khmer) runs the Unicode bidi algorithm on
        every word it measures or writes, building an object for each letter: most of the
        time a Khmer note takes. Text with no right-to-left letters always comes out of it
        as one left-to-right piece (checked against every note the app has), so that is
        given straight away. Anything else, or an fpdf2 without these, goes the usual way."""
        shaping, styles = self.text_shaping, getattr(self, "_preload_font_styles", None)
        if not shaping or styles is None or shaping.get("direction") or not left_to_right(text):
            return super()._preload_bidirectional_text(text, markdown, _initial_emphasis)
        shaping["paragraph_direction"] = shaping["fragment_direction"] = TextDirection.LTR
        emphasis = _initial_emphasis or ("B" in self.font_style, "I" in self.font_style,
                                         self.strikethrough, self.underline)
        return tuple(styles(text, markdown, _initial_emphasis=emphasis))

    def set_page_margins(self, margins: dict[str, float]) -> None:
        """margin: 2cm in a note's settings (mm, on paper: a compact PDF's page is bigger
        till it is shrunk). The sides not set keep fpdf2's own."""
        top, right, bottom, left = (margins.get(side, own * self.scale) / self.scale for side, own in
                                    (("top", self.t_margin), ("right", self.r_margin),
                                     ("bottom", self.b_margin), ("left", self.l_margin)))
        self.set_margins(left, top, right)
        self.set_auto_page_break(True, bottom)
        self.page_left, self.page_right = self.l_margin, self.r_margin
        self.margins_set = (self.l_margin, self.r_margin)

    def make_room(self, side: str, width: float, bottom: float) -> None:
        """Words go beside a drawing, width wide, until they get below bottom."""
        self.beside = (self.page, self.column, bottom, self.l_margin, self.r_margin)
        if side == "right":
            self.set_right_margin(self.r_margin + width + self.GAP / 2)
        else:
            self.set_left_margin(self.l_margin + width + self.GAP / 2)
        self.set_x(self.l_margin)

    def sides(self, page: int) -> tuple[float, float]:
        """A page's left and right margins. In a book (margin-inside:) the pages with an odd
        number are at the right, bound at their left; the others are the other way round."""
        inside, outside = self.margins_set
        return (outside, inside) if self.facing and (page + self.first_number) % 2 else (inside, outside)

    def turn_to(self, page: int) -> None:
        """Move the margins to where this page has them (what is moved in stays moved in)."""
        left, right = self.sides(page)
        if (left, right) != (self.page_left, self.page_right):
            self.set_left_margin(self.l_margin + left - self.page_left)
            self.set_right_margin(self.r_margin + right - self.page_right)
            self.page_left, self.page_right = left, right

    def end_beside(self, below: bool = True) -> None:
        """The full width again; below: also go under the drawing."""
        if self.beside is None:
            return
        page, column, bottom, left, right = self.beside
        self.beside = None
        self.set_left_margin(left)
        self.set_right_margin(right)
        if below and (page, column) == (self.page, self.column):
            self.set_y(max(self.get_y(), bottom))
        self.set_x(self.l_margin)

    @property
    def full_width(self) -> float:
        """How wide the words are where there is no drawing beside them."""
        return self.epw if self.beside is None else self.w - self.beside[3] - self.beside[4]

    def past_beside(self) -> None:
        """If the words have gone below the drawing (or to the next page), the full width again."""
        if self.beside is not None:
            page, column, bottom = self.beside[:3]
            if (page, column) != (self.page, self.column) or self.get_y() >= bottom:
                self.end_beside(below=False)

    @property
    def column_width(self) -> float:
        return (self.w - self.page_left - self.page_right - self.GAP * (self.columns - 1)) / self.columns

    def column_left(self, column: int, page: int = 0) -> float:
        """Where a column starts (page: on that page, not this one)."""
        return (self.sides(page)[0] if page else self.page_left) + column * (self.column_width + self.GAP)

    def use_column(self, column: int) -> None:
        self.column = column
        self.set_left_margin(self.column_left(column))
        self.set_right_margin(self.w - self.column_left(column) - self.column_width + self.inset)

    def move_right_side(self, by: float) -> None:
        """Words stop this much further from the right side, in the next columns too."""
        self.inset += by
        self.set_right_margin(self.r_margin + by)

    def next_area(self) -> None:
        """Go on in the next column, or on a new page after the last one."""
        self.end_beside(below=False)
        if self.column + 1 < self.columns:
            self.ends[(self.page, self.column)] = self.get_y()
            self.use_column(self.column + 1)
            self.set_xy(self.l_margin, self.t_margin)
        else:
            self.add_page()

    @property
    def accept_page_break(self) -> bool:
        """fpdf2 asks this before it starts a new page by itself (in write_html):
        with columns, the next column comes first."""
        if self.auto_page_break and self.column + 1 < self.columns:
            self.next_area()
            return False
        return self.auto_page_break

    def add_page(self, *args, **kwargs) -> None:  # type: ignore[no-untyped-def, override]
        if self.page:
            self.ends[(self.page, self.column)] = self.get_y()
        self.end_beside(below=False)                      # a new page has its full width
        if self.facing:
            self.turn_to(self.page + 1)
        if self.columns > 1:
            self.use_column(0)
        super().add_page(*args, **kwargs)

    def areas(self, first: tuple[int, int], last: tuple[int, int]) -> list[tuple[int, int]]:
        """Every (page, column) from first to last."""
        return [(page, column) for page in range(first[0], last[0] + 1) for column in range(self.columns)
                if first <= (page, column) <= last]

    def shrink(self) -> None:
        """Make every page its paper's size, shrinking what is on it to fit (a compact PDF)."""
        if self.scale == 1:
            return
        for number in range(1, self.pages_count + 1):
            page = self.pages[number]
            width, height = page.dimensions()
            page.set_dimensions(width * self.scale, height * self.scale)
            self.shrink_drawn(number)

    def drawn(self) -> dict[int, tuple[int, int]]:
        """How much is on each page: (its drawing commands' length, its links)."""
        return {number: (len(contents(self, number)), len(page.annots or ()))
                for number, page in self.pages.items()}

    def shrink_drawn(self, number: int, since: tuple[int, int] = (0, 0)) -> None:
        """Shrink what is on a page, or only what was put there since (drawn)."""
        page, (start, links) = self.pages[number], since
        commands = contents(self, number)
        if self.scale != 1 and (len(commands) > start or not start):
            commands[start:start] = b"q %.5f 0 0 %.5f 0 0 cm\n" % (self.scale, self.scale)
            commands += b"\nQ\n"
            for link in list(page.annots or ())[links:]:         # links move and shrink too
                corners = [float(n) * self.scale for n in str(link.rect).strip("[]").split()]
                link.rect = "[" + " ".join(f"{n:.2f}" for n in corners) + "]"


A4 = (210.0, 297.0)                             # mm


def contents(pdf: FPDF, page: int) -> bytearray:
    """The drawing commands of a page, so far. fpdf keeps them in a bytearray while the
    page is being made (its types also allow the finished stream, which comes later)."""
    return cast(bytearray, pdf.pages[page].contents)


def next_area(pdf: FPDF) -> None:
    """The next column, or a new page."""
    if isinstance(pdf, NotesPDF):
        pdf.next_area()
    else:
        pdf.add_page()


def behind(pdf: FPDF, page: int, at: int, draw) -> None:  # type: ignore[no-untyped-def]
    """Do draw(), but put what it draws behind what is already on the page.

    A PDF page is a list of drawing commands, done in order, so a box drawn after
    the words would cover them. So draw() draws as usual, at the end of this page,
    and its commands are then moved back to place at on the given page. q and Q
    around them keep their colours from leaking into what comes after.

    fpdf leaves out a colour that is already the current one. Moved to another
    place, the commands can't count on that, so draw() starts with no colour known:
    each colour it uses is written out (or a box would be black at a page's top)."""
    here = contents(pdf, pdf.page)
    start = len(here)
    saved = pdf.fill_color, pdf.draw_color, pdf.line_width
    pdf.fill_color = pdf.draw_color = None
    pdf.line_width = -1.0
    draw()
    commands = bytes(here[start:])
    del here[start:]
    pdf.fill_color, pdf.draw_color, pdf.line_width = saved   # as if nothing was drawn
    contents(pdf, page)[at:at] = b"q\n" + commands + b"Q\n"


def at_page_top(pdf: FPDF) -> bool:
    return pdf.get_y() <= pdf.t_margin + 0.01


def page_breaks(pdf: FPDF, heights: list[float]) -> set[int]:
    """Where a block of lines (their heights, in mm) must go on to a new page: the
    lines that start one. Like a word processor, it never leaves the first line alone
    at the bottom of a page (an "orphan"), or the last line alone at the top of the
    next (a "widow"): a line moves over with it."""
    breaks: set[int] = set()
    y, row = pdf.get_y(), 0
    while row < len(heights):
        fits, bottom = 0, y
        while row + fits < len(heights) and bottom + heights[row + fits] <= pdf.page_break_trigger:
            bottom += heights[row + fits]
            fits += 1
        if row + fits == len(heights):                     # the rest fits
            break
        take = fits
        if len(heights) - row - take == 1 and take >= 2:
            take -= 1                                      # a widow: one more line goes over
        if row == 0 and take == 1:
            take = 0                                       # an orphan: the first line goes over
        if take == 0 and y <= pdf.t_margin + 0.01:
            take = max(fits, 1)                            # a whole page can't help: cut it here
        row += take
        breaks.add(row)
        y = pdf.t_margin
    return breaks
