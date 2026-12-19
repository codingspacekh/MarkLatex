"""Draws a LaTeX formula as a picture, with matplotlib's "mathtext".

The preview shows these pictures, and the PDF puts them on its pages. (The web page
doesn't need them: KaTeX draws the formulas in the browser.)

mathtext knows most everyday LaTeX: fractions, roots, powers, sums, integrals,
Greek letters ... but not all of it. It has no rows and columns, so matrices and
systems of equations go to formula_grid.py, which lays those out itself. A formula
that can't be drawn gives None, and the caller shows the LaTeX as text instead.

matplotlib is big and takes a moment to load, so it is loaded the first time a
formula is drawn, not when the app starts.
"""
import io
import re
import warnings
from dataclasses import dataclass
from functools import lru_cache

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
}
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
    def swap(match: re.Match[str]) -> str:
        command = match[0]
        if command == r"\displaystyle":
            return ""
        if display and command == r"\frac":
            return r"\dfrac"
        return ALIASES.get(command, command)
    def words(match: re.Match[str]) -> str:
        return "\\" + TEXT_STYLES[match[1]] + "{" + match[2].replace(" ", "\\ ") + "}"
    latex = re.sub(r"\s*\n\s*", " ", latex)     # a new line is a space, like in LaTeX; mathtext fails on it
    latex = PMOD.sub(r"\\quad(\\mathrm{mod}\\ \1)", TEXT_COMMAND.sub(words, latex))
    return COMMAND.sub(swap, latex).strip()


@lru_cache(maxsize=256)                 # typing re-draws the preview: don't draw it all again
def draw(latex: str, size: float, color: str, dpi: int = 72, display: bool = False) -> Formula | None:
    """The formula as a PNG picture. size is in points; at dpi=72 a point is a pixel,
    so size 15 matches a 15 pixel font. None if it can't be drawn."""
    if r"\begin{" in latex:                 # a matrix, a system of equations ...
        from markdown_notes.markup import formula_grid
        return formula_grid.draw(latex, size, color, dpi, display, draw)
    latex = mathtext_latex(latex, display)
    if not latex:
        return None
    try:
        import matplotlib
        from matplotlib import mathtext
        from matplotlib.font_manager import FontProperties
    except ImportError:                     # matplotlib isn't installed
        return None
    prop = FontProperties(size=size, math_fontfamily="cm")   # cm: Computer Modern, LaTeX's own font
    text = f"${latex}$"
    try:
        # transparent: no white box around the formula
        with warnings.catch_warnings(), matplotlib.rc_context({"savefig.transparent": True}):
            warnings.simplefilter("ignore")      # a formula with no height warns while drawing
            # The same sizes math_to_image() works out, in points (pixels at 72 dpi).
            _, height, depth, _, _ = mathtext.MathTextParser("path").parse(text, dpi=72, prop=prop)
            picture = io.BytesIO()
            mathtext.math_to_image(text, picture, prop=prop, dpi=dpi, format="png", color=color)
    except (ValueError, RuntimeError, ZeroDivisionError):   # LaTeX that mathtext can't read
        return None
    png = picture.getvalue()
    width_px, height_px = png_size(png)
    scale = height_px / height if height else 0
    return Formula(png, width_px, height_px, round(depth * scale))


def png_size(png: bytes) -> tuple[int, int]:
    """A PNG file says how big it is in bytes 16 to 24."""
    return int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")
