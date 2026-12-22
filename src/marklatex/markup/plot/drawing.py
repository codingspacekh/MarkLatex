"""A whole ```plot block drawn as a picture (PNG, or SVG for a web page), kept
in the cache folder; and where a drawing goes on the page (place:, align:)."""
import io
import logging
import re
import warnings
from dataclasses import dataclass
from functools import lru_cache

from PIL import Image, PngImagePlugin

from marklatex.assets import KHMER as KHMER_FONT
from marklatex.assets import TEXT as TEXT_FONT
from marklatex.assets import font_file
from marklatex.markup.formulas import formula
from marklatex.markup.khmer import has_khmer
from marklatex.markup.plot.measure import TALLEST, bounds, keeps_shape, panel_height, y_scale
from marklatex.markup.plot.painter import Colours, Painter
from marklatex.markup.plot.parts import Panel
from marklatex.markup.plot.reader import read

PLACED = re.compile(r"^\s*place\s*:\s*(right|left)(?:\s+(\d+(?:\.\d+)?)\s*%)?\s*$",
                    re.MULTILINE | re.IGNORECASE)


SHARE = 0.4                                                # a drawing beside the words: 40% wide


WIDEST_SHARE = 0.7


def placement(source: str) -> str:
    """ "right" or "left" if the block says place: right (beside the words), else ""."""
    found = PLACED.search(source)
    return found[1].lower() if found else ""


ALIGNED = re.compile(r"^\s*align\s*:\s*(left|center|centre|right)\s*$", re.MULTILINE | re.IGNORECASE)


def alignment(source: str) -> str:
    """ "left", "right" or "center" (if it doesn't say): where a drawing on its own
    line goes. Left starts it where the words start (in a list item, under its words)."""
    found = ALIGNED.search(source)
    return found[1].lower().replace("centre", "center") if found else "center"


def share(source: str) -> float:
    """How much of the width a drawing beside the words takes: place: right 50% -> 0.5.
    40% if it doesn't say; never more than 70%, so there is room for words."""
    found = PLACED.search(source)
    if not found or not found[2]:
        return SHARE
    return min(max(float(found[2]) / 100, 0.1), WIDEST_SHARE)


BESIDE = 7.0                                               # cm: a drawing beside the words


ROOMIER = 1.35                                             # ... if it is wider than this many times that,
DRAWN_AT = 1.05                                            # it is drawn again, this many times as wide


def beside_source(source: str, cm: float = BESIDE) -> str:
    """A drawing with place: right goes beside the words, about 7 cm wide. Drawn at its
    own size (5 inches) and then shrunk, its words would come out too small. So it is
    drawn about as wide as it is shown (width: 7.4). Not if it says its own width, or
    isn't much wider already (unless it says how wide it is shown, place: right 50%)."""
    if re.search(r"^\s*width\s*:", source, re.MULTILINE | re.IGNORECASE):
        return source
    wide = round(cm * DRAWN_AT, 1)
    chosen = (found := PLACED.search(source)) is not None and bool(found[2])
    drawn = None if chosen else draw(source, dpi=50)
    if not chosen and (drawn is None or drawn.width / 50 * 2.54 <= round(cm * ROOMIER, 1)):
        return source
    return f"{source}\nwidth: {wide:g}"


# ---------------------------------------------------------------- drawing

@dataclass
class Drawing:
    data: bytes                                            # PNG or SVG
    width: int                                             # pixels (PNG)
    height: int
    problems: list[str]


DRAWING_FONTS = [(TEXT_FONT, ""), (TEXT_FONT, "I"), (TEXT_FONT, "B"), (KHMER_FONT, ""), (KHMER_FONT, "B")]


TEXT_SIZE = 9.0                                            # points


WIDTH = 5.0                                                # inches: a graph's width


DRAWING_VERSION = 12      # change it when drawings change: old ones in the cache are then not used


@lru_cache(maxsize=1)
def text_font() -> str:
    """Our text font (Source Sans 3) for the words in drawings, if it is there."""
    from matplotlib import font_manager
    try:
        for family, style in DRAWING_FONTS:
            font_manager.fontManager.addfont(str(font_file(family, style)))
    except (OSError, RuntimeError):
        return "DejaVu Sans"
    return TEXT_FONT


