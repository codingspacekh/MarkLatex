"""Draws a LaTeX formula as a picture, with matplotlib's "mathtext".

The preview shows these pictures, and the PDF puts them on its pages. (The web page
doesn't need them: KaTeX draws the formulas in the browser.)

mathtext knows most everyday LaTeX: fractions, roots, powers, sums, integrals,
Greek letters ... but not all of it. It has no rows and columns, so matrices and
systems of equations go to formula_grid.py, which lays those out itself. A formula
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
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from PIL import Image, PngImagePlugin

from marklatex.assets import KHMER as KHMER_FONT
from marklatex.assets import font_file
from marklatex.markup import formula_grid
from marklatex.markup.chemistry import chemistry_latex
from marklatex.markup.formula_base import Formula, group_end
from marklatex.markup.khmer import KHMER, KHMER_PHRASE

# LaTeX that mathtext doesn't know, and what it does know that means the same.
ALIASES = {
    r"\le": r"\leq", r"\ge": r"\geq", r"\tfrac": r"\frac", r"\lvert": "|", r"\rvert": "|",
    r"\lVert": r"\Vert", r"\rVert": r"\Vert", r"\implies": r"\Rightarrow", r"\iff": r"\Leftrightarrow",
    r"\land": r"\wedge", r"\lor": r"\vee", r"\quad": r"\ \ \ \ ", r"\qquad": r"\ \ \ \ \ \ \ \ ",
    r"\textstyle": "", r"\dbinom": r"\binom", r"\tbinom": r"\binom",
    r"\bmod": r"\ \mathrm{mod}\ ", r"\mod": r"\quad\mathrm{mod}\ ",
    # A \big bracket with no partner (see big_brackets) stays its own size.
    r"\big": "", r"\Big": "", r"\bigg": "", r"\Bigg": "", r"\bigl": "", r"\bigr": "",
    r"\Bigl": "", r"\Bigr": "", r"\biggl": "", r"\biggr": "", r"\Biggl": "", r"\Biggr": "",
    r"\bigm": "", r"\Bigm": "", r"\biggm": "", r"\Biggm": "",
    r"\limits": "", r"\nolimits": "",            # (see SIDE_LIMITS)
}
# How many {arguments} a command takes. LaTeX lets one letter or one command go without
# braces, \frac12 or \sqrt\pi; mathtext doesn't, so they are put in (with_braces).
ARGUMENTS = {
    "frac": 2, "dfrac": 2, "tfrac": 2, "cfrac": 2, "binom": 2, "dbinom": 2, "tbinom": 2,
    "sqrt": 1, "overline": 1, "underline": 1, "overrightarrow": 1, "overleftarrow": 1,
    "widehat": 1, "widetilde": 1, "vec": 1, "hat": 1, "bar": 1, "tilde": 1, "dot": 1, "ddot": 1,
    "mathbf": 1, "mathrm": 1, "mathit": 1, "mathbb": 1, "mathcal": 1, "mathsf": 1, "mathtt": 1,
    "mathfrak": 1, "boldsymbol": 1, "text": 1, "textbf": 1, "textit": 1, "textrm": 1,
    "operatorname": 1, "boxed": 1, "fbox": 1,
}
# Functions that LaTeX sets off with a thin space: 2 sin x, not 2sin x.
FUNCTIONS = ("arcsin", "arccos", "arctan", "sinh", "cosh", "tanh", "sin", "cos", "tan", "cot", "sec",
             "csc", "ln", "log", "lg", "exp", "det", "gcd")
FUNCTION_AFTER = re.compile(r"(?<=[\w)\]}|!'])(\\(?:" + "|".join(FUNCTIONS) + r"))(?![a-zA-Z])")
INTEGRAL = re.compile(r"\\(?:int|iint|iiint|oint)(?![a-zA-Z])")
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
# laid out as a double overline, and the two bars are then drawn as one arc (arc_ink).
ARC = re.compile(r"\\(?:overset\s*\{\\frown\}|overarc|arc|wideparen|overparen"
                 r"|(?P<arrow>overrightarrow))\s*\{")
ARC_MARK = r"\overline{\overline{"
# \overrightarrow{AB}: mathtext's arrow floats high over the letters, so it is drawn like
# an arc: three overlines keep the room, and draw_arcs draws an arrow there.
ARROW_MARK = r"\overline{\overline{\overline{"
# Words in a formula: \textbf{To boldly go}. mathtext has the \math... kind instead, which
# skips spaces, so they become "\ " (a space that stays).  No small caps: plain.
TEXT_STYLES = {"textbf": "mathbf", "textit": "mathit", "emph": "mathit", "textrm": "mathrm",
               "textup": "mathrm", "textnormal": "mathrm", "textsf": "mathsf", "texttt": "mathtt",
               "textsc": "mathrm"}
TEXT_COMMAND = re.compile(r"\\(" + "|".join(TEXT_STYLES) + r")\{([^{}]*)\}")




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
            mark, closing = (ARROW_MARK, "}}}") if wide else (r"\overrightarrow{", "}")
        else:
            mark, closing = (ARC_MARK, "}}") if wide else (r"\overset{\frown}{", "}")
        drawn = mark + inside + closing
        latex = latex[:found.start()] + drawn + latex[end:]
        at = found.start() + len(mark)                  # then look inside it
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


def spaced(latex: str) -> str:
    """The thin spaces LaTeX puts in and mathtext doesn't: before a function after a
    letter (2\\sin x, A\\cos t), and after an integral's limits (so the ∫ doesn't touch
    what is being added up)."""
    latex = FUNCTION_AFTER.sub(r"\\,\1", latex)
    out, at = [], 0
    for found in INTEGRAL.finditer(latex):
        if found.start() < at:
            continue
        end = found.end()
        while True:                                        # skip \limits and the limits
            end = skip_spaces(latex, end)
            if latex.startswith((r"\limits", r"\nolimits"), end):
                end = latex.index("limits", end) + len("limits")
            elif end < len(latex) and latex[end] in "_^":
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
    pending: list[bool] = []                               # what the next groups will be
    while at < len(latex):
        found = COMMAND.match(latex, at)
        if found:
            name = found[0]
            if name in FRACTIONS:
                out.append(r"\dfrac" if name == r"\frac" and not small[-1] else name)
                pending = [True, True]
            else:
                out.append(name)
            at = found.end()
        elif latex[at] == "\\":
            out.append(latex[at:at + 2])
            at += 2
        else:
            char = latex[at]
            if char in "^_":
                pending = [True]
            elif char == "{":
                small.append(pending.pop(0) if pending else small[-1])
            elif char == "}" and len(small) > 1:
                small.pop()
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


def mathtext_latex(latex: str, display: bool, wide_arcs: bool = True) -> str:
    """Our LaTeX in words mathtext knows. A formula on its own line (display) gets
    full-size fractions, like LaTeX's \\displaystyle, which mathtext doesn't have."""
    latex = chemistry_latex(latex)                    # \ce{2H2 + O2 -> 2H2O}: plain LaTeX first
    latex = with_arcs(big_brackets(spaced(with_braces(hidden_khmer(latex)))), wide=wide_arcs)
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
    latex = DEGREE.sub(r"\\degree ", LONE_PLUS.sub("^{+}", LONE_MINUS.sub(r"^{\\minus}", latex)))
    latex = PMOD.sub(r"\\quad(\\mathrm{mod}\\ \1)", TEXT_COMMAND.sub(words, latex))
    return long_arrows(COMMAND.sub(swap, latex).strip())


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
    if r"\begin{" in latex or r"\boxed" in latex or r"\fbox" in latex:   # a matrix, a system, a box ...
        return formula_grid.draw(latex, size, color, dpi, display, draw)
    found = ink(latex, size, dpi, display)
    if found is None:
        return None
    mask = found.mask if dpi > 100 else found.mask.point(DARKER)
    picture = Image.new("RGBA", mask.size, color)   # the colour everywhere ...
    picture.putalpha(mask)                          # ... seen only where there is ink
    png = io.BytesIO()
    picture.save(png, format="PNG")
    return Formula(png.getvalue(), picture.width, picture.height, found.depth)


@dataclass(frozen=True)
class Ink:
    """A formula before it has a colour: for each pixel, how much ink (0 to 255)."""
    mask: Image.Image
    depth: int


CACHE: dict[str, Path | None] = {"folder": None}


CACHE_LIMIT = 5000                          # pictures; a few hundred bytes each
INK_VERSION = 6                             # one more when formulas are drawn differently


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
            if arcs is None and ARC_MARK in latex:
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


def laid_out(latex: str, prop, dpi: int) -> Layout | None:  # type: ignore[no-untyped-def]
    """mathtext lays the formula out (glyphs and bars), then draws it. Done here in two
    steps, so the bars' places are known. (It is drawn here too, the way mathtext's
    to_raster does it, but on a picture tall enough for invisible space as well: with
    a \\phantom in it, to_raster cuts the bottom off.) This uses matplotlib's inner
    workings, which can change: if they do, None."""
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
        image = numpy.zeros((math.ceil(bottom - top), math.ceil(right - left)), numpy.uint8)
        shifted = _mathtext.ship(box, (-left, -top))
        for x, y, info in shifted.glyphs:
            # (matplotlib before 3.11 wants its own FT2Image: TypeError, and None below)
            info.font.draw_glyph_to_bitmap(image, int(x), int(y - info.metrics.iceberg),  # type: ignore[arg-type]
                                           info.glyph, antialiased=True)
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


def khmer_ink(latex: str, prop, dpi: int) -> Ink | None:  # type: ignore[no-untyped-def]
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

    layout = laid_out(KHMER_WORDS.sub(placeholder, latex), prop, dpi)
    if layout is None or not words:
        return None
    if ARC_MARK in latex:
        draw_arcs(layout)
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
    return Ink(Image.fromarray(canvas), depth)


def arc_ink(latex: str, prop, dpi: int) -> Ink | None:  # type: ignore[no-untyped-def]
    """The formula, with each double overline (see ARC) drawn as one arc: the two bars
    are rubbed out and an arc is drawn from the bottom one's ends up to the top one.
    None if mathtext changed (see laid_out): then it is drawn with the small arc."""
    layout = laid_out(latex, prop, dpi)
    if layout is None:
        return None
    draw_arcs(layout)
    return Ink(Image.fromarray(layout.image), layout.depth)


def draw_arcs(layout: Layout) -> None:
    """Each double overline in the picture becomes an arc, each triple one an arrow."""
    import numpy
    output, image, left, top = layout.output, layout.image, layout.left, layout.top
    bars = sorted(output.rects, key=lambda rect: rect[1])
    used: list[tuple[float, ...]] = []

    def under(upper: tuple[float, ...]) -> tuple[float, ...] | None:
        """The bar just under this one, as wide and in the same place: \\overline{\\overline{..}}."""
        return next((bar for bar in bars if bar is not upper and abs(bar[0] - upper[0]) < 0.01
                     and abs(bar[2] - upper[2]) < 0.01 and 0 < bar[1] - upper[1] < 6 * (upper[3] + 1)), None)

    for upper in bars:
        if any(upper is bar for bar in used) or (lower := under(upper)) is None:
            continue
        lowest = under(lower)
        stack = [upper, lower] + ([lowest] if lowest is not None else [])
        used += stack
        bottom = stack[-1]
        x0, x1 = math.floor(upper[0] - left), math.ceil(upper[0] + upper[2] - left) + 1
        y0, y1 = int(upper[1] - top), math.ceil(bottom[1] - top + bottom[3])
        # rub out the bars (a pixel more above and at the sides: mathtext rounds its bars'
        # places a little differently from these sums; below is the gap above the letters)
        image[max(y0 - 1, 0):y1, max(x0 - 1, 0):x1 + 1] = 0
        picture = (arrow_picture if lowest is not None else arc_picture)(x1 - x0, y1 - y0, upper[3])
        image[y0:y1, x0:x1] = numpy.maximum(image[y0:y1, x0:x1], picture)


def arrow_picture(width: int, height: int, thickness: float):  # type: ignore[no-untyped-def]
    """An arrow to the right along the bottom of width x height pixels, its head reaching
    up to the top; drawn 4 times bigger and shrunk, so its edges are smooth."""
    import numpy
    from PIL import ImageDraw
    big = Image.new("L", (width * 4, height * 4), 0)
    pen = max(round(thickness * 4), 3)
    pen_draw = ImageDraw.Draw(big)
    shaft = height * 4 - pen // 2 - 4                           # along the bottom
    reach = min(height * 4 - pen, width * 2)                    # how far back the head goes
    tip = width * 4 - pen // 2 - 1
    pen_draw.line((pen // 2, shaft, tip, shaft), fill=255, width=pen)
    for side in (-1, 1):
        pen_draw.line((tip, shaft, tip - reach, shaft + side * reach * 0.45), fill=255, width=pen)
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


