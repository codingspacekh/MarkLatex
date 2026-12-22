"""Suggestions inside a style (a ```style block, or [words]{style="..."}): what can be styled,
what can be said about it, and the values it can have. completion.py asks, and shows them.

It all comes from the tables styles.py reads a style with, so what is suggested can be read.
"""
import re

from marklatex.assets import ENGLISH, KHMER, KHMER_TEXT, KHMER_TITLES
from marklatex.markup import list_looks
from marklatex.markup.alerts import BADGE_COLORS
from marklatex.markup.front_matter import PAPERS
from marklatex.markup.icons import NAMES
from marklatex.markup.page_border import KINDS as KINDS_OF_BORDER
from marklatex.markup.styles import EXAMPLES, KINDS, LINE_STYLES, SELECTORS, WORDS, selector_of

CURSOR = "‸"                                               # (as in completion.py)
Choice = tuple[str, str, str]                              # what the list shows, what goes in, a few words
COLOURS = [name for name in BADGE_COLORS if name != "grey"]
FONT_USES = {**{name: "Khmer, for text" for name in (KHMER, *KHMER_TEXT)},
             **{name: "Khmer, for titles" for name in KHMER_TITLES}}
ENGLISH_USES = {name: use for use, names in ENGLISH.items() for name in names}
STARTS = {"share": ["50%", "70%", "90%"], "angle": ["0", "30", "45", "90"],
          "opacity": ["5%", "10%", "15%", "20%", "30%"]}
HELP = {"font": "a font's name",
        "khmer-font": "for its Khmer letters: Moul", "words": '"left | centre | right"',
        "title": '"Theorem {number}"'}


def font_use(name: str) -> str:
    """What one of the app's fonts is good for: "punchy", "Khmer, for titles"."""
    return ENGLISH_USES.get(name) or FONT_USES.get(name, "")


def app_first(fonts: tuple[str, ...], khmer: bool) -> list[str]:
    """The fonts, the app's own before the computer's: the English ones by what they are good
    for, then the Khmer ones; or, for khmer-font:, the Khmer ones only."""
    ours = [name for name in (*(() if khmer else ENGLISH_USES), *FONT_USES) if name in fonts]
    return ours + [name for name in fonts if name not in ours]


def in_sheet(before: str, fonts: tuple[str, ...]) -> tuple[str, list[Choice]]:
    """before: the style's text up to the cursor. (What was typed of the next word, what it
    can be): something to style, or after its { what can be said about it."""
    before = re.sub(r"/\*.*?(?:\*/|\Z)", "", before, flags=re.DOTALL)
    quiet = re.sub(r'"[^"\n]*"', lambda found: "_" * len(found[0]), before)    # ({page} in a title)
    opened = quiet.rfind("{")
    if opened > quiet.rfind("}"):
        names = before[:opened].rpartition("}")[2].strip().split("\n")[-1]
        return in_look(before[opened + 1:], selector_of(names.split(",")[-1]) or ".", fonts)
    typed = re.split(r"[,\n}]", before)[-1].lstrip()
    return typed, [(name, f"{name} {{ {CURSOR} }}", KINDS[name]) for name in SELECTORS if name != "."]


def in_look(before: str, selector: str, fonts: tuple[str, ...]) -> tuple[str, list[Choice]]:
    """The same, inside the { } of selector (or "words": of [words]{style="..."}): a property's
    name, or one of its values."""
    allowed = WORDS if selector == "words" else SELECTORS["." if selector.startswith(".") else selector]
    last = re.split(r"[;\n]", before)[-1]
    name, colon, value = last.partition(":")
    if colon:
        name = name.strip().lower()
        kind = allowed.get(name) or ("border" if name == "border" else "")
        return value.lstrip(), [(word, word, font_use(word)) for word in values(kind, name, fonts)]
    names = dict(allowed)
    for group, kind in (("border", "border"), ("padding", "length")):
        if f"{group}-top" in allowed:                      # (border: before border-top:)
            names = {group: kind, **names}
    return last.lstrip(), [(name, f"{name}: {CURSOR}", HELP.get(name) or EXAMPLES.get(kind)
                            or ", ".join(kind.split())) for name, kind in names.items()]


def values(kind: str, name: str, fonts: tuple[str, ...]) -> list[str]:
    """What a property can be: every value if there are few, else some to start from."""
    if kind == "colour":
        pale = "background" in name or name == "stripe"
        behind = [f"pale {colour}" for colour in COLOURS] if pale else []
        return [*COLOURS, "black", "white", *behind, "none"]
    if kind == "border":
        return [f"1 {style}" for style in LINE_STYLES] + ["none"]
    if kind == "marker":
        return [word for word in (*list_looks.LOOKS, "bold", *list_looks.BULLET_NAMES, *COLOURS)
                if word[0].isalpha()]
    if kind == "page-border":
        return [*KINDS_OF_BORDER, "none"]
    if kind == "icon":
        return NAMES
    if kind == "paper":
        return list(PAPERS)
    if kind in STARTS:
        return STARTS[kind]
    if kind == "yes":
        return ["yes", "no"]
    if kind == "font":
        return app_first(fonts, name == "khmer-font")
    return [] if kind in EXAMPLES or kind == "words" else kind.split()
