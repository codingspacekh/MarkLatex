"""Gives a note's blocks the looks its styles say (styles.py): the last step of reading a note.

Most blocks become a "styled" one, the same as a "::: theorem": a quote, an alert, a ::: frame, a
formula or a code block is then drawn in its style's box by the code that draws those, in every
output. A heading, a table and a list keep their kind, and have a look (Block.look). A list's
marker is written in its mark, as list-numbers: and bullets: do it (list_looks.py).
"""
from marklatex.markup import list_looks
from marklatex.markup.alerts import ALERT_COLORS, BADGE_COLORS
from marklatex.markup.icons import icon_words
from marklatex.markup.parser import TABLE_LINES, Block, every_block
from marklatex.markup.styles import Look, Sheet, look_of, title_of

# What a block looks like without a style, for what its style doesn't say.
USUAL = {
    "quote": "italic: yes; color: #57606a; border-left: 2.3pt solid #d0d7de; padding-top: 1.5mm; "
             "padding-bottom: 1.5mm; padding-left: 4mm",
    "frame": "border-top: 0.7pt solid gray; border-right: 0.7pt solid gray; border-bottom: 0.7pt solid gray; "
             "border-left: 0.7pt solid gray; padding-top: 3mm; padding-right: 4mm; padding-bottom: 3mm; "
             "padding-left: 4mm",
    "code": "background: #eaeef2; padding-top: 2.5mm; padding-right: 4mm; padding-bottom: 2.5mm; "
            "padding-left: 4mm; radius: 1.2mm",
    "formula": "",
}
COLOUR_OF = {strong: name for name, (strong, *_) in BADGE_COLORS.items() if name != "gray"}
ALERT_NAMES = {"quote": "quotation"}                      # > [!QUOTE]: "quote" is a > quote's own name
LINES = {"none": "no-lines", "rows": "row-lines", "all": "all-lines", "box": "box", "outside": "no-lines box"}


def dress(blocks: list[Block], sheet: Sheet) -> None:
    """Give the blocks their looks, and those with a title: their titles."""
    if not sheet.used:
        return
    lists(blocks, sheet)
    others(blocks, sheet)
    count: dict[str, int] = {}
    for block in every_block(blocks):
        if block.kind == "styled" and block.look and block.look.get("title"):
            count[block.style] = count.get(block.style, 0) + 1
            block.title = title_of(block.look, block.title, count[block.style])
        if block.look and block.look.get("icon"):
            with_icon(block, icon_words(block.look.get("icon"), block.look.get("icon-color")))


def with_icon(block: Block, icon: str) -> None:
    """icon: pencil: before a heading's words, a block's title, or the first words in it."""
    if block.kind == "heading":
        block.text = f"{icon} {block.text}"
    elif block.title or not block.blocks or block.blocks[0].kind != "paragraph":
        block.title = f"{icon} {block.title}".rstrip()
    else:
        block.blocks[0].text = f"{icon} {block.blocks[0].text}"


def others(blocks: list[Block], sheet: Sheet) -> None:
    for at, block in enumerate(blocks):
        others(block.blocks, sheet)
        for under in block.nested.values():
            others(under, sheet)
        if block.kind == "heading":
            block.look = sheet.heading(block.level, block.style.split())
        elif block.kind == "styled":
            block.look = sheet.named(block.style)
        elif block.kind == "table" and not block.plain:
            table(block, sheet)
        elif block.kind == "quote":
            quote(block, sheet)
        elif block.kind == "frame" and (look := sheet.looks.get("frame")):
            colour = block.style if block.style in BADGE_COLORS else "gray"
            usual = look_of(USUAL["frame"].replace("gray", colour))
            block.kind, block.style, block.look = "styled", "frame", look.over(usual)
        elif block.kind == "math" and (look := sheet.looks.get("formula")):
            blocks[at] = around(block, "formula", look)
        elif block.kind == "code" and block.language not in ("plot", "mermaid") and \
                (look := sheet.looks.get("code")):
            block.plain = True                             # (its box is the style's)
            block.style = "sized" if look.get("size") else ""
            blocks[at] = around(block, "code", look)


def around(block: Block, name: str, look: Look) -> Block:
    """The block in a "styled" one, which draws its box."""
    small, block.small = block.small, False
    return Block("styled", blocks=[block], style=name, look=look.over(look_of(USUAL[name])), small=small)


def quote(block: Block, sheet: Sheet) -> None:
    """A > quote as quote { } says, or an alert (> [!TIP]) as alerts { } and tip { } do."""
    if not block.alert:
        if look := sheet.looks.get("quote"):
            block.kind, block.style, block.look = "styled", "quote", over_usual(look, look_of(USUAL["quote"]))
        return
    name = ALERT_NAMES.get(block.alert, block.alert)
    look = sheet.looks.get(name, Look()).over(sheet.looks.get("alerts"))
    if not look:
        return
    colour = COLOUR_OF[ALERT_COLORS[block.alert][0]]
    usual = look_of(f"background: pale {colour}; border-left: 2.3pt solid {colour}; title-color: {colour}")
    if look.get("title") and block.title == block.alert.capitalize():
        block.title = ""                                   # (not said in the note: the style's own)
    elif look.get("title"):
        look = look.without(("title",))                    # its own words, in the style's place
    block.kind, block.style, block.look = "styled", name, over_usual(look, usual)


def over_usual(look: Look, usual: Look) -> Look:
    """The style over what is usual, without usual colours that can't be read on its background."""
    if look.get("background"):
        usual = usual.without(("color",))
    if look.get("title-background"):
        usual = usual.without(("title-color",))
    return look.over(usual)


def table(block: Block, sheet: Sheet) -> None:
    look = sheet.looks.get("table")
    if not look:
        return
    if look.get("lines") and not set(block.style.split()) & set(TABLE_LINES):    # (not in ::: table)
        block.style = f"{block.style} {LINES[look.get('lines')]}".strip()
    block.look = look.without(("lines",))


def lists(blocks: list[Block], sheet: Sheet, depth: int = 1, numbers: int = 1, bullets: int = 1) -> None:
    """depth: the list's own level, 1 for one in no other list; numbers and bullets: counted
    among the lists of its kind."""
    for block in blocks:
        numbered = block.kind == "numbered"
        if block.kind == "table" and block.numbered and not block.mark:       # a ::: grid's answers
            look = list_look(sheet, depth, "numbers", numbers)
            block.mark = list_looks.numbers_mark(look.get("marker"), block.numbered)
            if block.mark:
                block.rows = [[list_looks.dressed_answer(cell, block.mark) for cell in row]
                              for row in block.rows]
        inside = depth, numbers, bullets
        if block.kind in ("list", "numbered"):
            look = list_look(sheet, depth, "numbers", numbers) if numbered else \
                list_look(sheet, depth, "bullets", bullets)
            marker = look.get("marker")
            if marker and not block.mark:
                block.mark = list_looks.numbers_mark(marker, block.style) if numbered else \
                    list_looks.bullet_mark(marker, bullets)
            block.look = look.without(("marker",)) or None
            inside = depth + 1, numbers + numbered, bullets + (not numbered)
        lists(block.blocks, sheet, *inside)
        for under in block.nested.values():
            lists(under, sheet, *inside)


def list_look(sheet: Sheet, depth: int, kind: str, level: int) -> Look:
    look = Look()
    for name in ("list", f"list {depth}", kind, f"{kind} {level}"):
        look = sheet.looks.get(name, Look()).over(look)
    return look

