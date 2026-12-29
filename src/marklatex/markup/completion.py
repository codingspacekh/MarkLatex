"""Suggestions while typing: what could come next, where the cursor is.

suggest() looks at the text before the cursor to see where it is: in the note's
settings at the top, in a ```plot drawing, in a ```variation table, in a formula,
or in plain Markdown. Then it lists what fits there and starts with what has been
typed: \\fr -> \\frac{}{} ..., cur -> curve: ..., ::: f -> ::: frame, /ta -> a table.

If nothing starts with it, what has it inside its name or in the words about it is listed:
\\integral -> \\int, \\matrix -> \\begin{pmatrix}. LaTeX the note uses already comes first.

What can be listed is in completion_lists.py; what the note itself has (the names \\ref can
point at, its sources, its own commands) is found by note_words.py.

Like the formatting commands (format.py), it is plain Python: it gets the text and
the cursor's place, and gives back a Change, so it is tested with plain strings and
the editor (views/editor.py) only has to show the list.
"""
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace

from marklatex.markup import list_looks, note_words, plot
from marklatex.markup.completion_lists import (
    ALERTS,
    COLOURS,
    CURSOR,
    DIVS,
    EQUATION_COMMANDS,
    FENCES,
    FILLS,
    ICON_CHOICES,
    LOOKS,
    MARGIN_WORDS,
    MATH_COMMANDS,
    MATH_ENVIRONMENTS,
    PLOT_LINES,
    PLOT_PHRASES,
    PLOT_WORDS,
    SETTINGS_BLOCK,
    SNIPPETS,
    SOURCES,
    TEXT_COMMANDS,
    TEXT_ENVIRONMENTS,
    UNIT_NAMES,
    VARIATION_LINES,
    Suggestion,
    environment,
)
from marklatex.markup.format import Change
from marklatex.markup.front_matter import FONT_SETTINGS, FRONT_MATTER, HEADER_SETTINGS, NOTE_SETTINGS
from marklatex.markup.note_words import Nearby
from marklatex.markup.parser import MATH_FENCES, TABLE_LINES, ends_fence, is_fence
from marklatex.markup.shapes import BOX, SHAPES
from marklatex.markup.style_suggestions import Choice, app_first, font_use, in_look, in_sheet
from marklatex.markup.styles import Known

MOST = 30                                                  # at most this many in the list
MOST_FONTS = 90                                            # ... of fonts: all the app's own
LOOSE = 3                                                  # letters typed, to look inside the names too


@dataclass(frozen=True)
class Found:
    start: int                 # the typed words to replace: text[start:end]
    end: int
    items: list[Suggestion]


def accept(found: Found, item: Suggestion) -> Change:
    """The Change that puts the suggestion in place of what was typed."""
    words = item.text.replace(CURSOR, "")
    at = item.text.find(CURSOR)
    cursor = found.start + (at if at >= 0 else len(words))
    return Change(found.start, found.end, words, (cursor, cursor))


def stops(found: Found, item: Suggestion) -> list[int]:
    """Where Tab goes next once the suggestion is in: its other CURSORs, each empty { } or ""
    after the first, and its end. (Places in the new text; none if it has no CURSOR.)"""
    first, *others = item.text.split(CURSOR)
    if not others:
        return []
    words = item.text.replace(CURSOR, "")
    places, at = {len(words)}, len(first)
    for part in others[:-1]:
        at += len(part)
        places.add(at)
    places |= {empty.start() + 1 for empty in re.finditer(r'\{\}|""', words) if empty.start() >= len(first)}
    return [found.start + place for place in sorted(places) if place > len(first)]


# ---------------------------------------------------------------- where the cursor is

SETTING_LINE = re.compile(r"^[ \t]*[\w-]+[ \t]*:.*$|^[ \t]*$")    # (as front_matter reads them)
CODE_FENCES = ("plot", "variation", "style", "bibtex")       # the ones there is help in
MATH_OPENERS = tuple(opener for opener, _ in MATH_FENCES) + tuple(closer for _, closer in MATH_FENCES)
WORD_BEFORE = re.compile(r"[\w'-]*$")


