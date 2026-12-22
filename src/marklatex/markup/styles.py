"""A note's own styles, written like a web page's CSS, for all its outputs:

    h2        { color: blue; font: Moul; size: 16; border-bottom: 1 solid; space-above: 8mm }
    .theorem  { background: #fff8e1; border-left: 3 solid orange; padding: 4mm; title: "Theorem" }
    .key      { color: red; bold: yes }

They are in a file next to the notes (school.style, which a note asks for with "style: school"
in its settings), or in a ```style block of the note itself. A name with a dot is a style of
your own: "::: theorem" ... ":::" for blocks, [words]{.key} for words, ## Title {.key} for a
heading.

read_sheet() reads such a text into a Sheet: a Look for each name, the settings that say the
same as some of it (page { margin: 2cm } is margin: 2cm), and what it couldn't read, so that
nothing is left out without a word. A Look is a few "name: value" pairs, checked and written one
way ("border-left: 3pt solid orange"), so what draws a note only has to ask for them.
"""
import colorsys
import dataclasses
import difflib
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from functools import cached_property, lru_cache

from marklatex.markup.alerts import (
    BADGE_COLORS,
    BAND_COLORS,
    HEX_COLOR,
    INK,
    WORD_COLORS,
    badge_colors,
    heading_look,
    lightness,
    word_color,
)
from marklatex.markup.front_matter import NO, PAPERS, RULES, YES
from marklatex.markup.icons import read_icon
from marklatex.markup.list_looks import read_marker
from marklatex.markup.page_border import read_page_border
from marklatex.markup.spacing import Length, evaluate

SIDES = ("top", "right", "bottom", "left")
LINE_STYLES = ("solid", "dashed", "dotted", "double")
NONE = "none"

# What can be said about words, and about a box (a kind of value: see READERS).
WORDS = {"color": "colour", "background": "colour", "font": "font", "khmer-font": "font", "size": "size",
         "bold": "yes", "italic": "yes", "underline": "yes", "icon": "icon", "icon-color": "colour"}
BOX = {**{f"padding-{side}": "length" for side in SIDES}, **{f"border-{side}": "border" for side in SIDES},
       "radius": "length", "align": "left center right justify", "indent": "length",
       "space-above": "length", "space-below": "length"}
TITLE = {"title": "words", "title-color": "colour", "title-background": "colour", "title-font": "font"}
HEADING = {**WORDS, **BOX, "align": "left center right"}
PAGE = {"paper": "paper", "orientation": "portrait landscape", "columns": "1 2 3", "margin": "setting",
        **{f"margin-{side}": "setting" for side in (*SIDES, "inside", "outside")}, "digits": "khmer latin",
        "border": "page-border", "border-gap": "setting", "border-pages": "all first not-first",
        "border-corners": "square rounded fancy", "border-around": "page text"}
FOOTER = {"words": "words", "first-words": "words", "last-words": "words", "color": "colour",
          "background": "colour", "font": "font", "line": " ".join(RULES)}
HEADER = {**FOOTER, "logo": "words"}
TEXT = {"font": "font", "khmer-font": "font", "size": "points", "color": "colour", "align": "left justify",
        "indent": "setting", "space-below": "setting", "line-spacing": "number", "hyphenate": "yes"}
QUOTE = {**WORDS, **BOX}
FORMULA = {"align": "left center", **{name: kind for name, kind in QUOTE.items() if name not in (
    "align", "font", "khmer-font", "bold", "italic", "underline", "icon", "icon-color")}}
CODE = {name: kind for name, kind in FORMULA.items() if name != "align"}
TABLE = {"lines": "none rows all box outside", "line-color": "colour", "header-background": "colour",
         "header-color": "colour", "stripe": "colour", "align": "left center right",
         **{name: WORDS[name] for name in ("color", "background", "font", "khmer-font", "size")},
         **{f"padding-{side}": "length" for side in SIDES}}
LIST = {"marker": "marker", "indent": "length", "gap": "length",
        **{name: WORDS[name] for name in ("color", "font", "khmer-font", "size", "bold", "italic")}}
