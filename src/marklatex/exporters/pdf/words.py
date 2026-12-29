"""Words laid out in lines by hand, each line as tall as its tallest piece
(a formula, a badge, a word in another font)."""
import dataclasses
import io
import re
import weakref
from collections.abc import Callable, Collection
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

from fpdf import FPDF
from fpdf.fonts import TTFFont

from marklatex.exporters.pdf.fonts import fonts, note_font, picture_font, safe, width_of
from marklatex.exporters.pdf.searchable import hidden_latex
from marklatex.exporters.pdf.style import CODE_BACKGROUND, DPI, LINK_BLUE, MM, TEXT_COLOR, rgb
from marklatex.exporters.pictures import USUAL, picture_size
from marklatex.markup.alerts import badge_colors, word_color
from marklatex.markup.font_finder import KHMER_AIR, khmer_reach
from marklatex.markup.formulas import formula
from marklatex.markup.hyphenation import places as hyphen_places
from marklatex.markup.icons import PICTURED
from marklatex.markup.khmer import KHMER, ZERO_WIDTH_SPACE, has_khmer, word_breaks
from marklatex.markup.latex.references import UNKNOWN
from marklatex.markup.parser import Span, fill_length, is_web_address, parse_inline
from marklatex.markup.shapes import BOX, MIDDLE, Shape, corners, shape_of
from marklatex.markup.shapes import size as shape_size
from marklatex.markup.spacing import Length
from marklatex.markup.styles import Look, look_of


@dataclass
class Piece:
    """One word or formula on a line: how wide it is (mm), the space after it,
    and how far it reaches above and below the line the words sit on."""
    width: float
    space: float
    above: float
    below: float
    text: str = ""
    style: str = ""                                       # "B", "I", "U" ... ; "code" for the code font
    png: bytes = b""                                      # a formula's picture
    color: tuple[int, int, int] = TEXT_COLOR
    link: str = ""
    lead: float = 0                                       # mm before its letters (code's badge)
    fill: tuple[int, int, int] | None = None              # the box behind it: `code`, [EASY]{.green}
    soft: bool = False                                    # a line may break after it, with no space
                                                          # there: between two Khmer words
    breaks: bool = False                                  # the line ends after it (a line ending in \)
    family: str = ""                                      # its font, if not the words' own
    dots: bool = False                                    # {fill}: a dotted line to write on
    scale: float = 1.0                                    # its letters' size: 0.7 for H~2~O, x^2^
    rise: float = 0.0                                     # mm above the line (below: less than 0)
    strike: bool = False                                  # ~~a line through it~~
    stretch: bool = False                                 # ... taking what is left of its line
    latex: str = ""                                       # a formula's LaTeX (searchable.py)
    mark: int = -1                                        # an \\index{} mark: its number (no width)
    solid: bool = False                                   # {fill solid}: a line, not dots
    shape: Shape | None = None                            # [1]{.circle}: a shape round what is
    inside: "tuple[Piece, ...]" = ()                      # inside it
    picture: bool = False                                 # ![cat](cat.png): png is the picture's file


EM_SPACE = "\u2003"                                        # &emsp;, \\quad
THIN = 0.35                                                # em: a {space} no wider (\\,) holds its words
                                                           # together: a line doesn't break there
# A word, and the spaces after it. &nbsp; is a letter of its word: a line doesn't break at it,
# and at a line's start it stays.
WORD = re.compile("((?:\\S|\u00a0)*)([^\\S\u00a0]*)")


CODE_PAD = 0.8                                            # mm of badge on each side of `code`


CODE_SCALE = 0.88                                         # code letters are big: a little smaller


BOX_PAD = 1.4                                              # mm between [words]{.box} and its line


BADGE_PAD = 1.2                                           # mm of colour on each side of a badge


TALLEST = 0.85                                            # of a page: a picture is never taller


FILL_LEAST = 12.0                                         # mm: a {fill} is never shorter


MARK_COLOR = (255, 243, 163)                              # ==marked==: pale yellow behind it
SCRIPT = 0.7                                              # H~2~O, x^2^, a footnote's number: smaller
RISES = {"sup": 0.36, "footnote": 0.36, "sub": -0.14}     # ... and up or down, in em


PICTURES = ("icon", "emoji")                               # a piece's style, when it is one of these


