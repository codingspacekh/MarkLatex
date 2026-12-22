"""Draws a LaTeX formula as a picture, with matplotlib's "mathtext".

The preview shows these pictures, and the PDF puts them on its pages. (The web page
doesn't need them: KaTeX draws the formulas in the browser.)

mathtext knows most everyday LaTeX: fractions, roots, powers, sums, integrals,
Greek letters ... but not all of it. It has no rows and columns, so matrices and
systems of equations go to grid.py, which lays those out itself. A formula
that can't be drawn gives None, and the caller shows the LaTeX as text instead.

matplotlib is big and takes a moment to load, so it is loaded the first time a
formula is drawn, not when the app starts.

Reading LaTeX is the slow part (about 5 ms a formula), so it is done once: ink() gives
a grey picture of how much ink each pixel has, and draw() only paints it a colour. A
new theme is then quick, and with a cache folder (use_cache_folder) the grey pictures
are kept on disk, so a note opened again needs no LaTeX read at all.
"""
import hashlib
import io
import math
import re
import warnings
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from PIL import Image, PngImagePlugin

from marklatex.assets import KHMER as KHMER_FONT
from marklatex.assets import font_file
from marklatex.markup.formulas import grid
from marklatex.markup.formulas.base import (
    ARGUMENTS,
    COLOUR,
    FAST,
    Formula,
    group_end,
    is_light,
    named_colour,
    sidesets,
)
from marklatex.markup.formulas.chemistry import chemistry_latex
from marklatex.markup.formulas.forms import enclosing_group, plain_forms
from marklatex.markup.khmer import KHMER, KHMER_PHRASE

# LaTeX that mathtext doesn't know, and what it does know that means the same.
ALIASES = {
    r"\le": r"\leq", r"\ge": r"\geq", r"\tfrac": r"\frac",
    r"\implies": r"\Longrightarrow", r"\iff": r"\Longleftrightarrow",
    r"\land": r"\wedge", r"\lor": r"\vee", r"\quad": r"\ \ \ \ ", r"\qquad": r"\ \ \ \ \ \ \ \ ",
    r"\textstyle": "", r"\dbinom": r"\binom", r"\tbinom": r"\binom",
    r"\bmod": r"\ \mathrm{mod}\ ", r"\mod": r"\quad\mathrm{mod}\ ",
    # A \big bracket with no partner (see big_brackets) stays its own size.
    r"\big": "", r"\Big": "", r"\bigg": "", r"\Bigg": "", r"\bigl": "", r"\bigr": "",
    r"\Bigl": "", r"\Bigr": "", r"\biggl": "", r"\biggr": "", r"\Biggl": "", r"\Biggr": "",
    r"\bigm": "", r"\Bigm": "", r"\biggm": "", r"\Biggm": "",
    r"\limits": "", r"\nolimits": "",            # (see SIDE_LIMITS)
    r"\stackrel": r"\overset", r"\hphantom": r"\phantom",
    r"\cfrac": r"\dfrac", r"\bm": r"\boldsymbol", r"\pmb": r"\boldsymbol",
    r"\gets": r"\leftarrow", r"\impliedby": r"\Longleftarrow", r"\lnot": r"\neg", r"\j": r"\jmath",
    r"\square": "□", r"\Box": "□", r"\Diamond": "◇", r"\lozenge": "◊", r"\&": "&",
    # £: Computer Modern has a Θ where £ would be, so it comes from mathtext's other font
    # (STIX), which only its \mathfrak uses for it. (€ comes from there by itself.)
    r"\pounds": r"\mathfrak{£}", r"\textsterling": r"\mathfrak{£}", r"\euro": "€", r"\middle": "",
    r"\dotsc": r"\ldots", r"\dotso": r"\ldots", r"\dotsb": r"\cdots", r"\dotsm": r"\cdots",
    r"\dotsi": r"\cdots", r"\uline": r"\underline",
    # Sizes: the ones at the top of a formula are drawn in pieces (grid.py), and the ones deep
    # in it are left out (\displaystyle: display_fractions).
    r"\scriptstyle": "", r"\scriptscriptstyle": "", r"\tiny": "", r"\scriptsize": "",
    r"\footnotesize": "", r"\small": "", r"\normalsize": "", r"\large": "", r"\Large": "",
    r"\LARGE": "", r"\huge": "", r"\Huge": "",
}
# \not before a sign: mathtext strikes the letter before it instead, so the sign that is
# already struck through is used. (Others keep \not.)
NOT = {"=": r"\neq", "<": r"\nless", ">": r"\ngtr", r"\in": r"\notin", r"\le": r"\nleq",
       r"\leq": r"\nleq", r"\ge": r"\ngeq", r"\geq": r"\ngeq", r"\subset": r"\nsubset",
       r"\subseteq": r"\nsubseteq", r"\supset": r"\nsupset", r"\supseteq": r"\nsupseteq",
       r"\sim": r"\nsim", r"\approx": r"\napprox", r"\equiv": r"\nequiv", r"\cong": r"\ncong",
       r"\parallel": r"\nparallel", r"\mid": r"\nmid", r"\exists": r"\nexists"}
NOT_SIGN = re.compile(r"\\not\s*(=|<|>|\\[a-zA-Z]+)")
CFRAC_SIDE = re.compile(r"\\cfrac\s*\[[lrc]\]")         # \cfrac[l]{1}{x}: where its top sits
# \left( x \right): mathtext makes the brackets as tall as what is inside, and an x is
# shorter than a bracket, so they come out small. An invisible ( inside keeps them at
# least their own size (big_brackets puts a taller one in for \Big).
LEFT_BRACKET = re.compile(r"(\\left\s*(?:\\[{}|]|\\(?:langle|lfloor|lceil|vert|Vert)(?![a-zA-Z])|[()\[\]|.]))"
                          r"(?!\\rlap)")
# Functions that LaTeX sets off with a thin space: 2 sin x, not 2sin x.
FUNCTIONS = ("arcsin", "arccos", "arctan", "sinh", "cosh", "tanh", "sin", "cos", "tan", "cot", "sec",
             "csc", "ln", "log", "lg", "exp", "det", "gcd")
FUNCTION_AFTER = re.compile(r"(?<=[\w)\]}|!'])(\\(?:" + "|".join(FUNCTIONS) + r"))(?![a-zA-Z])")
# The same before a limit, a sum or an integral: 2 lim, (1/2) ∑. Not after a command
# (\cdot \lim has its space, \displaystyle \int needs none), but after a Greek letter.
OPERATOR_AFTER = re.compile(r"(?<=[\w)\]}|!'])\s*(\\(?:lim|limsup|liminf|max|min|sup|inf|sum|prod|int|iint"
                            r"|iiint|oint))(?![a-zA-Z])")
GREEK = re.compile(r"\\(?:alpha|beta|gamma|delta|(?:var)?epsilon|zeta|eta|(?:var)?theta|iota|kappa|lambda|mu"
                   r"|nu|xi|pi|rho|sigma|tau|upsilon|(?:var)?phi|chi|psi|omega|Gamma|Delta|Theta|Lambda|Xi|Pi|Sigma"
                   r"|Upsilon|Phi|Psi|Omega|infty)$")
INTEGRAL = re.compile(r"\\(?:int|iint|iiint|oint)(?![a-zA-Z])")
# The top of a big ∫ leans over what comes next (with limits, they make the room): so
# many em more.
INTEGRAL_LEAN = r"\hspace{0.3}"
# A + or - with nothing before it to add to or take from is a sign, close to its number:
# (1, -2), \left(-3\right), x \to -1. mathtext knows that only at a formula's start
# and after some signs, so the others are written {-}, which it draws close.
RELATIONS = ("to|rightarrow|leftarrow|Rightarrow|Leftarrow|Leftrightarrow|leftrightarrow|longrightarrow"
             "|implies|iff|Longrightarrow|Longleftrightarrow|mapsto|le|leq|leqslant|ge|geq|geqslant|ne|neq|approx|equiv|sim"
             "|simeq|cong|in|notin|times|cdot|div|pm|mp|cup|cap|ln|log|sin|cos|tan|exp")
LONE_SIGN = re.compile(
    r"((?:(?<!\\)[,;(\[=<>:]|\\\{|\\left\s*(?:\\[{}|]|\\[a-zA-Z]+|[()\[\]|.])|\\(?:" + RELATIONS
    + r")(?![a-zA-Z]))"
    r"(?:\s|~|\||\\[ ,;:!]|\\q?quad(?![a-zA-Z]))*)([-+]|\\(?:pm|mp)(?![a-zA-Z]))(?![-+=>])")
# \big( ... \big): brackets bigger than the letters inside need. mathtext sizes \left(
# ... \right) to what is inside, so a pair gets a tall invisible strut inside it.
BIG = re.compile(r"\\(big|Big|bigg|Bigg)([lrm]?)\s*"
                 r"(\\[{}|]|\\(?:langle|rangle|lfloor|rfloor|lceil|rceil|vert|Vert)(?![a-zA-Z])|[()\[\]|./])")
STRUTS = {"big": r"\frac{1}{1}", "Big": r"\dfrac{1}{1}", "bigg": r"\dfrac{\frac{1}{1}}{1}",
          "Bigg": r"\dfrac{\dfrac{1}{1}}{\dfrac{1}{1}}"}
