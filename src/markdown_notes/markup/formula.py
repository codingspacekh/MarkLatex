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

from PIL import Image, PngImagePlugin

# LaTeX that mathtext doesn't know, and what it does know that means the same.
ALIASES = {
    r"\le": r"\leq", r"\ge": r"\geq", r"\tfrac": r"\frac", r"\lvert": "|", r"\rvert": "|",
    r"\lVert": r"\Vert", r"\rVert": r"\Vert", r"\implies": r"\Rightarrow", r"\iff": r"\Leftrightarrow",
    r"\land": r"\wedge", r"\lor": r"\vee", r"\quad": r"\ \ \ \ ", r"\qquad": r"\ \ \ \ \ \ \ \ ",
    r"\textstyle": "", r"\dbinom": r"\binom", r"\tbinom": r"\binom",
    r"\bmod": r"\ \mathrm{mod}\ ", r"\mod": r"\quad\mathrm{mod}\ ",
    # Bigger brackets: mathtext can't size them by hand, so they stay their own size.
    r"\big": "", r"\Big": "", r"\bigg": "", r"\Bigg": "", r"\bigl": "", r"\bigr": "",
    r"\Bigl": "", r"\Bigr": "", r"\biggl": "", r"\biggr": "", r"\Biggl": "", r"\Biggr": "",
    r"\limits": "", r"\nolimits": "",            # (see SIDE_LIMITS)
}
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
ARC = re.compile(r"\\(?:overset\s*\{\\frown\}|overarc|arc|wideparen|overparen)\s*\{")
ARC_MARK = r"\overline{\overline{"
# Words in a formula: \textbf{To boldly go}. mathtext has the \math... kind instead, which
# skips spaces, so they become "\ " (a space that stays).  No small caps: plain.
TEXT_STYLES = {"textbf": "mathbf", "textit": "mathit", "emph": "mathit", "textrm": "mathrm",
               "textup": "mathrm", "textnormal": "mathrm", "textsf": "mathsf", "texttt": "mathtt",
               "textsc": "mathrm"}
TEXT_COMMAND = re.compile(r"\\(" + "|".join(TEXT_STYLES) + r")\{([^{}]*)\}")


@dataclass(frozen=True)
class Formula:
    png: bytes                  # the picture
    width: int                  # in pixels
    height: int
    depth: int                  # how far it goes below the line the text sits on (like the 1 in x₁)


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
        drawn = ARC_MARK + inside + "}}" if wide else r"\overset{\frown}{" + inside + "}"
        latex = latex[:found.start()] + drawn + latex[end:]
        at = found.start() + len(drawn) - len(inside) - (2 if wide else 1)   # then look inside it
    return latex


def mathtext_latex(latex: str, display: bool, wide_arcs: bool = True) -> str:
    """Our LaTeX in words mathtext knows. A formula on its own line (display) gets
    full-size fractions, like LaTeX's \\displaystyle, which mathtext doesn't have."""
    latex = with_arcs(latex, wide=wide_arcs)
    display = display or r"\displaystyle" in latex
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
        if display and command == r"\frac":
            return r"\dfrac"
        return ALIASES.get(command, command)
    def words(match: re.Match[str]) -> str:
        return "\\" + TEXT_STYLES[match[1]] + "{" + match[2].replace(" ", "\\ ") + "}"
    latex = re.sub(r"\s*\n\s*", " ", latex)     # a new line is a space, like in LaTeX; mathtext fails on it
    latex = DEGREE.sub(r"\\degree ", LONE_PLUS.sub("^{+}", LONE_MINUS.sub(r"^{\\minus}", latex)))
    latex = PMOD.sub(r"\\quad(\\mathrm{mod}\\ \1)", TEXT_COMMAND.sub(words, latex))
    return COMMAND.sub(swap, latex).strip()


@lru_cache(maxsize=4096)                # typing re-draws the preview: don't draw it all again
def draw(latex: str, size: float, color: str, dpi: int = 72, display: bool = False) -> Formula | None:
    """The formula as a PNG picture. size is in points; at dpi=72 a point is a pixel,
    so size 15 matches a 15 pixel font. None if it can't be drawn."""
    if r"\begin{" in latex:                 # a matrix, a system of equations ...
        from markdown_notes.markup import formula_grid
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
    file = cache_file(f"{matplotlib.__version__}|{latex}|{size}|{dpi}|{display}")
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
            arcs = arc_ink(latex, prop, dpi) if ARC_MARK in latex else None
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


def arc_ink(latex: str, prop, dpi: int) -> Ink | None:  # type: ignore[no-untyped-def]
    """The formula, with each double overline (see ARC) drawn as one arc.

    mathtext lays the formula out (glyphs and bars), then draws it. Here the same is
    done in two steps, so the bars' places are known: the two bars of a double
    overline are rubbed out and an arc is drawn from the bottom one's ends up to the
    top one. This uses matplotlib's inner workings, which can change: if they do,
    None, and the formula is drawn with the small arc instead."""
    try:
        import numpy
        from matplotlib import _mathtext
        from matplotlib.backends import backend_agg
        from matplotlib.mathtext import MathTextParser
        fontset = MathTextParser._font_type_mapping[prop.get_math_fontfamily()](   # type: ignore[attr-defined]
            prop, backend_agg.get_hinting_flag())
        box = _mathtext.Parser().parse(f"${latex}$", fontset, prop.get_size_in_points(), dpi)
        output = _mathtext.ship(box)
        raster = output.to_raster(antialiased=True)
        # where to_raster put the formula's top left corner (the same sums as it does)
        left = min([*[x + info.metrics.xmin for x, y, info in output.glyphs],
                    *[x for x, y, w, h in output.rects], 0]) - 1
        top = min([*[y - info.metrics.ymax for x, y, info in output.glyphs],
                   *[y for x, y, w, h in output.rects], 0]) - 1
        image = numpy.array(raster.image)
    except (ImportError, AttributeError, KeyError, TypeError):
        return None
    bars = sorted(output.rects, key=lambda rect: rect[1])
    for upper in bars:
        lower = next((bar for bar in bars if bar is not upper and abs(bar[0] - upper[0]) < 0.01
                      and abs(bar[2] - upper[2]) < 0.01 and 0 < bar[1] - upper[1] < 6 * (upper[3] + 1)), None)
        if lower is None:
            continue
        x0, x1 = math.floor(upper[0] - left), math.ceil(upper[0] + upper[2] - left) + 1
        y0, y1 = int(upper[1] - top), int(lower[1] - top) + max(int(lower[3]) - 1, 0) + 1
        # rub out the two bars (a pixel more above and at the sides: mathtext rounds its bars'
        # places a little differently from these sums; not below, where the letters are)
        image[max(y0 - 1, 0):y1, max(x0 - 1, 0):x1 + 1] = 0
        image[y0:y1, x0:x1] = numpy.maximum(image[y0:y1, x0:x1], arc_picture(x1 - x0, y1 - y0, upper[3]))
    return Ink(Image.fromarray(image), round(raster.depth))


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


def png_size(png: bytes) -> tuple[int, int]:
    """A PNG file says how big it is in bytes 16 to 24."""
    return int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")
