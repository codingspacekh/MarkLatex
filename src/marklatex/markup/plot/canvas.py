"""What every part of the painter uses: the colours, and a Canvas with the drawing's
size and the little things everything draws with (labels, arrows, line styles)."""
import math

from marklatex.markup.plot.geometry import Point
from marklatex.markup.plot.measure import bounds, is_graph, keeps_shape, offset, toward, y_scale
from marklatex.markup.plot.parts import COLORS, Item, Panel


class Colours:
    """Colour names to colours, for the light or the dark theme."""

    def __init__(self, dark: bool, paper: str):
        self.dark, self.paper = dark, paper
        self.ink = "#dce4ee" if dark else "#1f2328"

    def of(self, name: str, default: str = "black") -> str:
        chosen = COLORS[name or default][1 if self.dark else 0]
        return {"INK": self.ink, "PAPER": self.paper}.get(chosen, chosen)


LAYERS = {"under": 0.5, "shape": 1.5, "mark": 2.5}      # fills, then lines and shapes, then marks


class Canvas:
    """One panel's matplotlib Axes, sized to fit everything in the panel, and the
    little things every kind is drawn with."""

    def __init__(self, axes, panel: Panel, colours: Colours):  # type: ignore[no-untyped-def]
        self.axes, self.panel, self.colours = axes, panel, colours
        self.legend = next((item for item in panel.items if item.kind == "legend"), None)
        from matplotlib import rcParams
        self.text_size = float(rcParams["font.size"])          # 9 points, or the block's font: 11
        left, right, bottom, top = bounds(panel.items)
        self.middle = ((left + right) / 2, (bottom + top) / 2)    # labels go away from it
        self.span = max(right - left, top - bottom) or 1.0     # marks are sized from it
        self.index = 0                                          # the item being drawn
        self.captions: list[Item] = []                          # drawn last: under everything
        graph = is_graph(panel)
        exact = any(item.kind == "axes" and "exact" in item.words for item in panel.items)
        pad_x = (right - left or 1) * (0.0 if exact else 0.08 if graph else 0.04)   # axes: ..., exact:
        pad_y = (top - bottom or 1) * (0.0 if exact else 0.12 if graph else 0.06)   # not past their range
        self.view = (left - pad_x, right + pad_x, bottom - pad_y, top + pad_y)
        axes.set_xlim(self.view[0], self.view[1])
        axes.set_ylim(self.view[2], self.view[3])
        axes.axis("off")
        if keeps_shape(panel):
            axes.set_aspect(y_scale(panel), adjustable="box")   # a circle stays round, a square square

    def lowest(self, texts: list | None = None) -> float:  # type: ignore[type-arg]
        """Just under the lowest words (in axes units: 0 is the bottom of the drawing), so a
        caption or title written there covers none of them."""
        renderer = self.measuring()
        to_axes = self.axes.transAxes.inverted()
        bottoms = [to_axes.transform((0, words.get_window_extent(renderer).y0))[1]
                   for words in (self.axes.texts if texts is None else texts) if words.get_text()]
        return min([0.0, *bottoms]) - 0.04

    def measuring(self):  # type: ignore[no-untyped-def]
        """What measures words: the drawing's place on the page is worked out first."""
        figure = self.axes.figure
        if not hasattr(figure.canvas, "get_renderer"):    # a bare Figure: give it a canvas to measure on
            from matplotlib.backends.backend_agg import FigureCanvasAgg
            FigureCanvasAgg(figure)
        self.axes.apply_aspect()
        return figure.canvas.get_renderer()

    def keep_apart(self, texts: list) -> None:  # type: ignore[type-arg]
        """Leave out each of these words that would be written over one before it."""
        renderer = self.measuring()
        kept: list = []  # type: ignore[type-arg]
        for words in texts:
            box = words.get_window_extent(renderer)
            box = box.padded(0.12 * box.height, -0.12 * box.height)   # (a little room beside them, but
                                                           # not what a font leaves over and under)
            if any(box.overlaps(other) for other in kept):
                words.remove()
            else:
                kept.append(box)

    # ---------- helpers
    def colour(self, item: Item) -> str:
        return self.colours.of(item.color)

    def z(self, layer: str) -> float:
        """The layer, and inside it the order the lines were written in."""
        return LAYERS[layer] + self.index * 1e-4

    def away(self, at: Point, centre: Point | None = None) -> tuple[float, float]:
        """The direction from the middle of the drawing (or centre) out to a point."""
        centre = centre or self.middle
        direction = (at[0] - centre[0], at[1] - centre[1])
        return direction if math.hypot(*direction) > 1e-9 else (0, 1)

    def line_style(self, item: Item) -> dict:  # type: ignore[type-arg]
        style = {"color": self.colour(item), "linewidth": 2.2 if "thick" in item.flags else 1.4}
        if "dashed" in item.flags:
            style["linestyle"] = (0, (4, 3))
        elif "dotted" in item.flags:
            style["linestyle"] = (0, (1, 2))
        return style

    def label(self, text: str, at: Point, side: str, color: str, **more) -> None:  # type: ignore[no-untyped-def]
        dx, dy, ha, va = offset(side)
        self.axes.annotate(text, at, xytext=(dx, dy), textcoords="offset points", ha=ha, va=va, color=color,
                           **more)

    def arrow(self, a: Point, b: Point, style: dict, both: bool = False) -> None:  # type: ignore[type-arg]
        self.axes.annotate("", xy=b, xytext=a, arrowprops=dict(
            arrowstyle="<|-|>" if both else "-|>", color=style["color"], lw=style["linewidth"],
            linestyle=style.get("linestyle", "-"), shrinkA=0, shrinkB=0, mutation_scale=9))

    def segment_labels(self, item: Item, a: Point, b: Point) -> None:
        """A line's labels: beside its middle, or at an end ("left", "right" on a
        line across, or two labels)."""
        across = abs(b[0] - a[0]) >= abs(b[1] - a[1])     # more across than up and down
        for text, side in item.labels:
            words = side.split()
            if across and ("left" in words or "right" in words):     # at the end it names: a
                end = min(a, b) if "left" in words else max(a, b)    # name beside a line's end
            elif not across and ("above" in words or "below" in words):
                end = min(a, b, key=lambda p: p[1]) if "below" in words else max(a, b, key=lambda p: p[1])
            else:                                                     # beside its middle
                end = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            self.label(text, end, side or ("above" if across else "right"), self.colour(item))

    def beside(self, text: str, a: Point, b: Point, color: str, centre: Point | None = None,
               side: str = "") -> None:
        """Words beside the middle of the side ab: on the side away from the centre."""
        middle = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if side:
            dx, dy, ha, va = offset(side)
        else:
            normal = (-(b[1] - a[1]), b[0] - a[0])
            out = self.away(middle, centre)
            if normal[0] * out[0] + normal[1] * out[1] < 0:
                normal = (-normal[0], -normal[1])
            dx, dy, ha, va = toward(normal, 4)
        self.axes.annotate(text, middle, xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                           color=color, zorder=3)