OPENING = {"(", "[", r"\{", r"\langle", r"\lfloor", r"\lceil"}
# In a sentence LaTeX draws a sum smaller, with its limits at the side: a + ∑ₖ k.
# mathtext always draws it big, limits above and below. Its Unicode characters are
# drawn the small way, so in a sentence (and with \nolimits) they are used instead.
SIDE_LIMITS = {
    r"\sum": "∑", r"\prod": "∏", r"\coprod": "∐", r"\int": "∫", r"\oint": "∮", r"\iint": "∬",
    r"\iiint": "∭", r"\bigcup": "⋃", r"\bigcap": "⋂", r"\bigoplus": "⨁", r"\bigotimes": "⨂",
    r"\bigvee": "⋁", r"\bigwedge": "⋀",
}
# The same for words with a limit under them, like lim over x -> 0: as a plain word
# its limit goes to the side.
SIDE_WORDS = {r"\lim", r"\max", r"\min", r"\sup", r"\inf", r"\limsup", r"\liminf"}
# mathtext puts a gap between a letter and a lone sign above it (e^-, the electron),
# and before a degree sign (90^\circ). These are written so it gets them right.
LONE_MINUS = re.compile(r"\^(?:-|\{-\})")                 # e^-, e^{-}   ->  e^{\minus}
LONE_PLUS = re.compile(r"\^\+")                           # e^+          ->  e^{+}
DEGREE = re.compile(r"(?:\{\})?\^(?:\\circ\b|\{\\circ\})|°")   # 90^\circ, {}^\circ C, °  ->  \degree
PMOD = re.compile(r"\\pmod\{([^{}]*)\}")       # a \equiv b \pmod{n}  ->  a \equiv b (mod n)
COMMAND = re.compile(r"\\[a-zA-Z]+")
# The arc over two letters, AB (an arc of a circle). mathtext has no wide arc, so it is
# laid out as two bars stacked over the letters (see STEP), drawn as one arc (arc_ink).
# \overrightarrow{AB}: mathtext's arrow floats high over the letters, so it is drawn like
# an arc: three bars keep the room, and draw_arcs draws an arrow there.
ARC = re.compile(r"\\(?:overset\s*\{\\frown\}|overarc|arc|wideparen|overparen"
                 r"|(?P<arrow>(?:over|under)(?:right|left|leftright)arrow))\s*\{")
# The other arrows over and under letters are drawn the same way, as more bars stacked
# over them, or under (each one wider going down): how many bars each is.
ARROW_BARS = {"overrightarrow": ("over", 3), "overleftarrow": ("over", 5), "overleftrightarrow": ("over", 6),
              "underrightarrow": ("under", 3), "underleftarrow": ("under", 5),
              "underleftrightarrow": ("under", 6)}
# Not wide (when mathtext changed, see arc_ink): as near as mathtext's own arrows get.
SMALL_ARROWS = {"overrightarrow": r"\overrightarrow{", "overleftarrow": r"\overleftarrow{",
                "overleftrightarrow": r"\overset{\leftrightarrow}{",
                "underrightarrow": r"\underset{\rightarrow}{", "underleftarrow": r"\underset{\leftarrow}{",
                "underleftrightarrow": r"\underset{\leftrightarrow}{"}
# Words in a formula: \textbf{To boldly go}. mathtext has the \math... kind instead, which
# skips spaces, so they become "\ " (a space that stays).  No small caps: plain.
TEXT_STYLES = {"textbf": "mathbf", "textit": "mathit", "emph": "mathit", "textrm": "mathrm",
               "textup": "mathrm", "textnormal": "mathrm", "textsf": "mathsf", "texttt": "mathtt",
               "textsc": "mathrm"}
TEXT_COMMAND = re.compile(r"\\(" + "|".join(TEXT_STYLES) + r")\{([^{}]*)\}")
# Plain words, \text{at 25 °C}: mathtext writes what is in them as it is, commands and all
# ("\textbf" in letters). So what LaTeX allows in them comes out first (words_apart), and
# nothing that changes the maths (° -> \degree ...) reaches inside (outside_words).
WORDS = re.compile(r"\\(?:text|textrm|textup|textnormal|mbox)\s*\{")
# The formula fonts (Computer Modern) keep TeX's old order of letters: from U+00A0 to
# U+00C4 they hold other letters (° is fl, ± ffi, ² ffl, µ an accent, £ Θ ...). Those are
# written as LaTeX's own symbols, or else taken from the normal font (\mathdefault).
ODD_LETTER = re.compile("[\u00a0-\u00c4]")
LETTERS = {"°": r"\degree ", "±": r"\pm ", "µ": r"\mu ", "¹": "^{1}", "²": "^{2}", "³": "^{3}",
           "½": r"{}^{1}\!/{}_{2}", "¼": r"{}^{1}\!/{}_{4}", "¾": r"{}^{3}\!/{}_{4}", "§": r"\S ",
           "¶": r"\P ", "©": r"\copyright ", "®": r"\circledR ", "£": r"\mathfrak{£}", "\u00a0": r"\ "}
TEXT_ESCAPES = {"%": "%", "&": "&", "_": "_", "#": "#", " ": " ", ",": " ", ";": " ", ":": " ", "!": ""}
# Other names for brackets: \left only sizes the ones it knows, so they are swapped first.
BRACKET_NAMES = {"lbrace": r"\{", "rbrace": r"\}", "lvert": "|", "rvert": "|", "lVert": r"\Vert",
                 "rVert": r"\Vert"}
BRACKET_NAME = re.compile(r"\\(" + "|".join(BRACKET_NAMES) + r")(?![a-zA-Z])")




# \overbrace{a+b}^{n}, \underbrace{..}_{n} and \cancel{x}, which mathtext doesn't have: laid
# out as bars that keep their room, which draw_arcs then draws as a brace or a slash.
SHAPE = re.compile(r"\\(overbrace|underbrace|cancel|bcancel|xcancel|sout|smash|vphantom)(?![a-zA-Z])\s*")
# The marks are bars stacked over (or under) the letters, each one STEP em wider than the
# one nearer the letters: so no fraction's line, nor an \overline of the note's own, is ever
# taken for one. \cancel's bar under the letters is CANCEL em wider than the one over them.
# (CANCEL / STEP is half way between two script sizes, 0.7 ** -0.5: a script's step never
# looks like the other.)
STEP, CANCEL = 0.0211, 0.0252
ARROW_HEADS = {3: "right", 5: "left", 6: "both"}      # arrows: how many bars, over or under
STRIKE = 0.0277                         # the same for \sout's line through the letters
# The other way round, the bar over the letters the wider one: CANCEL em, \bcancel; STRIKE em,
# \xcancel. And both of them over the letters, CANCEL em apart: \widecheck.


def stack_mark(kind: str, bars: int) -> tuple[str, str]:
    """What goes before and after the letters for bars stacked over ("over") or under them."""
    return ("\\" + kind + "line{") * bars, "}" + (r"\hspace{" + f"{STEP}" + "}}") * (bars - 1)


def has_marks(latex: str) -> bool:
    """Bars in the formula that draw_arcs turns into arcs, arrows, braces or slashes."""
    return f"{{{STEP}}}" in latex or f"{{{CANCEL}}}" in latex or f"{{{STRIKE}}}" in latex


def with_shapes(latex: str, wide: bool) -> str:
    """\\overbrace, \\underbrace and \\cancel as marks for draw_arcs (or, not wide, as near
    as mathtext gets); \\smash{x}, \\vphantom{x} and \\sideset{_a}{'}\\sum as what mathtext knows."""
    latex = sidesets(latex)
    at = 0
    while (found := SHAPE.search(latex, at)) is not None:
        name, start = found[1], found.end()
        if not latex[start:start + 1] == "{":
            at = start
            continue
        end = group_end(latex, start)
        inside = latex[start + 1:end - 1]
        script = ""
        if name in ("overbrace", "underbrace"):            # the words over or under it: ^{n}, _{n}
            sign = "^" if name == "overbrace" else "_"
            rest = latex[end:].lstrip()
            if rest.startswith(sign):
                place = len(latex) - len(rest) + 1
                while place < len(latex) and latex[place] == " ":
                    place += 1
                if latex[place:place + 1] == "{":
                    close = group_end(latex, place)
                    script, end = latex[place + 1:close - 1], close
                elif (token := re.match(r"\\[a-zA-Z]+|.", latex[place:])) is not None:
                    script, end = token[0], place + token.end()
        if name in ("overbrace", "underbrace"):
            kind = name[:-5]                               # over, under
            opening, closing = stack_mark(kind, 4) if wide else ("\\" + kind + "line{", "}")
            mark = opening + inside + closing
            drawn = "\\" + kind + "set{" + script + "}{" + mark + "}" if script else "{" + mark + "}"
        elif name.endswith("cancel") or name == "sout":
            wider = CANCEL if name in ("cancel", "bcancel") else STRIKE
            inner, outer = (r"\overline{", r"\underline{")
            if name in ("bcancel", "xcancel"):
                inner, outer = outer, inner
            drawn = ("{" + outer + inner + inside + r"}\hspace{" + f"{wider}" + "}}}"
                     if wide else "{" + inside + "}")
        elif name == "smash":
            drawn = "{" + inside + "}"
        else:                                              # \vphantom: only height; left out
            drawn = ""                                     # (a phantom makes mathtext cut lines)
        latex = latex[:found.start()] + drawn + latex[end:]
        at = found.start() + 1                             # then look inside it
    return latex