LETTERS = ("color", "font", "khmer-font", "size", "bold", "italic")     # of a list, that its words have
WATERMARK = {"words": "words", "image": "words", "color": "colour", "font": "font", "size": "share",
             "angle": "angle", "opacity": "opacity", "layer": "behind over"}
LISTS = ("list", "numbers", "bullets")                 # each also with a level: "list 2"
ALERTS = ("alerts", "note", "tip", "important", "warning", "caution", "quotation", "example")
HEADINGS = ("h1", "h2", "h3", "h4", "h5", "h6")
# Everything a style file can name, and what can be said about it. "." is any .name.
SELECTORS: dict[str, dict[str, str]] = {
    "page": PAGE, "header": HEADER, "footer": FOOTER, "watermark": WATERMARK, "text": TEXT,
    "headings": {**HEADING, "numbers": "yes"}, **{name: HEADING for name in HEADINGS},
    **{name: LIST for kind in LISTS for name in (kind, *(f"{kind} {level}" for level in range(1, 5)))},
    "table": TABLE, "formula": FORMULA, "code": CODE, "quote": QUOTE, "frame": QUOTE,
    **{name: {**QUOTE, **TITLE} for name in ALERTS},
    ".": {**WORDS, **BOX, **TITLE},
}
OTHER_NAMES = {"p": "text", "body": "text", "paragraph": "text", "heading": "headings", "ol": "numbers",
               "ul": "bullets", "li": "list", "lists": "list", "tables": "table", "formulas": "formula",
               "math": "formula", "blockquote": "quote", "quotes": "quote", "frames": "frame", "pre": "code",
               "alert": "alerts"}
# The same things by CSS's names, for those who know them.
CSS_NAMES = {"font-size": "size", "font-family": "font", "text-align": "align", "margin-top": "space-above",
             "margin-bottom": "space-below", "margin-left": "indent", "border-radius": "radius",
             "background-color": "background", "text-indent": "indent", "line-height": "line-spacing",
             "colour": "color", "list-style": "marker", "list-style-type": "marker",
             "border-color": "line-color"}
CSS_VALUES = {("font-weight", "bold"): ("bold", "yes"), ("font-weight", "normal"): ("bold", "no"),
              ("font-style", "italic"): ("italic", "yes"), ("font-style", "normal"): ("italic", "no"),
              ("text-decoration", "underline"): ("underline", "yes"),
              ("text-decoration", "none"): ("underline", "no")}
# What is said by a setting that a note can have at its top too.
AS_SETTINGS = {**{("page", name): f"page-{name}" if name.startswith("border") else name for name in PAGE},
               **{("text", name): name for name in ("font", "khmer-font", "align", "indent", "line-spacing",
                                                    "hyphenate")},
               ("text", "size"): "font-size", ("text", "color"): "text-color",
               ("text", "space-below"): "paragraph-gap", ("headings", "font"): "heading-font",
               ("headings", "numbers"): "section-numbers", ("page", "digits"): "page-digits",
               **{(which, said): setting.replace("*", which) for which in ("header", "footer")
                  for said, setting in (("words", "*"), ("first-words", "first-*"), ("last-words", "last-*"),
                                        ("color", "*-color"), ("font", "*-font"), ("background", "*-band"),
                                        ("line", "*-rule"))},
               ("watermark", "words"): "watermark", ("watermark", "image"): "watermark",
               **{("watermark", name): f"watermark-{name}" for name in WATERMARK
                  if name not in ("words", "image")},
               ("header", "logo"): "logo", ("formula", "align"): "formulas"}



def as_setting(name: str, value: str) -> str:
    """A style's value as the setting called name has it: a header-band: blue is a pale one."""
    if not name.endswith("-band") or value == NONE or value.startswith("#"):
        return value
    return value.removeprefix("pale ") if value.startswith("pale ") else f"solid {value}"


# ---------------------------------------------------------------- one look

