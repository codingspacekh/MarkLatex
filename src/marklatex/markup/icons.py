"""Icons by name, :book: or :warning:, and which letters are emoji.

An icon is a letter of the app's own font MarkLatex Icons (assets/icons, made by
tools/make_icon_font.py from the free Phosphor icons), so it has the colour and the size of the
words it is in: [:star:]{color="orange"}. with_icons() puts the letters in place of the names,
before a note's words are taken apart (parser.parse_inline); each output then only has to draw
those letters in that font.

An emoji is a letter of the computer's; the PDF and LaTeX, which have no colours for letters,
draw it with the font Twemoji.
"""
import re

FAMILY = "MarkLatex Icons"
FIRST = 0xF400                                             # the first icon's letter (one only fonts use)

# What there is, by what it is about: each icon's name, then other names for it.
GROUPS: dict[str, dict[str, str]] = {
    "School": {
        "book": "", "book-open": "read", "books": "library", "notebook": "", "pencil": "write exercise",
        "pen": "", "eraser": "", "ruler": "", "pencil-ruler": "geometry", "backpack": "bag",
        "graduation-cap": "cap graduate", "student": "", "teacher": "", "chalkboard": "board",
        "exam": "test paper", "certificate": "", "medal": "", "trophy": "win", "lightbulb": "idea bulb hint",
        "note": "", "clipboard": "", "folder": "", "file": "document", "newspaper": "", "puzzle": "",
        "target": "goal", "brain": "think"},
    "Marks": {
        "check": "tick yes", "check-circle": "correct", "check-square": "done", "x": "cross no",
        "x-circle": "wrong", "warning": "caution", "info": "", "question": "help", "question-mark": "",
        "exclamation": "important", "star": "", "heart": "love", "flag": "", "bookmark": "", "pin": "",
        "quotes": "quote", "seal": "", "thumbs-up": "good like", "thumbs-down": "bad", "lightning": "energy",
        "fire": "hot", "sparkle": "new", "crown": "", "bell": "", "prohibit": "forbidden stop", "plus": "",
        "minus": "", "plus-circle": "add", "hand": "", "point": "", "eye": "look"},
    "Time": {"clock": "time", "alarm": "", "timer": "", "hourglass": "wait", "calendar": "date"},
    "Maths": {
        "calculator": "", "maths": "math", "function": "", "sigma": "sum", "pi": "", "infinity": "",
        "percent": "", "divide": "", "plus-minus": "", "root": "", "angle": "", "triangle": "", "square": "",
        "circle": "", "cube": "", "cylinder": "", "sphere": "", "shapes": "", "compass-tool": "",
        "chart-bar": "chart", "chart-line": "graph", "chart-pie": "", "chart-scatter": "", "dice": "chance",
        "coins": "", "scales": "balance"},
    "Science": {
        "flask": "chemistry", "test-tube": "", "atom": "physics", "microscope": "biology", "magnet": "",
        "dna": "", "thermometer": "temperature", "planet": "space", "rocket": "", "battery": "", "plug": "",
        "gauge": "", "gear": "settings", "wave": "", "radioactive": "", "biohazard": "", "virus": "",
        "bone": "", "ear": "", "heartbeat": "health", "pill": "", "drop": "water", "leaf": "", "plant": "",
        "tree": "", "flower": "", "fish": "", "bird": "", "mountains": "", "sun": "", "moon": "", "cloud": "",
        "rain": "", "snowflake": "cold", "wind": "", "waves": "sea", "recycle": ""},
    "People and places": {
        "person": "user", "people": "users group", "smile": "happy", "sad": "", "handshake": "", "clap": "",
        "home": "house", "building": "", "bank": "", "hospital": "", "factory": "", "farm": "",
        "globe": "world earth", "map": "", "map-pin": "place", "compass": ""},
    "Talk and media": {
        "chat": "speak", "speaker": "listen sound", "microphone": "", "megaphone": "", "phone": "",
        "envelope": "mail", "music": "", "video": "", "camera": "", "picture": "image", "film": "",
        "headphones": "", "play": ""},
    "Computers": {
        "computer": "", "laptop": "", "mobile": "", "printer": "", "keyboard": "", "mouse": "", "code": "",
        "database": "", "chip": "", "robot": "", "wifi": "", "link": "web", "lock": "", "key": "",
        "download": "", "upload": "", "search": "find"},
    "Things": {
        "scissors": "cut", "paperclip": "", "palette": "art", "brush": "", "hammer": "", "wrench": "tool",
        "money": "", "cart": "shop", "gift": "", "package": "", "tag": "", "umbrella": "", "car": "",
        "bus": "", "bicycle": "bike", "airplane": "plane", "train": "", "boat": "", "ball": "sport football",
        "food": "", "cake": "", "coffee": "break"},
    "Arrows": {
        "arrow-right": "next", "arrow-left": "back", "arrow-up": "", "arrow-down": "",
        "arrow-circle-right": "", "repeat": "again"},
}
NAMES = [name for group in GROUPS.values() for name in group]
LETTERS = {name: chr(FIRST + number) for number, name in enumerate(NAMES)}
OTHER_NAMES = {other: name for group in GROUPS.values() for name, others in group.items()
               for other in others.split()}