WIDE_CHECK = re.compile(r"\\widecheck\s*\{")
NARROW = re.compile(r"\s*(?:[a-zA-Z]|\\[ij]math)\s*")
NARROW_ROOM = r"\hspace{0.14}"


def with_arcs(latex: str, wide: bool) -> str:
    """\\arc{AB} (or \\overset{\\frown}{AB}, \\overarc, \\wideparen ...) as the double overline
    that arc_ink draws as one wide arc; or, not wide, as mathtext's own small arc."""
    at = 0
    while (found := ARC.search(latex, at)) is not None:
        depth, end = 1, found.end()
        while end < len(latex) and depth:              # the } that closes it
            depth += {"{": 1, "}": -1}.get(latex[end], 0)
            end += 1
        inside = latex[found.end():end - 1]
        if found["arrow"]:
            arrow = found["arrow"]
            if wide and NARROW.fullmatch(inside):       # one letter: the arrow is longer than it
                inside = NARROW_ROOM + inside.strip() + NARROW_ROOM
            mark, closing = stack_mark(*ARROW_BARS[arrow]) if wide else (SMALL_ARROWS[arrow], "}")
        else:
            mark, closing = stack_mark("over", 2) if wide else (r"\overset{\frown}{", "}")
        drawn = mark + inside + closing
        latex = latex[:found.start()] + drawn + latex[end:]
        at = found.start() + len(mark)                  # then look inside it
    return latex




def wide_checks(latex: str) -> str:
    """\\widecheck{abc} as two bars over the letters, the top one CANCEL em wider, which draw_arcs
    draws as one wide ∨."""
    at = 0
    while (found := WIDE_CHECK.search(latex, at)) is not None:
        end = group_end(latex, found.end() - 1)
        drawn = (r"\overline{\overline{" + latex[found.end():end - 1] + r"}\hspace{" + f"{CANCEL}" + "}}")
        latex = latex[:found.start()] + drawn + latex[end:]
        at = found.start() + 1
    return latex


def with_braces(latex: str) -> str:
    """\\frac12 -> \\frac{1}{2}, \\sqrt x -> \\sqrt{x}, x^\\frac12 -> x^{\\frac{1}{2}}: the
    braces LaTeX lets you leave out (for one letter or one command), put back."""
    out, at = [], 0
    while at < len(latex):
        found = COMMAND.match(latex, at)
        if latex[at] in "^_":                              # x^\frac12: the command and its
            space = at + 1                                 # arguments make one script
            while space < len(latex) and latex[space] == " ":
                space += 1
            script = COMMAND.match(latex, space)
            if script and script[0][1:] in ARGUMENTS:
                command, end = command_with_arguments(latex, space)
                out.append(latex[at] + "{" + command + "}")
                at = end
                continue
            out.append(latex[at])
            at += 1
        elif found and found[0][1:] in ARGUMENTS:
            command, at = command_with_arguments(latex, at)
            out.append(command)
        elif found:
            out.append(found[0])
            at = found.end()
        elif latex[at] == "\\":                            # \{ \, \\ ...: two characters
            out.append(latex[at:at + 2])
            at += 2
        else:
            out.append(latex[at])
            at += 1
    return "".join(out)


def skip_spaces(latex: str, at: int) -> int:
    while at < len(latex) and latex[at] == " ":
        at += 1
    return at


def command_with_arguments(latex: str, at: int) -> tuple[str, int]:
    """The command at this place with its arguments, each in braces (and the braces
    inside them put back too), and where it ends."""
    found = COMMAND.match(latex, at)
    assert found is not None
    name, at = found[0], found.end()
    out = [name]
    if name == r"\sqrt":                                   # \sqrt[3]{8}: its [ ] comes first
        space = skip_spaces(latex, at)
        if space < len(latex) and latex[space] == "[":
            end = group_end(latex, space, "[", "]")
            out.append("[" + with_braces(latex[space + 1:end - 1]) + "]")
            at = end
    for _ in range(ARGUMENTS[name[1:]]):
        space = skip_spaces(latex, at)
        if space >= len(latex) or latex[space] in "}^_&":
            break                                          # no argument: leave it to mathtext
        if latex[space] == "{":
            end = group_end(latex, space)
            out.append("{" + with_braces(latex[space + 1:end - 1]) + "}")
        elif (command := COMMAND.match(latex, space)) is not None:
            end = command.end()
            out.append("{" + command[0] + "}")
        elif latex[space] == "\\":                         # \{ \| ...
            end = space + 2
            out.append("{" + latex[space:end] + "}")
        else:
            end = space + 1
            out.append("{" + latex[space] + "}")
        at = end
    return "".join(out), at


def spaced(latex: str, display: bool = False) -> str:
    """The thin spaces LaTeX puts in and mathtext doesn't: before a function after a
    letter (2\\sin x, A\\cos t) and an operator (\\frac{1}{2}\\lim), and after an integral's
    limits (so the ∫ doesn't touch what is being added up). With no limits, a big ∫
    (display) needs more."""
    latex = FUNCTION_AFTER.sub(r"\\,\1", latex)
    def operator(found: re.Match[str]) -> str:
        before = latex[:found.start()]
        command = re.search(r"\\[a-zA-Z]+$", before)
        return found[0] if command and not GREEK.search(before) else r"\," + found[1]
    latex = OPERATOR_AFTER.sub(operator, latex)
    out, at = [], 0
    for found in INTEGRAL.finditer(latex):
        if found.start() < at:
            continue
        end = found.end()
        limits = False
        while True:                                        # skip \limits and the limits
            end = skip_spaces(latex, end)
            if latex.startswith((r"\limits", r"\nolimits"), end):
                end = latex.index("limits", end) + len("limits")
            elif end < len(latex) and latex[end] in "_^":
                limits = True
                end = skip_spaces(latex, end + 1)
                if end < len(latex) and latex[end] == "{":
                    end = group_end(latex, end)
                elif (command := COMMAND.match(latex, end)) is not None:
                    end = command.end()
                else:
                    end += 1
            else:
                break
        out.append(latex[at:end])
        if display and not limits and end < len(latex) and not latex.startswith((r"\int", r"\!"), end):
            out.append(INTEGRAL_LEAN)
        if end < len(latex) and not latex.startswith(("\\,", "\\;", "\\!", "\\ ", "\\quad", "}"), end):
            out.append(r"\,")
        at = end
    out.append(latex[at:])
    return "".join(out)


FRACTIONS = (r"\frac", r"\dfrac", r"\tfrac", r"\cfrac", r"\binom", r"\dbinom", r"\tbinom")


def display_fractions(latex: str) -> str:
    """On a line of its own LaTeX draws a fraction full size, but one inside another
    fraction, or in a power, smaller. mathtext has no display style, so the outer
    ones become \\dfrac and the rest stay \\frac."""
    out, at = [], 0
    small = [False]                                        # each { } group: inside a fraction or a script?
    waiting: list[list[bool]] = [[]]                       # in each group: what the next groups in it will be
    while at < len(latex):
        found = COMMAND.match(latex, at)
        if found:
            name = found[0]
            if name in FRACTIONS:
                out.append(r"\dfrac" if name == r"\frac" and not small[-1] else name)
                waiting[-1] = [True, True]
            else:
                out.append(name)
            at = found.end()
        elif latex[at] == "\\":
            out.append(latex[at:at + 2])
            at += 2
        else:
            char = latex[at]
            if char in "^_":                               # (x^2: no group of its own)
                waiting[-1] = [True] if latex[skip_spaces(latex, at + 1):].startswith("{") else []
            elif char == "{":
                small.append(waiting[-1].pop(0) if waiting[-1] else small[-1])
                waiting.append([])
            elif char == "}" and len(small) > 1:
                small.pop()
                waiting.pop()
            out.append(char)
            at += 1
    return "".join(out)


def big_brackets(latex: str) -> str:
    """\\Big( ... \\Big) as \\left( ... \\right), with an invisible strut inside as tall
    as a \\Big bracket. One with no partner at the same depth stays its own size."""
    marks: list[tuple[re.Match[str], int, bool]] = []      # (the \\big, how deep in { }, opening?)
    depth = 0
    at = 0
    while at < len(latex):
        if latex[at] == "\\":
            found = BIG.match(latex, at)
            if found:
                side, bracket = found[2], found[3]
                opening = side == "l" or (side != "r" and bracket in OPENING)
                if bracket in ("|", r"\|", r"\vert", r"\Vert") and not side:   # | ... | pair up
                    opening = not any(mark[0][3] == bracket and mark[2] for mark in marks)
                marks.append((found, depth, opening))
                at = found.end()
                continue
            at += 2
            continue
        depth += {"{": 1, "}": -1}.get(latex[at], 0)
        at += 1
    partners: dict[int, int] = {}
    waiting: list[int] = []
    for number, (_, depth, opening) in enumerate(marks):
        if opening:
            waiting.append(number)
        elif waiting and marks[waiting[-1]][1] == depth:
            partners[waiting.pop()] = number
    closers = set(partners.values())
    out, at = [], 0
    for number, (found, _, _) in enumerate(marks):
        out.append(latex[at:found.start()])
        size, bracket = found[1], found[3]
        if number in partners:
            out.append(r"\left" + bracket + r"\rlap{\phantom{" + STRUTS[size] + "}}")
        elif number in closers:
            out.append(r"\right" + bracket)
        else:
            out.append(bracket if bracket != "." else "")
        at = found.end()
    out.append(latex[at:])
    return "".join(out)