@dataclass(frozen=True)
class Border:
    """A line at one side of a box."""
    width: float                                    # points
    style: str                                      # one of LINE_STYLES
    colour: str                                     # a colour's name, or "#d1242f"

    def paint(self, dark: bool = False) -> str:
        return paint(self.colour, dark)


@dataclass(frozen=True)
class Look:
    """How something looks: what a style says about it, as (name, value) pairs. The rest is as
    usual, so each question below can have the answer "not said": None or ""."""
    said: tuple[tuple[str, str], ...] = ()

    @cached_property
    def values(self) -> dict[str, str]:
        return dict(self.said)

    def __bool__(self) -> bool:
        return bool(self.said)

    def get(self, name: str) -> str:
        return self.values.get(name, "")

    def over(self, under: "Look | None") -> "Look":
        """This look, and what only the other one says."""
        return Look(tuple(({**under.values, **self.values} if under else self.values).items()))

    def around(self, inner: "Look") -> "Look":
        """This look as what is inside it has it: a font there is for its Khmer letters too."""
        fonts = inner.get("font") and not inner.get("khmer-font")
        return inner.over(self.without(("khmer-font",)) if fonts else self)

    def only(self, names: Iterable[str]) -> "Look":
        return Look(tuple(pair for pair in self.said if pair[0] in names))

    def without(self, names: Iterable[str]) -> "Look":
        return Look(tuple(pair for pair in self.said if pair[0] not in names))

    def yes(self, name: str) -> bool | None:
        """bold: yes -> True, bold: no -> False; None if it isn't said."""
        return self.get(name) == "yes" if name in self.values else None

    def length(self, name: str) -> Length | None:
        said = self.get(name)
        return Length.read(said) if said else None

    def border(self, side: str) -> Border | None:
        width, _, rest = self.get(f"border-{side}").partition(" ")
        style, _, colour = rest.partition(" ")
        return Border(float(width.removesuffix("pt")), style, colour) if rest else None

    def borders(self) -> dict[str, Border]:
        return {side: line for side in SIDES if (line := self.border(side)) is not None}

    def padding(self, side: str, usual: tuple[str, str] = ("2mm", "3mm")) -> Length:
        """The room between a side of the box and its words. usual: above and below, and beside,
        where the box has a line or a background and nothing is said."""
        said = self.length(f"padding-{side}")
        if said is not None:
            return said
        if not self.back() and self.border(side) is None:
            return Length()
        return Length.read(usual[side in ("left", "right")])

    def is_box(self) -> bool:
        """True if something is drawn round its words, or behind all of its width."""
        return bool(self.back() or self.borders())

    def usual_line(self) -> bool:
        """True for a big heading that still has the thin line under it: nothing else is drawn."""
        return not (self.back() or self.get("align") == "center" or self.yes("underline")
                    or any(name.startswith("border") for name in self.values))

    def colour(self, dark: bool = False) -> str:
        """Its words' colour, as "#d1242f"; "" for the usual one. On a dark background words
        whose colour isn't said are white."""
        said = self.get("color")
        if said and said != NONE:
            return paint(said, dark)
        back = self.back(dark)
        return "" if not back else INK[0] if lightness(back) > 0.55 else "#ffffff"

    def back(self, dark: bool = False, name: str = "background") -> str:
        said = self.get(name)
        return paint(said, dark, behind=True) if said and said != NONE else ""

    def times(self, text_size: float) -> float | None:
        """How big its letters are next to the text's, whose size this is (points)."""
        said = self.get("size")
        if not said:
            return None
        return float(said[:-2]) if said.endswith("em") else float(said[:-2]) / text_size

    def written(self) -> str:
        """The look as it is written in a style: "color: red; bold: yes" (look_of reads it)."""
        return "; ".join(f'{name}: "{value}"' if ";" in value else f"{name}: {value}"
                         for name, value in self.said)