def where(text: str, offset: int) -> tuple[str, str]:
    """(place, the line so far): place is "settings", "plot", "variation", "style", "bibtex",
    "code", "math" or "text"."""
    before = text[:offset]
    lines = before.split("\n")
    line = lines[-1]
    if lines[0].strip() == "---" and len(lines) > 1 and all(SETTING_LINE.match(row) for row in lines[1:-1]):
        return "settings", line                          # (a --- rule with words under it isn't)
    fence, opening, math = "", "", False
    for row in lines[:-1]:
        if fence:
            fence, opening = ("", "") if ends_fence(row, opening) else (fence, opening)
        elif is_fence(row):
            fence, opening = (row.strip().strip("`").split() or ["code"])[0], row
        elif row.strip().startswith(MATH_OPENERS) and not closed_on_line(row):
            math = not math                                # $$ on its own line opens or closes
    if fence:
        return (fence if fence in CODE_FENCES else "code"), line
    if math or odd_dollars(line):
        return "math", line
    if re.sub(r"^ {0,3}`{3,}", "", line).count("`") % 2:     # `code` in a sentence
        return "code", line
    return "text", line


def closed_on_line(row: str) -> bool:
    """$$x^2$$ opens and closes on one line."""
    words = row.strip()
    return (words.startswith("$$") and words.endswith("$$") and len(words) > 4) or \
        (words.startswith(r"\[") and words.endswith(r"\]"))


def odd_dollars(line: str) -> bool:
    """True if the cursor is inside $...$ on this line: an odd number of $ before it."""
    line = re.sub(r"`[^`]*`", "", line)                    # (a `$` in code isn't one)
    if len(re.findall(r"(?<!\\)\$", line.replace("$$", ""))) % 2 == 1:
        return True
    return line.count("$$") % 2 == 1 or line.rfind(r"\(") > line.rfind(r"\)")     # $$x, \(x


# ---------------------------------------------------------------- the suggestions

def asks_for_more(item: Suggestion) -> bool:
    """True if the cursor is left where something else goes, \\ref{ } or font: , and not before
    words that are there to be changed."""
    _, cursor, after = item.text.partition(CURSOR)
    return bool(cursor) and not after[:1].isalnum()


def suggest(text: str, offset: int, forced: bool = False, fonts: tuple[str, ...] = (),
            known: Callable[[], Known] = Known, sheet: bool = False,
            nearby: Callable[[], Nearby] = Nearby) -> Found | None:
    """What could go at the cursor, or None. Without forced (Ctrl+Space), something
    must have been typed first, so the list doesn't pop up all the time. fonts are
    the names of the fonts the computer has, for font: and {font="..."}. known() gives the
    styles there are, and nearby() the notes and pictures: they are only asked where one could
    go. sheet: the text is a style file's."""
    if sheet:                                              # a style file: all of it is a style
        return style_found(in_sheet(text[:offset], fonts), offset, forced)
    place, line = where(text, offset)
    if place == "code":
        return None
    if place == "settings":
        listed = setting_suggestions(line, offset, forced, fonts, known, text, nearby)
    elif place == "style":
        inside = text[:offset].rpartition("```style")[2].partition("\n")[2]
        listed = style_found(in_sheet(inside, fonts), offset, forced)
    elif place == "bibtex":
        kind = re.fullmatch(r"\s*(@\w*)", line)
        listed = found(offset - len(kind[1]), offset, kind[1], SOURCES, True) if kind else None
    elif place == "variation":
        typed = line.lstrip()
        listed = None if ":" in line else \
            found(offset - len(typed), offset, typed, VARIATION_LINES, forced or bool(typed))
    elif (asked := named_suggestions(line, offset, text, nearby)) is not None:
        listed = asked[0]
    elif command := re.search(r"\\[a-zA-Z]*(?:\{[a-zA-Z]*|[(\[])?$", line):    # \fr -> \frac{}{}
        listed = command_suggestions(command[0], place, line, offset, forced, text)
    elif place == "plot":
        listed = plot_suggestions(line, offset, forced)
    else:
        listed = markdown_suggestions(line, offset, forced, fonts, known)
        if listed is None and place == "text":
            listed = text_suggestions(line, offset, forced, text, nearby)
    return None if listed is None else over_the_end(listed, text)


def over_the_end(listed: Found, text: str) -> Found:
    """\\ref{la|}: the } a suggestion ends with is there already, so it is written over."""
    ends = {end_of_its_own(item.text) for item in listed.items}
    end = ends.pop()
    if ends or not end or not text.startswith(end, listed.end):
        return listed
    return replace(listed, end=listed.end + len(end))