def mathtext_latex(latex: str, display: bool, wide_arcs: bool = True, measure_khmer: bool = True) -> str:
    """Our LaTeX in words mathtext knows. A formula on its own line (display) gets
    full-size fractions, like LaTeX's \\displaystyle, which mathtext doesn't have."""
    latex = plain_forms(sidesets(chemistry_latex(latex)), display)   # \ce{2H2 + O2 -> ..}: plain LaTeX
    latex = BRACKET_NAME.sub(lambda found: BRACKET_NAMES[found[1]], words_apart(latex))
    latex = CFRAC_SIDE.sub(r"\\cfrac", COLOUR.sub("", latex))
    latex = NOT_SIGN.sub(lambda found: NOT.get(found[1], found[0]), latex)
    latex = outside_words(latex, lambda part: LONE_SIGN.sub(r"\1{\2}", part))
    latex = hidden_khmer(latex) if measure_khmer else latex      # (coloured: khmer_ink keeps its room)
    latex = with_arcs(big_brackets(spaced(with_braces(latex), display)), wide=wide_arcs)
    latex = LEFT_BRACKET.sub(r"\1\\rlap{\\phantom{(}}", binomials(latex, display))
    latex = wide_checks(latex) if wide_arcs else latex.replace(r"\widecheck", r"\check")
    latex = re.sub(r"\\check(?![a-zA-Z])\s*\{", r"\\overset{\\vee}{", latex)
    latex = with_shapes(latex, wide=wide_arcs)
    display = display or r"\displaystyle" in latex
    if display:
        latex = display_fractions(latex)
    def swap(match: re.Match[str]) -> str:
        command = match[0]
        if command == r"\displaystyle":
            return ""
        after = match.string[match.end():].lstrip()
        if command in SIDE_LIMITS or command in SIDE_WORDS:
            if after.startswith(r"\limits") or (display and not after.startswith(r"\nolimits")):
                return command                         # limits above and below
            if command in SIDE_LIMITS:
                return SIDE_LIMITS[command]
            if after.startswith(("_", r"\nolimits")):
                if command in (r"\limsup", r"\liminf"):      # two words: \operatorname gets those wrong
                    return r"\mathrm{lim\," + command[4:] + "}"
                return r"\operatorname{" + command[1:] + "}"   # a thin space after, like LaTeX
        return ALIASES.get(command, command)
    def words(match: re.Match[str]) -> str:
        return "\\" + TEXT_STYLES[match[1]] + "{" + match[2].replace(" ", "\\ ") + "}"
    latex = re.sub(r"\s*\n\s*", " ", latex)     # a new line is a space, like in LaTeX; mathtext fails on it
    latex = re.sub(r"(?<!\\)\\&", "&", latex)          # \& (a grid's cells are cut at & before this)
    # := as one sign, ≔: mathtext puts a space after a colon, LaTeX doesn't between two relations
    def maths(part: str) -> str:
        part = part.replace(":=", r"\;≔\;").replace("=:", r"\;≕\;")
        part = DEGREE.sub(r"\\degree ", LONE_PLUS.sub("^{+}", LONE_MINUS.sub(r"^{\\minus}", part)))
        return ODD_LETTER.sub(lambda found: letter_form(found[0]), part)
    latex = outside_words(latex, maths)
    latex = PMOD.sub(r"\\quad(\\mathrm{mod}\\ \1)", TEXT_COMMAND.sub(words, latex))
    return long_arrows(grid.trimmed(COMMAND.sub(swap, latex)))   # (a "\\ " at its end stays)


def words_apart(latex: str) -> str:
    """Plain words with LaTeX in them, \\text{the \\textbf{bold} word, if $x > 0$}, as
    pieces mathtext can draw: \\text{the }\\textbf{bold}\\text{ word, if }{x > 0}."""
    out, at = [], 0
    for found in WORDS.finditer(latex):
        if found.start() < at:
            continue
        end = group_end(latex, found.end() - 1)
        inside = latex[found.end():end - 1]
        out.append(latex[at:found.start()])
        plain = "\\" not in inside and "$" not in inside and not ODD_LETTER.search(inside)
        out.append(found[0] + inside + "}" if plain else word_pieces(inside))
        at = end
    return "".join(out) + latex[at:]


def word_pieces(inside: str) -> str:
    """What is in a \\text{}: words, \\textbf{..} and the like, $maths$ and commands."""
    pieces: list[str] = []
    words = ""
    def words_done() -> None:
        nonlocal words
        if words:
            pieces.append(r"\text{" + words + "}")
        words = ""
    at = 0
    while at < len(inside):
        letter = inside[at]
        if letter == "$":
            end = inside.find("$", at + 1)
            end = len(inside) if end < 0 else end
            words_done()
            pieces.append("{" + inside[at + 1:end] + "}")
            at = end + 1
        elif letter == "\\" and at + 1 < len(inside) and not inside[at + 1].isalpha():
            if inside[at + 1] in TEXT_ESCAPES:                # \%, \&, \_ ... and spaces
                words += TEXT_ESCAPES[inside[at + 1]]
            else:                                         # \{, \}, \$: as maths
                words_done()
                pieces.append("{\\" + inside[at + 1] + "}")
            at += 2
        elif letter == "\\":
            name = re.match(r"\\([a-zA-Z]+)\s*", inside[at:])
            assert name is not None
            start = at + name.end()
            words_done()
            if start < len(inside) and inside[start] == "{" and (name[1] in TEXT_STYLES or WORDS.match(
                    inside, at)):
                end = group_end(inside, start)
                pieces.append(words_apart(inside[at:end]))   # \textbf{..}: drawn as \mathbf
                at = end
            else:
                pieces.append("{\\" + name[1] + "}")         # \LaTeX, \quad ...: as maths
                at = start
        elif ODD_LETTER.match(letter):                    # °, ±, ² ...: see LETTERS
            words_done()
            pieces.append("{" + letter_form(letter, after_words=True) + "}")
            at += 1
        else:
            words += " " if letter == "~" else letter
            at += 1
    words_done()
    return "".join(pieces)


def letter_form(letter: str, after_words: bool = False) -> str:
    """One of the letters the formula fonts hold wrongly (ODD_LETTER), as mathtext draws it
    right. After words, a ² has nothing to sit on: it gets an empty one, {}^{2}."""
    form = LETTERS.get(letter, r"\mathdefault{" + letter + "}")
    return "{}" + form if after_words and form.startswith("^") else form


def outside_words(latex: str, change: Callable[[str], str]) -> str:
    """latex with change made to it, but not to the plain words in its \\text{}."""
    out, at = [], 0
    for found in WORDS.finditer(latex):
        if found.start() < at:
            continue
        end = group_end(latex, found.end() - 1)
        out += [change(latex[at:found.start()]), latex[found.start():end]]
        at = end
    return "".join(out) + change(latex[at:])


def binomials(latex: str, display: bool) -> str:
    """\\binom{n}{k} in a formula on its own line, and \\dbinom anywhere: mathtext draws
    them small, so they are a fraction with no line, at full size, between \\left( \\right).
    (The arguments are in braces by now: with_braces.)"""
    out, at = [], 0
    for found in re.finditer(r"\\(d?binom)(?![a-zA-Z])", latex):
        if found.start() < at or (found[1] == "binom" and not display):
            continue
        top_start = skip_spaces(latex, found.end())
        if top_start >= len(latex) or latex[top_start] != "{":
            continue
        top_end = group_end(latex, top_start)
        bottom_start = skip_spaces(latex, top_end)
        if bottom_start >= len(latex) or latex[bottom_start] != "{":
            continue
        bottom_end = group_end(latex, bottom_start)
        out += [latex[at:found.start()], r"\left(\genfrac{}{}{0}{0}",
                latex[top_start:top_end], latex[bottom_start:bottom_end], r"\right)"]
        at = bottom_end
    return "".join(out) + latex[at:]


def row_of(drawn: Formula, row: int) -> Formula | None:
    """One row of lines of equations (align), cut out of its picture, as wide as the whole:
    the preview shows each row on a line of its own, with its number. The cuts are half
    way between the rows. None if it has no such row."""
    if not 0 <= row < len(drawn.rows):
        return None
    top, baseline, bottom = drawn.rows[row]
    above = 0 if row == 0 else (drawn.rows[row - 1][2] + top) // 2
    below = drawn.height if row == len(drawn.rows) - 1 else (bottom + drawn.rows[row + 1][0]) // 2
    with Image.open(io.BytesIO(drawn.png)) as picture:
        piece = picture.crop((0, above, drawn.width, below))
    png = io.BytesIO()
    piece.save(png, format="PNG", compress_level=FAST)
    return Formula(png.getvalue(), piece.width, piece.height, below - baseline)