def classes_look(style: str) -> Look:
    """What a heading's own classes say ({.band .blue .center}), as a style would say it."""
    own = heading_look(style)
    said = {"align": "center" * own.center, "underline": "yes" * own.underline}
    if own.band:
        strong = own.colour or BAND_COLORS["ink"][0]
        said["background"] = f"pale {own.colour or 'gray'}" if own.pale else strong
        said["color"] = "black" if own.pale else "white"
    elif own.colour:
        said["color"] = own.colour
    return Look(tuple((name, value) for name, value in said.items() if value))


def paint(said: str, dark: bool = False, behind: bool = False) -> str:
    """A style's colour as "#d1242f": red, pale red (as a badge has behind it) or a #colour. In
    the dark preview a light #colour behind words is made dark, and dark words are made light."""
    name = said.removeprefix("pale ")
    if name != said:
        return badge_colors(name, dark)[1]
    colour = word_color(name, dark)
    if dark and name.startswith("#") and (lightness(colour) > 0.5) == behind:
        hue, _, strong = colorsys.rgb_to_hls(*(int(colour[at:at + 2], 16) / 255 for at in (1, 3, 5)))
        light, strong = (0.15, min(strong, 0.35)) if behind else (0.72, min(strong, 0.85))
        parts = colorsys.hls_to_rgb(hue, light, strong)
        colour = "#" + "".join(f"{round(255 * part):02x}" for part in parts)
    return colour


# ---------------------------------------------------------------- reading a value

def read_colour(said: str) -> str | None:
    words = said.lower().replace("grey", "gray").split()
    pale = words[:1] == ["pale"]
    name = " ".join(words[pale:])
    if name in (NONE, "transparent") and not pale:
        return NONE
    if pale:
        return f"pale {name}" if name in BADGE_COLORS else None
    return name if name in WORD_COLORS or HEX_COLOR.fullmatch(name) else None


def read_length(said: str) -> str | None:
    if said.strip() == "0":
        return "0mm"
    length = evaluate(said, {})
    return str(length) if length is not None else None


POINTS = re.compile(r"(\d+(?:\.\d+)?|\.\d+)\s*(pt|em|%)?")


def read_size(said: str) -> str | None:
    """16 and 16pt: points; 1.2em and 120%: next to the text's size."""
    found = POINTS.fullmatch(said.strip().lower())
    if found is None or not 0 < float(found[1]) <= 400:
        return None
    number = float(found[1]) / (100 if found[2] == "%" else 1)
    return f"{number:g}{'em' if found[2] in ('em', '%') else 'pt'}"


def read_points(said: str) -> str | None:
    size = read_size(said)
    return size.removesuffix("pt") if size and size.endswith("pt") else None


def read_border(said: str) -> str | None:
    """ "3 solid orange" -> "3pt solid orange"; each part can be left out, but not all."""
    width, style, colour = "", "", ""
    if said.strip().lower() in (NONE, "0"):
        return NONE
    for word in re.sub(r"(?i)\b(pale)\s+", r"\1_", said).split():
        if not width and (found := re.fullmatch(r"(\d+(?:\.\d+)?|\.\d+)(pt|px|mm)?", word.lower())):
            points = float(found[1]) * {"px": 0.75, "mm": 72 / 25.4}.get(found[2] or "", 1)
            width = f"{points:.4g}pt"
        elif not style and word.lower() in LINE_STYLES:
            style = word.lower()
        elif not colour and (read := read_colour(word.replace("_", " "))) and read != NONE:
            colour = read
        else:
            return None
    return f"{width or '1pt'} {style or 'solid'} {colour or 'black'}" if width or style or colour else None


def read_yes(said: str) -> str | None:
    word = said.strip().lower()
    return "yes" if word in YES else "no" if word in NO else None


def read_number(said: str) -> str | None:
    return said.strip() if re.fullmatch(r"\d+(?:\.\d+)?|\.\d+", said.strip()) else None


def read_share(said: str) -> str | None:
    """60%: of the page's width; 90: points."""
    said = said.strip().lower().replace(" ", "")
    found = re.fullmatch(r"(\d+(?:\.\d+)?|\.\d+)(?:%|pt)?", said)
    return said if found and float(found[1]) > 0 else None


