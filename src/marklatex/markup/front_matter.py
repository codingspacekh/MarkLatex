"""Settings at the very top of a note, for its web page and PDF ("front matter"):

    ---
    title: 9709 Cheat sheet
    header: 9709 Mathematics | | {date}
    footer: Formulas, tips and tricks | | Page {page} of {pages}
    ---

Each line is "name: value". Other Markdown apps (Obsidian, Pandoc, Jekyll) write
settings the same way, in a language called YAML; we only read these simple lines.
The block is not part of the text: the preview and the exports leave it out.
"""
import datetime
import re
from dataclasses import dataclass
from pathlib import Path

from marklatex.markup.alerts import ALERT_COLORS, BADGE_COLORS, badge_colors, lightness, word_color

# --- on the first line, then "name: value" lines (or blank ones), then --- again.
FRONT_MATTER = re.compile(r"\A---[ \t]*\n((?:[ \t]*[\w-]+[ \t]*:.*\n|[ \t]*\n)*)---[ \t]*(?:\n|\Z)")
SETTING = re.compile(r"^[ \t]*([\w-]+)[ \t]*:[ \t]*(.*?)[ \t]*$", re.MULTILINE)
PLACE = re.compile(r"\{([\w-]+)\}")                     # {page}, {date}, {title} ...


def split_front_matter(text: str) -> tuple[dict[str, str], str]:
    """The settings, and the note without them. A note without settings gives {}."""
    text = text.replace("\r\n", "\n")
    found = FRONT_MATTER.match(text)
    if not found:
        return {}, text
    settings = {}
    for name, value in SETTING.findall(found[1]):
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]                         # title: "A: B" -> A: B
        settings[name.lower()] = value
    return settings, text[found.end():]


def today() -> str:
    day = datetime.date.today()
    return f"{day.day} {day:%B %Y}"                     # 19 December 2026


def fill_in(template: str, values: dict[str, str]) -> str:
    """Put the values in place of {name}. A name we don't know stays as it is."""
    return PLACE.sub(lambda found: values.get(found[1].lower(), found[0]), template)


def three_parts(line: str) -> tuple[str, str, str]:
    """A header or footer line: "left | centre | right". Without a |, it is centred."""
    parts = [part.strip() for part in line.split("|")]
    if len(parts) == 1:
        return "", parts[0], ""
    if len(parts) == 2:
        return parts[0], "", parts[1]
    return parts[0], parts[1], " | ".join(parts[2:])


# The settings for the page margins, beyond header: and footer:
#     first-header: ...       page 1's own header (empty: none on page 1); first-footer: too
#     page-start: 2           the first page's number
#     page-digits: khmer      page numbers in Khmer digits: ១ ២ ៣
#     header-color: red       its words and line in a colour; header-band: red, a pale band
#     header-rule: double     two lines under it (or none); footer-rule: too
#     logo: images/logo.png   a picture at the header's left
HEADER_SETTINGS = ("header", "footer", "first-header", "first-footer", "last-header", "last-footer")


def has_margins(settings: dict[str, str]) -> bool:
    """True if any page has a header or footer (a logo makes a header)."""
    return any(settings.get(name) for name in (*HEADER_SETTINGS, "logo"))


def has_header(settings: dict[str, str]) -> bool:
    return any(settings.get(name) for name in ("header", "first-header", "last-header", "logo"))


def page_number(settings: dict[str, str], page: int) -> str:
    """How page number page (1 for the first) shows: page-start: 2 adds 1, and
    page-digits: khmer writes it ១ ២ ៣."""
    page += (page_start(settings) or 1) - 1
    return khmer_digits(str(page)) if is_khmer_digits(settings) else str(page)


def is_khmer_digits(settings: dict[str, str]) -> bool:
    return settings.get("page-digits", "").strip().lower() in ("khmer", "km")


def khmer_digits(text: str) -> str:
    """ "12" -> "១២"."""
    return text.translate(str.maketrans("0123456789", "០១២៣៤៥៦៧៨៩"))


def margin_setting(settings: dict[str, str], which: str, page: int, pages: int) -> str:
    """Which setting gives this page's header (which="header") or footer: page 1 has
    its own if first-header: is set, even to nothing, and the last page if
    last-header: is (like an exam's "Turn over", not on its last page)."""
    if page == 1 and f"first-{which}" in settings:
        return f"first-{which}"
    if page == pages and f"last-{which}" in settings:
        return f"last-{which}"
    return which