def joins(piece: Piece, after: Piece) -> bool:
    """True if the next piece is more of the same word, cut only where a line may
    break (Khmer words): it is drawn together with this one."""
    return (piece.soft and not piece.space and not piece.png and not after.png and not after.lead
            and (piece.style, piece.color, piece.link, piece.fill, piece.family, piece.scale, piece.rise,
             piece.strike) ==
            (after.style, after.color, after.link, after.fill, after.family, after.scale, after.rise,
             after.strike))


def stretched(line: list[Piece], width: float) -> list[Piece]:
    """The line with its {fill}s and {space}s sharing out what is left of it, like LaTeX's \\dotfill."""
    fills = [piece for piece in line if piece.stretch]
    left = width - Words.width(line)
    if not fills or left <= 0:
        return line
    more = left / len(fills)
    return [dataclasses.replace(piece, width=piece.width + more) if piece.stretch else piece
            for piece in line]


def unstretched(pieces: list[Piece]) -> list[Piece]:
    """Pieces of lines already laid out, to be laid out again in another width."""
    return [dataclasses.replace(piece, width=FILL_LEAST if piece.dots else 0.0) if piece.stretch else piece
            for piece in pieces]


def narrower(piece: Piece, width: float) -> Piece:
    """A formula wider than a whole line, made as small as the line (it can't be cut)."""
    if not piece.png or piece.width <= width or width <= 0:
        return piece
    scale = width / piece.width
    return dataclasses.replace(piece, width=width, above=piece.above * scale, below=piece.below * scale)


class Own(NamedTuple):
    """The fonts words have of their own (a style's, or [words]{font="Moul"}), as families of the
    PDF: for all the letters the first has, and for Khmer letters. "": the usual ones."""
    text: str = ""
    khmer: str = ""


NO_OWN = Own()


def own_font(pdf: FPDF, name: str, khmer: str, now: Own, heading: bool = False) -> Own:
    """The fonts called name and khmer (font:, khmer-font:; "" for neither), over the ones now."""
    chosen, letters = note_font(pdf, name), note_font(pdf, khmer)
    own = Own(chosen[heading]) if chosen else now
    return Own(own.text, letters[heading]) if letters else own


def styled_letters(look: Look, style: str) -> str:
    """The letters' style ("BI") as a look changes it: bold: yes, italic: no ..."""
    for name, letter in (("bold", "B"), ("italic", "I"), ("underline", "U")):
        if (said := look.yes(name)) is not None:
            style = style.replace(letter, "") + letter * said
    return "".join(sorted(style, key="BIU".index))


def resized(piece: Piece, times: float) -> Piece:
    """A piece of words this many times as big (a number in a shape stays as it is)."""
    if piece.shape is not None:
        return piece
    return dataclasses.replace(piece, **{name: getattr(piece, name) * times for name in
                                         ("width", "space", "above", "below", "lead", "scale", "rise")})


Cut = Callable[[list[Piece], float], "tuple[Piece, Piece] | None"]   # a word, the room -> its parts


def spread(line: list[Piece], width: float) -> list[Piece]:
    """The line as wide as width (align: justify): what is left over goes into its
    spaces, shared out. A line with no spaces, or much too short (more than a third of
    it left over), stays as it is."""
    gaps = [number for number, piece in enumerate(line[:-1]) if piece.space > 0]
    left = width - Words.width(line)
    if not gaps or left <= 0.01 or left > width / 3 or any(piece.stretch for piece in line):
        return line
    more = left / len(gaps)
    return [dataclasses.replace(piece, space=piece.space + more) if number in gaps else piece
            for number, piece in enumerate(line)]


# A PDF's texts cut into pieces, and the font each leaves set (None: no font set)
PIECES: "weakref.WeakKeyDictionary[FPDF, dict[tuple, tuple[list[Piece], tuple | None]]]" = \
    weakref.WeakKeyDictionary()