def end_of_its_own(words: str) -> str:
    """The bracket at the end of a suggestion that closes one typed before it: laws} -> }."""
    words = words.replace(CURSOR, "")
    if words.endswith('"}') and words.count('"') % 2:
        return '"}'
    for end, opener in (("]]", "["), ("}", "{"), (")", "("), ("]", "[")):
        if words.endswith(end) and words.count(end[0]) > words.count(opener):
            return end
    return ""


REFERENCE = re.compile(r"\\(?:eqref|ref|pageref|autoref|cref|Cref|nameref)\*?\{(?:[^{}]*,\s*)?([^{},]*)$")
CITATION = re.compile(r"\\(?:cite[a-z]*|Cite[tp]|parencite|textcite|autocite|footcite|nocite)\*?"
                      r"(?:\[[^\]]*\]){0,2}\{(?:[^{}]*,\s*)?([^{},]*)$"
                      r"|\[(?:[^\[\]]*[\s;])?@([\w:.\-/+]*)$")
OTHER_NOTE = re.compile(r"!?\[\[([^\[\]\n]*)$|^\s*\\(?:input|include)\{([^{}]*)$")
PICTURE = re.compile(r"!\[[^\]]*\]\(([^()\s]*)$|\\includegraphics(?:\[[^\]]*\])?\{([^{}]*)$")
COLOUR = re.compile(r"\\(?:textcolor|color|colorbox|cellcolor|rowcolor)\{([a-zA-Z]*)$"
                    r"|\]\{(?:[^{}]*\s)?colou?r\s*=\s*\"?([a-zA-Z]*)$")
UNIT = re.compile(r"\\(?:SI|qty|SIrange|qtyrange|si|unit)\s*(?:\{[^{}]*\})*\{[^{}]*?(\\[a-zA-Z]*)$")
BIB_FILE = re.compile(r"\\bibliography\{(?:[^{}]*,\s*)?([^{},]*)$")


def named_suggestions(line: str, offset: int, text: str, nearby: Callable[[], Nearby]
                      ) -> tuple[Found | None] | None:
    """Inside \\ref{ }, \\cite{ }, [[ ]], ![](  ): the names that can go there. None if the
    cursor isn't in one; (None,) if it is, but no name fits."""
    def those(typed: str, names: Iterable[tuple[str, str]], end: str) -> tuple[Found | None]:
        choices = [Suggestion(name, name + end, detail) for name, detail in names]
        return (found(offset - len(typed), offset, typed, choices, True, least=1),)

    if at := REFERENCE.search(line):
        return those(at[1], note_words.labels(text).items(), "}")
    if at := CITATION.search(line):
        return those(at[1] or at[2] or "", note_words.sources(text, nearby()).items(),
                     "}" if at[2] is None else "]")
    if at := OTHER_NOTE.search(line):
        return those(at[1] or at[2] or "", ((name, "a note") for name in nearby().notes),
                     "]]" if at[2] is None else "}")
    if at := PICTURE.search(line):
        fits = [name for name in nearby().pictures if not re.search(r"[\s()]", name)]
        return those(at[1] or at[2] or "", ((name, "") for name in fits), ")" if at[2] is None else "}")
    if at := COLOUR.search(line):
        return those(at[1] or at[2] or "", ((name, "") for name in COLOURS), "}")
    if at := UNIT.search(line):
        return (found(offset - len(at[1]), offset, at[1], UNIT_NAMES, True),)
    if at := BIB_FILE.search(line):
        return those(at[1], ((name.removesuffix(".bib"), name) for name in nearby().sources), "}")
    return None