def margin_text(settings: dict[str, str], which: str, page: int, pages: int, values: dict[str, str]) -> str:
    """The header (which="header") or footer of this page, filled in."""
    line = settings.get(margin_setting(settings, which, page, pages), "")
    return fill_in(line, {**values, "page": page_number(settings, page),
                          "pages": page_number(settings, pages)})


# ---------- every setting, and what each one means for the page

COLOUR_NAMES = " ".join(BADGE_COLORS)
RULES = ("line", "double", "thick", "bar", "both", "none")


@dataclass(frozen=True)
class NoteSetting:
    values: str = ""             # the words it can be, for suggestions ("" for any words)
    help: str = ""               # a few words about it


NOTE_SETTINGS = {
    "title": NoteSetting(help="the web page's and PDF's title"),
    "header": NoteSetting(help="left | centre | right"),
    "footer": NoteSetting(help="{page} of {pages}"),
    "first-header": NoteSetting(help="page 1's own"),
    "first-footer": NoteSetting(help="page 1's own"),
    "last-header": NoteSetting(help="the last page's own"),
    "last-footer": NoteSetting(help="the last page's own"),
    "page-start": NoteSetting(help="the first page's number"),
    "page-digits": NoteSetting("khmer", "page numbers in Khmer digits"),
    "formulas": NoteSetting("left", "left: formulas at the left"),
    "section-numbers": NoteSetting("yes", "1, 1.1 ... before ## and ###"),
    "font-size": NoteSetting(help="points: smaller text"),
    "columns": NoteSetting("1 2 3", "columns of text"),
    "header-rule": NoteSetting(" ".join(RULES), "the line under the header; bar: beside its words"),
    "footer-rule": NoteSetting(" ".join(RULES), "the line over the footer; both: under it too"),
    "header-color": NoteSetting(COLOUR_NAMES, "the header's colour"),
    "footer-color": NoteSetting(COLOUR_NAMES, "the footer's colour"),
    "header-band": NoteSetting(COLOUR_NAMES, "a pale band behind the header"),
    "footer-band": NoteSetting(COLOUR_NAMES, "a pale band behind the footer"),
    "header-font": NoteSetting(help="the header's font: Moul"),
    "footer-font": NoteSetting(help="the footer's font"),
    "logo": NoteSetting(help="images/logo.png"),
    "watermark": NoteSetting(help="DRAFT, or images/logo.png: across every page"),
    "watermark-color": NoteSetting(COLOUR_NAMES, "the watermark's colour"),
    "watermark-opacity": NoteSetting("5% 10% 15% 20% 30%", "how strong it is"),
    "watermark-angle": NoteSetting("0 30 45 90", "how far it is turned"),
    "watermark-size": NoteSetting("50% 70% 90%", "of the page's width, or points: 90"),
    "watermark-font": NoteSetting(help="the watermark's font: Moul"),
    "watermark-layer": NoteSetting("behind over", "behind the words, or over them"),
    "page-border": NoteSetting("double thin thick dashed dotted thick-thin thin-thick none",
                               "a border around every page: double blue"),
    "page-border-gap": NoteSetting("5mm 1cm 1.5cm", "how far it is from the paper's edge"),
    "page-border-pages": NoteSetting("all first not-first", "the pages that have it"),
    "page-border-corners": NoteSetting("square rounded fancy", "its corners; fancy: for certificates"),
    "page-border-around": NoteSetting("page text", "text: the header and footer are outside it"),
    "font": NoteSetting(help="the words' font: Georgia"),
    "heading-font": NoteSetting(help="the headings' font: Moul"),
    "list-numbers": NoteSetting(help="I pink square, ក yellow diamond, ១ blue circle"),
    "bullets": NoteSetting(help="• red, –: a list's, then an inner list's"),
    "khmer-font": NoteSetting(help="Khmer letters' font: Moul"),
    "text-color": NoteSetting(COLOUR_NAMES, "the words' colour"),
    "style": NoteSetting(help="school: how everything looks, from school.style"),
    "paper": NoteSetting("a4 a5 a3 a6 b5 letter legal", "the paper; a5 landscape turns it"),
    "orientation": NoteSetting("portrait landscape", "the paper upright or turned"),
    "margin": NoteSetting(help="2cm, or 2cm 3cm: top and bottom, sides"),
    "margin-inside": NoteSetting(help="3cm: beside the binding, on facing pages"),
    "margin-outside": NoteSetting(help="1.5cm: the other side, on facing pages"),
    "align": NoteSetting("justify left", "justify: lines as wide as the column"),
    "indent": NoteSetting(help="1cm: each paragraph's first line moved in"),
    "paragraph-gap": NoteSetting(help="0.8em: the space after a paragraph"),
    "line-spacing": NoteSetting("1.15 1.5 2", "how far apart lines are (1: as usual)"),
    "list-indent": NoteSetting(help="2em: how far a list's words are moved in"),
    "hyphenate": NoteSetting("yes no", "long words broken by hyphens"),
    "bibliography": NoteSetting(help="refs.bib: the sources \\cite points at"),
    "citation-style": NoteSetting("author-year numbers", "(Knuth, 1984) in place of [1]"),
}
FONT_SETTINGS = ("font", "khmer-font", "heading-font", "header-font", "footer-font",
                 "watermark-font")                       # their values: the computer's fonts


