"""What formula.py and formula_grid.py both use: a drawn formula, and reading
LaTeX's {groups}. formula.py draws a formula, and hands one with a grid in it
(a matrix, a system ...) to formula_grid.py, which draws each cell with it."""
import re
from dataclasses import dataclass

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