def read_angle(said: str) -> str | None:
    said = said.strip().lower().removesuffix("deg").removesuffix("°").strip()
    return said if re.fullmatch(r"-?\d+(\.\d+)?", said) else None


def read_opacity(said: str) -> str | None:
    """12% or 0.12."""
    said = said.strip().replace(" ", "")
    found = re.fullmatch(r"(\d+(?:\.\d+)?|\.\d+)(%)?", said)
    return said if found and 0 < float(found[1]) <= (100 if found[2] else 1) else None


def read_paper(said: str) -> str | None:
    words = said.lower().split()
    return " ".join(words) if words and all(word in (*PAPERS, "landscape", "portrait") for word in words) \
        else None


READERS = {"colour": read_colour, "length": read_length, "size": read_size, "points": read_points,
           "border": read_border, "yes": read_yes, "share": read_share, "angle": read_angle,
           "opacity": read_opacity, "number": read_number, "paper": read_paper,
           "marker": read_marker, "icon": read_icon, "page-border": read_page_border,
           "font": lambda said: re.sub(r"[;{}\"|]", "", said).split(",")[0].strip() or None,
           "words": lambda said: said, "setting": lambda said: said if all(
               evaluate(part, {}) is not None for part in said.split()) and said.strip() else None}
EXAMPLES = {"colour": "red, pale blue or #1a7f37", "length": "4mm or 1em", "size": "16 (points) or 1.2em",
            "points": "11 (points)", "border": "1 solid red", "yes": "yes or no", "number": "1.5",
            "share": "60% (of the page's width) or 90 (points)", "angle": "45", "opacity": "10%",
            "paper": "a4 or a5 landscape", "marker": "square pink, bold, star or – red", "setting": "2cm",
            "icon": "pencil, or any sign: ★", "page-border": "double blue, or 2 dashed red"}


def read_value(kind: str, said: str) -> str | None:
    """The value written one way, or None if it isn't one of this kind."""
    if kind in READERS:
        return READERS[kind](said)
    word = said.strip().lower()                     # one of a few words: "left center right"
    return word if word in kind.split() else None


def spread_out(name: str, said: str, allowed: Mapping[str, str]) -> list[tuple[str, str]]:
    """padding: 2mm 4mm and border: 1 solid, for each side, as CSS has them (but a page's border
    is one thing)."""
    if name == "border" and name not in allowed:
        return [(f"border-{side}", said) for side in SIDES]
    if name == "padding":
        parts = said.split()
        if 1 <= len(parts) <= 4:
            top = parts[0]
            right = parts[1] if len(parts) > 1 else top
            sides = (top, right, parts[2] if len(parts) > 2 else top, parts[3] if len(parts) > 3 else right)
            return [(f"padding-{side}", part) for side, part in zip(SIDES, sides, strict=True)]
        return [("padding-top", said)]              # (not a length: said to be wrong)
    return [(name, said)]


def read_pair(name: str, said: str, allowed: Mapping[str, str], what: str) -> tuple[dict[str, str], str]:
    """One "name: value" of a style: (what it says, "") or ({}, what is wrong with it)."""
    name = written = name.lower()
    if (name, said.lower()) in CSS_VALUES:
        name, said = CSS_VALUES[name, said.lower()]
    if name not in allowed:
        name = CSS_NAMES.get(name, name)
    found = {}
    for one, value in spread_out(name, said, allowed):
        if one not in allowed:
            boxes = [group for group in ("border", "padding") if f"{group}-top" in allowed]
            near = difflib.get_close_matches(written, [*allowed, *boxes], 1, 0.7)
            hint = f' (did you mean "{near[0]}"?)' if near and near[0] != written else ""
            return {}, f'{what} can\'t have "{written}"{hint}'
        read = read_value(allowed[one], value)
        if read is None:
            example = EXAMPLES.get(allowed[one], ", ".join(allowed[one].split()))
            return {}, f'"{name}: {said}" isn\'t understood: it can be {example}'
        found[one] = read
    return found, ""


