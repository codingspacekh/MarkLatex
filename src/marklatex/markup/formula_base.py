"""What formula.py and formula_grid.py both use: a drawn formula, and reading
LaTeX's {groups}. formula.py draws a formula, and hands one with a grid in it
(a matrix, a system ...) to formula_grid.py, which draws each cell with it."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Formula:
    png: bytes                  # the picture
    width: int                  # in pixels
    height: int
    depth: int                  # how far it goes below the line the text sits on (like the 1 in x₁)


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
