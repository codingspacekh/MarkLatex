"""Writes a note's blocks into the PDF: headings, paragraphs, lists, quotes,
frames, formulas, drawings. fpdf2 can draw simple HTML, so some go in as HTML
(HtmlWriter); the rest are drawn here (drawn_here), word by word."""
import dataclasses
import io
import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from fpdf import FPDF
from PIL import Image

from marklatex.exporters.base import Exporter
from marklatex.exporters.html_renderer import block_html
from marklatex.exporters.pdf.boxes import draw_box, on_paper
from marklatex.exporters.pdf.contents import keep_pages, start_section
from marklatex.exporters.pdf.fonts import fonts, safe, width_of
from marklatex.exporters.pdf.page import (
    NotesPDF,
    at_page_top,
    behind,
    contents,
    next_area,
    page_breaks,
)
from marklatex.exporters.pdf.searchable import hidden_latex
from marklatex.exporters.pdf.style import (
    ACCENT,
    CODE_BACKGROUND,
    DPI,
    LINE,
    MM,
    MUTED,
    RULE_COLOR,
    SIZE,
    TEXT_COLOR,
    rgb,
)
from marklatex.exporters.pdf.tables import TableWriter
from marklatex.exporters.pdf.words import (
    CODE_SCALE,
    NO_OWN,
    Piece,
    Words,
    own_font,
    spread,
    styled_letters,
    unstretched,
)
from marklatex.markup import plot
from marklatex.markup.alerts import alert_colors, badge_colors, heading_look
from marklatex.markup.formulas import formula
from marklatex.markup.latex.captions import TABLE_WORDS
from marklatex.markup.list_layout import EDGE, GAP, column
from marklatex.markup.list_looks import BULLETS, shown_marker
from marklatex.markup.parser import Block, as_written, bare, parse_inline, task
from marklatex.markup.spacing import Length, Spacing
from marklatex.markup.styles import LETTERS, Look

PICTURE_WIDTH = 300                     # a picture's width, in fpdf2's pixels (72 to the inch)
PROBLEM = (207, 34, 46)                 # red: a line of a ```plot block that couldn't be read
HEADING_PADDING = ("1mm", "2.5mm")      # round a heading's words in its style's box
CAPTION_ROOM = 3 * LINE                 # room under a picture or table for its caption (mm), with
                                        # the gaps between them


# A list item's marker, and where it ends (mm from the column's left side).
Mark = tuple[str, float]


def captioned(following: Block | None) -> bool:
    """True if the block after a picture or table is its caption (Figure: ...)."""
    return following is not None and following.kind == "caption"


def existing_file(image_path: Path) -> str | None:
    """fpdf2 needs a picture's full path. A missing picture would stop the export,
    so it is left out instead (None)."""
    return str(image_path) if image_path.is_file() else None


class HtmlWriter:
    """Blocks that fpdf2 draws from HTML wait here, so that it gets them all at once."""

    def __init__(self, pdf: FPDF, notes_folder: str | Path):
        self.pdf, self.notes_folder = pdf, notes_folder
        self.waiting: list[Block] = []

    def flush(self, align: str = "") -> None:
        if not self.waiting:
            return
        html = "\n".join(block_html(dataclasses.replace(block, mark="")) for block in self.waiting)
        self.waiting = []
        if align:                                          # ::: center: fpdf2's own way to say it
            html = html.replace("<p>", f'<p align="{align}">')
        html = Exporter.fix_image_paths(html, self.notes_folder, existing_file)
        html = html.replace("<img ", f'<img width="{PICTURE_WIDTH}" ')   # a sensible size
        family = fonts(self.pdf)
        self.pdf.set_font(family.text, size=SIZE)
        self.pdf.write_html(safe(html, self.pdf), font_family=family.text, pre_code_font=family.code,
                            li_prefix_color=ACCENT)

    def write(self, block: Block, align: str = "") -> None:
        self.waiting.append(block)
        self.flush(align)


def beside_side(block: Block, pdf: FPDF) -> str:
    """ "right" or "left" for a ```plot block with place: right, when there is room
    for words beside it (one column); else ""."""
    if block.kind != "code" or block.language != "plot" or block.nested:
        return ""
    if not isinstance(pdf, NotesPDF) or pdf.columns > 1:
        return ""
    return plot.placement(block.text)


def flows_beside(block: Block) -> bool:
    """Words that can go beside a drawing: paragraphs, lists and formulas (a wide one
    is made smaller to fit), and lists with those inside. A heading, table, another
    drawing ... starts under it."""
    if bare(block) is not block and not (block.look or Look()).is_box():   # (a formula in its style)
        return flows_beside(bare(block))
    return block.kind in ("paragraph", "list", "numbered", "math", "space") and all(
        flows_beside(inner) for under in block.nested.values() for inner in under)


def display_formula(latex: str, pdf: FPDF, color: tuple[int, int, int] = TEXT_COLOR,
                    size: float = SIZE) -> formula.Formula | None:
    """A formula on a line of its own ($$ ... $$), drawn a little bigger than the text."""
    return formula.draw(latex, size * fonts(pdf).math_scale * 1.12, "#%02x%02x%02x" % color,
                        dpi=DPI, display=True)


def sized(source: str, pdf: FPDF) -> float:
    """A drawing that says its width: (cm) is that wide on paper, even when font-size: 9
    shrinks the page (NotesPDF.shrink): so it is drawn bigger by this much first."""
    scale = pdf.scale if isinstance(pdf, NotesPDF) else 1.0
    return scale if re.search(r"^\s*width\s*:", source, re.MULTILINE | re.IGNORECASE) else 1.0


HERE = ("math", "table", "quote", "frame", "rule", "code", "pagebreak",   # always drawn_here
        "definitions", "footnotes", "toc", "caption", "bibliography", "index",
        "space", "placed", "indented", "styled")


def drawn_here(block: Block) -> bool:
    """Words, formulas, tables, quotes, code and rules are laid out by this file.
    A paragraph with a picture goes in as HTML, which fpdf2 draws well."""
    if block.kind in HERE or block.nested or block.small or block.look and block.kind == "heading":
        return True
    if block.kind not in ("heading", "paragraph", "list", "numbered"):
        return False
    lines = block.items if block.kind in ("list", "numbered") else [block.text]
    return not any(span.kind == "image" for line in lines for span in parse_inline(line))


def bold_words(text: str) -> str:
    """The text in **bold**, but not its $formulas$, [badges]{.red} or a style's
    coloured icon: "**Result:** $a^2$"
    (bold around a formula would leave it as its LaTeX)."""
    parts = []
    for part in re.split(r"(\$[^$]+\$|\[[^\]\n]+\]\{(?:\.[\w-]+|style=\"[^\"\n]*\")\})", text):
        found = re.fullmatch(r"(\s*)(.*?)(\s*)", part, re.DOTALL)
        if part.startswith(("$", "[")) or found is None or not found[2]:
            parts.append(part)
        else:
            parts.append(f"{found[1]}**{found[2]}**{found[3]}")
    return "".join(parts)


# Heading sizes (points) and the space above them (mm).
LEFT_FORMULA = 8.0                                         # mm in from the left: formulas: left


FORMULA_GAP = 0.2                                          # lines of space above and below a formula


