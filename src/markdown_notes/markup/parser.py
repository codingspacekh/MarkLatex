"""Our own Markdown reader. It turns text into a list of blocks, and a line of
text into a list of spans. The preview (Day 57) and the exporters (Day 61) draw
these, so the reading is done in one place only.

It understands a useful part of Markdown, not all of it: for example, you can't
put bold text inside a link. Day 56 compares it with the real markdown library.
"""
import re
from dataclasses import dataclass, field

# "# Title #" may end with closing marks, but only after a space: "# Learn C#" keeps its "#".
HEADING = re.compile(r"^(#{1,6})\s+(.*?)(?:\s+#+)?\s*$")
RULE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")          # ---  or  ***  or  ___
BULLET = re.compile(r"^\s*[-*+]\s+(.*)$")
NUMBERED = re.compile(r"^\s*\d+[.)]\s+(.*)$")
FENCE = "```"

# A #tag and a [[link to a note]]. The highlighter and the note index use these too,
# so all three always agree on what counts as a tag or a link.
# A tag is # then a letter, then letters, digits, - or _.  "# Title" (with a space)
# is a heading, and "C#" or "&#39;" have something stuck in front, so they don't count.
TAG = r"(?<![\w#&])#(?P<tag_name>[^\W\d_][\w-]*)"
WIKILINK = r"\[\[(?P<wiki_name>[^\[\]\n]+)\]\]"

INLINE = re.compile(
    r"(?P<code>`(?P<code_text>[^`]+)`)"
    rf"|(?P<wikilink>{WIKILINK})"
    r"|(?P<image>!\[(?P<alt>[^\]]*)\]\((?P<src>[^)\s]+)\))"
    r"|(?P<link>\[(?P<label>[^\]]+)\]\((?P<href>[^)\s]+)\))"
    r"|(?P<bold>\*\*(?P<bold_text>[^*]+?)\*\*)"
    r"|(?P<italic>(?<![*\w])\*(?P<italic_text>[^*\s][^*]*?)\*(?!\*))"
    rf"|(?P<tag>{TAG})"
)


@dataclass
class Block:
    kind: str                   # heading, paragraph, list, numbered, quote, code, rule
    text: str = ""              # the words (for code: the code itself)
    level: int = 0              # 1 to 6, for headings
    items: list[str] = field(default_factory=list)  # for list and numbered


@dataclass
class Span:
    kind: str                   # text, bold, italic, code, link, image, wikilink, tag
    text: str                   # what is shown (for an image: the alt text)
    target: str = ""            # where a link goes, or the image file


def is_web_address(address: str) -> bool:
    """True for "https://example.com/cat.png", False for "images/cat.png"."""
    return "://" in address


def starts_block(line: str) -> bool:
    """True if this line starts something new, so a paragraph must stop."""
    return bool(line.startswith((FENCE, ">")) or HEADING.match(line) or RULE.match(line)
                or BULLET.match(line) or NUMBERED.match(line))


def parse(text: str) -> list[Block]:
    """Split Markdown text into blocks."""
    lines = text.replace("\r\n", "\n").split("\n")
    blocks = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith(FENCE):                         # ``` code block ```
            i += 1
            code = []
            while i < len(lines) and not lines[i].startswith(FENCE):
                code.append(lines[i])
                i += 1
            blocks.append(Block("code", "\n".join(code)))
            i += 1                                         # skip the closing ```
        elif not line.strip():                             # blank lines only separate
            i += 1
        elif match := HEADING.match(line):
            blocks.append(Block("heading", match[2], level=len(match[1])))
            i += 1
        elif RULE.match(line):
            blocks.append(Block("rule"))
            i += 1
        elif line.startswith(">"):
            quoted = []
            while i < len(lines) and lines[i].startswith(">"):
                quoted.append(lines[i][1:].strip())
                i += 1
            blocks.append(Block("quote", "\n".join(quoted)))
        elif BULLET.match(line) or NUMBERED.match(line):
            pattern = BULLET if BULLET.match(line) else NUMBERED
            items = []
            while i < len(lines) and (match := pattern.match(lines[i])):
                items.append(match[1])
                i += 1
            blocks.append(Block("list" if pattern is BULLET else "numbered", items=items))
        else:                                              # a paragraph: lines until a gap
            words = [line.strip()]
            i += 1
            while i < len(lines) and lines[i].strip() and not starts_block(lines[i]):
                words.append(lines[i].strip())
                i += 1
            blocks.append(Block("paragraph", "\n".join(words)))
    return blocks


def parse_inline(text: str) -> list[Span]:
    """Split one block's words into spans: plain text, bold, italic, code, links ..."""
    spans = []
    position = 0
    for match in INLINE.finditer(text):
        if match.start() > position:                       # plain text before the match
            spans.append(Span("text", text[position:match.start()]))
        if match["code"]:
            spans.append(Span("code", match["code_text"]))
        elif match["wikilink"]:
            name = match["wiki_name"].strip()
            spans.append(Span("wikilink", name, name))
        elif match["tag"]:
            spans.append(Span("tag", match["tag"]))
        elif match["image"]:
            spans.append(Span("image", match["alt"], match["src"]))
        elif match["link"]:
            spans.append(Span("link", match["label"], match["href"]))
        elif match["bold"]:
            spans.append(Span("bold", match["bold_text"]))
        else:
            spans.append(Span("italic", match["italic_text"]))
        position = match.end()
    if position < len(text):
        spans.append(Span("text", text[position:]))
    return spans


def image_sources(text: str) -> list[str]:
    """Where every picture in the text is, like ["images/cat.png"]. Pictures written
    inside a ``` code block are just text, so they aren't included."""
    sources = []
    for block in parse(text):
        for words in (block.items if block.kind in ("list", "numbered") else [block.text]):
            if block.kind != "code":
                sources += [span.target for span in parse_inline(words) if span.kind == "image"]
    return sources
