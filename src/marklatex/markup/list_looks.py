"""How a note's lists look: its numbers in coloured shapes, and its bullets.

    ---
    list-numbers: I pink square, ក yellow diamond, ១ blue circle
    bullets: • –
    ---

list-numbers: for each kind of number (1 A a I i ក ១), a colour, a shape (shapes.py), bold, or
some of them; with no kind first, it is for them all. bullets: the bullet of a list, then of a
list in it ...: a sign or its name (dash, dot, star ...), with a colour if it has one: "– red".
"::: list blue circle" says the same for the lists inside it only.

A marker is then a bit of Markdown, like [IV]{.square .pink}, so whatever can show a note's
words can show it: shown_marker() gives an item's.
"""

from marklatex.markup.alerts import BADGE_COLORS, word_color
from marklatex.markup.icons import EMOJI, icon
from marklatex.markup.numbering import list_marker
from marklatex.markup.shapes import SHAPES

BULLETS = ["•", "◦", "▪"]                               # a list's bullet, one for each level
BULLET_NAMES = {"dot": "•", "ring": "◦", "block": "▪", "dash": "–", "star": "★", "arrow": "➤",
                "check": "✓", "triangle": "▸", "-": "–", "*": "•", "+": "+"}
KINDS = ("1", "A", "a", "I", "i", "ក", "១")
NUMBER = "\ue020"                                       # in a look: where the number goes
LOOKS = (*SHAPES, "solid", "outline")


def number_looks(text: str) -> dict[str, str]:
    """ "I pink square, 1 bold" -> {"I": "[№]{.pink .square}", "1": "**№.**"} (№: NUMBER)."""
    found: dict[str, str] = {}
    for part in text.split(","):
        words = part.split()
        if not words:
            continue
        kind = words[0].rstrip(".)")
        chosen = [kind] if kind in KINDS else list(KINDS)
        look = number_look([word.lower() for word in (words[1:] if kind in KINDS else words)])
        found.update({kind: look for kind in chosen})
    return {kind: look for kind, look in found.items() if look}


def is_colour(word: str) -> bool:
    return word in BADGE_COLORS or bool(word_color(word))


def number_look(words: list[str]) -> str:
    """ ["pink", "square"] -> "[№]{.square .pink}"; "" for nothing special."""
    colour = next((word for word in words if is_colour(word)), "")
    looks = [f".{word}" for word in words if word in LOOKS]
    if any(word in SHAPES for word in words):
        paint = [f".{colour}" if colour in BADGE_COLORS else f"color={colour}"] if colour else []
        return f"[{NUMBER}]{{{' '.join(looks + paint)}}}"
    look = f"**{NUMBER}.**" if "bold" in words else f"{NUMBER}." if colour else ""
    return f"[{look}]{{color={colour}}}" if colour else look


def bullet_looks(text: str) -> list[str]:
    """ "• red, –" -> ["[•]{color=red}", "–"], one for each level. The commas can be left out
    where a new sign starts the next one: "• –"."""
    found: list[str] = []
    for word in text.replace(",", " ").split():
        if is_colour(word.lower()):                     # its sign's colour (alone: for all of them)
            sign = found.pop() if found else BULLETS[0]
            found.append(f"[{sign}]{{color={word.lower()}}}")
        else:
            found.append(BULLET_NAMES.get(word.lower()) or bullet_icon(word) or word[:2])
    return found


def dress(blocks: list, settings: dict[str, str]) -> None:  # type: ignore[type-arg]
    """Give each list in a note's blocks the look its settings ask for."""
    numbers = number_looks(settings.get("list-numbers", ""))
    bullets = bullet_looks(settings.get("bullets", ""))
    if numbers or bullets:
        dress_lists(blocks, numbers, bullets)


def dress_lists(blocks: list, numbers: dict[str, str], bullets: list[str], level: int = 0) -> None:  # type: ignore[type-arg]
    """level: how many lists with bullets these blocks are in. A list with a look already (of
    its own ::: list) keeps it."""
    for block in blocks:
        if block.kind == "numbered" and not block.mark:
            block.mark = numbers.get(block.style.removesuffix(")") or "1", "")
        elif block.kind == "list" and bullets and not block.mark:
            block.mark = bullets[min(level, len(bullets) - 1)]
        elif block.kind == "table" and block.numbered and not block.mark:   # a ::: grid's answers
            block.mark = numbers.get(block.numbered.removesuffix(")"), "")
            if block.mark:
                block.rows = [[dressed_answer(cell, block.mark) for cell in row] for row in block.rows]
        dress_lists(block.blocks, numbers, bullets, level)
        for under in block.nested.values():
            dress_lists(under, numbers, bullets, level + (block.kind == "list"))


def read_marker(said: str) -> str | None:
    """A style's marker: "square pink", "I bold, ក blue circle", "– red", "star": the same words
    as list-numbers: and bullets: have. None if one of them is none of these."""
    parts = [part.split() for part in said.split(",") if part.strip()]
    for words in parts:
        rest = words[1:] if words[0].rstrip(".)") in KINDS and len(words) > 1 else words
        if not all(word.lower() in (*LOOKS, "bold", *BULLET_NAMES) or is_colour(word) or is_bullet(word)
                   for word in rest):
            return None
    return ", ".join(" ".join(words) for words in parts) or None


def is_sign(word: str) -> bool:
    """True for "★" or "→": a letter or two that are no letters or digits."""
    return len(word) <= 2 and not any(letter.isalnum() for letter in word)


def numbers_mark(marker: str, style: str) -> str:
    """The look a style's marker gives a list of numbers of this kind; "" for none."""
    parts = [" ".join(word for word in part.split() if not is_bullet(word)) for part in marker.split(",")]
    return number_looks(",".join(parts)).get(style.removesuffix(")") or "1", "")


def bullet_mark(marker: str, level: int) -> str:
    """The bullet a style's marker gives a list with bullets. A colour alone is for the usual one."""
    words = marker.replace(",", " ").split()
    sign = next((BULLET_NAMES.get(word.lower()) or bullet_icon(word) or word
                 for word in words if is_bullet(word)), "")
    colour = next((word.lower() for word in words if is_colour(word)), "")
    return f"[{sign or BULLETS[(level - 1) % len(BULLETS)]}]{{color={colour}}}" if colour else sign


def is_bullet(word: str) -> bool:
    return word.lower() in BULLET_NAMES or is_sign(word) or bool(bullet_icon(word))


def bullet_icon(word: str) -> str:
    """:pencil: as a bullet (its letter), or an emoji; "" for anything else."""
    return icon(word) if word.startswith(":") else word if EMOJI.fullmatch(word) else ""


def dressed(marker: str, look: str) -> str:
    """A list's marker in its look: "IV." -> "[IV]{.square .pink}"."""
    if not look:
        return marker
    return look.replace(NUMBER + ".", marker).replace(NUMBER, marker.rstrip(".)"))


def dressed_answer(cell: str, look: str) -> str:
    marker, space, words = cell.partition(" ")
    return dressed(marker, look) + space + words if marker else cell


def shown_marker(block, number: int, level: int = 0) -> str:  # type: ignore[no-untyped-def]
    """What goes before item number (1 for the first) of a list, as Markdown. level: how many
    lists it is in, for the bullets of a note that says nothing about them."""
    if block.kind == "numbered":
        return dressed(list_marker(block, number), block.mark)
    return block.mark or BULLETS[level % len(BULLETS)]