PAIR = re.compile(r"\s*([\w-]+)\s*:\s*(.*?)\s*", re.DOTALL)
PART = re.compile(r"""(?:"[^"\n]*"|'[^'\n]*'|[^;\n])+""")    # up to a ; or the line's end


def pairs(text: str) -> list[tuple[int, str, str]]:
    """ "color: red; title: 'A; b'" -> [(0, "color", "red"), (11, "title", "A; b")]: where each
    starts, its name and its value ("" for the name of what isn't a pair)."""
    found = []
    for part in PART.finditer(text):
        if not part[0].strip():
            continue
        at = part.start() + len(part[0]) - len(part[0].lstrip())
        pair = PAIR.fullmatch(part[0])
        if pair is None:
            found.append((at, "", part[0].strip()))
            continue
        value = pair[2]
        if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        found.append((at, pair[1], value))
    return found


def read_look(text: str, selector: str = ".", what: str = "a style") -> tuple[Look, list[tuple[int, str]]]:
    """The look "color: red; bold: yes" says, and its problems: (where in the text, what)."""
    values: dict[str, str] = {}
    problems = []
    for at, name, said in pairs(text):
        if not name:
            problems.append((at, f'"{said}" isn\'t "name: value"'))
            continue
        read, problem = read_pair(name, said, SELECTORS[selector], what)
        values.update(read)
        if problem:
            problems.append((at, problem))
    return Look(tuple(values.items())), problems


@lru_cache(maxsize=1000)
def look_of(text: str) -> Look:
    """The look written so: Look.written() the other way."""
    return read_look(text)[0]


# ---------------------------------------------------------------- a whole style file

@dataclass(frozen=True)
class Sheet:
    """Every style a note has."""
    looks: dict[str, Look] = field(default_factory=dict)       # "h2", ".theorem" ...
    settings: dict[str, str] = field(default_factory=dict)     # what a note's settings can say too
    problems: list[str] = field(default_factory=list)          # what couldn't be read
    used: bool = False                                         # the note asks for a style

    def over(self, under: "Sheet") -> "Sheet":
        """This sheet, and what only the other one says."""
        looks = {name: self.looks.get(name, Look()).over(under.looks.get(name))
                 for name in (*under.looks, *self.looks)}
        return Sheet(looks, {**without_replaced(under.settings, self.settings), **self.settings},
                     [*under.problems, *self.problems], self.used or under.used)

    def names(self) -> list[str]:
        """The note's own styles: theorem, key ..."""
        return [name[1:] for name in self.looks if name.startswith(".")]

    def named(self, name: str) -> Look | None:
        return self.looks.get(f".{name}")

    def heading(self, level: int, classes: Iterable[str]) -> Look | None:
        """How ## Title {.key} looks: what headings, h2, .key and its other classes (.blue) say,
        each over the one before. None if no style says anything about it."""
        classes = list(classes)
        look = Look()
        for name in ("headings", f"h{level}", *(f".{name}" for name in classes)):
            look = self.looks.get(name, Look()).over(look)
        look = look.without(TITLE)
        return classes_look(" ".join(classes)).over(look) if look else None

    def under(self, settings: dict[str, str]) -> dict[str, str]:
        """A note's settings, with this sheet's under them: the note's own win."""
        return {**without_replaced(self.settings, settings), **settings}

    def without_what(self, settings: Mapping[str, str]) -> "Sheet":
        """This sheet, without what the note says itself with heading-font: or list-indent:."""
        looks = self.looks
        for setting, names, said in (("heading-font", HEADINGS, "font"),
                                     ("list-indent", tuple(SELECTORS), "indent")):
            if settings.get(setting):
                looks = {name: look.without((said,)) if name in names and (said == "font" or
                                                                           name.split()[0] in LISTS) else look
                         for name, look in looks.items()}
        return dataclasses.replace(self, looks=looks)