def note_title(settings: dict[str, str], title: str) -> str:
    """title: in the settings, or the note's own name."""
    return settings.get("title", title)


def margin_values(settings: dict[str, str], title: str) -> dict[str, str]:
    """What {title}, {date} and the settings' names become in a header or footer."""
    return {"title": title, "date": today(), **settings}


def columns(settings: dict[str, str]) -> int:
    """columns: 2 -> 2 (1 to 3; 1 if it isn't a number)."""
    try:
        return min(max(int(settings.get("columns", "1")), 1), 3)
    except ValueError:
        return 1


def font_size(settings: dict[str, str]) -> float | None:
    """font-size: 9 -> 9.0 (points), or None if it isn't set (or isn't a number)."""
    try:
        return float(settings["font-size"]) if "font-size" in settings else None
    except ValueError:
        return None


def page_start(settings: dict[str, str]) -> int | None:
    """page-start: 63 -> 63, or None if it isn't set (or isn't a number)."""
    try:
        return int(settings["page-start"]) if "page-start" in settings else None
    except ValueError:
        return None


# paper: a5, paper: letter landscape ... (mm, upright)
PAPERS = {"a3": (297.0, 420.0), "a4": (210.0, 297.0), "a5": (148.0, 210.0), "a6": (105.0, 148.0),
          "b5": (176.0, 250.0), "letter": (215.9, 279.4), "legal": (215.9, 355.6),
          "executive": (184.15, 266.7)}
UNITS = {"mm": 1.0, "cm": 10.0, "in": 25.4, "pt": 25.4 / 72.27, "bp": 25.4 / 72, "pc": 25.4 / 6}
LENGTH = re.compile(r"^\s*(\d+(?:\.\d+)?|\.\d+)\s*(mm|cm|in|pt|bp|pc)?\s*$", re.IGNORECASE)
SIDES = ("top", "right", "bottom", "left")


@dataclass(frozen=True)
class Paper:
    """The page a note is printed on: paper:, and margin: (or margin-top: ...)."""
    name: str                                       # "a4", "letter" ...
    width: float                                    # mm, as it lies (landscape: the long side)
    height: float
    landscape: bool
    margins: dict[str, float]                       # top, right, bottom, left (mm): the ones set
    chosen: bool                                    # paper: or a margin is set (else the app's own)
    facing: bool = False                            # margin-inside: left and right swap on each page


def length(text: str) -> float | None:
    """ "2cm" -> 20.0 (mm); "1in" -> 25.4; "15mm"; a number alone is in cm (as 2 means 2cm)."""
    found = LENGTH.match(text)
    if not found:
        return None
    return float(found[1]) * UNITS[(found[2] or "cm").lower()]