FRAME_PAD = 4.0                                            # mm between a ::: frame and its words


SMALL = 0.85                                               # ::: small words: this much smaller


HEADINGS = {1: (22, 4.0), 2: (16, 6.5), 3: (13, 5.0), 4: (11.5, 4.5), 5: (11, 4.0), 6: (10, 4.0)}


class BlockWriter:
    """Writes one block straight onto the page, line by line (Words), so a line with a
    tall formula is as tall as it needs to be. A quote's box goes behind its words."""

    def __init__(self, pdf: FPDF, html: HtmlWriter):
        self.pdf, self.html = pdf, html
        self.base: float = SIZE                           # points: the text's size here (a style's)
        self.size: float = SIZE                           # ... and of the words being written
        self.letters = ""                                 # "B" in a bold style
        self.own = NO_OWN                                 # a style's fonts
        self.spacing: Spacing = getattr(pdf, "spacing", None) or Spacing()   # indent:, line-spacing: ...
        self.text_line: float = LINE * self.spacing.line  # mm: from one line of text to the next
        self.line: float = self.text_line                 # ... of the words being written
        self.align = ""                                   # "center" or "right" in ::: center
        self.indent: float = 0                            # mm: more inside a quote
        self.gap_at = (0, -1.0)                           # the page, and where the last list ended
        self.in_item = 0                                  # > 0 under a list item
        self.lead: list[Mark] = []                        # VI. ក.: the "VI." before ក.
        self.beside_formula: list[Mark] = []              # 3. $$x$$: its "3."
        self.italic = False                               # True inside a quote
        self.color: tuple[int, int, int] = getattr(pdf, "ink", TEXT_COLOR)   # the words' colour
        self.justify = getattr(pdf, "justify", False) is True   # align: justify

    def write(self, block: Block, following: Block | None = None, then: Block | None = None) -> None:
        """Write the block (write_itself), and remember the page of what a \\label names."""
        self.write_itself(block, following, then)
        if isinstance(self.pdf, NotesPDF):
            for label in (block.label, *block.row_labels):
                if label:
                    self.pdf.label_pages.setdefault(label, self.pdf.page)

    def write_itself(self, block: Block, following: Block | None, then: Block | None) -> None:
        """Write the block. following is the block after it, and then the one after
        that: a heading stays on the same page as the start of what follows, like a
        word processor's "keep with next", and a question stays with its drawing."""
        pdf = self.pdf
        if block.small:                                   # ::: small: small grey words
            saved = self.size, self.line, self.color
            self.size, self.line, self.color = self.base * SMALL, self.text_line * SMALL, MUTED
            self.write(dataclasses.replace(block, small=False), following, then)
            self.size, self.line, self.color = saved
            pdf.set_text_color(*self.color)
            return
        pdf.set_text_color(*self.color)
        if block.kind == "pagebreak":                     # a new page, even with columns
            if not at_page_top(pdf) or (isinstance(pdf, NotesPDF) and pdf.column > 0):
                pdf.add_page()
            return
        if block.kind == "space":                         # {vspace 1cm}: down the page, but not
            height = self.mm(block.style)                  # over its end (as in LaTeX)
            if pdf.get_y() + height > pdf.page_break_trigger:
                next_area(pdf)
            else:
                pdf.ln(height)
            return
        if block.kind in ("placed", "indented"):          # ::: center, ::: indent 1cm
            before = self.align, self.indent
            if block.kind == "placed":
                self.align = block.style
            else:
                self.indent += min(self.mm(block.style), (pdf.epw - self.indent) * 0.8)
            for number, inner in enumerate(block.blocks):
                after = [*block.blocks[number + 1:], *filter(None, (following, then))]
                self.write(inner, *after[:2])
            self.align, self.indent = before
            return
        if block.kind == "styled":                        # ::: theorem: a style of the note's own
            self.styled(block)
            return
        if block.kind == "math":
            self.display(block.text, block.number, left=block.style == "left", rows=block.row_numbers,
                         on_last_row=block.environment == "multline")
        elif block.kind == "table":
            writer = TableWriter(pdf, self.indent + self.beside_table(block), self.color, self.own)
            whole = writer.whole_height(block) if captioned(following) else None
            if whole is not None and pdf.get_y() + whole + CAPTION_ROOM > pdf.page_break_trigger \
                    and not at_page_top(pdf):
                next_area(pdf)                             # a small table and its caption: together
            writer.write(block)
        elif block.kind == "quote":
            self.quote(block)
        elif block.kind == "frame":
            self.frame(block)
        elif block.kind == "code" and block.language == "plot" and self.drawing(
                block.text, self.least(following) if following is not None and following.plain
                else CAPTION_ROOM if captioned(following) else 0):
            pass                                           # drawn, by drawing()
        elif block.kind == "code" and block.language == "plot":
            self.write(dataclasses.replace(block, language=""))   # nothing to draw: its text, and why
            self.plot_problems(plot.problems(block.text))
            return
        elif block.kind == "code" and block.plain:         # in its style's box (styled_blocks.py)
            self.code_lines(block.text, 1 if block.style == "sized" else CODE_SCALE, inside=True)
        elif block.kind == "code":
            pdf.ln(LINE * 0.2)
            if pdf.get_y() + self.least(block) > pdf.page_break_trigger and not at_page_top(pdf):
                next_area(pdf)                 # no room for its first lines: no empty box here
            self.boxed(lambda: self.code_lines(block.text), fill=CODE_BACKGROUND)
            pdf.ln(LINE * 0.6)
        elif block.kind == "definitions":                  # the word in bold, its meaning under it
            for word, meaning in block.rows:
                if word:
                    self.lines([bold_words(word)], indent=self.indent, italic=self.italic)
                self.lines([meaning], indent=self.indent + 8, italic=self.italic)
                pdf.ln(LINE * 0.2)
            pdf.ln(LINE * 0.3)
        elif block.kind == "caption":                      # Figure 1: words, small, in the middle
            above_table = following is not None and following.kind == "table" and block.title in TABLE_WORDS
            under = self.least(following) if above_table else 0     # (a table's: kept with it)
            if pdf.get_y() + LINE + under > pdf.page_break_trigger and not at_page_top(pdf):
                next_area(pdf)
            size, line = self.size, self.line
            self.size, self.line = self.base * SMALL, LINE * SMALL
            pdf.ln(LINE * 0.15)
            self.lines([block.text], indent=self.indent, italic=self.italic, center=True)
            pdf.ln(LINE * (0 if above_table else 0.5))     # (a table has room above it)
            self.size, self.line = size, line
        elif block.kind == "toc":                          # [TOC]: written when the PDF is done
            keep_pages(pdf, len(block.rows), pdf.numbering if isinstance(pdf, NotesPDF) else str)
            return                                         # (no gap: the page after them is new,
                                                           # so a \newpage after them stays one)
        elif block.kind == "footnotes":                    # at the end: a short line, then them
            pdf.ln(LINE * 0.6)
            pdf.set_draw_color(*RULE_COLOR)
            pdf.line(pdf.l_margin + self.indent, pdf.get_y(), pdf.l_margin + self.indent + 40, pdf.get_y())
            pdf.set_draw_color(0)
            pdf.ln(LINE * 0.3)
            size, line = self.size, self.line
            self.size, self.line = self.base * SMALL, LINE * SMALL
            self.marked_lines([f"{n}." for n in range(1, len(block.items) + 1)], block.items,
                              self.indent + EDGE * self.size / pdf.k)
            self.size, self.line = size, line
        elif block.kind == "index":                        # \\printindex: each word, and its pages
            self.write(Block("heading", block.title, level=2))
            pages = getattr(pdf, "index_pages", {})
            numbering = pdf.numbering if isinstance(pdf, NotesPDF) else str
            for level, words, see, marks in block.rows:
                found = sorted({pages[int(mark)] for mark in marks.split() if int(mark) in pages})
                where = ", ".join([numbering(page) for page in found] + ([f"*{see}*"] if see else []))
                self.lines([words + (f", {where}" if where else "")], indent=self.indent + 6 * int(level))
        elif block.kind == "bibliography" and block.style:   # citation-style: author-year
            self.lines(block.items, indent=self.indent + 6, first=-6)
            pdf.ln(LINE * 0.3)
        elif block.kind == "bibliography":                 # the references: [1] its words
            self.marked_lines([f"[{n}]" for n in range(1, len(block.items) + 1)], block.items, self.indent)
            pdf.ln(LINE * 0.3)
        elif block.kind == "rule":                         # a light line across the page
            pdf.ln(LINE * 0.6)
            pdf.set_draw_color(*RULE_COLOR)
            pdf.set_line_width(0.4)
            pdf.line(pdf.l_margin + self.indent, pdf.get_y(), pdf.l_margin + pdf.epw, pdf.get_y())
            pdf.set_line_width(0.2)
            pdf.set_draw_color(0)
            pdf.ln(LINE * 0.6)
        elif not drawn_here(block):                        # a picture inside a quote
            if captioned(following) and not at_page_top(pdf) and \
                    pdf.get_y() + self.pictures_height(block) + CAPTION_ROOM > pdf.page_break_trigger:
                next_area(pdf)                             # a picture and its caption: together
            pdf.set_left_margin(pdf.l_margin + self.indent)
            self.html.write(block, self.align)
            pdf.set_left_margin(pdf.l_margin - self.indent)
        elif block.kind == "heading":
            self.size, space = self.heading_size(block)
            self.line = self.size / pdf.k * 1.25           # the font's height and a little more
            heading = self.line * (1 + len(block.text) // 70) + space + (1.5 if block.level <= 2 else 0)
            if block.look:
                sides = self.box_sides(block.look, HEADING_PADDING)
                heading += sides["top"] + sides["bottom"]
            under = self.least(following)
            if following is not None and following.kind == "heading":   # ### then ####: the
                size, gap = self.heading_size(following)                 # second one keeps with
                under = gap + size / pdf.k * 1.25 + self.least(then)     # its block, so both do
            if following is not None and self.leads_in(following, then):
                together = sum(self.line_heights(following.text)) + LINE * 0.8 + self.least(then)
                if together < pdf.page_break_trigger - pdf.t_margin - heading:   # a question, its
                    under = together                       # drawing and this: all three stay together
            if pdf.get_y() + heading + under > pdf.page_break_trigger:
                next_area(pdf)                             # alone at the bottom of a page: no
            if not at_page_top(pdf):                       # no space above it at a page's top
                pdf.ln(space)
            start_section(pdf, block.text, block.level)    # (the outline, and the contents)
            look = heading_look(block.style)               # ## Answer {.center .blue} ...
            if block.look:
                self.styled_heading(block, block.look)
                self.size, self.line = self.base, self.text_line
                return
            if look.band:                                  # ## Lesson {.band}: in a coloured band
                self.band(block)
            else:
                words = look.colors()[1]
                self.lines([block.text], indent=self.indent, family=fonts(pdf).heading,
                           color=rgb(words) if words else None, center=look.center, underline=look.underline)
            if block.level <= 2 and not (look.band or look.center or look.underline):   # a thin line
                pdf.set_draw_color(*RULE_COLOR)                                          # under the big ones
                pdf.line(pdf.l_margin + self.indent, pdf.get_y(), pdf.l_margin + pdf.epw, pdf.get_y())
                pdf.set_draw_color(0)
                pdf.ln(1.5)
            self.size, self.line = self.base, self.text_line
            return                                         # the next block brings its own space
        elif block.kind == "paragraph":
            if self.keeps_with_next(block, following):      # a question stays with its figure,
                next_area(pdf)                              # "So:" with its answer
            self.lines([block.text], indent=self.indent, italic=self.italic, justify=self.justify,
                       first=self.mm(block.first) if block.first else 0)
            if self.spacing.paragraph_gap is not None:
                pdf.ln(self.mm(str(self.spacing.paragraph_gap)))
                return
        else:
            self.list_items(block)
            if self.gap_at != (pdf.page, pdf.get_y()):     # (one gap, however many lists end here)
                pdf.ln(LINE * 0.5)
                self.gap_at = (pdf.page, pdf.get_y())
            return
        pdf.ln(LINE * 0.5)                                 # a gap after the block

    def mm(self, length: str) -> float:
        """A length in the note ("10mm+2em") in mm, as they are till the page is shrunk
        (font-size: 9)."""
        return Length.read(length).size(self.size / self.pdf.k, self.pdf.epw - self.indent,
                                        1 / getattr(self.pdf, "scale", 1.0))

    def beside_table(self, block: Block) -> float:
        """In ::: center or ::: right: how far in a table goes (mm)."""
        side = block.look.get("align") if block.look else ""
        side = (side if side != "left" else "") if side else self.align
        if not side:
            return 0
        writer = TableWriter(self.pdf, self.indent, self.color, self.own)
        _, _, widths, _ = writer.measure(block)
        spare = max(0.0, self.pdf.epw - self.indent - writer.span(widths) - 0.1)
        return spare / 2 if side == "center" else spare

    def list_items(self, block: Block) -> None:
        """A list, in its style's letters: list 1 { font: Battambang }."""
        with self.lettered((block.look or Look()).only(LETTERS)):
            self.items_of(block)

    def items_of(self, block: Block) -> None:
        """A list. All its words start at one place, as far in as its widest marker needs,
        and its markers end at one place before them (list_layout.py). What is under an
        item (its own lists, more paragraphs, formulas) starts where its words do."""
        em = self.size / self.pdf.k                        # (mm)
        numbered = block.kind == "numbered"
        markers = []
        for number, item in enumerate(block.items, start=1):
            ticked = task(item)[0]                         # - [ ], - [x]
            box = "" if ticked is None else "☑" if ticked else "☐"
            marker = shown_marker(block, number, self.in_item)
            markers.append(" ".join(filter(None, (marker, box))) if numbered else box or marker)
        outer, align = self.indent, self.align
        self.align = ""                                    # (a list in ::: center starts at the left)
        look = block.look or Look()                        # (list 2 { indent: 1cm; gap: 2mm })
        said, gap = look.length("indent") or self.spacing.list_indent, look.length("gap")
        step = None if said is None else self.mm(str(said))
        edge = 0 if self.in_item or step is not None else EDGE * em
        words_at = outer + edge + column(map(self.marker_width, markers), em, step)
        for number, (item, marker) in enumerate(zip(block.items, markers, strict=True)):
            item = task(item)[1]
            if number and gap is not None and not at_page_top(self.pdf):
                self.pdf.ln(self.mm(str(gap)))
            inner_blocks = block.nested.get(number, [])
            if self.needs_next(item, inner_blocks, words_at):   # not "IV. (10 marks)" alone at a
                next_area(self.pdf)                        # page's foot, away from its question
            marks = [*self.lead, (marker, words_at - GAP * em)]
            self.lead = []
            starts = bare(inner_blocks[0]).kind if inner_blocks and not item else ""
            if starts == "math":                           # 3. $$x = 1$$: its number goes beside
                self.beside_formula = marks                # the formula (display)
            elif starts in ("list", "numbered"):           # VI. ក. ...: its first line is its
                self.lead = marks                          # list's first item
            else:
                self.lines([item], indent=words_at, italic=self.italic, marks=marks, justify=self.justify)
                if starts == "" and item and inner_blocks and inner_blocks[0].kind == "paragraph":
                    self.paragraph_gap()                   # (its next paragraph, as after any other)
            self.indent = words_at
            self.in_item += 1
            for at, inner in enumerate(inner_blocks):
                self.inner(inner, inner_blocks[at + 1:at + 3])
            self.in_item -= 1
            self.indent = outer
            if isinstance(self.pdf, NotesPDF):
                self.pdf.past_beside()
        self.align = align

    def paragraph_gap(self) -> None:
        gap = self.spacing.paragraph_gap
        self.pdf.ln(LINE * 0.5 if gap is None else self.mm(str(gap)))

    def needs_next(self, item: str, inner: list[Block], indent: float) -> bool:
        """True if a list item must start on the next page, to stay with what is under it: a
        line or two that lead in to a list, a formula, a drawing ... Only if they fit there."""
        pdf = self.pdf
        if not inner or at_page_top(pdf) or (isinstance(pdf, NotesPDF) and pdf.beside is not None):
            return False
        lines = self.line_heights(item, indent) if item else []
        if len(lines) > 2:
            return False
        drawing = 0.0
        if beside_side(inner[0], pdf):                     # a drawing, with the words after it beside it
            drawing = self.side_drawing(inner[0])[2]
            inner = inner[1:]
        need = sum(lines) + max(drawing, self.first_lines(inner[0], indent) if inner else 0)
        return pdf.get_y() + need > pdf.page_break_trigger and need < pdf.page_break_trigger - pdf.t_margin

    def first_lines(self, block: Block, indent: float) -> float:
        """How much of a block under a list item must be on the item's own page (mm)."""
        if block.kind in ("list", "numbered"):
            under = block.nested.get(0, [])
            lines = self.line_heights(block.items[0], indent) if block.items[0] else []
            if len(lines) > 2 or not under:
                return sum(lines if len(lines) < 4 else lines[:2])
            return sum(lines) + self.first_lines(under[0], indent)
        if block.kind == "paragraph" and not drawn_here(block):   # (pictures)
            return self.pictures_height(block) + LINE
        if block.kind == "paragraph":
            lines = self.line_heights(block.text, indent)
            return 0.5 * LINE + sum(lines if len(lines) < 4 else lines[:2])
        if bare(block).kind == "math":                     # (just the formula)
            return self.least(block) - 2 * LINE + 2 * FORMULA_GAP * LINE
        return self.least(block)

    def marker_width(self, marker: str) -> float:
        measure = Words(self.pdf, self.size, gap=0, own=self.own)
        return measure.width(measure.pieces(marker))

    def marked_lines(self, markers: list[str], items: list[str], indent: float = 0) -> None:
        """Items with their markers, like a list's: the footnotes, the references."""
        em = self.size / self.pdf.k
        words_at = indent + column(map(self.marker_width, markers), em)
        for marker, item in zip(markers, items, strict=True):
            self.lines([item], indent=words_at, marks=[(marker, words_at - GAP * em)])

    def band(self, block: Block) -> None:
        """A heading in a band across the page: its words in the band's colour, on it."""
        pdf = self.pdf
        look = heading_look(block.style)
        back, words = (rgb(c) for c in look.colors())
        page, top = pdf.page, pdf.get_y()
        at = len(contents(pdf, page))
        pdf.ln(1.2)
        self.lines([block.text], indent=self.indent + 2.5, family=fonts(pdf).heading, color=words,
                   center=look.center, underline=look.underline)
        pdf.ln(0.6)
        bottom = pdf.get_y()
        def draw() -> None:
            pdf.set_fill_color(*back)
            pdf.rect(pdf.l_margin + self.indent, top, pdf.epw - self.indent, bottom - top, style="F",
                     round_corners=True, corner_radius=1.2)
        if pdf.page == page:                               # (a band never goes over a page break)
            behind(pdf, page, at, draw)
        pdf.ln(1.5)

    def drawing(self, source: str, keep: float = 0) -> bool:
        """A ```plot block's graph or drawing (markup/plot/), in the middle, never
        wider than the column. keep: room (mm) to leave under it, for the answers that
        go with it (a ::: grid). False if nothing in it could be drawn."""
        pdf = self.pdf
        drawn = plot.draw(source, dpi=DPI)
        if drawn is None:
            return False
        width, height = self.drawing_size(source, drawn)
        pdf.ln(LINE * 0.3)
        if pdf.get_y() + height + keep > pdf.page_break_trigger and not at_page_top(pdf):
            next_area(pdf)                                 # a drawing is never cut in two
        space = pdf.epw - self.indent - width               # align: left, right, or the middle
        left = pdf.l_margin + self.indent + {"left": 0, "right": space}.get(plot.alignment(source), space / 2)
        pdf.image(io.BytesIO(drawn.data), x=left, y=pdf.get_y(), w=width, h=height)
        pdf.set_y(pdf.get_y() + height)
        self.plot_problems(drawn.problems)
        pdf.ln(LINE * 0.3)
        return True

    def plot_problems(self, problems: list[str]) -> None:
        """The lines of a ```plot block that couldn't be read, small and red under its
        drawing, as in the preview."""
        size, line = self.size, self.line
        self.size, self.line = self.base * SMALL, LINE * SMALL
        self.lines([as_written(f"plot: {problem}") for problem in problems], indent=self.indent,
                   color=PROBLEM)
        self.size, self.line = size, line

    def drawing_size(self, source: str, drawn: plot.Drawing) -> tuple[float, float]:
        """How big a drawing is on the page (mm): as drawn, never wider than the column."""
        width = min(drawn.width * MM / DPI / sized(source, self.pdf), self.pdf.epw - self.indent)
        return width, width * drawn.height / drawn.width

    def inner(self, block: Block, following: list[Block]) -> None:
        """A block under a list item. A drawing with place: right goes beside the words
        after it there too, as at the top level (PdfExporter.export)."""
        pdf = self.pdf
        if isinstance(pdf, NotesPDF) and pdf.beside is not None and not flows_beside(block):
            pdf.end_beside()
        if side := beside_side(block, pdf):
            self.beside(block, side)
        else:
            self.write(block, *following)
        if isinstance(pdf, NotesPDF):
            pdf.past_beside()

    def beside(self, block: Block, side: str) -> None:
        """A ```plot block with place: right: the drawing at that side, at most 40% of
        the width (or place: right 50%), and the words after it go beside it (NotesPDF.make_room)."""
        pdf = self.pdf
        drawn, width, height = self.side_drawing(block)
        if drawn is None or not isinstance(pdf, NotesPDF):
            self.write(block)
            return
        if pdf.get_y() + height > pdf.page_break_trigger and not at_page_top(pdf):
            next_area(pdf)
        self.plot_problems(drawn.problems)                 # (over it: its words go beside it)
        top = pdf.get_y() + LINE * 0.2
        left = pdf.l_margin + pdf.epw - width if side == "right" else pdf.l_margin + self.indent
        pdf.image(io.BytesIO(drawn.data), x=left, y=top, w=width, h=height)
        pdf.make_room(side, width, top + height + LINE * 0.5)

    def side_drawing(self, block: Block) -> tuple[plot.Drawing | None, float, float]:
        """A ```plot block with place: right, drawn, with its width and height on the page (mm)."""
        room = self.pdf.epw * plot.share(block.text)
        drawn = plot.draw(plot.beside_source(block.text, room / 10), dpi=DPI)   # (cm)
        if drawn is None:
            return None, 0.0, 0.0
        width = min(drawn.width * MM / DPI / sized(block.text, self.pdf), room)
        return drawn, width, width * drawn.height / drawn.width

    def least(self, block: Block | None) -> float:
        """Roughly how much of the block must fit under a heading (mm): its first
        two lines, the top of a table, a whole formula ..."""
        if block is None or block.kind in ("pagebreak", "rule"):
            return 0
        if block.kind == "space":
            return self.mm(block.style) + 2 * LINE
        if block.kind in ("placed", "indented"):
            return self.least(block.blocks[0]) if block.blocks else 0
        if block.kind == "styled":
            return self.space_before(block.look or Look()) + self.styled_least(block)
        if block.kind == "heading":
            size, space = self.heading_size(block)
            return space + size / self.pdf.k * 1.25 + 2 * LINE
        if block.kind == "math":
            drawn = display_formula(block.text, self.pdf, size=self.base)
            return (drawn.height * MM / DPI if drawn else LINE) + 2 * LINE
        if block.kind == "table":                          # a small table: all of it (it isn't
            whole = TableWriter(self.pdf, self.indent, self.color, self.own).whole_height(block)   # split);
            if whole is not None:                          # else its header and first row
                return whole
            return 1.5 * LINE if block.plain else 4 * LINE  # (a grid has no header)
        if block.kind == "code" and block.language == "plot":
            picture = plot.draw(block.text, dpi=DPI)
            if picture is not None:                        # the whole drawing, and room for
                return self.drawing_size(block.text, picture)[1] + 2 * LINE   # answers under it
        if block.kind == "code":                           # its box's first two lines (all, if it
            lines = block.text.count("\n") + 1           # has 3 or fewer: it isn't split then)
            return 5 + self.size * CODE_SCALE / self.pdf.k * 1.45 * (lines if lines < 4 else 2)
        if block.kind == "frame":                          # its first block
            return 1.3 * LINE + (self.least(block.blocks[0]) if block.blocks else 0)
        if block.kind == "quote":                          # an alert's title, and what's under it
            title = 1.5 * LINE if block.alert else 0.5 * LINE
            return title + (self.least(block.blocks[0]) if block.blocks else LINE)
        if block.items and not block.items[0] and block.nested.get(0):   # 1. $$x$$: the formula
            return self.least(block.nested[0][0])
        if block.kind in ("paragraph", "list", "numbered") and (block.text or block.items):
            heights = self.line_heights(block.items[0] if block.items else block.text)
            # Its first two lines. With 3 or fewer it can't be split (no widows or
            # orphans, page_breaks), so all of them.
            return sum(heights if len(heights) < 4 else heights[:2]) + 0.5 * LINE
        return 2.5 * LINE

    def pictures_height(self, block: Block) -> float:
        """How tall the pictures in these words will be (mm), drawn PICTURE_WIDTH wide."""
        total = 0.0
        for span in parse_inline(block.text):
            if span.kind != "image":
                continue
            try:
                with Image.open(Path(self.html.notes_folder) / span.target) as picture:
                    total += PICTURE_WIDTH * 25.4 / 72 * picture.height / picture.width
            except (OSError, ValueError, ZeroDivisionError):   # not found, or on the web
                continue
        return total

    def line_heights(self, text: str, indent: float | None = None) -> list[float]:
        """How tall each line of these words will be (mm), wrapped to the column (or, in a list,
        to what is right of indent)."""
        room = self.pdf.epw - (self.indent + 12 if indent is None else indent)
        words = Words(self.pdf, self.base, gap=self.text_line - self.base / self.pdf.k, own=self.own)
        return [words.line_height(line)
                for line in words.wrap(words.pieces(text, self.letters), room, words.cutter())]

    def drawing_after(self, block: Block | None) -> bool:
        """True for a drawing that goes under the words before it (not beside them)."""
        return (block is not None and block.kind == "code" and block.language == "plot"
                and not beside_side(block, self.pdf))

    def leads_in(self, block: Block, following: Block | None) -> bool:
        """True for a paragraph that belongs to what is under it: a question to its drawing, a
        line or two to a table."""
        if block.kind != "paragraph" or following is None:
            return False
        return self.drawing_after(following) or (
            following.kind in ("math", "quote", "table", "code", "styled")
            and len(self.line_heights(block.text)) <= 2)

    def keeps_with_next(self, block: Block, following: Block | None) -> bool:
        """True if a paragraph must go on to the next column or page, to stay with what
        is under it ("keep with next"): a question and its drawing, or a line or two
        that leads in to a formula, a box or a table ("So:" and the answer). Only if
        together they fit in a fresh column."""
        pdf = self.pdf
        if at_page_top(pdf) or following is None:
            return False
        if not self.leads_in(block, following):
            return False
        need = sum(self.line_heights(block.text)) + LINE * 0.8 + self.least(following)
        return pdf.get_y() + need > pdf.page_break_trigger and need < pdf.page_break_trigger - pdf.t_margin

    def quote(self, block: Block) -> None:
        """The blocks inside a quote, moved in, with a line down the left side. A quote is
        grey and slanted; an alert (> [!TIP]) has a coloured title and a pale box behind it."""
        pdf = self.pdf
        strong, pale = alert_colors(block.alert) if block.alert else ("#d0d7de", "")
        pdf.ln(LINE * 0.2)
        if pdf.get_y() + self.least(block) > pdf.page_break_trigger and not at_page_top(pdf):
            next_area(pdf)                 # no room for its title and first lines: on the next page
        self.boxed(lambda: self.quote_inside(block, strong), fill=rgb(pale) if pale else None,
                   bar=rgb(strong))
        pdf.ln(LINE * 0.5)

    def frame(self, block: Block) -> None:
        """::: frame: its blocks in a thin box, moved in from all four sides, with the
        box's corners in its colour (like an exam's front page). ::: frame plain: only the box."""
        pdf = self.pdf
        assert isinstance(pdf, NotesPDF)
        pdf.ln(LINE * 0.3)
        if pdf.get_y() + self.least(block) > pdf.page_break_trigger and not at_page_top(pdf):
            next_area(pdf)
        def inside() -> None:
            saved = self.indent
            self.indent += FRAME_PAD
            pdf.move_right_side(FRAME_PAD)                 # (the words stop short of its right side)
            pdf.ln(FRAME_PAD * 0.6)
            for inner in block.blocks:
                self.write(inner)
            pdf.ln(FRAME_PAD * 0.3)
            self.indent = saved
            pdf.move_right_side(-FRAME_PAD)
        self.boxed(inside, border=None if block.style == "plain" else rgb(badge_colors(block.style)[0]),
                   plain=block.style == "plain")
        pdf.ln(LINE * 0.5)

    def boxed(self, content, fill=None, bar=None, border=None,  # type: ignore[no-untyped-def]
              plain=False) -> None:
        """Write content(), with a box behind it: a fill colour, a line down its left
        side (bar), a thin line all round (plain), that with its corners in a colour
        (border), or some of them. The box can only be drawn once the content is in, when its size
        is known, so it is put behind it (behind()), on each page it is on."""
        pdf = self.pdf
        assert isinstance(pdf, NotesPDF)
        first, top = (pdf.page, pdf.column), pdf.get_y()
        start = len(contents(pdf, pdf.page))         # where the box goes in, behind the words
        indent, width = self.indent, pdf.epw - self.indent
        content()
        last, bottom = (pdf.page, pdf.column), pdf.get_y()
        for area in pdf.areas(first, last):                # each page and column it is in
            above = top if area == first else pdf.t_margin
            below = bottom if area == last else pdf.ends.get(area, float(pdf.page_break_trigger or 0))
            if below - above < 0.5:                        # nothing of it here
                continue
            left = pdf.column_left(area[1], area[0]) + indent
            def box(above: float = above, below: float = below, left: float = left) -> None:
                if fill:
                    pdf.set_fill_color(*fill)
                    pdf.rect(left, above, width, below - above, style="F", round_corners=bar is None,
                             corner_radius=1.2)
                if bar:
                    pdf.set_draw_color(*bar)
                    pdf.set_line_width(0.8)
                    pdf.line(left + 0.4, above, left + 0.4, below)
                if plain:
                    pdf.set_draw_color(*TEXT_COLOR)
                    pdf.set_line_width(0.25)
                    pdf.rect(left, above, width, below - above)
                if border:
                    frame_lines(pdf, left, above, left + width, below, border)
            behind(pdf, area[0], start if area[0] == first[0] else 0, box)

    # ---------- a style of the note's own (styles.py)
    def heading_size(self, block: Block) -> tuple[float, float]:
        """How big a heading's letters are (points), and the space above it (mm)."""
        size, space = HEADINGS[block.level]
        if block.look:
            times = block.look.times(SIZE * getattr(self.pdf, "scale", 1.0))
            above = block.look.length("space-above")
            size = SIZE * times if times else size
            space = self.mm(str(above)) if above is not None else space
        return size, space

    def styled_heading(self, block: Block, look: Look) -> None:
        """A heading as the note's style says. (The space above it is there already.)"""
        pdf = self.pdf
        if block.level <= 2 and look.usual_line():        # the usual line under it
            look = look.over(Look((("border-bottom", "0.57pt solid #d0d7de"),)))

        def words() -> None:
            letters, own, align = self.letters, self.own, self.align
            if said := look.get("align"):
                self.align = said if said != "left" else ""
            self.letters = styled_letters(look.only(("italic", "underline")), "")
            bold = look.yes("bold") is not False and "I" not in self.letters    # (its font is bold)
            family = fonts(pdf).heading if bold else fonts(pdf).text
            self.own = own_font(pdf, look.get("font"), look.get("khmer-font"), NO_OWN, heading=bold)
            if not bold and look.yes("bold") is not False:
                self.letters = "B" + self.letters
            self.lines([block.text], indent=self.indent, family=family,
                       color=rgb(look.colour()) if look.colour() else None)
            self.letters, self.own, self.align = letters, own, align
        self.in_box(look, words, usual=HEADING_PADDING)
        after = look.length("space-below")
        pdf.ln(self.mm(str(after)) if after is not None else 1.5 if look.is_box() else 0)

    def space_before(self, look: Look) -> float:
        """The space above a "::: theorem" block (mm)."""
        above = look.length("space-above")
        return self.mm(str(above)) if above is not None else LINE * 0.3 * look.is_box()

    def box_sides(self, look: Look, usual: tuple[str, str] = ("2mm", "3mm")) -> dict[str, float]:
        """The room between each side of a look's box and its words, with its border (mm)."""
        borders = look.borders()
        return {side: self.mm(str(look.padding(side, usual)))
                + (on_paper(self.pdf, borders[side].width) if side in borders else 0)
                for side in ("top", "right", "bottom", "left")}

    def styled_least(self, block: Block) -> float:
        """How much of a "::: theorem" block must fit where it starts: its title and what is
        under it, and all of its box if that is all there is."""
        look = block.look or Look()
        assert isinstance(self.pdf, NotesPDF)
        sides, times = self.box_sides(look), max(look.times(self.base * self.pdf.scale) or 1, 1)
        band = 1.6 * sides["top"] if look.back(name="title-background") else 0
        title = LINE * 1.2 + band if block.title else 0
        inside = self.least(block.blocks[0]) if block.blocks else LINE
        return sides["top"] + (title + inside) * times + sides["bottom"] * (len(block.blocks) < 2)

    def styled(self, block: Block) -> None:
        """::: theorem ... :::, a style of the note's own: its blocks in the style's font, colour
        and size, in a box with its background and borders, under its title."""
        pdf = self.pdf
        look = block.look or Look()
        assert isinstance(pdf, NotesPDF)
        after = look.length("space-below")
        if pdf.get_y() + self.least(block) > pdf.page_break_trigger and not at_page_top(pdf):
            next_area(pdf)                                 # no room for its first lines here
        if not at_page_top(pdf):
            pdf.ln(self.space_before(look))
        align, justify = self.align, self.justify
        if said := look.get("align"):
            self.align = said if said in ("center", "right") else ""
            self.justify = said == "justify"
        with self.lettered(look):
            self.in_box(look, lambda: self.styled_inside(block), title=lambda: self.styled_title(block, look)
                        if block.title else None)
        self.align, self.justify = align, justify
        pdf.ln(self.mm(str(after)) if after is not None else LINE * 0.5)

    @contextmanager
    def lettered(self, look: Look) -> Iterator[None]:
        """What is written in this "with" has the look's letters: size, font, colour, bold ..."""
        if not look:
            yield
            return
        saved = self.base, self.size, self.line, self.text_line, self.letters, self.own, self.color
        if times := look.times(self.base * getattr(self.pdf, "scale", 1.0)):
            self.base = self.size = self.base * times
            self.text_line *= times
            self.line = self.text_line
        self.letters = styled_letters(look, self.letters)
        self.own = own_font(self.pdf, look.get("font"), look.get("khmer-font"), self.own)
        self.color = rgb(look.colour()) if look.colour() else self.color
        yield
        self.base, self.size, self.line, self.text_line, self.letters, self.own, self.color = saved
        self.pdf.set_text_color(*self.color)

    def styled_title(self, block: Block, look: Look) -> None:
        own, back = self.own, look.back(name="title-background")
        self.own = own_font(self.pdf, look.get("title-font"), "", own)
        said = Look((("color", look.get("title-color")), ("background", look.get("title-background"))))
        self.lines([bold_words(block.title)], indent=self.indent,
                   color=rgb(said.colour()) if said.colour() else self.color)
        self.own = own
        self.pdf.ln(0 if back else -LINE * 0.1)

    def styled_inside(self, block: Block) -> None:
        for number, inner in enumerate(block.blocks):
            self.write(inner, *block.blocks[number + 1:number + 3])
        self.pdf.set_y(self.pdf.get_y() - self.gap_under(block.blocks[-1] if block.blocks else None))

    def gap_under(self, block: Block | None) -> float:
        """The gap a block leaves after it (mm): none is wanted before a box's lower side."""
        if block is None or block.kind in ("heading", "space", "pagebreak", "toc") or at_page_top(self.pdf):
            return 0
        if block.kind in ("placed", "indented"):
            return self.gap_under(block.blocks[-1] if block.blocks else None)
        gap = self.spacing.paragraph_gap
        if block.kind == "paragraph" and gap is not None:
            return self.mm(str(gap))
        return LINE * (0.5 + 0.6 * (block.kind in ("table", "code") and not block.plain))

    def in_box(self, look: Look, content: Callable[[], None], title: Callable[[], None] | None = None,
               usual: tuple[str, str] = ("2mm", "3mm")) -> None:
        """Write content() (under title()), moved in from the sides of the look's box, then put
        the box behind it, on each page and column it is on."""
        pdf = self.pdf
        assert isinstance(pdf, NotesPDF)
        room = self.box_sides(look, usual)
        outer, moved = self.indent, look.length("indent")
        self.indent += self.mm(str(moved)) if moved is not None else 0
        radius = look.length("radius")
        first, top = (pdf.page, pdf.column), pdf.get_y()
        start, start_left = len(contents(pdf, pdf.page)), self.indent
        width = pdf.epw - self.indent
        self.indent += room["left"]
        pdf.move_right_side(room["right"])
        pdf.ln(room["top"])
        title_height = 0.0
        if title is not None:
            title()
            if look.back(name="title-background") and pdf.get_y() > top:
                pdf.ln(room["top"] * 0.6)
                title_height = pdf.get_y() - top
                pdf.ln(room["top"])
        content()
        pdf.ln(room["bottom"])
        pdf.move_right_side(-room["right"])
        self.indent = outer
        if not (look.is_box() or title_height):
            return
        last, bottom = (pdf.page, pdf.column), pdf.get_y()
        for area in pdf.areas(first, last):
            above = top if area == first else pdf.t_margin
            below = bottom if area == last else pdf.ends.get(area, float(pdf.page_break_trigger or 0))
            if below - above < 0.5:
                continue
            left = pdf.column_left(area[1], area[0]) + start_left

            def box(area: tuple[int, int] = area, above: float = above, below: float = below,
                    left: float = left) -> None:
                draw_box(pdf, look, left, above, width, below - above,
                         self.mm(str(radius)) if radius is not None else 0,
                         area == first, area == last, title_height)
            behind(pdf, area[0], start if area[0] == first[0] else 0, box)

    def code_lines(self, code: str, scale: float = CODE_SCALE, inside: bool = False) -> None:
        """A code block's lines, as they are: every space kept, a line too long for the page
        carried on below it. inside: in the box of its style, which has the room round it."""
        pdf = self.pdf
        size = self.size * scale
        room, ink = (0.0, self.color) if inside else (4.0, TEXT_COLOR)
        height = size / pdf.k * 1.45
        pdf.set_font(fonts(pdf).code, "", size)
        letter = width_of(pdf, "M")                # every letter of the code font is this wide
        fits = max(10, int((pdf.epw - self.indent - 2 * room) / letter))   # letters a line
        words = Words(pdf, self.size, gap=0)
        pdf.ln(room * 0.625)
        chunks = [line[at:at + fits] for line in code.expandtabs(4).split("\n")
                  for at in range(0, max(len(line), 1), fits)]
        breaks = page_breaks(pdf, [height] * len(chunks))
        for row, chunk in enumerate(chunks):
            if row in breaks:
                next_area(pdf)
            top = pdf.get_y()
            pdf.set_text_color(*ink)
            x = pdf.l_margin + self.indent + room          # this column
            for part, style, family in words.by_font(chunk, "code"):   # ⁻ or Khmer: a font that has it
                words.font(style, family)
                if style == "code":                        # (words.font has the usual code's size)
                    pdf.set_font(fonts(pdf).code, "", size)
                words.put(safe(part, pdf), x, top + height * 0.72)
                x += len(part) * letter if style == "code" else width_of(pdf, part)
            pdf.set_y(top + height)
        words.font("code")
        pdf.ln(room * 0.625)

    def quote_inside(self, block: Block, strong: str) -> None:
        self.pdf.ln(LINE * 0.3)
        saved = self.indent, self.italic, self.color
        self.indent += 5
        if block.alert:
            self.lines([bold_words(block.title)], indent=self.indent, color=rgb(strong))
            self.pdf.ln(-LINE * 0.25 if block.blocks else LINE * 0.3)   # (only a title: room under it)
        else:
            self.italic, self.color = True, MUTED               # grey, like the preview
        for inner in block.blocks:
            self.write(inner)
        self.indent, self.italic, self.color = saved
        self.pdf.set_text_color(*self.color)

    def lines(self, texts: list[str], indent: float = 0, italic: bool = False,
              marks: list[Mark] | None = None, color: tuple[int, int, int] | None = None, family: str = "",
              center: bool = False, underline: bool = False, justify: bool = False,
              first: float = 0) -> None:
        """Each text as lines of words and formulas, wrapped to the page. marks: a list
        item's bullet or number, which goes before its first line (two for VI. ក.). center
        puts each line in the middle; underline draws a line under its words; justify
        makes each line but the last as wide as the column (align: justify); first moves
        the first line in (mm)."""
        pdf = self.pdf
        words = Words(pdf, self.size, gap=self.line - self.size / pdf.k, family=family, own=self.own)
        color = color or self.color
        style = self.letters + "I" * (italic and "I" not in self.letters)
        for text in texts:
            marks = marks or []
            rest = words.pieces(text, style, color)
            shapes = [piece for marker, _ in marks for piece in words.pieces(marker) if piece.shape]
            if shapes:                                    # a number in a circle: its line is as tall
                rest.insert(0, Piece(0, 0, max(piece.above for piece in shapes),
                                     max(piece.below for piece in shapes)))
            if marks and not rest:                        # an item with no words: its marker alone
                rest = [Piece(0, 0, 0.75 * words.em, 0.25 * words.em)]
            if first and rest:
                rest.insert(0, Piece(first, 0, 0.75 * words.em, 0.25 * words.em))
            while rest:                                   # (the marker goes before the first line)
                left_over = self.wrapped_lines(words, rest, indent, marks, center, underline, color, justify)
                if len(left_over) < len(rest):            # some lines are written: the marker too
                    marks = []
                rest = left_over
        pdf.set_text_color(*self.color)

    def wrapped_lines(self, words: Words, pieces: list[Piece], indent: float,
                      marks: list[Mark], center: bool, underline: bool,
                      color: tuple[int, int, int], justify: bool = False) -> list[Piece]:
        """Write the pieces as lines as wide as the column. Beside a drawing, a line
        too wide for the room there (a long formula) goes under the drawing instead:
        the pieces still to write then come back, to be wrapped to the full width. So do
        those below the drawing, and on the next page."""
        pdf = self.pdf
        full = pdf.full_width if isinstance(pdf, NotesPDF) else pdf.epw
        wrapped = words.wrap(pieces, pdf.epw - indent, words.cutter(), full - indent)
        heights = [words.line_height(line) for line in wrapped]
        breaks = page_breaks(pdf, heights)
        for row, (line, height) in enumerate(zip(wrapped, heights, strict=True)):
            if (isinstance(pdf, NotesPDF) and pdf.beside is not None
                    and words.width(line) > pdf.epw - indent + 0.01):
                pdf.end_beside()                          # under the drawing, at the full width
                return unstretched([piece for each in wrapped[row:] for piece in each])
            narrow = isinstance(pdf, NotesPDF) and pdf.beside is not None
            if row in breaks:
                next_area(pdf)
            elif narrow and isinstance(pdf, NotesPDF):
                pdf.past_beside()
            if narrow and isinstance(pdf, NotesPDF) and pdf.beside is None:   # past the drawing now
                return unstretched([piece for each in wrapped[row:] for piece in each])
            top, left = pdf.get_y(), pdf.l_margin + indent     # (after a break: the new column's)
            if row == 0:
                self.draw_marks(words, marks, top, words.above(line), color)
            x = left
            if center or self.align:                       # (::: right: all of what is left)
                spare = max(0.0, pdf.epw - indent - words.width(line))
                x += spare if self.align == "right" and not center else spare / 2
            elif justify and row < len(wrapped) - 1 and not line[-1].breaks:   # not its last line
                line = spread(line, pdf.epw - indent)
            words.draw_line(line, x, top)
            if underline:
                under = top + words.gap / 2 + words.above(line) + 0.12 * words.em
                pdf.set_draw_color(*color)
                pdf.set_line_width(max(0.25, 0.06 * words.em))
                pdf.line(x, under, x + words.width(line), under)
                pdf.set_line_width(0.2)
                pdf.set_draw_color(0)
            pdf.set_y(top + height)
        return []

    def draw_marks(self, words: Words, marks: list[Mark], top: float, above: float,
                   color: tuple[int, int, int]) -> None:
        """A list item's marker (or two), each ending at its place, level with its first line."""
        for marker, end in marks:                         # (a bullet is in the accent colour)
            pieces = words.pieces(marker, color=ACCENT if marker in BULLETS else color)
            words.draw_line(pieces, self.pdf.l_margin + end - words.width(pieces), top, above=above)
            words.font("")                                # (so that copied words aren't "◦this")
            words.put(" ", self.pdf.l_margin + end, top + words.gap / 2 + above)

    def display(self, latex: str, number: str = "", left: bool = False, rows: list[str] | None = None,
                on_last_row: bool = False) -> None:
        """A formula on its own line, in the middle of the column (or, left, a little in
        from its left side), and its equation number, if it has one, at the right: (1).
        Lines of equations (align) have a number for each row (rows), level with it; a
        multline's one number is level with its last row (on_last_row)."""
        pdf = self.pdf
        drawn = display_formula(latex, pdf, self.color, self.base)
        marks, self.beside_formula = self.beside_formula, []
        pdf.ln(LINE * FORMULA_GAP)
        top = pdf.get_y()
        if drawn is None:                                  # can't be drawn: show the LaTeX
            pdf.set_font(fonts(pdf).code, size=SIZE)
            pdf.multi_cell(0, LINE, safe(f"$${latex}$$", pdf), align="C")
            height = pdf.get_y() - top
            self.item_marks(marks, top + SIZE / pdf.k)
        else:
            width, height = drawn.width / DPI * MM, drawn.height / DPI * MM
            room = pdf.epw - self.indent
            if width > room:                               # wider than the column: smaller
                width, height = room, height * room / width
            if top + height > pdf.page_break_trigger:      # no room left on this page
                next_area(pdf)
                top = pdf.get_y()
            space = pdf.epw - self.indent - width
            inset = 0 if self.in_item else LEFT_FORMULA    # under a list item: under its words
            x = pdf.l_margin + self.indent + (min(inset, max(0, space)) if left else max(0, space) / 2)
            pdf.image(io.BytesIO(drawn.png), x=x, y=top, w=width, h=height)
            hidden_latex(pdf, latex, x, top, width, height)
            pdf.set_y(top + height)
            first = drawn.rows[0][1] if len(drawn.rows) > 1 else drawn.height - drawn.depth
            self.item_marks(marks, top + first * height / drawn.height)
            numbers = rows or ([""] * (len(drawn.rows) - 1) + [number] if on_last_row and number else [])
            if numbers and len(numbers) == len(drawn.rows):
                self.row_numbers(numbers, [top + baseline * height / drawn.height
                                           for _, baseline, _ in drawn.rows])
                number = ""
            elif rows:                                     # (rows it couldn't find: in the middle)
                number = number or ", ".join(row for row in rows if row)
        if drawn is None:                                  # not drawn: all its numbers
            number = number or ", ".join(row for row in rows or [] if row)
        if number:
            below = pdf.get_y()
            pdf.set_font(fonts(pdf).text, size=SIZE)
            pdf.set_xy(pdf.l_margin, top + height / 2 - LINE / 2)          # level with its middle
            pdf.cell(pdf.epw, LINE, f"({number})", align="R")
            pdf.set_xy(pdf.l_margin, below)
        pdf.ln(LINE * FORMULA_GAP)

    def item_marks(self, marks: list[Mark], baseline: float) -> None:
        """The number of a list item that starts with a formula, level with it: 3.   x = 1"""
        if marks:
            below = self.pdf.get_y()
            self.draw_marks(Words(self.pdf, self.size, gap=0, own=self.own), marks, baseline, 0, self.color)
            self.pdf.set_xy(self.pdf.l_margin, below)
            self.pdf.set_text_color(*self.color)

    def row_numbers(self, numbers: list[str], baselines: list[float]) -> None:
        """(1), (2) ... at the right, each on its row's baseline (mm from the page's top)."""
        pdf = self.pdf
        pdf.set_font(fonts(pdf).text, size=SIZE)
        for number, baseline in zip(numbers, baselines, strict=True):
            if number:
                words = f"({number})"
                pdf.text(pdf.l_margin + pdf.epw - width_of(pdf, words), baseline, words)


CORNER = 5.0            # mm: how long a ::: frame's coloured corners are


def frame_lines(pdf: FPDF, left: float, top: float, right: float, bottom: float,
                colour: tuple[int, int, int]) -> None:
    """A thin grey box, with a short thick bar in the colour along both sides of each corner."""
    pdf.set_draw_color(*RULE_COLOR)
    pdf.set_line_width(0.25)
    pdf.rect(left, top, right - left, bottom - top)
    pdf.set_draw_color(*colour)
    pdf.set_line_width(0.9)
    for x, y, across, down in ((left, top, 1, 1), (right, top, -1, 1), (left, bottom, 1, -1),
                               (right, bottom, -1, -1)):
        pdf.line(x, y, x + across * CORNER, y)                 # along the top or bottom
        pdf.line(x, y, x, y + down * CORNER)                   # and down or up the side