def without_replaced(settings: dict[str, str], over: Mapping[str, str]) -> dict[str, str]:
    """A note's margin: 2cm is for every side, so a style's margin-left: isn't kept then. Its
    header: is for every page, so neither is a style's for the first page."""
    gone = ["margin"] if "margin" in over or "margins" in over else []
    for which in {"header", "footer"} & set(over):
        gone += [f"first-{which}", f"last-{which}"]
    return {name: value for name, value in settings.items() if not name.startswith(tuple(gone))}


COMMENT = re.compile(r"/\*.*?(?:\*/|\Z)", re.DOTALL)
RULE = re.compile(r"""([^{}]*)\{((?:"[^"\n]*"|'[^'\n]*'|[^{}])*)(\}|\Z)""")
NAMES = re.compile(r"(?:[^\n]*,[ \t]*\n)*[^\n]*\s*\Z")         # the last line, and those ending in a comma
KINDS = {"page": "the page", "header": "the header", "footer": "the footer",
         "watermark": "the watermark",
         "text": "the text", "headings": "a heading",
         **{name: "a heading" for name in HEADINGS}, ".": "a style of your own", "table": "a table",
         "formula": "a formula", "code": "a code block", "quote": "a quote", "frame": "a frame",
         **{name: "a list" for name in SELECTORS if name.split()[0] in LISTS},
         **{name: "an alert" for name in ALERTS}}


@lru_cache(maxsize=64)
def read_sheet(text: str, name: str = "") -> Sheet:
    """A style file's text. name goes before its problems: "school.style, line 3: ..."."""
    text = text.replace("\r\n", "\n")
    text = COMMENT.sub(lambda found: re.sub(r"[^\n]", " ", found[0]), text)    # (each line stays in place)
    looks: dict[str, Look] = {}
    settings: dict[str, str] = {}
    problems: list[str] = []

    def problem(at: int, words: str) -> None:
        line = text.count("\n", 0, at) + 1
        problems.append(f"{name + ', ' if name else ''}line {line}: {words}")

    end = 0
    for rule in RULE.finditer(text):
        between = text[end:rule.start()].strip()
        end = rule.end()
        names = NAMES.search(rule[1])
        assert names is not None                       # (it matches nothing at all, too)
        first = rule.start() + names.start()
        for at, stray in lines_of(rule[1][:names.start()]):    # (a line on its own before the name)
            problem(rule.start() + at, f'"{stray[:30]}" is out of place')
        if between:
            problem(rule.start(), f'"{between[:30]}" is out of place')
        if not rule[3]:
            problem(first, f'"{names[0].strip()}" has a {{ but no }}')
        for selector in names[0].split(","):
            kind = selector_of(selector)
            if kind is None:
                problem(first, unknown_selector(selector.strip()))
                continue
            look, wrong = read_look(rule[2], "." if kind.startswith(".") else kind,
                                    KINDS["." if kind.startswith(".") else kind])
            for at, words in wrong:
                problem(rule.start(2) + at, words)
            said = {setting: as_setting(setting, value) for one, value in look.said
                    if (setting := AS_SETTINGS.get((kind, one)))}
            settings = {**without_replaced(settings, said), **said}
            rest = look.without(one for one, _ in look.said if (kind, one) in AS_SETTINGS)
            if rest or kind.startswith("."):
                looks[kind] = rest.over(looks.get(kind))
    if left := text[end:].strip():
        problem(end + len(text[end:]) - len(text[end:].lstrip()), f'"{left.splitlines()[0][:30]}" is out of '
                "place: a style is a name, then { name: value; ... }")
    return Sheet(looks, settings, list(dict.fromkeys(problems)), used=True)


def lines_of(text: str) -> list[tuple[int, str]]:
    """The lines with something on them: (where each starts, its words)."""
    return [(found.start(), found[0].strip()) for found in re.finditer(r"[^\n]*\S[^\n]*", text)]


def selector_of(written: str) -> str | None:
    """ " H2 " -> "h2", ".Theorem" -> ".Theorem"; None if there is no such thing to style."""
    name = " ".join(written.split())
    if re.fullmatch(r"\.[^\s.{}:#>]+", name):
        return name
    name = name.lower()
    name = OTHER_NAMES.get(name, name)
    return name if name in SELECTORS and name != "." else None