class Words:
    """Lays words and formulas out in lines by hand. fpdf2's write() wraps words
    itself, but gives every line the same height, so a tall formula would run into
    the line above. Here each line is as tall as its tallest piece."""

    def __init__(self, pdf: FPDF, size: float, gap: float, family: str = "", own: Own = NO_OWN,
                 room: float = 0.0):
        self.room = room or pdf.epw                       # mm: the line's, for {width=45%}
        self.pdf, self.size, self.gap = pdf, size, gap   # points; mm between two lines
        self.em = size / pdf.k                            # the font's size in mm
        self.fonts = fonts(pdf)
        self.family = family or self.fonts.text           # the words' font (a heading's: Sora)
        # the Khmer letters' font, if they have their own (font: Georgia in a Khmer note)
        self.khmer = self.fonts.khmer_heading if self.family == self.fonts.heading else self.fonts.khmer
        self.own = own                                    # a style's fonts
        self.letters: dict[tuple[str, str], Collection[int]] = {}   # (family, style) -> its letters
        self.scale = 1.0                                  # the size of the letters being measured
        self.fonts_set = 0                                # how many times font() has set one

    def pieces(self, text: str, style: str = "", color: tuple[int, int, int] = TEXT_COLOR) -> list[Piece]:
        """The text cut into words and formulas. style is for all of it: "B" in a table's
        header, "I" in a quote. Remembered: a paragraph is measured to see if it fits,
        then drawn (nothing changes a piece once it is made, so they can be shared). The
        font is left as cutting it leaves it (a list's marker, then a space in its font)."""
        pdf = self.pdf
        known = PIECES.setdefault(pdf, {})
        look = (text, style, color, self.size, self.family, self.khmer, self.own, self.gap,
                self.room if "![" in text else 0)          # (a shape's height: the gap; {width=45%})
        if look not in known:
            fonts_set = self.fonts_set
            found = self.cut(text, style, color)
            left = (pdf.font_family, pdf.font_style + "U" * pdf.underline, pdf.font_size_pt) \
                if self.fonts_set != fonts_set else None
            known[look] = (found, left)
        found, left = known[look]
        if left is not None:
            pdf.set_font(*left)
        return list(found)

    def cut(self, text: str, style: str, color: tuple[int, int, int]) -> list[Piece]:
        pdf = self.pdf
        found: list[Piece] = []
        for span in parse_inline(text.replace("\n", " ").replace("\t", " ")):
            if span.kind == "break":                       # a line that ended with \
                if found:
                    found[-1].breaks = True
                continue
            if span.kind == "fill":                        # {fill}, {fill 4cm}
                length = self.length(span.target)
                found.append(Piece(length or FILL_LEAST, 0, 0.75 * self.em, 0.25 * self.em, color=color,
                                   dots=True, stretch=length is None, solid="solid" in span.also))
                continue
            if span.kind == "space":                       # {space 2cm}, {space}
                self.add_space(found, self.length(span.target))
                continue
            if span.kind == "badge":                       # [EASY]{.green}: words on its colour
                found += self.badge_pieces(span, style)
                continue
            if span.kind == "styled":                      # [words]{.key}: as its style says
                found += self.styled_pieces(span, style, color)
                continue
            if span.kind == "shape" and (shape := shape_of(span.target)) is not None:
                found.append(self.shaped(span.text, style, color, shape))   # [1]{.circle .blue}
                continue
            if span.kind == "index":                       # \\index{wave}: drawn as nothing, but
                found.append(Piece(0, 0, 0, 0, color=color, mark=int(span.target)))   # its page is kept
                continue
            if span.kind == "image" and (picture := self.picture(span)) is not None:
                found.append(picture)
                continue
            if span.kind == "page":                        # \\pageref{fig:a}: its page's number, known
                span = Span("text", self.page_of(span))    # once the PDF has been written before
            own_colour = word_color(span.target if span.kind == "color" else span.color)
            ink = rgb(own_colour) if own_colour else color    # [words]{color=red}
            if span.kind in ("code", "kbd") and min(ink) > 200:
                ink = TEXT_COLOR                           # (in a dark band, `code` is still on pale grey)
            if span.kind == "math":
                drawn = formula.draw(span.text, self.size * self.fonts.math_scale, "#%02x%02x%02x" % ink,
                                     dpi=DPI)
                if drawn is not None:
                    width, height, depth = (pixels / DPI * MM
                                            for pixels in (drawn.width, drawn.height, drawn.depth))
                    found.append(Piece(width, 0, height - depth, depth, png=drawn.png, latex=span.text))
                    continue
                span = Span("code", f"${span.text}$")      # can't be drawn: its LaTeX
            looks = {"bold": "B", "italic": "I", "link": "U", "underline": "U"}
            letters = style + "".join(looks.get(look, "") for look in (span.kind, *span.also))
            kind = "code" if span.kind in ("code", "kbd") else "".join(sorted(set(letters), key="BIU".index))
            self.scale = SCRIPT if span.kind in RISES else 1.0
            link = span.target if span.kind == "link" else ""
            own = self.own                                 # [សាលា]{font="Moul"}: its font
            if span.kind == "font":
                own = own_font(pdf, span.target, "", own, self.family == self.fonts.heading)
            self.font(kind, own.text)
            words = f"[{span.text}]" if span.kind == "image" else span.text
            first = len(found)
            for bare, after in WORD.findall(words):
                if not bare and not after:                 # (the end)
                    continue                               # (an invisible &#8203; only joins or parts words)
                bare = safe(bare if has_khmer(bare) else bare.strip(ZERO_WIDTH_SPACE), pdf)
                wide = after.count(EM_SPACE)               # \quad (few fonts have this letter)
                space = width_of(pdf, " ") * (len(after) - wide) + self.em * wide
                if not bare:                               # just spaces: they go after the last piece
                    if wide and (not found or found[-1].breaks):   # (at a line's start: a \quad stays)
                        found.append(Piece(0, 0, 0.75 * self.em, 0.25 * self.em))
                    if found:
                        found[-1].space += space
                    continue
                for khmer_word in (word_breaks(bare) if has_khmer(bare)               # Khmer: a line
                                   else re.split(f"{ZERO_WIDTH_SPACE}+", bare)):
                    khmer_word = khmer_word.replace(ZERO_WIDTH_SPACE, "")              # may break between
                    upright = kind.replace("I", "") if has_khmer(khmer_word) else kind   # words. Khmer is
                    for part, part_style, family in self.by_font(khmer_word, upright, own):  # never
                        self.font(part_style, family)                                      # slanted
                        rise = RISES.get(span.kind, 0.0) * self.em
                        wide = self.em * self.scale if part_style in PICTURES else width_of(pdf, part)
                        above, below = self.reach(part)
                        found.append(Piece(wide, 0, above + max(rise, 0), below + max(-rise, 0),
                                           part, part_style, b"", LINK_BLUE if link else ink, link,
                                           family=family, scale=self.scale, rise=rise,
                                           strike="strike" in (span.kind, *span.also)))
                    found[-1].soft = True
                found[-1].soft = False
                found[-1].space = space
                self.font(kind, own.text)
            self.scale = 1.0
            if span.kind in ("code", "kbd") and len(found) > first:   # a box behind it
                found[first:] = self.filled(found[first:], CODE_BACKGROUND, CODE_PAD)
            elif "mark" in (span.kind, *span.also) and len(found) > first:
                found[first:] = self.filled(found[first:], MARK_COLOR, CODE_PAD)
        return found

    def reach(self, words: str) -> tuple[float, float]:
        """How far words in the font now set reach above and below their line (mm). Khmer in a tall
        font, like Moul, needs more than the usual line: then its lines are further apart."""
        em, font = self.em * self.scale, self.pdf.current_font
        above, below = 0.75 * em, 0.25 * em
        if isinstance(font, TTFFont) and has_khmer(words):
            tall, deep = khmer_reach(str(font.ttffile), font.collection_font_number or 0)
            spare = (self.gap - KHMER_AIR * em) / 2        # (half of the gap is above, half below)
            above, below = max(above, tall * em - spare), max(below, deep * em - spare)
        return above, below

    def picture(self, span: Span) -> Piece | None:
        """![cat](cat.png){width=4cm}: the picture, standing on the line the words sit on. With no
        width it is its own size, but no wider than USUAL."""
        path = Path(getattr(self.pdf, "notes_folder", ".")) / span.target
        size = None if is_web_address(span.target) else picture_size(path)
        if size is None:
            return None
        scale = 1 / getattr(self.pdf, "scale", 1.0)
        if span.width:
            width = Length.read(span.width).size(self.em, self.room, scale)
        else:
            width = min(USUAL, size[0] * scale)
        tallest = TALLEST * (self.pdf.page_break_trigger - self.pdf.t_margin)
        width = max(1.0, min(width, tallest * size[0] / size[1]))
        return Piece(width, 0, width * size[1] / size[0], 0, png=path.read_bytes(), picture=True)

    def page_of(self, span: Span) -> str:
        page = getattr(self.pdf, "known_pages", {}).get(span.target)
        return UNKNOWN if page is None else getattr(self.pdf, "numbering", str)(page)

    def filled(self, pieces: list[Piece], back: tuple[int, int, int], pad: float) -> list[Piece]:
        """The pieces with a colour behind them, and room for it at both ends (a formula at an
        end stays its size: the room is a piece of its own)."""
        empty = Piece(0, 0, 0.75 * self.em, 0.25 * self.em)
        if pieces[0].png or pieces[0].shape:
            pieces = [dataclasses.replace(empty), *pieces]
        if pieces[-1].png or pieces[-1].shape:
            pieces = [*pieces, dataclasses.replace(empty)]
        for piece in pieces:
            piece.fill = back
        pieces[0].lead = pad
        pieces[0].width += pad
        pieces[-1].width += pad
        return pieces

    def badge_pieces(self, span: Span, style: str) -> list[Piece]:
        """[EASY]{.green}: its words, bold and in its colour (**bold** words and $formulas$
        are fine in it), on a pale box."""
        words, back = (rgb(colour) for colour in badge_colors(span.target))
        pieces = self.cut(span.text, "".join(sorted({*style, "B"}, key="BIU".index)), words)
        if pieces:
            pieces[-1].space = 0
            pieces = self.filled(pieces, back, BADGE_PAD)
        return pieces

    def styled_pieces(self, span: Span, style: str, color: tuple[int, int, int]) -> list[Piece]:
        """[words]{.key}: words (Markdown too) in the colour, font, size ... of a style."""
        look, own = look_of(span.target), self.own
        self.own = own_font(self.pdf, look.get("font"), look.get("khmer-font"), own,
                            self.family == self.fonts.heading)
        ink = rgb(look.colour()) if look.colour() else color
        pieces = self.cut(span.text, styled_letters(look, style), ink)
        self.own = own
        times = look.times(self.size * getattr(self.pdf, "scale", 1.0))
        if times:
            pieces = [resized(piece, times) for piece in pieces]
        return self.filled(pieces, rgb(look.back()), CODE_PAD) if look.back() and pieces else pieces

    def shaped(self, text: str, style: str, color: tuple[int, int, int], shape: Shape) -> Piece:
        """[1]{.circle .blue}: a number in a shape, or [words]{.box}: any words in a box. It is
        one piece: what is inside it is drawn with it (draw_shape)."""
        _, _, ink = shape.colors()
        own = rgb(ink) if shape.colour else color
        if shape.name == BOX:
            inside = self.cut(text, style, own)
            width = self.width(inside) + 2 * BOX_PAD
            above = max([0.75 * self.em, *(piece.above for piece in inside)]) + 0.8
            below = max([0.25 * self.em, *(piece.below for piece in inside)]) + 0.8
        else:
            inside = self.cut(text, "B", own)
            width, height = shape_size(shape.name, self.width(inside), self.em)
            near = min(self.gap / 2, 0.2 * self.em)        # (the gap between lines is room too)
            above = height / 2 + MIDDLE * self.em - near
            below = height / 2 - MIDDLE * self.em - near
        return Piece(width, 0, above, max(0.0, below), shape=shape, inside=tuple(inside))

    def length(self, target: str) -> float | None:
        """{space 2cm}'s length in mm; None if it takes what is left of its line. (With
        font-size: 9 the page is shrunk later, so 2 cm is more than 20 mm till then.)"""
        return fill_length(target, self.em, self.pdf.epw, 1 / getattr(self.pdf, "scale", 1.0))

    def draw_shape(self, piece: Piece, x: float, baseline: float) -> None:
        """A piece in a shape: the shape, then its words in its middle."""
        assert piece.shape is not None
        pdf, shape = self.pdf, piece.shape
        inside, edge, _ = shape.colors()
        saved = pdf.line_width
        pdf.set_line_width(0.3)
        pdf.set_draw_color(*rgb(edge))
        if inside:
            pdf.set_fill_color(*rgb(inside))
        style = "DF" if inside else "D"
        if shape.name == BOX:
            top, height = baseline - piece.above, piece.above + piece.below
        else:
            height = shape_size(shape.name, 0, self.em)[1]
            top = baseline - MIDDLE * self.em - height / 2
        if shape.name == "circle" and piece.width <= height + 0.01:
            pdf.ellipse(x, top, piece.width, height, style=style)
        elif shape.name == "diamond":
            points = corners(piece.width, height)
            pdf.polygon([(x + across, top + down) for across, down in points], style=style)
        else:                                              # (a wide circle: round at both ends)
            radius = {"circle": height / 2 - 0.01, "rounded": 0.25 * height}.get(shape.name, 0)
            pdf.rect(x, top, piece.width, height, style=style, round_corners=radius > 0, corner_radius=radius)
        pdf.set_line_width(saved)
        words = list(piece.inside)
        left = x + (piece.width - self.width(words)) / 2
        self.draw_line(words, left, baseline - self.gap / 2 - self.above(words))

    def add_space(self, found: list[Piece], length: float | None) -> None:
        """A {space 2cm} after the pieces found. It is the space after the last word, so a
        line may break there; at a line's start, or a thin one, it is a piece of its own."""
        starting = not found or found[-1].breaks
        if length is None or starting or length <= THIN * self.em:
            found.append(Piece(length or 0, 0, 0.75 * self.em, 0.25 * self.em, stretch=length is None))
        else:
            found[-1].space += length

    def by_font(self, word: str, style: str, own: Own = NO_OWN) -> list[tuple[str, str, str]]:
        """The word cut where its font changes: (part, style, family). Khmer letters get
        their own font if they have one (self.khmer), and a letter the font lacks, like
        ∈, gets the fallback font (style "fallback"). Most words come back whole.
        own: the fonts the words chose for themselves, for the letters they have."""
        parts: list[tuple[str, str, str]] = []
        if self.fonts.unicode and (drawn := PICTURED.search(word)):      # 📚, :book:
            before, after = word[:drawn.start()], word[drawn.end():]
            return [*(self.by_font(before, style, own) if before else ()),
                    (drawn[0], drawn.lastgroup or "", ""),
                    *(self.by_font(after, style, own) if after else ())]
        for letter in word:
            khmer = bool(KHMER.match(letter))
            family = next((mine for mine in ((own.khmer, own.text) if khmer else (own.text,))
                           if mine and ord(letter) in self.letters_of(style, mine)),
                          self.khmer if khmer else "")     # (they lack it: the usual one)
            looks = style
            if style == "code" and self.fonts.unicode and ord(letter) not in self.letters_of("code", ""):
                looks = ""                                 # `ក.`: the code font has no Khmer: the text's
            wanted = looks if looks == "code" or ord(letter) in self.letters_of(looks, family) else "fallback"
            if not self.fonts.fallback and wanted == "fallback":
                wanted = style                             # no fallback font: as it is
            if parts and parts[-1][1:] == (wanted, family):
                parts[-1] = (parts[-1][0] + letter, wanted, family)
            else:
                parts.append((letter, wanted, family))
        return parts

    def letters_of(self, style: str, family: str) -> Collection[int]:
        """The letters a font has (its "cmap")."""
        if (family, style) not in self.letters:
            self.font(style, family)
            font = self.pdf.current_font
            self.letters[family, style] = set(font.cmap) if isinstance(font, TTFFont) else set()
        return self.letters[family, style]

    def font(self, style: str, family: str = "", scale: float | None = None) -> None:
        self.fonts_set += 1
        size = self.size * (self.scale if scale is None else scale)
        if style == "fallback":
            self.pdf.set_font(self.fonts.fallback, "", size)
        elif style in PICTURES:
            self.pdf.set_font(picture_font(self.pdf, style), "", size)
        elif style == "code":
            self.pdf.set_font(self.fonts.code, "", size * CODE_SCALE)
        else:
            self.pdf.set_font(family or self.family, style, size)

    @staticmethod
    def width(pieces: list[Piece]) -> float:
        """How wide the pieces are on one line, without the space after the last."""
        return sum(p.width + p.space for p in pieces) - (pieces[-1].space if pieces else 0)

    @staticmethod
    def widest(pieces: list[Piece]) -> float:
        """How wide the pieces are with a new line only where they say so (a line ending in \\)."""
        lines: list[list[Piece]] = [[]]
        for piece in pieces:
            lines[-1].append(piece)
            if piece.breaks:
                lines.append([])
        return max(map(Words.width, lines))

    @staticmethod
    def wrap(pieces: list[Piece], width: float, cut: "Cut | None" = None,
             full: float = 0.0) -> list[list[Piece]]:
        """The pieces as lines no wider than width. A line only breaks at a space:
        pieces with none between them, like "m" and the formula in m$^2$, stay
        together (unless together they are wider than a whole line). A formula is
        never cut. With cut (hyphenate: yes: Words.cutter), an English word that doesn't
        fit at a line's end is broken where TeX would (hy-phen-ation), if a part of it fits.
        full: how wide a line is under the drawing these are beside, if they are beside one: a
        formula too wide for that is made smaller (narrower)."""
        words: list[list[Piece]] = [[]]                   # pieces with no space between them
        for piece in pieces:
            piece = narrower(piece, max(width, full))
            words[-1].append(piece)
            if piece.space or piece.soft or piece.breaks:  # (or between two Khmer words)
                words.append([])
        lines: list[list[Piece]] = [[]]
        used = 0.0
        waiting = [word for word in words if word]
        while waiting:
            word = waiting.pop(0)
            size = sum(piece.width + piece.space for piece in word) - word[-1].space
            if lines[-1] and used + size > width + 0.01:
                parts = cut(word, width - used) if cut else None
                if parts is not None:                      # hy- here, phenation on the next line
                    lines[-1].append(parts[0])
                    waiting.insert(0, [parts[1]])
                lines.append([])
                used = 0
                if parts is not None:
                    continue
            if size > width:                               # too wide for a line: cut between its pieces
                for piece in word:
                    if lines[-1] and used + piece.width > width + 0.01:
                        lines.append([])
                        used = 0
                    lines[-1].append(piece)
                    used += piece.width + piece.space
            else:
                lines[-1] += word
                used += size + word[-1].space
            if word[-1].breaks:                            # a line ending with \: a new one
                lines.append([])
                used = 0
        return [stretched(line, width) for line in lines if line] or [[]]

    def above(self, line: list[Piece]) -> float:
        """How far the line reaches above its baseline: its tallest piece."""
        return max([0.75 * self.em] + [p.above for p in line])

    def line_height(self, line: list[Piece]) -> float:
        below = max([0.25 * self.em] + [p.below for p in line])
        return self.above(line) + below + self.gap

    def draw_line(self, line: list[Piece], left: float, top: float, above: float | None = None) -> None:
        """Draw the line from left, its baseline above (or its tallest piece) below top."""
        pdf = self.pdf
        baseline = top + self.gap / 2 + (self.above(line) if above is None else above)
        x = left
        for number, piece in enumerate(line):
            if piece.mark >= 0:                            # an \\index{} mark: the page it is on
                pages = getattr(pdf, "index_pages", None)
                if pages is not None:
                    pages.setdefault(piece.mark, pdf.page_no())
                x += piece.space
                continue
            if piece.fill and (number == 0 or line[number - 1].fill != piece.fill or piece.lead):
                self.badge(line[number:], x, baseline)
            if piece.shape is not None:
                self.draw_shape(piece, x, baseline)
            elif piece.dots:
                self.dots(piece, x, baseline)
            elif piece.png:
                pdf.image(io.BytesIO(piece.png), x=x, y=baseline - piece.above, w=piece.width,
                          h=piece.above + piece.below)
                if piece.latex:
                    hidden_latex(pdf, piece.latex, x, baseline - piece.above, piece.width,
                                 piece.above + piece.below)
            elif not (number and joins(line[number - 1], piece)):   # drawn with the piece before
                self.font(piece.style, piece.family, piece.scale)
                pdf.set_text_color(*piece.color)
                text, last = piece.text, number
                while last + 1 < len(line) and joins(line[last], line[last + 1]):   # a word's
                    last += 1                              # syllables, drawn as one
                    text += line[last].text
                shaping = pdf.text_shaping
                if piece.style == "emoji":                 # (🇰🇭 is two letters: shaping makes them one)
                    pdf.set_text_shaping(True)
                self.put(text, x + piece.lead, baseline - piece.rise)
                pdf.text_shaping = shaping
            if piece.strike:                               # ~~gone~~: a line through it (and the
                more = piece.space if number + 1 < len(line) and line[number + 1].strike else 0
                pdf.set_draw_color(*piece.color)          # space, if the next word is struck too)
                pdf.set_line_width(max(0.2, 0.06 * self.em))
                pdf.line(x, baseline - 0.27 * self.em, x + piece.width + more, baseline - 0.27 * self.em)
                pdf.set_line_width(0.2)
            if piece.link:
                pdf.link(x, baseline - piece.above, piece.width, piece.above + piece.below, piece.link)
            x += piece.width + piece.space

    def dots(self, piece: Piece, x: float, baseline: float) -> None:
        """A {fill}: dots along the line the words sit on, a little in from its ends ({fill
        solid}: a line)."""
        pdf = self.pdf
        width = pdf.line_width
        pdf.set_draw_color(*piece.color)
        pdf.set_line_width(0.25)
        if not piece.solid:
            pdf.set_dash_pattern(dash=0.25, gap=0.85)
        pdf.line(x + 0.6, baseline + 0.4, x + piece.width - 0.6, baseline + 0.4)
        pdf.set_dash_pattern()
        pdf.set_line_width(width)

    def put(self, text: str, x: float, baseline: float) -> None:
        """Write the text with its baseline at (x, baseline). fpdf2's text() can't shape
        Khmer; its cell() can, so a PDF with shaping on writes with cell() instead."""
        pdf = self.pdf
        if not text:                                       # (an item with no words)
            return
        if not pdf.text_shaping:
            pdf.text(x, baseline, text)
            return
        margin, pdf.c_margin = pdf.c_margin, 0
        pdf.set_xy(x, baseline - 0.3 * pdf.font_size)     # cell() puts the baseline 0.3 em down
        pdf.cell(text=text, h=0)
        pdf.c_margin = margin

    def cutter(self) -> "Cut | None":
        """How wrap() may break a word: hyphen_cut with hyphenate: yes, else not at all."""
        return self.hyphen_cut if getattr(self.pdf, "hyphenate", False) is True else None

    def hyphen_cut(self, word: list[Piece], room: float) -> tuple[Piece, Piece] | None:
        """The word (one piece of English letters, maybe with punctuation around it) as
        its first part with a hyphen, as wide as room at most, and the rest; None if it
        can't be broken so."""
        if len(word) != 1 or word[0].png or word[0].dots or word[0].mark >= 0 or word[0].fill:
            return None
        piece = word[0]
        found = re.fullmatch(r"([^A-Za-z]*)([A-Za-z]+)([^A-Za-z]*)", piece.text)
        if not found or "-" in found[3]:
            return None
        pdf = self.pdf
        saved = (pdf.font_family, pdf.font_style + "U" * pdf.underline, pdf.font_size_pt)
        self.font(piece.style, piece.family, piece.scale)
        try:
            for at in reversed(hyphen_places(found[2])):
                head = found[1] + found[2][:at] + "-"
                wide = width_of(pdf, head)
                if wide <= room + 0.01:
                    tail = piece.text[len(head) - 1:]
                    return (dataclasses.replace(piece, text=head, width=wide, space=0.0),
                            dataclasses.replace(piece, text=tail, width=width_of(pdf, tail)))
            return None
        finally:
            if saved[0]:                                   # (the font it had before)
                pdf.set_font(*saved)

    def badge(self, line: list[Piece], x: float, baseline: float) -> None:
        """A pale rounded box behind `code` or a badge, as far as it goes on this line."""
        fill = line[0].fill or CODE_BACKGROUND
        size = max([1.0] + [piece.scale for piece in line if piece.fill == fill])
        width, above, below = 0.0, 0.78 * self.em * size, 0.26 * self.em * size
        for number, piece in enumerate(line):
            if piece.fill != fill or (number and piece.lead):
                break
            width += piece.width
            if piece.png:                                  # (as tall as the formula in it)
                above, below = max(above, piece.above), max(below, piece.below)
            if number + 1 < len(line) and line[number + 1].fill == fill and not line[number + 1].lead:
                width += piece.space                       # the space between two of its words
        self.pdf.set_fill_color(*fill)
        self.pdf.rect(x, baseline - above, width, above + below, style="F",
                      round_corners=True, corner_radius=0.7)


Lines = list[list[Piece]]  # a cell's words, wrapped: its lines, each a list of pieces
