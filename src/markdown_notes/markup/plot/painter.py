"""Draws the Items of one panel onto a matplotlib figure."""
import math

from markdown_notes.markup.plot.geometry import Point, arc_of, circle_of, radius
from markdown_notes.markup.plot.measure import (
    arrows_length,
    axes_3d_ends,
    bounds,
    curve_points,
    direction,
    is_graph,
    keeps_shape,
    nice_step,
    number_text,
    offset,
    smooth,
    spread,
    toward,
    y_scale,
)
from markdown_notes.markup.plot.parts import COLORS, MARKERS, Item, Panel, flat


class Colours:
    """Colour names to colours, for the light or the dark theme."""

    def __init__(self, dark: bool, paper: str):
        self.dark, self.paper = dark, paper
        self.ink = "#dce4ee" if dark else "#1f2328"

    def of(self, name: str, default: str = "black") -> str:
        chosen = COLORS[name or default][1 if self.dark else 0]
        return {"INK": self.ink, "PAPER": self.paper}.get(chosen, chosen)


LAYERS = {"under": 0.5, "shape": 1.5, "mark": 2.5}      # fills, then lines and shapes, then marks


class Painter:
    """Draws one panel's items on a matplotlib Axes: one method for each kind.
    Lines and shapes are layered in the order they are written: grid lines first
    stay under a shaded triangle written after them."""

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
        pad_x = (right - left or 1) * (0.08 if graph else 0.04)
        pad_y = (top - bottom or 1) * (0.12 if graph else 0.06)
        self.view = (left - pad_x, right + pad_x, bottom - pad_y, top + pad_y)
        axes.set_xlim(self.view[0], self.view[1])
        axes.set_ylim(self.view[2], self.view[3])
        axes.axis("off")
        if keeps_shape(panel):
            axes.set_aspect(y_scale(panel), adjustable="box")   # a circle stays round, a square square

    def paint(self) -> None:
        for index, item in enumerate(self.panel.items):
            self.index = index
            getattr(self, "draw_" + item.kind.replace(" ", "_"), lambda item: None)(item)
        if self.legend is not None:
            place = " ".join(self.legend.words).strip()
            if place == "right":                           # beside the graph, not on it
                self.axes.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False)
            else:
                self.axes.legend(loc=place.replace("top", "upper").replace("bottom", "lower") or "best",
                                 frameon=False)
        below = self.lowest()
        for item in self.captions:
            words = self.axes.text(0.5, below, item.text, transform=self.axes.transAxes, ha="center",
                                   va="top", color=self.colours.of(item.color or "black"),
                                   fontsize=self.text_size)
            below = self.lowest([words])
        if self.panel.title:
            self.axes.text(0.5, below, self.panel.title, transform=self.axes.transAxes, ha="center",
                           va="top", fontweight="bold")

    def lowest(self, texts: list | None = None) -> float:  # type: ignore[type-arg]
        """Just under the lowest words (in axes units: 0 is the bottom of the drawing), so a
        caption or title written there covers none of them."""
        figure = self.axes.figure
        if not hasattr(figure.canvas, "get_renderer"):    # a bare Figure: give it a canvas to measure on
            from matplotlib.backends.backend_agg import FigureCanvasAgg
            FigureCanvasAgg(figure)
        renderer = figure.canvas.get_renderer()
        self.axes.apply_aspect()
        to_axes = self.axes.transAxes.inverted()
        bottoms = [to_axes.transform((0, words.get_window_extent(renderer).y0))[1]
                   for words in (self.axes.texts if texts is None else texts) if words.get_text()]
        return min([0.0, *bottoms]) - 0.04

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

    # ---------- the kinds
    def draw_axes(self, item: Item) -> None:
        left, right, bottom, top = self.view
        ink = self.colours.ink
        style = {"color": ink, "linewidth": 1.0}
        self.arrow((left, 0), (right, 0), style)             # across the whole drawing, even
        self.arrow((0, bottom), (0, top), style)             # where x or y is below 0
        names = dict(word.split("=", 1) for word in item.words if "=" in word)
        if "numbers" in item.words:
            self.axis_numbers(item)
        if "numbers" in item.words:                          # past the arrow's tip: under it, it
            self.axes.annotate(names.get("x", ""), (right, 0), xytext=(5, 0),   # would sit on the
                               textcoords="offset points", ha="left", va="center",   # last number
                               style="italic")
        else:
            self.axes.annotate(names.get("x", ""), (right, 0), xytext=(0, -5), textcoords="offset points",
                               ha="right", va="top", style="italic")
        self.axes.annotate(names.get("y", ""), (0, top), xytext=(4, 0), textcoords="offset points",
                           ha="left", va="top", style="italic")

    def draw_axes_3d(self, item: Item) -> None:
        """Axes in space: x toward us (slanting down to the left), y across, z up."""
        style = {"color": self.colours.ink, "linewidth": 1.0}
        names = {"x": "x", "y": "y", "z": "z"} | dict(word.split("=", 1) for word in item.words)
        for (end, side), axis in zip(zip(axes_3d_ends(item, self.panel.items),
                                         ("below left", "right", "above"), strict=True), "xyz", strict=True):
            self.arrow((0, 0), end, style)
            self.label(names[axis], end, side, self.colours.ink, style="italic")
        self.label("O", (0, 0), "below right", self.colours.ink)
        if "numbers" in item.flags:
            self.axis_3d_numbers(item)

    def axis_3d_numbers(self, item: Item) -> None:
        """axes 3d: ..., numbers: a mark and a number at each step along x, y and z, up
        to a little before each arrow. x's marks go across, y's up, z's across."""
        ends = axes_3d_ends(item, self.panel.items)
        lengths = [math.hypot(*end) / math.hypot(*flat(*unit)) for end, unit in
                   zip(ends, ((1, 0, 0), (0, 1, 0), (0, 0, 1)), strict=True)]
        lengths[0] = lengths[1]                # x is drawn longer than it is (it looks short):
                                               # its numbers go as far as y's, not crowded to its end
        step = 1.0 if max(lengths) <= 12 else nice_step(max(lengths))
        small = {"fontsize": self.text_size * 0.8, "color": self.colours.ink, "textcoords": "offset points"}
        mark = {"color": self.colours.ink, "lw": 0.8, "zorder": self.z("mark")}
        size = 0.012 * self.span
        for axis, length in enumerate(lengths):
            for k in range(1, math.floor((length - 0.35 * step) / step + 1e-9) + 1):
                place = [0.0, 0.0, 0.0]
                place[axis] = k * step
                x, y = flat(*place)
                if axis == 1:                              # y goes across: an upright mark, the number below
                    self.axes.plot([x, x], [y - size, y + size], **mark)
                    self.axes.annotate(number_text(k * step), (x, y), xytext=(0, -3), ha="center",
                                       va="top", **small)
                else:                                      # x slants, z goes up: a mark across,
                                                           # the number to its left
                    self.axes.plot([x - size, x + size], [y, y], **mark)
                    self.axes.annotate(number_text(k * step), (x, y), xytext=(-4, 0), ha="right",
                                       va="center", **small)

    def draw_projections(self, item: Item) -> None:
        """projections: A B: thin dashed lines from each point to the axes (pairs of ends)."""
        style = self.line_style(item) | {"linewidth": 1.8 if "thick" in item.flags else 0.9}
        for a, b in zip(item.points[::2], item.points[1::2], strict=True):
            self.axes.plot([a[0], b[0]], [a[1], b[1]], zorder=self.z("shape"), **style)

    def axis_numbers(self, item: Item) -> None:
        """A number at each step along both axes, with a little mark, and 0 once."""
        left, right, bottom, top = bounds(self.panel.items)
        small = {"fontsize": self.text_size * 0.85, "color": self.colours.ink, "textcoords": "offset points"}
        mark = {"color": self.colours.ink, "lw": 0.8, "zorder": self.z("mark")}
        size = 0.012 * self.span
        x_step = item.numbers[0] if item.numbers else nice_step(right - left)
        y_step = item.numbers[0] if item.numbers else nice_step(top - bottom)
        for k in range(math.ceil(left / x_step - 1e-9), math.floor(right / x_step + 1e-9) + 1):
            if k:
                self.axes.plot([k * x_step] * 2, [-size, size], **mark)
                self.axes.annotate(number_text(k * x_step), (k * x_step, 0), xytext=(0, -3), ha="center",
                                   va="top", **small)
        for k in range(math.ceil(bottom / y_step - 1e-9), math.floor(top / y_step + 1e-9) + 1):
            if k:
                self.axes.plot([-size, size], [k * y_step] * 2, **mark)
                self.axes.annotate(number_text(k * y_step), (0, k * y_step), xytext=(-3, 0), ha="right",
                                   va="center", **small)
        self.axes.annotate("0", (0, 0), xytext=(-3, -3), ha="right", va="top", **small)

    def draw_squares(self, item: Item) -> None:
        """Squared paper: thin lines every step (every 2 ...), under what is written after it."""
        step = item.numbers[0] if item.numbers else 1.0
        up = item.numbers[1] if len(item.numbers) > 1 else step   # every 0.1 by 0.5: its own step up
        (x0, y0), (x1, y1) = item.points
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        style = {"color": self.colours.of(item.color or "pale grey"), "lw": 0.6, "zorder": self.z("shape")}
        for k in range(round((x1 - x0) / step) + 1):
            self.axes.plot([x0 + k * step] * 2, [y0, y1], **style)
        for k in range(round((y1 - y0) / up) + 1):
            self.axes.plot([x0, x1], [y0 + k * up] * 2, **style)

    def draw_curve(self, item: Item) -> None:
        low, high = self.view[2], self.view[3]
        runs: list[list[Point]] = [[]]
        for x, y in curve_points(item):                    # a gap where it has no value
            if math.isfinite(y) and low - (high - low) * 5 < y < high + (high - low) * 5:
                runs[-1].append((x, y))
            elif runs[-1]:
                runs.append([])
        runs = [run for run in runs if run]
        name = item.labels[0][0] if item.labels else None
        for number, run in enumerate(runs):
            self.axes.plot([p[0] for p in run], [p[1] for p in run], label=name if number == 0 else None,
                           zorder=self.z("shape"), **self.line_style(item))
        if name and self.legend is None and runs:          # no legend: the name goes at its end
            self.label(name, runs[-1][-1], item.labels[0][1] or "right", self.colour(item))

    def draw_line(self, item: Item) -> None:
        a, b = item.points
        self.axes.plot([a[0], b[0]], [a[1], b[1]], solid_capstyle="round", zorder=self.z("shape"),
                       **self.line_style(item))
        self.segment_labels(item, a, b)

    def draw_path(self, item: Item) -> None:
        drawn = smooth(item.points) if "smooth" in item.flags else item.points
        style = self.line_style(item)
        self.axes.plot([p[0] for p in drawn], [p[1] for p in drawn], solid_capstyle="round",
                       zorder=self.z("shape"), **style)
        if "arrow" in item.flags:
            self.arrow(drawn[-2], drawn[-1], style)
        for text, side in item.labels:                     # a path's label goes at its end
            self.label(text, item.points[-1], side or "right", self.colour(item))

    draw_wire = draw_path

    def draw_arrow(self, item: Item) -> None:
        self.arrow(item.points[0], item.points[1], self.line_style(item), both="both ends" in item.words)
        self.segment_labels(item, item.points[0], item.points[1])

    def draw_shape(self, item: Item, shape) -> None:  # type: ignore[no-untyped-def]
        """A rect, polygon or fill: filled with fill, edged with its colour."""
        hatched = "hatched" in item.flags                  # (a hatched fill's colour is its lines')
        fill = item.fill or (item.color if item.kind == "fill" and not hatched else "")
        shape.set_facecolor(self.colours.of(fill) if fill else "none")
        if item.kind == "fill":
            shape.set_edgecolor("none")
        elif item.color or not item.fill:                  # an edge in its colour
            shape.set_edgecolor(self.colour(item))
            shape.set_linewidth(self.line_style(item)["linewidth"])
        else:                                              # only filled: a thin edge of the same
            shape.set_edgecolor(self.colours.of(item.fill))
        self.hatch(item, shape)
        shape.set_zorder(self.z("under" if item.kind == "fill" else "shape"))
        self.axes.add_patch(shape)

    def hatch(self, item: Item, shape) -> None:  # type: ignore[no-untyped-def]
        """..., hatched: thin slanting lines across the shape, like a shaded area."""
        if "hatched" not in item.flags:
            return
        shape.set_hatch("////")
        colour = self.colours.of(item.color) if item.color else self.colours.ink
        if hasattr(shape, "set_hatchcolor"):               # (matplotlib 3.10 and later)
            shape.set_hatchcolor(colour)
            shape.set_hatch_linewidth(0.8)
        elif item.kind == "fill":                          # before: its lines are its edge's colour
            shape.set_edgecolor(colour)

    def draw_rect(self, item: Item) -> None:
        from matplotlib.patches import Rectangle
        (x0, y0), (x1, y1) = item.points
        self.draw_shape(item, Rectangle((min(x0, x1), min(y0, y1)), abs(x1 - x0), abs(y1 - y0)))
        for text, _ in item.labels:                        # its name, inside its top right corner
            self.axes.annotate(text, (max(x0, x1), max(y0, y1)), xytext=(-4, -3), textcoords="offset points",
                               ha="right", va="top", style="italic")

    def draw_polygon(self, item: Item) -> None:
        from matplotlib.patches import Polygon
        self.draw_shape(item, Polygon(item.points))
        if "sides" in item.words:                          # sides "3" "4" "5": beside each side, outside
            ps = item.points
            centre = (sum(p[0] for p in ps) / len(ps), sum(p[1] for p in ps) / len(ps))
            color = self.colours.of(item.label_color) if item.label_color else self.colours.ink
            for number, (text, _) in enumerate(item.labels):
                if text and number < len(ps):
                    self.beside(text, ps[number], ps[(number + 1) % len(ps)], color, centre)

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

    def draw_fill(self, item: Item) -> None:
        from matplotlib.patches import Polygon
        if item.lower:                                     # between y = ... and y = ...
            upper = [(x, y) for x, y in curve_points(item) if math.isfinite(y)]
            lower = [(x, y) for x, y in curve_points(item, curve=item.lower) if math.isfinite(y)]
            corners = [*upper, *lower[::-1]]
        elif item.formula:                                 # under y = ...: down to the x axis
            drawn = [(x, y) for x, y in curve_points(item) if math.isfinite(y)]
            corners = [(drawn[0][0], 0.0), *drawn, (drawn[-1][0], 0.0)]
        else:
            corners = item.points
        if not item.fill and not item.color and "hatched" not in item.flags:
            item.fill = "pale grey"
        self.draw_shape(item, Polygon(corners))

    def draw_ellipse(self, item: Item) -> None:
        """ellipse: (0, 0) radius 2 by 3: 2 across, 3 up."""
        from matplotlib.patches import Ellipse
        (across, up), style = item.numbers, self.line_style(item)
        shape = Ellipse(item.points[0], 2 * across, 2 * up, linestyle=style.get("linestyle", "-"))
        self.draw_shape(item, shape)
        for text, side in item.labels:                     # its name: up and right, outside it
            at = (item.points[0][0] + across * 0.71, item.points[0][1] + up * 0.71)
            self.label(text, at, side or "above right", self.colour(item))

    def draw_circle(self, item: Item) -> None:
        from matplotlib.patches import Circle
        style = self.line_style(item)
        centre, size = circle_of(item)
        fill = self.colours.of(item.fill) if item.fill else "none"
        shape = Circle(centre, size, facecolor=fill, edgecolor=style["color"], linewidth=style["linewidth"],
                       linestyle=style.get("linestyle", "-"), zorder=self.z("shape"))
        self.hatch(item, shape)
        self.axes.add_patch(shape)

    def draw_arc(self, item: Item) -> None:
        from matplotlib.patches import Arc
        style = self.line_style(item)
        centre, size, first, second = arc_of(item)
        self.axes.add_patch(Arc(centre, 2 * size, 2 * size, theta1=first, theta2=second, color=style["color"],
                                lw=style["linewidth"], linestyle=style.get("linestyle", "-"),
                                zorder=self.z("shape")))
        if "arrow" in item.flags:                          # an arrowhead at its end: a turn
            end = math.radians(second)
            tip = (centre[0] + size * math.cos(end), centre[1] + size * math.sin(end))
            step = 0.05 * self.span                        # back along the arc a little
            back = end - step / max(size, 1e-9)
            self.arrow((centre[0] + size * math.cos(back), centre[1] + size * math.sin(back)), tip, style)
        middle = math.radians((first + second) / 2)
        at = (centre[0] + size * math.cos(middle), centre[1] + size * math.sin(middle))
        for text, side in item.labels:                     # its label: outside its middle
            dx, dy, ha, va = offset(side) if side else toward((math.cos(middle), math.sin(middle)))
            self.axes.annotate(text, at, xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                               color=self.colour(item), zorder=3)

    def draw_sector(self, item: Item) -> None:
        from matplotlib.patches import Wedge
        centre, size, first, second = arc_of(item)
        self.draw_shape(item, Wedge(centre, size, first, second))

    def draw_label(self, item: Item) -> None:
        """Names at points: on the side asked, or out from the middle of the drawing."""
        color = self.colours.of(item.color) if item.color else self.colours.ink
        for at, (text, side) in zip(item.points, item.labels, strict=True):
            dx, dy, ha, va = offset(side) if side else toward(self.away(at), 6)
            self.axes.annotate(text, at, xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                               color=color, fontweight="bold", zorder=3)

    def draw_length(self, item: Item) -> None:
        """length: A B "6": the words beside the side AB, away from the middle."""
        for text, side in item.labels:
            self.beside(text, item.points[0], item.points[1], self.colour(item), side=side)

    def draw_right_angle(self, item: Item) -> None:
        """The little square that marks a right angle at the first point."""
        corner, a, b = item.points
        size = min(0.045 * self.span, 0.3 * min(math.dist(corner, a), math.dist(corner, b)))
        ua = ((a[0] - corner[0]) / math.dist(corner, a), (a[1] - corner[1]) / math.dist(corner, a))
        ub = ((b[0] - corner[0]) / math.dist(corner, b), (b[1] - corner[1]) / math.dist(corner, b))
        square = [(corner[0] + ua[0] * size, corner[1] + ua[1] * size),
                  (corner[0] + (ua[0] + ub[0]) * size, corner[1] + (ua[1] + ub[1]) * size),
                  (corner[0] + ub[0] * size, corner[1] + ub[1] * size)]
        self.axes.plot([p[0] for p in square], [p[1] for p in square], color=self.colour(item), lw=1,
                       zorder=self.z("mark"))

    def draw_ticks(self, item: Item) -> None:
        """Little marks across the middle of sides, for sides of equal length: | or || ..."""
        count = int(item.numbers[0]) if item.numbers else 1
        half, gap = 0.022 * self.span, 0.014 * self.span
        for a, b in zip(item.points[::2], item.points[1::2], strict=True):
            length = math.dist(a, b) or 1
            along = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
            across = (-along[1], along[0])
            middle = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            for number in range(count):
                shift = (number - (count - 1) / 2) * gap
                x, y = middle[0] + along[0] * shift, middle[1] + along[1] * shift
                self.axes.plot([x - across[0] * half, x + across[0] * half],
                               [y - across[1] * half, y + across[1] * half], color=self.colour(item), lw=1.2,
                               zorder=self.z("mark"))

    def draw_points(self, item: Item) -> None:
        marker, hollow = MARKERS[item.marker or "dot"]
        hollow = hollow or "hollow" in item.flags
        size = 8 if "big" in item.flags else 5 if marker != "o" else 4
        xs, ys, color = [p[0] for p in item.points], [p[1] for p in item.points], self.colour(item)
        if any(item.errors):
            self.axes.errorbar(xs, ys, yerr=item.errors, fmt=marker, color=color, ms=size, capsize=3, lw=1,
                               zorder=3)
        else:
            self.axes.plot(xs, ys, marker, color=color, ms=size, mew=1.2, zorder=3,
                           mfc=self.colours.paper if hollow else color, linestyle="none")
        for text, side in item.labels:
            self.label(text, item.points[0], side or "above", color if item.color else self.colours.ink)

    draw_point = draw_points

    def draw_text(self, item: Item) -> None:
        self.label(item.text, item.points[0], item.side, self.colours.of(item.color),
                   fontweight="bold" if "bold" in item.flags else "normal",
                   style="italic" if "italic" in item.flags else "normal")

    def draw_caption(self, item: Item) -> None:
        self.captions.append(item)                         # drawn at the end, under the lowest words

    def draw_angle(self, item: Item) -> None:
        from matplotlib.patches import Arc
        corner, a, b = item.points
        turns = sorted(math.degrees(math.atan2(p[1] - corner[1], p[0] - corner[0])) for p in (a, b))
        if turns[1] - turns[0] > 180:                      # the small way round, not the reflex angle
            turns = [turns[1], turns[0] + 360]
        size = 0.18 * min(math.dist(corner, a), math.dist(corner, b))
        color = self.colour(item)
        sizes = [size, size * 1.25] if "double" in item.flags else [size]   # equal angles: two arcs
        for each in sizes:
            self.axes.add_patch(Arc(corner, 2 * each, 2 * each, theta1=turns[0], theta2=turns[1], color=color,
                                    lw=1, zorder=self.z("mark")))
        middle = math.radians(sum(turns) / 2)
        reach = sizes[-1] + 0.6 * size
        for text, _ in item.labels:
            at = (corner[0] + reach * math.cos(middle), corner[1] + reach * math.sin(middle))
            self.axes.annotate(text, at, ha="center", va="center", color=color, zorder=3)

    def draw_arrows(self, item: Item) -> None:
        """A row of arrows, all one way (down 1.2), or arrows all round a point."""
        style = self.line_style(item)
        if "around" in item.words:
            count = int(item.numbers[0]) if item.numbers else 8
            inner, outer = item.numbers[1:3] if len(item.numbers) > 2 else (0.3, 1.0)
            (x, y) = item.points[0]
            for n in range(count):
                turn = 2 * math.pi * n / count
                self.arrow((x + inner * math.cos(turn), y + inner * math.sin(turn)),
                           (x + outer * math.cos(turn), y + outer * math.sin(turn)), style)
            return
        (dx, dy), length = direction(item), arrows_length(item)
        for x, y in spread(item.points, int(item.numbers[0]) if item.numbers else 3):
            self.arrow((x, y), (x + dx * length, y + dy * length), style)

    def draw_marks(self, item: Item) -> None:
        self.put_marks(item, spread(item.points, int(item.numbers[0]) if item.numbers else 5))

    def draw_grid(self, item: Item) -> None:
        step = item.numbers[0] if item.numbers else 1.0
        (x0, y0), (x1, y1) = item.points
        columns, rows = round(abs(x1 - x0) / step) + 1, round(abs(y1 - y0) / step) + 1
        self.put_marks(item, [(min(x0, x1) + c * step, min(y0, y1) + r * step)
                              for c in range(columns) for r in range(rows)])

    def draw_ring(self, item: Item) -> None:
        count = int(item.numbers[1]) if len(item.numbers) > 1 else 12
        (x, y), size = item.points[0], radius(item)
        self.put_marks(item, [(x + size * math.cos(2 * math.pi * n / count),
                               y + size * math.sin(2 * math.pi * n / count)) for n in range(count)])

    def put_marks(self, item: Item, spots: list[Point]) -> None:
        """A marker (squares, dots ...) or a "symbol" at each spot."""
        color = self.colour(item)
        if item.text:
            for x, y in spots:
                self.axes.text(x, y, item.text, ha="center", va="center", color=color,
                               fontsize=self.text_size * 0.9)
            return
        marker, hollow = MARKERS[item.marker or "dots"]
        self.axes.plot([s[0] for s in spots], [s[1] for s in spots], marker, color=color, ms=6, mew=1,
                       zorder=3, mfc=self.colours.of("pale grey") if hollow else color, linestyle="none")

    def draw_resistor(self, item: Item) -> None:
        """A circuit's resistor: a box on the wire from a to b."""
        from matplotlib.patches import Rectangle
        a, b = item.points
        length, middle = math.dist(a, b), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        long, wide = length * 0.8, length * 0.3
        self.axes.add_patch(Rectangle((middle[0] - long / 2, middle[1] - wide / 2), long, wide, zorder=2,
                                      angle=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])),
                                      rotation_point="center", facecolor=self.colours.paper,
                                      edgecolor=self.colours.ink, lw=1.3))
        # Its words start at the box's edge on their side, not at its middle (they would
        # cover the box): half the box's size across and up, as it is turned.
        turn = math.atan2(b[1] - a[1], b[0] - a[0])
        reach_x = abs(math.cos(turn)) * long / 2 + abs(math.sin(turn)) * wide / 2
        reach_y = abs(math.sin(turn)) * long / 2 + abs(math.cos(turn)) * wide / 2
        for text, side in item.labels:
            dx, dy, ha, va = offset(side or "right")
            edge = (middle[0] + math.copysign(reach_x, dx) * (abs(dx) > 1e-9),
                    middle[1] + math.copysign(reach_y, dy) * (abs(dy) > 1e-9))
            self.axes.annotate(text, edge, xytext=(dx, dy), textcoords="offset points", ha=ha, va=va)

    def draw_cell(self, item: Item) -> None:
        """A circuit's cell (battery) on the wire from a to b: a long thin line and
        a short thick one, across the wire."""
        a, b = item.points
        length, middle = math.dist(a, b), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        along = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        across, gap = (-along[1], along[0]), length * 0.12
        self.axes.plot([middle[0] - along[0] * gap * 1.5, middle[0] + along[0] * gap * 1.5],
                       [middle[1] - along[1] * gap * 1.5, middle[1] + along[1] * gap * 1.5],
                       color=self.colours.paper, lw=4, zorder=2)            # a gap in the wire
        for shift, half, width in ((-gap, length * 0.45, 1.3), (gap, length * 0.22, 3.0)):
            x, y = middle[0] + along[0] * shift, middle[1] + along[1] * shift
            dx, dy = across[0] * half, across[1] * half
            self.axes.plot([x - dx, x + dx], [y - dy, y + dy], color=self.colours.ink, lw=width, zorder=3,
                           solid_capstyle="butt")
        for text, side in item.labels:
            dx, dy, ha, va = offset(side or "left")
            self.axes.annotate(text, middle, xytext=(dx * 3, dy), textcoords="offset points", ha=ha, va=va)
