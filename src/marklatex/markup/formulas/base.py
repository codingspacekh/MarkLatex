"""What formula.py and grid.py both use: a drawn formula, and reading
LaTeX's {groups}. formula.py draws a formula, and hands one with a grid in it
(a matrix, a system ...) to grid.py, which draws each cell with it."""
import re
from dataclasses import dataclass

from PIL import ImageColor

from marklatex.markup.alerts import word_color

# A formula's picture is only passed on (the PDF reads its pixels and packs them its own
# way; the preview shows it): packed quickly, not small. 1 of PNG's levels 0 to 9.
FAST = 1


@dataclass(frozen=True)
class Formula:
    png: bytes                  # the picture
    width: int                  # in pixels
    height: int
    depth: int                  # how far it goes below the line the text sits on (like the 1 in x₁)
    # Lines of equations (aligned, gathered ...): each row's (top, baseline, bottom) in
    # pixels from the picture's top, for its equation number to sit level with it
    rows: tuple[tuple[int, int, int], ...] = ()


def group_end(latex: str, start: int, opening: str = "{", closing: str = "}") -> int:
    """Where the group that opens at start ends (just after its closing bracket)."""
    depth, at = 0, start
    while at < len(latex):
        if latex[at] == "\\":
            at += 2
            continue
        depth += {opening: 1, closing: -1}.get(latex[at], 0)
        at += 1
        if depth == 0:
            return at
    return len(latex)


def png_size(png: bytes) -> tuple[int, int]:
    """A PNG file says how big it is in bytes 16 to 24."""
    return int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")


# How many {arguments} a command takes. LaTeX lets one letter or one command go without
# braces, \frac12 or \sqrt\pi; mathtext doesn't, so they are put in (with_braces).
ARGUMENTS = {
    "frac": 2, "dfrac": 2, "tfrac": 2, "cfrac": 2, "binom": 2, "dbinom": 2, "tbinom": 2,
    "sqrt": 1, "overline": 1, "underline": 1, "overrightarrow": 1, "overleftarrow": 1,
    "widehat": 1, "widetilde": 1, "vec": 1, "hat": 1, "bar": 1, "tilde": 1, "dot": 1, "ddot": 1,
    "mathbf": 1, "mathrm": 1, "mathit": 1, "mathbb": 1, "mathcal": 1, "mathsf": 1, "mathtt": 1,
    "mathfrak": 1, "boldsymbol": 1, "text": 1, "textbf": 1, "textit": 1, "textrm": 1,
    "operatorname": 1, "boxed": 1, "fbox": 1,
    "stackrel": 2, "overset": 2, "underset": 2, "overbrace": 1, "underbrace": 1, "cancel": 1,
    "bcancel": 1, "xcancel": 1, "smash": 1, "hphantom": 1, "vphantom": 1, "phantom": 1,
    "check": 1, "bm": 1, "pmb": 1, "uline": 1, "sout": 1,
}

# \color{red} x and \textcolor{blue}{y}: mathtext has no colours, so they are left out here,
# and put on the picture after it is drawn (coloured in formula.py).
COLOUR = re.compile(r"\\(textcolor|color)(?![a-zA-Z])\s*(?:\[([a-zA-Z]*)\])?\s*\{([^{}]*)\}")


def plain_colour(name: str, model: str = "") -> str:
    """A colour as every part of the app knows it: a name (red) as it is, and red!50 or
    [HTML]{1A7F37} as #colour. (KaTeX and the words' {color=...} know only those.)"""
    if not model and "!" not in name:
        return name.strip()
    found = named_colour(name, model)
    return "#%02x%02x%02x" % found if found else name.partition("!")[0].strip()


def plain_colours(latex: str) -> str:
    """The formula with each of its colours as plain_colour writes it."""
    return COLOUR.sub(lambda found: f"\\{found[1]}{{{plain_colour(found[3], found[2] or '')}}}", latex)


def is_light(color: str) -> bool:
    """True for letters light enough to be on a dark page."""
    return sum(ImageColor.getrgb(color)[:3]) > 3 * 128


def named_colour(name: str, model: str = "", dark: bool = False) -> tuple[int, int, int] | None:
    """red, #1a7f37, red!50 (half of it, on white), or LaTeX's models: HTML 1A7F37, rgb 1,0,0,
    RGB 255,0,0, gray 0.5."""
    name = name.strip()
    try:
        if model == "HTML":
            return ImageColor.getrgb("#" + name)[:3]
        if model in ("rgb", "RGB", "gray"):
            shares = [float(share) * (1 if model == "RGB" else 255) for share in name.split(",")]
            shares = shares * 3 if model == "gray" else shares
            red, green, blue = (min(max(round(share), 0), 255) for share in shares)
            return red, green, blue
        first, *mixed = name.split("!")
        found = ImageColor.getrgb(word_color(first, dark) or "none")[:3]
        if mixed:
            share = float(mixed[0]) / 100
            other = (named_colour(mixed[1], dark=dark) if len(mixed) > 1 else (255, 255, 255)) or found
            red, green, blue = (round(a * share + b * (1 - share)) for a, b in zip(found, other, strict=True))
            return red, green, blue
        return found
    except ValueError:                                           # not a colour we know: left as it is
        return None


SIDESET = re.compile(r"\\sideset\s*\{")


def sidesets(latex: str) -> str:
    """\\sideset{_a^b}{'}\\sum_{n=1}^{N}, scripts at a big operator's corners, written the way
    every part of the app can draw it (mathtext and KaTeX don't know \\sideset):
    {}_a^b\\sum_{n=1}^{N}{}^{\\prime}."""
    at = 0
    while (found := SIDESET.search(latex, at)) is not None:
        start = found.end() - 1
        end = group_end(latex, start)
        if latex[end:end + 1] != "{":
            at = end
            continue
        end2 = group_end(latex, end)
        operator = re.match(r"\s*(\\[a-zA-Z]+)", latex[end2:])
        if operator is None:
            at = end2
            continue
        limits_end = end2 + operator.end()                 # its own limits, _{n=1}^{N}, first
        while (limit := re.match(r"\s*[_^]\s*", latex[limits_end:])) is not None:
            place = limits_end + limit.end()
            if latex[place:place + 1] == "{":
                limits_end = group_end(latex, place)
            elif (token := re.match(r"\\[a-zA-Z]+|.", latex[place:])) is not None:
                limits_end = place + token.end()
            else:
                break
        drawn = (corner(latex[start + 1:end - 1]) + operator[1] + latex[end2 + operator.end():limits_end]
                 + corner(latex[end + 1:end2 - 1]))
        latex = latex[:found.start()] + drawn + latex[limits_end:]
        at = found.start() + len(drawn)
    return latex


def corner(scripts: str) -> str:
    """Scripts at a corner, after an empty {}: _a^b as they are, ' as a prime up."""
    scripts = scripts.strip()
    if not scripts:
        return ""
    if scripts[0] in "_^":
        return "{}" + scripts
    return "{}^{" + scripts.replace("'", r"\prime ") + "}"