def command_suggestions(typed: str, place: str, line: str, offset: int, forced: bool, text: str
                        ) -> Found | None:
    """After a \\: LaTeX's commands, and the note's own. In plain words, one for formulas goes in
    with its $ $ round it: \\alpha -> $\\alpha$."""
    if re.search(r"\\(?:(?:re|provide)?(?:new)?command\*?\s*\{?|def\s*)$", line[:-len(typed)]):
        return None                                        # \newcommand{\mine: a name being made up
    if re.search(r"\\\\$", line) and typed == "\\":         # \\ ends a line: not a command
        return None
    own = [Suggestion("\\" + name, "\\" + name + (f"{{{CURSOR}}}" + "{}" * (count - 1) if count else ""),
                      "your own command") for name, count in note_words.own_commands(text).items()]
    maths = MATH_COMMANDS + MATH_ENVIRONMENTS
    if place == "text":
        own += [environment(name, CURSOR, "a box of your own") for name in note_words.own_boxes(text)]
        words = TEXT_COMMANDS + TEXT_ENVIRONMENTS
        named = {item.label for item in words}
        if not re.search(r"\\(?:newcommand|renewcommand|def)", line):       # (its $ $ are for later)
            maths = [replace(item, text=f"${item.text}$") for item in maths]
        choices = own + words + [item for item in maths if item.label not in named]
    else:
        choices = own + maths + (EQUATION_COMMANDS if place == "math" else [])
    if name := note_words.open_environment(text, offset):
        choices.insert(0, Suggestion(rf"\end{{{name}}}", rf"\end{{{name}}}", "its end"))
    listed = found(offset - len(typed), offset, typed, choices, forced or len(typed) > 1, len(choices))
    if listed is None:
        return None

    def order(item: Suggestion) -> tuple[bool, int]:       # all typed, then the most used in the note
        used = len(re.findall(re.escape(item.label) + r"(?![a-zA-Z])", text))
        return item.label != typed, -used
    return replace(listed, items=sorted(listed.items, key=order)[:MOST])


def style_found(asked: tuple[str, list[Choice]], offset: int, forced: bool) -> Found | None:
    """What style_suggestions.py found, for the list."""
    typed, choices = asked
    return found(offset - len(typed), offset, typed, [Suggestion(*choice) for choice in choices],
                 forced or bool(typed), MOST_FONTS)


def found(start: int, end: int, typed: str, choices: list[Suggestion], show: bool,
          most: int = MOST, least: int = LOOSE) -> Found | None:
    """The choices that start with what was typed (in that case first, then any case); or, if
    none does, those with it inside their name or at the start of a word about them."""
    if not show:
        return None
    exact = [item for item in choices if item.label.startswith(typed)]
    loose = [item for item in choices if item not in exact and item.label.lower().startswith(typed.lower())]
    items = (exact + loose)[:most] or inside(typed, choices, least)[:most]
    if not items or (len(items) == 1 and items[0].text.replace(CURSOR, "") == typed):
        return None                                        # nothing, or just what is there
    return Found(start, end, items)


def inside(typed: str, choices: list[Suggestion], least: int) -> list[Suggestion]:
    """With at least this many letters typed: \\matrix -> \\begin{pmatrix}; \\integral -> \\int
    (its detail says "integral")."""
    word = re.sub(r"^\W+", "", typed).lower()
    if len(word) < least:
        return []
    about = re.compile(r"\b" + re.escape(word), re.IGNORECASE)
    named = [item for item in choices if word in item.label.lower()]
    return named + [item for item in choices if item not in named and about.search(item.detail)]


def setting_suggestions(line: str, offset: int, forced: bool, fonts: tuple[str, ...] = (),
                        known: Callable[[], Known] = Known, text: str = "",
                        nearby: Callable[[], Nearby] = Nearby) -> Found | None:
    """In the settings at the top: a setting's name (not one that is set already), or one of
    its values."""
    name, colon, value = line.partition(":")
    if not colon:
        typed = line.strip()
        block = text[:text.find("\n---", 3) if "\n---" in text[3:] else offset]
        others = set(re.findall(r"^[ \t]*([\w-]+)[ \t]*:", block, re.MULTILINE))
        choices = [Suggestion(key, f"{key}: {CURSOR}", setting.help) for key, setting in NOTE_SETTINGS.items()
                   if key not in others]
        return found(offset - len(typed), offset, typed, choices, forced or bool(typed))
    name = name.strip().lower()
    if name in HEADER_SETTINGS and (at := re.search(r"\{[\w-]*$", value)):      # footer: Page {pa
        return found(offset - len(at[0]), offset, at[0], MARGIN_WORDS, True)
    setting = NOTE_SETTINGS.get(name)
    values = setting.values.split() if setting else []
    typed = value.lstrip()
    if name in FONT_SETTINGS:
        values = app_first(fonts, name == "khmer-font")
    elif name in ("logo", "watermark"):
        values = list(nearby().pictures)
    elif name == "bibliography":
        values, typed = list(nearby().sources), value.rpartition(",")[2].lstrip()
    elif name == "style":                                  # style: school, ex
        values, typed = list(known().files), value.rpartition(",")[2].lstrip()
    choices = [Suggestion(word, word, font_use(word)) for word in values]
    return found(offset - len(typed), offset, typed, choices, forced or bool(typed), MOST_FONTS)


