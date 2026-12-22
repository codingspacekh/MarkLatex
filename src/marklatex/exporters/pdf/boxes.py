"""Draws what a style (markup/styles.py) puts round and behind a block: its background, its
borders and its round corners."""
from fpdf import FPDF

from marklatex.exporters.pdf.style import MM, rgb
from marklatex.markup.styles import SIDES, Border, Look

CORNERS = {"TOP_LEFT": ("top", "left"), "TOP_RIGHT": ("top", "right"),
           "BOTTOM_LEFT": ("bottom", "left"), "BOTTOM_RIGHT": ("bottom", "right")}


def on_paper(pdf: FPDF, points: float) -> float:
    """Points as mm of a page that is shrunk later (font-size: 9)."""
    return points / 72 * MM / getattr(pdf, "scale", 1.0)


def border_width(pdf: FPDF, border: Border | None) -> float:
    return on_paper(pdf, border.width) if border else 0.0


def draw_box(pdf: FPDF, look: Look, left: float, top: float, width: float, height: float,
             radius: float = 0, starts: bool = True, ends: bool = True, title: float = 0) -> None:
    """The box of a look. starts and ends: False where it goes on from the page before, or on
    the next one: no line there. title: how tall the part with its title is."""
    borders = look.borders()
    if not starts:
        borders.pop("top", None)
    if not ends:
        borders.pop("bottom", None)
    lines = set(borders.values())
    whole = len(borders) == 4 and len(lines) == 1          # the same line all round
    radius = min(radius, width / 2, height / 2)
    # A corner is round if the lines of its two sides are the same (or there are none).
    # (none of it if the box is cut there by a page's end)
    corners = [name for name, (one, other) in CORNERS.items() if radius > 0
               and (whole or one not in borders and other not in borders)
               and (starts or one != "top") and (ends or one != "bottom")]

    def filled(colour: str, tall: float, round_at: list[str]) -> None:
        if colour:
            pdf.set_fill_color(*rgb(colour))
            pdf.rect(left, top, width, tall, style="F", round_corners=round_at or False,  # type: ignore[arg-type]
                     corner_radius=radius)
    filled(look.back(), height, corners)
    if title and starts:
        filled(look.back(name="title-background"), title,
               [name for name in corners if name.startswith("TOP")])
    if whole and corners:
        line = lines.pop()
        half = set_line(pdf, line) / 2
        pdf.rect(left + half, top + half, width - 2 * half, height - 2 * half, style="D",
                 round_corners=True, corner_radius=max(radius - half, 0.01))
        if line.style == "double":
            pdf.rect(left + 5 * half, top + 5 * half, width - 10 * half, height - 10 * half, style="D",
                     round_corners=True, corner_radius=max(radius - 5 * half, 0.01))
    else:
        for side in SIDES:
            if side in borders:
                draw_side(pdf, borders[side], side, left, top, width, height)
    pdf.set_dash_pattern()
    pdf.set_line_width(0.2)
    pdf.set_draw_color(0)


def set_line(pdf: FPDF, border: Border) -> float:
    """The pen for a border; how thick it is (mm). A double one is two thin lines."""
    width = border_width(pdf, border)
    pen = width / 3 if border.style == "double" else width
    pdf.set_draw_color(*rgb(border.paint()))
    pdf.set_line_width(pen)
    if border.style == "dashed":
        pdf.set_dash_pattern(dash=max(2 * pen, 0.8), gap=max(3 * pen, 1.0))   # (a pen's end is square,
    elif border.style == "dotted":                         # so each dash is longer by its width)
        pdf.set_dash_pattern(dash=0.01, gap=max(2 * pen, 0.5))
    else:
        pdf.set_dash_pattern()
    return pen


def draw_side(pdf: FPDF, border: Border, side: str, left: float, top: float, width: float,
              height: float) -> None:
    """A line along one side of a box, just inside it."""
    pen = set_line(pdf, border)
    for away in ((pen / 2, border_width(pdf, border) - pen / 2) if border.style == "double" else (pen / 2,)):
        if side in ("top", "bottom"):                      # (half a pen in: its ends are square)
            y = top + away if side == "top" else top + height - away
            pdf.line(left + pen / 2, y, left + width - pen / 2, y)
        else:
            x = left + away if side == "left" else left + width - away
            pdf.line(x, top + pen / 2, x, top + height - pen / 2)