def unknown_selector(name: str) -> str:
    near = difflib.get_close_matches(name.lower(), [*SELECTORS, *OTHER_NAMES], 1, 0.6)
    hint = f'did you mean "{near[0]}"?' if near else f'a style of your own starts with a dot: ".{name}"' \
        if re.fullmatch(r"[^\s.{}:#>]+", name) else "it can be page, text, h1, list, table ... or .name"
    return f'there is no "{name}" to style ({hint})' if name else "a { with no name before it"


@dataclass(frozen=True)
class Known:
    """The styles there are, for the suggestions while typing."""
    files: tuple[str, ...] = ()                                # what style: can ask for
    names: tuple[str, ...] = ()                                # the note's own: theorem, key ...


# ---------------------------------------------------------------- styles in a note's text

BLOCK_NAMES = ("grid", "frame", "list", "table", "small", "note", "center", "centre", "right", "indent",
               "styled")                            # what ::: can say without a style
WORDS_LOOK = r'\{\s*style\s*=\s*"(?P<look>[^"\n]*)"\s*\}'        # [words]{style="color: red"}
NAMED_WORDS = re.compile(r"(?P<words>\[[^\]\n]+\])(?:\{\s*(?P<names>(?:\.[^\s{}.]+\s*)+)\}"
                         rf"|{WORDS_LOOK})")
NAMED_BLOCK = re.compile(r"^(?P<start>(?:[ \t]*>)*[ \t]*:::+[ \t]*)(?:\{\s*\.(?P<braced>[^\s{}]+)\s*\}"
                         r"|(?P<name>[^\s{}]+))(?P<more>[^\n]*)$", re.MULTILINE)


def with_styles(text: str, sheet: Sheet, problems: list[str]) -> str:
    """The note with each of its own styles where it uses them: [words]{.key} becomes
    [words]{style="color: red"}, and "::: theorem" becomes "::: styled theorem", which the
    parser reads. Names nobody knows are put in problems, if the note has a style at all."""
    def words(found: re.Match[str]) -> str:
        if found["look"] is not None:
            look, wrong = read_look(found["look"])
            problems.extend(f'{found["words"]}{{style=...}}: {what}' for _, what in wrong)
        else:
            names = [name[1:] for name in found["names"].split()]
            known = [mine for name in names if (mine := sheet.named(name)) is not None]
            if not known:
                if sheet.used and len(names) == 1 and names[0] not in (*BADGE_COLORS, "underline", "circle",
                                                                       "square", "diamond", "rounded", "box"):
                    problems.append(f'there is no style ".{names[0]}" for {found["words"]}')
                return found[0]
            look = Look()
            for mine in known:
                look = mine.over(look)
        only_boxes = [name for name in look.values if name not in WORDS and name not in TITLE]
        if only_boxes:
            problems.append(f'{found["words"]}: words can\'t have "{only_boxes[0]}", only a ::: block can')
        return f'{found["words"]}{{style="{look.only(WORDS).written()}"}}'

    def block(found: re.Match[str]) -> str:
        name = found["braced"] or found["name"]
        if sheet.named(name) is not None:
            return f"{found['start']}styled {name}{found['more']}"
        if sheet.used and name.lower() not in BLOCK_NAMES:
            problems.append(f'there is no style ".{name}" for "::: {name}"')
        return found[0]

    if sheet.used or 'style' in text:
        text = NAMED_WORDS.sub(words, text)
    return NAMED_BLOCK.sub(block, text) if sheet.used and ":::" in text else text


def title_of(look: Look, words: str, number: int) -> str:
    """What is at the top of a "::: theorem Pythagoras" block: "Theorem 2 (Pythagoras)", if its
    style says title: "Theorem {number}"."""
    title = look.get("title").replace("{number}", str(number))
    return f"{title} ({words})" if title and words else title or words