NAME_OF = {letter: name for name, letter in LETTERS.items()}
ICON = re.compile(f"[{chr(FIRST)}-{chr(FIRST + len(NAMES) - 1)}]")
ICON_NAME = r"(?<![\w:]):(?P<icon>[a-z][a-z-]*):(?![\w:])"
# :book:, but not in `code`, a formula, \:book:, a link's address or {what is said about words}
NOT_THERE = r"`[^`]*`|\$[^\s$](?:[^$\n]*[^\s\\$])?\$(?!\d)|\\\(.*?\\\)|\\.|\]\([^)\s]*\)|\{[^{}\n]*\}|https?://\S+"
FIND = re.compile(rf"(?:{NOT_THERE})|{ICON_NAME}", re.DOTALL)


def icon(name: str) -> str:
    """ "book" (or ":book:", or another name it has) -> its letter; "" if there is none."""
    name = name.strip().strip(":").lower()
    return LETTERS.get(OTHER_NAMES.get(name, name), "")


def with_icons(text: str) -> str:
    """The text with each :book: as that icon's letter. A name that is no icon stays as it is."""
    if text.count(":") < 2:
        return text
    return FIND.sub(lambda found: (icon(found["icon"]) or found[0]) if found["icon"] else found[0], text)


def without_icons(text: str) -> str:
    """The words alone, for where no font can be chosen: a PDF's outline, a file's title."""
    return re.sub(ICON.pattern + " ?", "", text).rstrip() if ICON.search(text) else text


def read_icon(said: str) -> str | None:
    """A style's icon: a name, or any sign or emoji: ★. None for anything else."""
    said = said.strip()
    if icon(said):
        return said.strip(":").lower()
    sign = said and len(said) <= 12 and " " not in said and not any(letter.isalpha() for letter in said)
    return said if sign or EMOJI.fullmatch(said) else None


def icon_words(said: str, colour: str = "") -> str:
    """A style's icon as a note's words: ":book:", "★", or [:book:]{style="color: blue"}."""
    words = icon(said) or said
    return f'[{words}]{{style="color: {colour}"}}' if colour else words


# The letters that are shown in colour without being asked (Unicode's Emoji_Presentation), below
# U+1F000. The others there (☀ ✏ ⚠) are signs, unless U+FE0F follows.
COLOURED = "⌚⌛⏩-⏬⏰⏳◽◾☔☕♈-♓♿⚓⚡⚪⚫⚽⚾⛄⛅⛎⛔⛪⛲⛳⛵⛺⛽✅✊✋✨❌❎❓-❕❗➕-➗➰➿⬛⬜⭐⭕"
ONE = (rf"(?:[{COLOURED}](?!\uFE0E)\uFE0F?|[\U0001F000-\U0001FAFF](?!\uFE0E)\uFE0F?|[\u00A9-\u3299]\uFE0F)"
       "[\U0001F3FB-\U0001F3FF]?[\U000E0020-\U000E007F]*")
EMOJI = re.compile(r"[\U0001F1E6-\U0001F1FF]{2}|[0-9#*]\uFE0F?\u20E3|"
                   rf"{ONE}(?:\u200D(?:{ONE}|[\u2600-\u27BF]))*")
PICTURED = re.compile(rf"(?P<icon>{ICON.pattern})|(?P<emoji>{EMOJI.pattern})")