LONG_ARROW = re.compile(r"\\x(right|left)arrow(?![a-zA-Z])")
ARROW_EM, DASH_EM = 1.287, 0.185        # \rightarrow's width in em, and what each dash adds


def long_arrows(latex: str) -> str:
    """\\xrightarrow[under]{over}: the words over (and under) an arrow as long as they
    are. mathtext has no arrows that stretch, so it is an arrow with dashes in front,
    each overlapping the one before, enough of them to reach across the words."""
    out, at = [], 0
    while (found := LONG_ARROW.search(latex, at)) is not None:
        out.append(latex[at:found.start()])
        at, under, over = skip_spaces(latex, found.end()), "", ""
        if at < len(latex) and latex[at] == "[":
            end = group_end(latex, at, "[", "]")
            under, at = latex[at + 1:end - 1], skip_spaces(latex, end)
        if at < len(latex) and latex[at] == "{":
            end = group_end(latex, at)
            over, at = latex[at + 1:end - 1], end
        reach = max(script_width(over), script_width(under)) + 0.6      # a little past the words
        dashes = r"\minus\!\!\!" * max(0, math.ceil((reach - ARROW_EM) / DASH_EM))
        arrow = (dashes + r"\rightarrow" if found[1] == "right"
                 else r"\leftarrow" + dashes.replace(r"\minus\!\!\!", r"\!\!\!\minus"))
        arrow = r"\overset{" + (over or r"\ ") + "}{" + arrow + "}"
        arrow = r"\underset{" + under + "}{" + arrow + "}" if under else arrow
        out.append(r"\;" + arrow + r"\;")              # the room on each side of a relation
    return "".join(out) + latex[at:]


@lru_cache(maxsize=256)
def script_width(latex: str) -> float:
    """How wide these words are as a script (over an arrow), in em: 0 for none."""
    if not latex.strip():
        return 0.0
    try:
        from matplotlib import mathtext
        from matplotlib.font_manager import FontProperties
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            parsed = mathtext.MathTextParser("agg").parse(
                "${}^{" + latex + "}$", dpi=72, prop=FontProperties(size=10, math_fontfamily="cm"))
        return float(parsed.width) / 10
    except (ImportError, ValueError, RuntimeError):
        return 0.45 * len(re.sub(r"\\[a-zA-Z]+|[{}_^]", "", latex))   # a guess: about the letters


@lru_cache(maxsize=4096)                # typing re-draws the preview: don't draw it all again
def draw(latex: str, size: float, color: str, dpi: int = 72, display: bool = False) -> Formula | None:
    """The formula as a PNG picture. size is in points; at dpi=72 a point is a pixel,
    so size 15 matches a 15 pixel font. None if it can't be drawn."""
    latex = plain_forms(latex, display)
    if in_pieces(latex):                            # a matrix, a system, a box, {\Large words} ...
        pieces = grid.draw(latex, size, color, dpi, display, draw)
        if pieces is not None or grid.must_be_laid_out(latex):
            return pieces                           # (only sizes, too deep in it: without them)
    if COLOUR.search(latex):
        return coloured(latex, size, color, dpi, display)
    found = ink(latex, size, dpi, display)
    if found is None:
        return None
    return pictured(found, Image.new("RGB", found.mask.size, color), dpi)


def in_pieces(latex: str) -> bool:
    """A formula grid.py draws, piece by piece: with a matrix, a box, or letters of another size."""
    return grid.has_grid(latex) or grid.has_sizes(latex)


def pictured(found: "Ink", colours: Image.Image, dpi: int) -> Formula:
    """The formula's picture: the colours everywhere, seen only where there is ink."""
    mask = found.mask if dpi > 100 else found.mask.point(DARKER)
    picture = colours.convert("RGBA")
    picture.putalpha(mask)
    png = io.BytesIO()
    picture.save(png, format="PNG", compress_level=FAST)
    return Formula(png.getvalue(), picture.width, picture.height, found.depth)


Frame = tuple[float, float, int, int]       # a picture's left, top, height and width (see laid_out)


@dataclass(frozen=True)
class Ink:
    """A formula before it has a colour: for each pixel, how much ink (0 to 255)."""
    mask: Image.Image
    depth: int
    frame: Frame | None = None              # where its corners are in mathtext's sums, if laid out here


# ---------- colours
def coloured(latex: str, size: float, color: str, dpi: int, display: bool) -> Formula | None:
    """A formula with \\textcolor{red}{x} or \\color{red} in it. It is drawn in one colour, and
    again without each coloured part (a \\phantom, which keeps its room): the ink that is
    missing then is that part's, and gets its colour."""
    import numpy
    from matplotlib.font_manager import FontProperties
    whole, parts = colour_parts(latex)
    prop = FontProperties(size=size, math_fontfamily="cm")
    full = ink_in(mathtext_latex(whole, display), prop, dpi)
    if full is None:
        found = ink(whole, size, dpi, display)
        return None if found is None else pictured(found, Image.new("RGB", found.mask.size, color), dpi)
    ink_there = numpy.asarray(full.mask).astype(int)
    colours = numpy.asarray(Image.new("RGB", full.mask.size, color)).copy()
    for without, model, name in parts:
        rgb = named_colour(name, model, is_light(color))
        rest = (ink_in(mathtext_latex(without, display, measure_khmer=False), prop, dpi, full.frame)
                if rgb else None)
        if rgb is None or rest is None:
            continue
        kept = numpy.zeros_like(ink_there)
        down = (full.mask.height - full.depth) - (rest.mask.height - rest.depth)   # (level with it)
        picture = numpy.asarray(rest.mask)[max(-down, 0):, :kept.shape[1]]
        picture = picture[:kept.shape[0] - max(down, 0)]
        kept[max(down, 0):max(down, 0) + picture.shape[0], :picture.shape[1]] = picture
        if (kept - ink_there).clip(0).sum() > 0.02 * ink_there.sum():
            continue                                             # not the same letters: never mind
        colours[ink_there - kept > 0] = rgb
    return pictured(full, Image.fromarray(colours), dpi)


