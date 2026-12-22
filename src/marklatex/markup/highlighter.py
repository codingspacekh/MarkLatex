"""Finds the Markdown parts of a note, so the editor can colour them while you type.

It doesn't colour anything itself: it returns (tag, start, end) for every match,
and the editor view turns tags into colours. Each rule is a regular expression.
"""
import re

from marklatex.markup.front_matter import FRONT_MATTER
from marklatex.markup.icons import ICON_NAME, LETTERS, OTHER_NAMES
from marklatex.markup.khmer import KHMER_RUN
from marklatex.markup.numbering import MARKER
from marklatex.markup.parser import (
    FENCED_CODE,
    FILL,
    FONT_SPAN,
    FOOTNOTE_REF,
    MARK,
    MATH,
    PAGE_BREAK,
    PAREN_MATH,
    SHAPED,
    SPACE,
    STRIKE,
    TAG,
    WIKILINK,
)
from marklatex.markup.styles import NAMED_WORDS

M = re.MULTILINE

ICON_WORD = re.compile(ICON_NAME.replace("[a-z][a-z-]*", "|".join(sorted((*LETTERS, *OTHER_NAMES),
                                                                         key=len, reverse=True))))
# (tag name, pattern). Later rules are drawn on top of earlier ones.
RULES = [
    ("list", re.compile(rf"^[ \t]*(?:[-*+]|(?:{MARKER})[.)])(?= )", M)),   # "- ", "1. ", "b) ", "IV. " ...
    ("quote", re.compile(r"^>.*$", M)),
    ("italic", re.compile(r"(?<![*\w])\*(?!\s)[^*\n]+?\*(?!\*)")),
    ("bold", re.compile(r"\*\*(?!\s)[^*\n]+?\*\*")),
    ("link", re.compile(r"!?\[[^\]\n]*\]\([^)\n]*\)")),          # links and ![pictures]
    ("link", re.compile(SHAPED)),                                   # [1]{.circle .blue}
    ("link", re.compile(NAMED_WORDS)),                              # [EASY]{.green}, [words]{.key}
    ("link", re.compile(FONT_SPAN)),                                # [words]{font="Moul"}
    ("link", re.compile(FILL)),                                     # {fill}
    ("link", re.compile(SPACE)),                                    # {space}, {space 2cm}
    ("link", re.compile(r"\{(?:space|fill|vspace)[ \t][^{}\n]*\}|\{(?:no)?indent\}")),   # {space 2*answer}
    ("link", re.compile(FOOTNOTE_REF)),                             # [^1]
    ("link", ICON_WORD),                                            # :book:
    ("italic", re.compile(STRIKE)),                                 # ~~gone~~
    ("bold", re.compile(MARK)),                                     # ==marked==
    ("list", re.compile(r"^:[ \t]", M)),                           # : a definition's meaning
    ("tag", re.compile(TAG)),                                       # #school
    ("wikilink", re.compile(WIKILINK)),                             # [[Another note]]
    ("math", re.compile(MATH)),                                     # $x^2$
    ("math", re.compile(PAREN_MATH)),                               # \(x^2\)
    ("code", re.compile(r"`[^`\n]+`")),
    ("heading", re.compile(r"^#{1,6} .*$", M)),
    # $$ a formula on lines of its own $$, or \[ ... \], or \begin{equation} ... \end{equation}
    ("math", re.compile(r"^[ \t]*(?:\$\$|\\\[|\\begin\{equation\*?\}).*?"
                        r"(?:\$\$|\\\]|\\end\{equation\*?\})[ \t]*$", M | re.DOTALL)),
    ("comment", re.compile(r"<!--.*?-->", re.DOTALL)),              # <!-- not shown -->
    ("comment", FRONT_MATTER),                                      # the settings at the top
    ("comment", re.compile(PAGE_BREAK.pattern, M)),                 # \newpage
    ("codeblock", re.compile(FENCED_CODE, M | re.DOTALL)),          # last, so it wins
    ("khmer", KHMER_RUN),                                           # in Kantumruy Pro (only a font)
]


# A style file (school.style), in the same colours.
STYLE_RULES = [
    ("heading", re.compile(r"[^{}\n;]+(?=\{)")),                      # h2, .rule
    ("link", re.compile(r"[\w-]+(?=[ \t]*:)")),                       # color:
    ("code", re.compile(r'"[^"\n]*"')),                              # "Rule {number}"
    ("comment", re.compile(r"/\*.*?(?:\*/|\Z)", re.DOTALL)),
    ("khmer", KHMER_RUN),
]


def style_spans(text: str) -> list[tuple[str, int, int]]:
    """The same as find_spans, for a style file."""
    return [(tag, match.start(), match.end()) for tag, pattern in STYLE_RULES
            for match in pattern.finditer(text)]


def find_spans(text: str) -> list[tuple[str, int, int]]:
    """Every (tag, start, end) in the text, in the order of RULES."""
    spans = []
    for tag, pattern in RULES:
        for match in pattern.finditer(text):
            spans.append((tag, match.start(), match.end()))
    return spans