@lru_cache(maxsize=256)
def draw(source: str, dpi: int = 100, dark: bool = False, paper: str = "#ffffff",
         kind: str = "png") -> Drawing | None:
    """The block drawn as a picture ("png"), or as SVG for a web page ("svg").
    None if nothing in it could be drawn. PNGs are kept in the cache folder."""
    try:
        import matplotlib
    except ImportError:
        return None
    versions = f"{DRAWING_VERSION}|{matplotlib.__version__}"
    file = formula.cache_file(f"plot|{versions}|{source}|{dpi}|{dark}|{paper}|{kind}")
    if file is not None and kind == "png" and file.exists():
        try:
            with Image.open(file) as saved:
                problems = [p for p in saved.info.get("problems", "").split("\n") if p]
                found = Drawing(file.read_bytes(), saved.width, saved.height, problems)
            file.touch()
            return found
        except OSError:                                    # a broken file: draw it again
            pass
    panels, problems = read(source)
    if not panels:
        return None
    try:
        data = render(panels, dpi, Colours(dark, paper), kind)
    except (ValueError, RuntimeError, OverflowError):      # matplotlib refused
        return None
    if kind == "svg":
        return Drawing(data, 0, 0, problems)
    with Image.open(io.BytesIO(data)) as image:
        found = Drawing(data, image.width, image.height, problems)
        if file is not None:
            info = PngImagePlugin.PngInfo()
            info.add_text("problems", "\n".join(problems))
            try:
                file.parent.mkdir(parents=True, exist_ok=True)
                image.save(file, pnginfo=info)
            except OSError:                                # no room, no permission: don't keep it
                pass
    return found


def problems(source: str) -> list[str]:
    """What is wrong with a block, to be shown under its drawing: its lines that can't be
    read, or that there is nothing in it to draw."""
    panels, found = read(source)
    return found if panels else found or ["nothing to draw"]


def svg_data(source: str) -> str | None:
    """The drawing for a web page: SVG, so it stays sharp when zoomed."""
    drawn = draw(source, kind="svg")
    return None if drawn is None else drawn.data.decode("utf-8")


DOLLAR = re.compile(r"(?<!\\)\$")


SHARP = 300                     # dpi of a formula put into a drawing (an SVG drawing can grow)


def as_latex(text: str) -> str:
    """Words with $formulas$ in them as one formula: "ចម្ងាយ $d$" -> "\\text{ចម្ងាយ }d"."""
    pieces = DOLLAR.split(text)
    out = []
    for number, piece in enumerate(pieces):
        if number % 2:
            out.append("{" + piece + "}")
        elif piece:
            out.append(r"\text{" + piece.replace("{", r"\{").replace("}", r"\}") + "}")
    return "".join(out)


def khmer_with_maths(figure) -> None:  # type: ignore[no-untyped-def]
    """matplotlib draws words with a $formula$ in them all as a formula, and its formulas
    have no Khmer letters. So each such label is drawn as one of our formulas (which
    write Khmer words themselves, see formula.khmer_ink) and put where the label was."""
    from matplotlib.colors import to_hex
    from matplotlib.offsetbox import AnnotationBbox, OffsetImage
    from matplotlib.text import Text
    labels = [text for text in figure.findobj(Text) if text.get_visible() and text.get_rotation() == 0
              and DOLLAR.search(text.get_text()) and has_khmer(text.get_text())]
    if not labels:
        return
    texts = [(label, label.get_text()) for label in labels]
    for label, _ in texts:
        label.set_text("")                                # (mathtext would draw Khmer as boxes)
    figure.canvas.draw()                                  # so each label knows its place
    for label, text in texts:
        colour = to_hex(label.get_color())
        drawn = formula.draw(as_latex(text), label.get_fontsize(), colour, dpi=SHARP)
        if drawn is None:
            label.set_text(text)
            continue
        across = {"left": 0.0, "center": 0.5, "right": 1.0}[label.get_horizontalalignment()]
        up = {"bottom": 0.0, "baseline": drawn.depth / drawn.height, "center": 0.5,
              "center_baseline": 0.5, "top": 1.0}[label.get_verticalalignment()]
        # Its anchor point, in the drawing's own numbers: they stay right when the picture
        # is cut to size as it is saved (a place in the figure would move).
        axes = label.axes or figure.axes[0]
        where = axes.transData.inverted().transform(label._get_xy_display())
        picture = OffsetImage(numpy_picture(drawn.png), zoom=72 / SHARP)
        axes.add_artist(AnnotationBbox(picture, tuple(where), xycoords="data", frameon=False, pad=0,
                                       box_alignment=(across, up), annotation_clip=False,
                                       zorder=label.get_zorder()))


def numpy_picture(png: bytes):  # type: ignore[no-untyped-def]
    import numpy
    with Image.open(io.BytesIO(png)) as picture:
        return numpy.asarray(picture.convert("RGBA"))