def ink_in(latex: str, prop, dpi: int, frame: Frame | None = None) -> Ink | None:  # type: ignore[no-untyped-def]
    """The formula's ink, drawn here, in this frame. None if it can't be."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            found = khmer_ink(latex, prop, dpi, frame) if KHMER.search(latex) else None
            return found or own_ink(latex, prop, dpi, frame)
    except (ValueError, RuntimeError, ZeroDivisionError):
        return None


def colour_parts(latex: str) -> tuple[str, list[tuple[str, str, str]]]:
    """The formula with no colours, and for each colour in it: the formula with that part
    hidden, and the colour (its model, HTML or rgb, and its name)."""
    parts = []
    commands = len(COLOUR.findall(latex))
    for number in range(commands):
        without, model, name = one_colour(latex, number)
        parts.append((without, model, name))
    return one_colour(latex, None)[0], parts


def one_colour(latex: str, hidden: int | None) -> tuple[str, str, str]:
    """The formula with each coloured part in { }, the one of this number hidden."""
    model = name = ""
    number = 0
    while (found := COLOUR.search(latex)) is not None:
        start = skip_spaces(latex, found.end())
        if found[1] == "textcolor" and latex[start:start + 1] == "{":
            end = group_end(latex, start)
            inside, start = latex[start + 1:end - 1], found.start()
        elif found[1] == "textcolor":                            # \\textcolor{red} x: one letter
            letter = re.compile(r"\\[a-zA-Z]+|\\.|.|$").match(latex, start)
            inside, end, start = letter[0] if letter else "", letter.end() if letter else start, found.start()
        else:                                                    # \\color{red}: to the group's end
            begin, end = enclosing_group(latex, found.start())
            inside, start = latex[found.end():end], found.start()
            if latex[begin:start].strip():                       # (a + after letters keeps its room)
                inside = "{}" + inside
        opening = "{"
        if number == hidden:
            opening, model, name = r"\phantom{", found[2] or "", found[3]
        latex = latex[:start] + opening + inside + "}" + latex[end:]
        number += 1
    return latex, model, name


CACHE: dict[str, Path | None] = {"folder": None}


# A formula that ends in a space, or in {} (a piece with a matrix after it: grid.py): the
# room after its last letter is part of it.
ENDS_IN_SPACE = re.compile(r"(?:\\[ ,;:>]|~|\\hspace\{[^{}]*\}|\\h?phantom\{[^{}]*\}|\{\})\s*$")


CACHE_LIMIT = 5000                          # pictures; a few hundred bytes each
INK_VERSION = 12                            # one more when formulas are drawn differently


def use_cache_folder(folder: Path | None) -> None:
    """Keep drawn formulas in this folder, to save drawing them again next time.
    So that it doesn't grow for ever, the older half goes once there are too many."""
    CACHE["folder"] = folder
    if folder is None or not folder.is_dir():
        return
    try:
        files = sorted(folder.glob("*.png"), key=lambda file: file.stat().st_mtime)
        if len(files) > CACHE_LIMIT:
            for file in files[: len(files) // 2]:
                file.unlink()
    except OSError:                              # someone else is tidying it too: never mind
        pass


@lru_cache(maxsize=4096)
def ink(latex: str, size: float, dpi: int, display: bool) -> Ink | None:
    """The formula's ink, from the cache folder if it is there. None if mathtext
    can't read it."""
    original, latex = latex, mathtext_latex(latex, display)
    if not latex:
        return None
    try:
        import matplotlib
        import numpy  # comes with matplotlib
        from matplotlib import mathtext
        from matplotlib.font_manager import FontProperties
    except ImportError:                     # matplotlib isn't installed
        return None
    file = cache_file(f"{INK_VERSION}|{matplotlib.__version__}|{latex}|{size}|{dpi}|{display}")
    if file is not None and file.exists():
        try:
            with Image.open(file) as saved:
                found = Ink(saved.copy(), int(saved.info["depth"]))
            file.touch()                         # used: not one of the old ones to go
            return found
        except (OSError, KeyError, ValueError):   # a broken file: draw it again
            pass
    prop = FontProperties(size=size, math_fontfamily="cm")   # cm: Computer Modern, LaTeX's own font
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")      # a formula with no height warns while drawing
            arcs = khmer_ink(latex, prop, dpi) if KHMER.search(latex) else None
            if arcs is None and ENDS_IN_SPACE.search(latex):   # room after it, which mathtext's own
                arcs = own_ink(latex, prop, dpi)               # picture cuts off
            if arcs is None and has_marks(latex):
                arcs = arc_ink(latex, prop, dpi)
            if arcs is None:                     # no arcs, or mathtext changed: its own small arc
                plain = mathtext_latex(original, display, wide_arcs=False)
                drawn = mathtext.MathTextParser("agg").parse(f"${plain}$", dpi=dpi, prop=prop,
                                                             antialiased=True)
                arcs = Ink(Image.fromarray(numpy.asarray(drawn.image)), round(drawn.depth))
            found = arcs
    except (ValueError, RuntimeError, ZeroDivisionError):   # LaTeX that mathtext can't read
        return None
    if file is not None:
        save_ink(found, file)
    return found


@dataclass
class Layout:
    """A formula laid out by mathtext and drawn, and how to find its parts in the picture:
    a place (x, y) in mathtext's sums is pixel (x - left, y - top)."""
    output: Any                     # mathtext's glyphs and bars (rects: x, y, width, height)
    image: Any                      # the picture: a numpy array of ink
    left: float
    top: float
    depth: int

    @property
    def frame(self) -> Frame:
        height, width = self.image.shape
        return self.left, self.top, height, width


def laid_out(latex: str, prop, dpi: int,  # type: ignore[no-untyped-def]
             frame: Frame | None = None) -> Layout | None:
    """mathtext lays the formula out (glyphs and bars), then draws it. Done here in two
    steps, so the bars' places are known. (It is drawn here too, the way mathtext's
    to_raster does it, but on a picture tall enough for invisible space as well: with
    a \\phantom in it, to_raster cuts the bottom off.) This uses matplotlib's inner
    workings, which can change: if they do, None. frame: the corners of another formula's
    picture, to draw this one in the same place (coloured)."""
    try:
        import numpy
        from matplotlib import _mathtext
        from matplotlib.backends import backend_agg
        from matplotlib.mathtext import MathTextParser
        fontset = MathTextParser._font_type_mapping[prop.get_math_fontfamily()](   # type: ignore[attr-defined]
            prop, backend_agg.get_hinting_flag())
        box = _mathtext.Parser().parse(f"${latex}$", fontset, prop.get_size_in_points(), dpi)
        output = _mathtext.ship(box)
        glyphs, rects = output.glyphs, output.rects
        # the formula's corners: a place (x, y) is pixel (x - left, y - top). The formula's
        # box goes from y = 0 down to its baseline (y = box.height), then down its depth.
        left = min([*[x + info.metrics.xmin for x, y, info in glyphs], *[x for x, y, w, h in rects], 0]) - 1
        top = min([*[y - info.metrics.ymax for x, y, info in glyphs], *[y for x, y, w, h in rects], 0]) - 1
        right = max([*[x + info.metrics.xmax for x, y, info in glyphs],
                     *[x + w for x, y, w, h in rects], box.width]) + 1
        bottom = max([*[y - info.metrics.ymin for x, y, info in glyphs],
                      *[y + h for x, y, w, h in rects], box.height + box.depth]) + 1
        tall, broad = math.ceil(bottom - top), math.ceil(right - left)
        if frame is not None:
            left, top, tall, broad = frame
        image = numpy.zeros((tall, broad), numpy.uint8)
        shifted = _mathtext.ship(box, (-left, -top))
        for x, y, info in shifted.glyphs:
            info.font.draw_glyph_to_bitmap(image, int(x), int(y - info.metrics.iceberg), info.glyph,
                                           antialiased=True)
        for x, y, width, height in shifted.rects:
            thick = max(int(height) - 1, 0)
            row = int(y + height / 2 - 0.5) if thick == 0 else int(y)
            image[row:row + thick + 1, math.floor(x):math.ceil(x + width) + 1] = 0xFF
    except (ImportError, AttributeError, KeyError, TypeError):
        return None
    baseline = box.height - top                           # (ship puts the baseline box.height down)
    return Layout(output, image, left, top, round(image.shape[0] - baseline))


def quad(prop, dpi: int) -> float:  # type: ignore[no-untyped-def]
    """mathtext's em in pixels: \\hspace{1} is this wide."""
    from matplotlib.backends import backend_agg
    from matplotlib.mathtext import MathTextParser
    fontset = MathTextParser._font_type_mapping[prop.get_math_fontfamily()](   # type: ignore[attr-defined]
        prop, backend_agg.get_hinting_flag())
    return float(fontset.get_quad("normal", prop.get_size_in_points(), dpi))


# Khmer words in a formula, \text{គេបាន} or bare: mathtext can't draw Khmer (it has no
# Khmer letters, and doesn't put Khmer's letters in their places). See khmer_ink.
KHMER_WORDS = re.compile(
    r"\\(text|textrm|textbf|mathrm|mathbf|mathit|mathsf|mbox|operatorname)\{((?:[^{}\\]|\\.)*)\}"
    rf"|(?P<bare>{KHMER_PHRASE.pattern})")                # (Khmer words, with spaces between)
SCALES = [0.7 ** level for level in range(6)]  # a script is 0.7 as big, a script's script 0.49 ...
TAG, TAG_STEP = 0.0937, 0.0113          # the bars' widths, in em: no other bar is likely to be one
STRUT = "("                             # an invisible ( makes room above and below a word


@lru_cache(maxsize=64)
def bar_to_baseline(prop, dpi: int) -> float | None:  # type: ignore[no-untyped-def]
    """How far below a bar over an empty space (\\overline{\\hspace{1}}) the line's
    baseline is, in pixels: measured once, next to an x."""
    layout = laid_out(r"x\overline{\hspace{1}}", prop, dpi)
    if layout is None or not layout.output.glyphs or not layout.output.rects:
        return None
    return float(layout.output.glyphs[0][1] - layout.output.rects[0][1])


PHANTOM = re.compile(r"\\h?phantom\s*\{")


def hidden_khmer(latex: str) -> str:
    """Khmer words in a \\phantom{..} (an empty space as wide as what is in it, used to
    line rows up under a word like \\text{គេមាន}) become a space of that width.
    Nothing in a phantom is drawn, so the words needn't be placed (khmer_ink), only
    measured; mathtext can't measure Khmer itself (it has no Khmer letters)."""
    if not KHMER.search(latex):
        return latex
    out, start = [], 0
    for found in PHANTOM.finditer(latex):
        if found.start() < start:
            continue                                   # a phantom inside one already done
        depth, end = 1, found.end()
        while end < len(latex) and depth:
            depth += {"{": 1, "}": -1}.get(latex[end], 0) if latex[end - 1] != "\\" else 0
            end += 1
        inside = latex[found.end():end - 1]
        out += [latex[start:found.end()], KHMER_WORDS.sub(khmer_space, inside), "}"]
        start = end
    return "".join(out) + latex[start:]


def khmer_space(match: re.Match[str]) -> str:
    """\\hspace{..} as wide as these Khmer words would be drawn, in em."""
    text = match["bare"] if match["bare"] else match[2].replace("\\ ", " ").replace("\\,", " ")
    if not KHMER.search(text):
        return match[0]
    width = khmer_width(text, match[1] in ("textbf", "mathbf"))
    return match[0] if width is None else r"\hspace{" + f"{width:.4f}" + "}"


@lru_cache(maxsize=256)
def khmer_width(text: str, bold: bool) -> float | None:
    """How wide Khmer words are in a formula, in em: the same at any size."""
    try:
        from matplotlib.font_manager import FontProperties
        from matplotlib.ft2font import FT2Font
    except ImportError:
        return None
    size, dpi = 12.0, 100
    font = FT2Font(str(font_file(KHMER_FONT, "B" if bold else "")))
    font.set_size(size * KHMER_SIZE, dpi)
    font.set_text(text, 0)
    return float(font.get_width_height()[0] / 64 / quad(FontProperties(size=size, math_fontfamily="cm"), dpi))


@dataclass
class KhmerWords:
    text: str
    bold: bool
    tag: float                      # how wide its bar is, in mathtext's em


# Formulas are drawn bigger than the words around them (LaTeX's letters are small), so
# a Khmer word in one is drawn smaller again, to come out about the size of the text.
KHMER_SIZE = 0.85


def khmer_ink(latex: str, prop, dpi: int,  # type: ignore[no-untyped-def]
              frame: Frame | None = None) -> Ink | None:
    """The formula with its Khmer words in place, shaped like Khmer is written.

    Each Khmer word becomes an empty space exactly as wide as the word, starting with a
    short bar (\\overline{\\hspace{..}}) whose width is this word's own tag. mathtext lays
    the formula out with those; each bar then says where its word goes and how big it is
    (in a script it is smaller). The bars are rubbed out and the words drawn there by
    matplotlib's FreeType, which shapes Khmer. None if mathtext changed and the bars
    can't be found."""
    try:
        import numpy
        from matplotlib.ft2font import FT2Font
    except ImportError:
        return None
    size = prop.get_size_in_points()
    em = quad(prop, dpi)
    words: list[KhmerWords] = []

    def shaped(text: str, bold: bool, points: float):  # type: ignore[no-untyped-def]
        font = FT2Font(str(font_file(KHMER_FONT, "B" if bold else "")))
        font.set_size(points, dpi)
        font.set_text(text, 0)
        return font

    def placeholder(match: re.Match[str]) -> str:
        text = match["bare"] if match["bare"] else match[2].replace("\\ ", " ").replace("\\,", " ")
        if not KHMER.search(text):
            return match[0]
        bold = match[1] in ("textbf", "mathbf")
        width = shaped(text, bold, size * KHMER_SIZE).get_width_height()[0] / 64 / em
        tag = TAG + TAG_STEP * len(words)              # each word's bar a different width
        words.append(KhmerWords(text, bold, tag))
        return (r"{\overline{\hspace{" + f"{tag:.4f}" + r"}}\hspace{" + f"{max(width - tag, 0):.4f}"
                + r"}\rlap{\phantom{" + STRUT + "}}}")

    layout = laid_out(KHMER_WORDS.sub(placeholder, latex), prop, dpi, frame)
    if layout is None or not words:
        return None
    if has_marks(latex):
        draw_arcs(layout, em, hidden=frame is not None)
    drop = bar_to_baseline(prop, dpi)
    if drop is None:
        return None
    rects = list(layout.output.rects)
    image = layout.image
    pictures = []                                      # (bitmap, its left and top in the picture)
    for word in words:
        # The word's bar: its tag's width, at full size or a script's size.
        found = next(((rect, scale) for rect in rects for scale in SCALES
                      if abs(rect[2] - word.tag * em * scale) < TAG_STEP / 4 * em * scale), None)
        if found is None:
            if frame is not None:                      # a hidden one (coloured): only its room
                continue
            return None
        rect, scale = found
        rects.remove(rect)
        points = size * scale * KHMER_SIZE
        x, y, width, thickness = rect
        left, baseline = x - layout.left, y - layout.top + drop * scale
        x0, x1 = math.floor(left) - 1, math.ceil(left + width) + 2
        y0, y1 = math.floor(y - layout.top) - 1, math.ceil(y - layout.top + thickness) + 1
        image[max(y0, 0):max(y1, 0), max(x0, 0):max(x1, 0)] = 0           # rub out the bar
        font = shaped(word.text, word.bold, points)
        font.draw_glyphs_to_bitmap(antialiased=True)
        bitmap = numpy.asarray(font.get_image())
        descent = font.get_descent() / 64
        pictures.append((bitmap, round(left), round(baseline + descent) - bitmap.shape[0]))
    # The words may reach higher or lower than the formula: make room.
    grow_top = max([0] + [-top for _, _, top in pictures])
    grow_left = max([0] + [-left for _, left, _ in pictures])
    places = [(bitmap, left + grow_left, top + grow_top) for bitmap, left, top in pictures]
    height = max([image.shape[0] + grow_top] + [top + bitmap.shape[0] for bitmap, _, top in places])
    width = max([image.shape[1] + grow_left] + [left + bitmap.shape[1] for bitmap, left, _ in places])
    canvas = numpy.zeros((height, width), dtype=numpy.uint8)
    canvas[grow_top:grow_top + image.shape[0], grow_left:grow_left + image.shape[1]] = image
    for bitmap, left, top in places:
        area = canvas[top:top + bitmap.shape[0], left:left + bitmap.shape[1]]
        area[...] = numpy.maximum(area, bitmap[:area.shape[0], :area.shape[1]])
    depth = layout.depth + (height - grow_top - image.shape[0])          # deeper if a word hangs lower
    return Ink(Image.fromarray(canvas), depth, layout.frame)


def arc_ink(latex: str, prop, dpi: int) -> Ink | None:  # type: ignore[no-untyped-def]
    """The formula, with each double overline (see ARC) drawn as one arc: the two bars
    are rubbed out and an arc is drawn from the bottom one's ends up to the top one.
    None if mathtext changed (see laid_out): then it is drawn with the small arc."""
    return own_ink(latex, prop, dpi)


def own_ink(latex: str, prop, dpi: int, frame: Frame | None = None) -> Ink | None:  # type: ignore[no-untyped-def]
    """The formula laid out and drawn here (laid_out), its marks too."""
    layout = laid_out(latex, prop, dpi, frame)
    if layout is None:
        return None
    if has_marks(latex):
        draw_arcs(layout, quad(prop, dpi), hidden=frame is not None)
    return Ink(Image.fromarray(layout.image), layout.depth, layout.frame)


def draw_arcs(layout: Layout, em: float, hidden: bool = False) -> None:
    """The marks (see STEP) drawn: bars stacked over the letters, each STEP narrower going
    down, are an arc (2), an arrow (3; 5 to the left, 6 both ways) or a brace (4,
    \\overbrace); under them, each STEP wider going down, an arrow (3, 5, 6) or a brace (4,
    \\underbrace). A bar over the letters and one under
    them CANCEL wider: a slash (\\cancel). em: mathtext's em in pixels (quad). hidden: some of
    its letters may be missing (coloured)."""
    import numpy
    output, image, left, top = layout.output, layout.image, layout.left, layout.top
    bars = sorted(output.rects, key=lambda rect: rect[1])
    used: list[tuple[float, ...]] = []

    def wider_by(bar: tuple[float, ...], other: tuple[float, ...], ems: float) -> bool:
        """other starts where bar does and is ems wider (at full size, or a script's)."""
        if bar is other or abs(bar[0] - other[0]) > 0.01:
            return False
        difference = other[2] - bar[2]
        return any(abs(difference - ems * em * scale) < 0.05 * ems * em * scale for scale in SCALES)

    def next_in_stack(bar: tuple[float, ...], down_wider: bool) -> tuple[float, ...] | None:
        """The next bar down where this one starts, if it is close and one STEP narrower
        (or wider): only the very next one, so a fraction's line never joins a stack."""
        following = next((other for other in bars if 0 < other[1] - bar[1] < 6 * (bar[3] + 1)
                          and abs(other[0] - bar[0]) < 0.01), None)
        if following is None or any(following is done for done in used):
            return None
        return following if (wider_by(bar, following, STEP) if down_wider
                             else wider_by(following, bar, STEP)) else None

    def box(upper: tuple[float, ...], bottom: tuple[float, ...]) -> tuple[int, int, int, int]:
        width = min(upper[2], bottom[2])                         # the letters' width
        return (math.floor(upper[0] - left), math.ceil(upper[0] + width - left) + 1,
                int(upper[1] - top), math.ceil(bottom[1] - top + bottom[3]))

    def rub_out(bar: tuple[float, ...]) -> None:
        # (a pixel more around it: mathtext rounds its bars' places a little differently)
        x0, y0 = math.floor(bar[0] - left), int(bar[1] - top)
        x1, y1 = math.ceil(bar[0] + bar[2] - left) + 1, math.ceil(bar[1] - top + bar[3])
        image[max(y0 - 1, 0):y1 + 1, max(x0 - 1, 0):x1 + 1] = 0

    def paint(picture, x0: int, y0: int) -> None:  # type: ignore[no-untyped-def]
        if y0 < 0 or x0 < 0:                                     # (off the picture's edge: cut)
            picture, y0, x0 = picture[max(-y0, 0):, max(-x0, 0):], max(y0, 0), max(x0, 0)
        picture = picture[:image.shape[0] - y0, :image.shape[1] - x0]
        height, width = picture.shape
        image[y0:y0 + height, x0:x0 + width] = numpy.maximum(image[y0:y0 + height, x0:x0 + width], picture)

    for upper in bars:
        if any(upper is bar for bar in used):
            continue
        for down_wider in (False, True):
            stack = [upper]
            while len(stack) < 6 and (following := next_in_stack(stack[-1], down_wider)) is not None:
                stack.append(following)
            heads = ARROW_HEADS.get(len(stack))
            shape = ({2: arc_picture, 4: brace_picture} if not down_wider
                     else {4: under_brace_picture}).get(len(stack))
            if shape is None and heads is None:
                continue
            used += stack
            for bar in stack:
                rub_out(bar)
            if shape is not None:
                x0, x1, y0, y1 = box(stack[0], stack[-1])
                paint(shape(x1 - x0, y1 - y0, upper[3]), x0, y0)
                continue
            # An arrow: its line where the bar by the letters was, its head as tall as 3 bars
            # and reaching a third of that past the line, into the gap by the letters.
            x0, x1, y0, y1 = box(stack[-3], stack[-1]) if not down_wider else box(stack[0], stack[2])
            height = y1 - y0
            extra = max(height // 3, 2)
            picture = arrow_picture(x1 - x0, height + extra, upper[3], heads or "right")
            if down_wider:                                       # under the letters: upside down
                paint(picture[::-1], x0, y0 - extra)
            else:
                paint(picture, x0, y0)
            break
    glyphs = output.glyphs

    def crossing(upper: tuple[float, ...], lower: tuple[float, ...]):  # type: ignore[no-untyped-def]
        """What these two bars stand for: the line through the letters between them."""
        return next((picture for narrow, wide, ems, picture in (
            (upper, lower, CANCEL, slash_picture), (upper, lower, STRIKE, strike_picture),
            (lower, upper, CANCEL, back_slash_picture), (lower, upper, STRIKE, cross_picture))
            if wider_by(narrow, wide, ems)), None)

    for upper in bars:                                           # \\cancel, \\sout, \\widecheck
        if any(upper is bar for bar in used):
            continue
        lower = next((bar for bar in bars if bar[1] > upper[1] and crossing(upper, bar) is not None
                      and not any(bar is done for done in used)), None)          # (the nearest)
        if lower is None:
            continue
        line = crossing(upper, lower)
        if not any(upper[0] <= x + info.metrics.xmin < upper[0] + min(upper[2], lower[2])
                   and upper[1] < y < lower[1] + lower[3] for x, y, info in glyphs):
            if line is back_slash_picture and lower[1] - upper[1] <= 6 * (upper[3] + 1):
                line = check_picture                             # nothing between them: \\widecheck
            elif not hidden:
                continue
        used += [upper, lower]
        rub_out(upper)
        rub_out(lower)
        x0, x1, y0, y1 = box(upper, lower)
        paint(line(x1 - x0, y1 - y0, upper[3]), x0, y0)


def arrow_picture(width: int, height: int, thickness: float, heads: str = "right"):  # type: ignore[no-untyped-def]
    """An arrow width x height pixels, its line three quarters of the way down, its head
    opening up and down a quarter of the height; drawn 4 times bigger and shrunk, so
    its edges are smooth. heads: "right", "left" or "both"."""
    import numpy
    from PIL import ImageDraw
    big = Image.new("L", (width * 4, height * 4), 0)
    pen = max(round(thickness * 4), 3)
    pen_draw = ImageDraw.Draw(big)
    shaft = height * 3                                          # three quarters down
    rise = max(height - pen, pen)                               # how far the head opens up and down
    reach = min(rise / 0.45, width * (1 if heads == "both" else 2))   # how far back it goes
    start, tip = pen // 2, width * 4 - pen // 2 - 1
    pen_draw.line((start, shaft, tip, shaft), fill=255, width=pen)
    for side in (-1, 1):
        if heads in ("right", "both"):
            pen_draw.line((tip, shaft, tip - reach, shaft + side * reach * 0.45), fill=255, width=pen)
        if heads in ("left", "both"):
            pen_draw.line((start, shaft, start + reach, shaft + side * reach * 0.45), fill=255, width=pen)
    return numpy.asarray(big.resize((width, height), Image.Resampling.BOX))


def strike_picture(width: int, height: int, thickness: float):  # type: ignore[no-untyped-def]
    """A line across the middle (\\sout)."""
    import numpy
    from PIL import ImageDraw
    big = Image.new("L", (width * 4, height * 4), 0)
    pen = max(round(thickness * 4), 3)
    middle = height * 2 + pen
    ImageDraw.Draw(big).line((0, middle, width * 4, middle), fill=255, width=pen)
    return numpy.asarray(big.resize((width, height), Image.Resampling.BOX))


def brace_picture(width: int, height: int, thickness: float):  # type: ignore[no-untyped-def]
    """A curly brace along width x height pixels, its tip up in the middle (\\overbrace):
    from each end it curls up to a line half way up, which curls up to the tip."""
    import numpy
    from PIL import ImageDraw
    big = Image.new("L", (width * 4, height * 4), 0)
    pen = max(round(thickness * 4), 3)
    w, h = width * 4, height * 4
    edge = pen // 2 + 1
    middle, curl = h / 2, min(h / 2, w / 8)

    def bend(start, corner, end):  # type: ignore[no-untyped-def]
        return [((1 - t) ** 2 * start[0] + 2 * (1 - t) * t * corner[0] + t * t * end[0],
                 (1 - t) ** 2 * start[1] + 2 * (1 - t) * t * corner[1] + t * t * end[1])
                for t in (step / 12 for step in range(13))]

    half = (bend((edge, h - edge), (edge, middle), (edge + curl, middle))
            + bend((w / 2 - curl, middle), (w / 2, middle), (w / 2, edge)))
    other = [(w - x, y) for x, y in reversed(half)]
    ImageDraw.Draw(big).line(half + other, fill=255, width=pen, joint="curve")
    return numpy.asarray(big.resize((width, height), Image.Resampling.BOX))


def under_brace_picture(width: int, height: int, thickness: float):  # type: ignore[no-untyped-def]
    """The brace upside down, its tip down (\\underbrace)."""
    return brace_picture(width, height, thickness)[::-1]


def slash_picture(width: int, height: int, thickness: float):  # type: ignore[no-untyped-def]
    """A line from the bottom left corner to the top right one (\\cancel)."""
    import numpy
    from PIL import ImageDraw
    big = Image.new("L", (width * 4, height * 4), 0)
    pen = max(round(thickness * 4), 3)
    ImageDraw.Draw(big).line((pen, height * 4 - pen, width * 4 - pen, pen), fill=255, width=pen)
    return numpy.asarray(big.resize((width, height), Image.Resampling.BOX))


def back_slash_picture(width: int, height: int, thickness: float):  # type: ignore[no-untyped-def]
    """A line from the top left corner to the bottom right one (\\bcancel)."""
    return slash_picture(width, height, thickness)[::-1]


def cross_picture(width: int, height: int, thickness: float):  # type: ignore[no-untyped-def]
    """Both of those (\\xcancel)."""
    import numpy
    slash = slash_picture(width, height, thickness)
    return numpy.maximum(slash, slash[::-1])


def check_picture(width: int, height: int, thickness: float):  # type: ignore[no-untyped-def]
    """A wide ∨ over the letters (\\widecheck)."""
    import numpy
    from PIL import ImageDraw
    big = Image.new("L", (width * 4, height * 4), 0)
    pen = max(round(thickness * 4), 3)
    ImageDraw.Draw(big).line((pen, pen, width * 2, height * 4 - pen, width * 4 - pen, pen), fill=255,
                             width=pen, joint="curve")
    return numpy.asarray(big.resize((width, height), Image.Resampling.BOX))


def arc_picture(width: int, height: int, thickness: float):  # type: ignore[no-untyped-def]
    """An arc (the top of an ellipse) filling width x height pixels, drawn 4 times bigger
    and shrunk, so its edges are smooth."""
    import numpy
    from PIL import ImageDraw
    big = Image.new("L", (width * 4, height * 4), 0)
    pen = max(round(thickness * 4), 3)
    ImageDraw.Draw(big).arc((pen // 2, pen // 2, width * 4 - pen // 2 - 1, height * 8 - pen), 180, 360,
                            fill=255, width=pen)
    return numpy.asarray(big.resize((width, height), Image.Resampling.BOX))


def is_cached(latex: str, size: float, dpi: int, display: bool = False) -> bool:
    """True if draw() would find this formula's ink in the cache folder (a matrix, a box
    or one with colours is made of parts: never, here)."""
    latex = plain_forms(latex, display)
    if CACHE["folder"] is None or in_pieces(latex) or COLOUR.search(latex):
        return False
    try:
        import matplotlib
    except ImportError:
        return False
    plain = mathtext_latex(latex, display)
    file = cache_file(f"{INK_VERSION}|{matplotlib.__version__}|{plain}|{size}|{dpi}|{display}")
    return file is not None and file.exists()


def cache_file(key: str) -> Path | None:
    folder = CACHE["folder"]
    if folder is None:
        return None
    return folder / (hashlib.sha256(key.encode()).hexdigest()[:32] + ".png")


def save_ink(found: Ink, file: Path) -> None:
    """Save the ink as a grey PNG, with its depth written inside it."""
    info = PngImagePlugin.PngInfo()
    info.add_text("depth", str(found.depth))
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        found.mask.save(file, pnginfo=info)
    except OSError:                              # no room, no permission: just don't keep it
        pass


# A picture for the screen is small, and a sharp screen blurs it when it doubles its
# size, so its thin lines look grey next to the words. Its half-inked pixels are
# made darker to make up for that: 50% ink becomes 68%, 10% becomes 28%.
DARKER = [round(255 * (ink / 255) ** 0.55) for ink in range(256)]