def plot_suggestions(line: str, offset: int, forced: bool) -> Found | None:
    """In a ```plot block: a kind of line at its start, then the words after it."""
    kind, colon, rest = line.partition(":")
    if not colon:
        typed = line.lstrip()
        if "=" in typed:                                   # A = (1, 2): a named point
            return None
        choices = [Suggestion(name, start, start.partition(":")[2].replace(CURSOR, "").strip()[:28])
                   for name, start in PLOT_LINES.items()]
        return found(offset - len(typed), offset, typed, choices, forced or bool(typed))
    last = re.split(r",\s*|:\s*", line)[-1]               # the part being written now
    word = WORD_BEFORE.search(last)
    typed = word[0] if word and not last.endswith(" ") else ""
    if '"' in last.replace('""', "") and last.count('"') % 2:   # inside "words": nothing
        return None
    choices = [Suggestion(word, word) for word in PLOT_WORDS]
    choices += [Suggestion(name, start) for name, start in PLOT_PHRASES.items()]
    whole = last.lstrip()                                  # "x fr" -> x from (two words)
    if " " in whole and (two := found(offset - len(whole), offset, whole, choices, True)) is not None:
        return two
    if typed != last.strip() and not forced:              # else only at the start of a part
        return None
    return found(offset - len(typed), offset, typed, choices, forced or bool(typed))


def markdown_suggestions(line: str, offset: int, forced: bool, fonts: tuple[str, ...] = (),
                         known: Callable[[], Known] = Known) -> Found | None:
    """```plot, ::: frame, > [!NOTE], ## Title {.band}, [words]{font="Moul"}, {fill}."""
    if family := re.search(r'\]\{\s*font\s*=\s*"([^"}]*)$', line):    # [words]{font="Mo
        choices = [Suggestion(name, f'{name}"}}', font_use(name)) for name in app_first(fonts, False)]
        return found(offset - len(family[1]), offset, family[1], choices, True, MOST_FONTS)
    if look := re.search(r'\]\{\s*style\s*=\s*"([^"}]*)$', line):     # [words]{style="col
        return style_found(in_look(look[1], "words", fonts), offset, True)
    if name := re.search(r"(?:^|[\s(\[*])(:[a-z-]*)$", line):    # :boo -> :book:
        return found(offset - len(name[1]), offset, name[1], ICON_CHOICES, forced or len(name[1]) > 1,
                     MOST_FONTS)
    if brace := re.search(r"!\[[^\]]*\]\([^)\s]+\)\{([a-z]*)$", line):    # ![cat](cat.png){
        return found(offset - len(brace[1]), offset, brace[1],
                     [Suggestion("width", "width=‸%}", "how wide it is: 45% of the text, 4cm")], True)
    if brace := re.search(r"(?:^|[^\\\w])\[[^\[\]]*\]\{([a-z]*)$", line):    # [words]{ (not \sqrt[3]{)
        return found(offset - len(brace[1]), offset, brace[1],
                     [Suggestion("font", 'font="‸"}', "these words in another font"),
                      Suggestion("style", 'style="‸"}', "how these words look: color: red; bold: yes"),
                      Suggestion("color", "color=‸}", "these words in a colour"),
                      Suggestion("underline", ".underline}", "a line under them")], True)
    if fence := re.fullmatch(r" {0,3}```(\w*)", line):
        return found(offset - len(fence[1]), offset, fence[1], FENCES, forced or bool(fence[1]))
    if div := re.fullmatch(r"\s*:::+\s*([^\s{}]*)", line):
        own = [Suggestion(name, f"{name} ‸\n\n:::", "a style of your own") for name in known().names]
        return found(offset - len(div[1]), offset, div[1], own + DIVS, forced or bool(div[1]))
    if frame := re.fullmatch(r"\s*:::+\s*frame\s+(\w*)", line):
        colours = [Suggestion(colour, colour) for colour in [*COLOURS, "plain"]]
        return found(offset - len(frame[1]), offset, frame[1], colours, True)
    if said := re.fullmatch(r"\s*:::+\s*(list|table)\s+(?:[\w-]+\s+)*([\w-]*)", line):
        words = [*list_looks.LOOKS, *COLOURS, *list_looks.BULLET_NAMES] if said[1] == "list" else TABLE_LINES
        choices = [Suggestion(word, word) for word in words if word[0].isalpha()]
        return found(offset - len(said[2]), offset, said[2], choices, True)
    if shaped := re.search(r"(?<!^)\]\{(?:[^{}]*\s)?\.([^\s{}.]*)$", line):  # [1]{.cir, [EASY]{.gr
        looks = (*known().names, *SHAPES, BOX, "solid", "outline", *COLOURS, "underline")
        choices = [Suggestion(look, look) for look in looks]
        return found(offset - len(shaped[1]), offset, shaped[1], choices, True)
    if alert := re.fullmatch(r"\s*>\s*\[!(\w*)", line):
        return found(offset - len(alert[1]), offset, alert[1], ALERTS, True)
    if look := re.search(r"^#{1,6}\s.*\{[^}]*\.([^\s{}.]*)$", line):
        own = [Suggestion(name, name, "a style of your own") for name in known().names]
        return found(offset - len(look[1]), offset, look[1], own + LOOKS, True)
    if mark := re.search(r"^#{1,6}\s.*\s\{([#-]?)$", line):        # ## Title {
        return found(offset - len(mark[1]), offset, mark[1],
                     [Suggestion("#name", f"#{CURSOR}}}", "a name, for \\ref"),
                      Suggestion("-", "-}", "no number"),
                      *(Suggestion(f".{look.label}", f".{look.label}}}", "its look")
                        for look in LOOKS)], True)
    if fill := re.search(r"(?<!\])\{([fsvn][a-z]*)$", line):       # Name: {fi, {sp
        return found(offset - len(fill[1]), offset, fill[1], FILLS, True)
    return None