def render(panels: list[Panel], dpi: int, colours: Colours, kind: str) -> bytes:

    # Letters the first font hasn't got come from the next: Khmer from Kantumruy Pro
    # (matplotlib shapes it, with its libraqm), ∝, ≈ ... from DejaVu.
    chosen = [item.numbers[0] for panel in panels for item in panel.items if item.kind == "font"]
    settings = {"font.family": [text_font(), KHMER_FONT, "DejaVu Sans"],
                "font.size": chosen[0] if chosen else TEXT_SIZE,      # font: 11
                "mathtext.fontset": "cm", "text.color": colours.ink,
                "svg.fonttype": "path", "svg.hashsalt": "plot"}
    # A label with Khmer and a $formula$ is measured before khmer_with_maths draws it
    # again: matplotlib would log that its formula fonts have no Khmer letters.
    quiet = logging.getLogger("matplotlib.mathtext")
    level = quiet.level
    quiet.setLevel(logging.ERROR)
    try:
        return figure_bytes(panels, dpi, colours, kind, settings)
    finally:
        quiet.setLevel(level)


PAD = 0.05                      # inches left round a drawing when it is cut to size
AXES_SHARE = 0.775              # how much of a figure matplotlib gives to what is drawn in it
CLOSE = 0.01                    # inches: a drawing this near the size it asked for is that size


def figure_bytes(panels: list[Panel], dpi: int, colours: Colours, kind: str, settings: dict) -> bytes:
    """The picture, cut to what is drawn. matplotlib's own size for it is with room all round,
    so to be as wide as its width: says (and as high as its height:), it is drawn, measured,
    and drawn again with what was missing added."""
    from matplotlib import rc_context
    with rc_context(settings), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        asked = {item.kind: item.numbers[0] / 2.54 for panel in panels for item in panel.items
                 if item.kind in ("width", "height")}      # width: 12, height: 6 (cm)
        room = {name: size / AXES_SHARE for name, size in asked.items()}
        figure = drawn_figure(panels, colours, room)
        for _ in range(4 if asked else 0):
            box = figure.get_tightbbox(figure.canvas.get_renderer())
            missing = {name: asked[name] - 2 * PAD - size for name, size in
                       (("width", box.width), ("height", box.height)) if name in asked}
            if all(abs(size) < CLOSE for size in missing.values()):
                break
            # (never more than twice: a drawing that keeps its shape can't fill any size)
            larger = {name: min(max(room[name] + size / AXES_SHARE, 0.3), 2 * asked[name])
                      for name, size in missing.items()}
            if larger == room:
                break
            room = larger
            figure = drawn_figure(panels, colours, room)
        output = io.BytesIO()
        figure.savefig(output, format=kind, dpi=dpi, bbox_inches="tight", pad_inches=PAD, transparent=True)
    return output.getvalue()


def drawn_figure(panels: list[Panel], colours: Colours, chosen: dict[str, float]):  # type: ignore[no-untyped-def]
    """The panels on a figure as wide and high as chosen (inches), or as they need."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    width = WIDTH if len(panels) == 1 else min(6.5, 2.4 * len(panels))
    if len(panels) == 1 and keeps_shape(panels[0]):    # a tall drawing gets narrower instead
        left, right, bottom, top = bounds(panels[0].items)
        tall = (top - bottom) * y_scale(panels[0])
        width = min(WIDTH, max(0.8, TALLEST * (right - left) / max(tall, 1e-9)))
    width = chosen.get("width", width)
    each = width / len(panels)
    height = chosen.get("height", max(panel_height(panel, each, len(panels), "width" in chosen)
                                              for panel in panels))
    figure = Figure(figsize=(width, height))
    FigureCanvasAgg(figure)
    for axes, panel in zip(figure.subplots(1, len(panels), squeeze=False)[0], panels, strict=True):
        Painter(axes, panel, colours).paint()
    khmer_with_maths(figure)
    if any(item.kind == "frame" for panel in panels for item in panel.items):
        framed(figure, colours.ink)
    return figure


FRAME_ROOM = 0.08               # inches between a drawing and the box round it (frame)


def framed(figure, ink: str) -> None:  # type: ignore[no-untyped-def]
    """A thin box round all that is drawn."""
    from matplotlib.patches import Rectangle
    box = figure.get_tightbbox(figure.canvas.get_renderer()).padded(FRAME_ROOM)
    wide, high = figure.get_size_inches()                 # (its place as a part of the figure: that
    figure.add_artist(Rectangle(                           # stays right when it is cut to size)
        (box.x0 / wide, box.y0 / high), box.width / wide, box.height / high, fill=False, edgecolor=ink,
        linewidth=0.8, transform=figure.transFigure, clip_on=False))
