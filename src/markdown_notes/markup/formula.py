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


def mathtext_latex(latex: str, display: bool) -> str:
    """Our LaTeX in words mathtext knows. A formula on its own line (display) gets
    full-size fractions, like LaTeX's \\displaystyle, which mathtext doesn't have."""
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
    latex = mathtext_latex(latex, display)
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
            drawn = mathtext.MathTextParser("agg").parse(f"${latex}$", dpi=dpi, prop=prop, antialiased=True)
    except (ValueError, RuntimeError, ZeroDivisionError):   # LaTeX that mathtext can't read
        return None
    mask = Image.fromarray(numpy.asarray(drawn.image))     # one byte a pixel: a grey picture
    found = Ink(mask, round(drawn.depth))
    if file is not None:
        save_ink(found, file)
    return found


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