def text_suggestions(line: str, offset: int, forced: bool, text: str, nearby: Callable[[], Nearby]
                     ) -> Found | None:
    """In plain words: /table and the other snippets, --- on the first line, [^1], #tag, @source;
    and, when asked, the note's own words."""
    if (slash := re.fullmatch(r"(\s*)(/\w*)", line)) is not None:
        choices = [replace(item, text=item.text.replace("\n", "\n" + slash[1])) for item in SNIPPETS]
        return found(offset - len(slash[2]), offset, slash[2], choices, True, len(choices))
    if text[:offset] == "---" and FRONT_MATTER.match(text) is None:
        return Found(0, offset, [SETTINGS_BLOCK])
    if (mark := re.search(r"\[\^([^\]\s]*)$", line)) is not None:
        written, waiting = note_words.footnotes(text[:offset - len(mark[0])] + text[offset:])
        if mark.start() == 0:                              # at a line's start: the words of one
            choices = [Suggestion(name, f"{name}]: {CURSOR}", "its words") for name in waiting]
        else:
            number = next(n for n in range(1, len(written + waiting) + 2) if str(n) not in written + waiting)
            choices = [Suggestion(str(number), f"{number}]", "a new footnote")]
            choices += [Suggestion(name, f"{name}]", "") for name in written]
        return found(offset - len(mark[1]), offset, mark[1], choices, True)
    if (tag := re.search(r"(?:^|\s)#([^\W\d_][\w-]*)$", line)) is not None:
        choices = [Suggestion(name, name, "a tag") for name in nearby().tags]
        return found(offset - len(tag[1]), offset, tag[1], choices, True)
    if (source := re.search(r"(?<![\w@\\\[/])@([A-Za-z][\w:.\-/+]*)$", line)) is not None:
        choices = [Suggestion(*pair) for pair in
                   ((key, key, words) for key, words in note_words.sources(text, nearby()).items())]
        return found(offset - len(source[1]), offset, source[1], choices, True)
    word = WORD_BEFORE.search(line)
    if forced and word is not None and len(word[0]) > 1:   # Ctrl+Space: a word written before
        words = re.findall(r"[^\W\d_][\w'-]{3,}", text[:offset - len(word[0])] + " " + text[offset:])
        often = sorted(dict.fromkeys(words), key=lambda each: -words.count(each)) if len(words) < 5000 \
            else list(dict.fromkeys(words))
        choices = [Suggestion(each, each) for each in often]
        return found(offset - len(word[0]), offset, word[0], choices, True)
    return None