def paper(settings: dict[str, str]) -> Paper:
    """paper: a5 landscape; margin: 2cm (every side), 2cm 3cm (top and bottom, left and
    right), 1cm 2cm 3cm (top, the sides, bottom) or 1cm 2cm 3cm 4cm (top, right, bottom,
    left: as CSS has them); margin-left: 3cm for one side; margin-inside: 3cm and
    margin-outside: 2cm for a book's: inside is at the left of pages 1, 3 ..., where they are
    bound, and at the right of pages 2, 4 ..."""
    words = f"{settings.get('paper', '')} {settings.get('orientation', '')}".lower().replace(",", " ").split()
    name = next((word for word in words if word in PAPERS), "a4")
    landscape = "landscape" in words
    width, height = PAPERS[name]
    if landscape:
        width, height = height, width
    margins: dict[str, float] = {}
    found = [length(part) for part in settings.get("margin", settings.get("margins", "")).split()]
    sizes = [size for size in found if size is not None]
    if sizes and len(sizes) == len(found) <= 4:
        if len(sizes) < 3:
            sizes = (sizes * 4)[:4] if len(sizes) == 1 else sizes * 2      # 2cm; 2cm 3cm
        elif len(sizes) == 3:
            sizes.append(sizes[1])                                          # top, sides, bottom
        margins = dict(zip(SIDES, sizes, strict=True))
    for side in SIDES:
        one = length(settings.get(f"margin-{side}", ""))
        if one is not None:
            margins[side] = one
    inside, outside = (length(settings.get(f"margin-{side}", "")) for side in ("inside", "outside"))
    facing = inside is not None or outside is not None      # a book's: left is inside, on page 1
    if inside is not None:
        margins["left"] = inside
    if outside is not None:
        margins["right"] = outside
    return Paper(name, width, height, landscape, margins, bool(margins) or name != "a4" or landscape,
                 facing)


YES, NO = ("yes", "true", "on", "auto", "1"), ("no", "false", "off", "none", "manual", "0")


def justified(settings: dict[str, str]) -> bool:
    """align: justify: each line of a paragraph as wide as the column, like LaTeX."""
    return settings.get("align", settings.get("text-align", "")).strip().lower() == "justify"


def hyphenates(settings: dict[str, str]) -> bool:
    """hyphenate: yes: long words broken between lines (also with align: justify,
    unless hyphenate: no)."""
    said = settings.get("hyphenate", settings.get("hyphens", "")).strip().lower()
    return said in YES or (justified(settings) and said not in NO)


def formulas_left(settings: dict[str, str]) -> bool:
    return settings.get("formulas", "").strip().lower() == "left"


@dataclass(frozen=True)
class MarginLook:
    """How a header (or footer) looks: header-color, header-band and header-rule. The colours
    below are "#1a7f37", or "" for the usual one."""
    colour: str                  # its words and line: a colour's name or #1a7f37, or ""
    band: str                    # behind it: blue (pale), solid blue or #1a7f37, or ""
    rule: str                    # its line: one of RULES

    def back(self) -> str:
        """The band's colour."""
        name = self.band.removeprefix("solid ")
        if not self.band:
            return ""
        return strong_color(name) if name != self.band or name.startswith("#") else badge_colors(name)[1]

    def ink(self) -> str:
        """Its words' colour. On a dark band they are white, if it isn't said."""
        if self.colour:
            return strong_color(self.colour)
        if self.band.startswith(("#", "solid ")):
            return "#ffffff" if lightness(self.back()) < 0.55 else ""
        return badge_colors(self.band)[0] if self.band else ""

    def ink_alone(self) -> str:
        """Its words' colour where the band isn't drawn (a web page, LaTeX): not white on white."""
        ink = strong_color(self.colour) if self.colour else ""
        if not ink or not self.band or lightness(ink) < 0.7:
            return ink
        back = self.back()
        return back if lightness(back) < 0.7 else ""

    def line(self) -> str:
        """Its line's colour: the band's own on a dark band."""
        return self.back() if self.band.startswith(("#", "solid ")) else self.ink()


def strong_color(name: str) -> str:
    """A header's colour: a name (red, white) or #1a7f37; grey for a name there isn't."""
    return badge_colors(name)[0] if name in BADGE_COLORS else word_color(name) or badge_colors(name)[0]


def margin_look(settings: dict[str, str], which: str) -> MarginLook:
    """which is "header" or "footer"."""
    colour, band = (settings.get(f"{which}-{part}", "").strip().lower() for part in ("color", "band"))
    return MarginLook("" if colour == "none" else colour, "" if band == "none" else band,
                      settings.get(f"{which}-rule", "line").strip().lower())


def logo_path(settings: dict[str, str], notes_folder: str | Path) -> Path | None:
    """logo: images/logo.png -> the picture's file (next to the notes, or a full path),
    or None if there is no logo or no such file."""
    name = settings.get("logo", "").strip()
    if not name:
        return None
    path = Path(name).expanduser()
    path = path if path.is_absolute() else Path(notes_folder) / path
    return path if path.is_file() else None


ALERT_KINDS = tuple(ALERT_COLORS)        # (for the suggestions: > [!NOTE] ...)
