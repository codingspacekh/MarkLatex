"""The symbols of a circuit, each on the wire from one point to the other: a resistor,
a cell, a lamp, a switch ... Join them up with wire:, which goes under them."""
import math
from dataclasses import dataclass

from marklatex.markup.plot.canvas import Canvas
from marklatex.markup.plot.geometry import Point
from marklatex.markup.plot.measure import offset
from marklatex.markup.plot.parts import Item


@dataclass
class Wire:
    """The piece of wire a symbol goes on: its middle, which way it goes, and how long."""
    middle: Point
    along: Point                                           # a step of 1 along the wire, a to b
    across: Point                                          # and across it (to the left of a to b)
    length: float

    def at(self, along: float, across: float = 0.0) -> Point:
        """The point this far along the wire from its middle, and this far across,
        both in lengths of the wire: at(0.5) is b."""
        size = self.length
        return (self.middle[0] + (self.along[0] * along + self.across[0] * across) * size,
                self.middle[1] + (self.along[1] * along + self.across[1] * across) * size)


def wire_of(item: Item) -> Wire:
    a, b = item.points
    length = math.dist(a, b) or 1.0
    along = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
    return Wire(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), along, (-along[1], along[0]), length)


class CircuitPainter(Canvas):
    """Draws the symbols of a circuit."""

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

    # ---------- the newer symbols, each drawn with what's below

    def gap(self, wire: Wire, half: float) -> None:
        """Takes the wire away (paints over it) from half before its middle to half after."""
        ends = [wire.at(-half), wire.at(half)]
        self.axes.plot([p[0] for p in ends], [p[1] for p in ends], color=self.colours.paper, lw=4, zorder=2,
                       solid_capstyle="butt")

    def stroke(self, points: list[Point], width: float = 1.3, **more) -> None:  # type: ignore[no-untyped-def]
        self.axes.plot([p[0] for p in points], [p[1] for p in points], color=self.colours.ink, lw=width,
                       zorder=3, solid_capstyle="butt", **more)

    def shape(self, shape) -> None:  # type: ignore[no-untyped-def]
        """A patch on the wire: the paper's colour inside, so the wire doesn't show through."""
        shape.set_facecolor(self.colours.paper)
        shape.set_edgecolor(self.colours.ink)
        shape.set_linewidth(1.3)
        shape.set_zorder(2.5)
        self.axes.add_patch(shape)

    def symbol_labels(self, item: Item, wire: Wire, half_along: float, half_across: float,
                      default: str = "") -> None:
        """Its labels, just outside it: above it on a wire going across, right of it on
        one going up (or on the side asked for)."""
        reach_x = (abs(wire.along[0]) * half_along + abs(wire.across[0]) * half_across) * wire.length
        reach_y = (abs(wire.along[1]) * half_along + abs(wire.across[1]) * half_across) * wire.length
        default = default or ("above" if abs(wire.along[0]) >= abs(wire.along[1]) else "right")
        for text, side in item.labels:
            dx, dy, ha, va = offset(side or default)
            edge = (wire.middle[0] + math.copysign(reach_x, dx) * (abs(dx) > 1e-9),
                    wire.middle[1] + math.copysign(reach_y, dy) * (abs(dy) > 1e-9))
            self.axes.annotate(text, edge, xytext=(dx, dy), textcoords="offset points", ha=ha, va=va)

    def round_symbol(self, item: Item, letter: str) -> None:
        """A circle on the wire with a letter in it: A (ammeter), V (voltmeter), M (motor) ..."""
        from matplotlib.patches import Circle
        wire = wire_of(item)
        self.shape(Circle(wire.middle, 0.3 * wire.length))
        self.axes.text(*wire.middle, letter, ha="center", va="center", zorder=3,
                       fontsize=self.text_size * 1.1)
        self.symbol_labels(item, wire, 0.3, 0.3)

    def draw_ammeter(self, item: Item) -> None:
        self.round_symbol(item, "A")

    def draw_voltmeter(self, item: Item) -> None:
        self.round_symbol(item, "V")

    def draw_motor(self, item: Item) -> None:
        self.round_symbol(item, "M")

    def draw_meter(self, item: Item) -> None:
        """meter: A B "G": a circle with its letter (G, a galvanometer; Ω, an ohmmeter ...)."""
        self.round_symbol(item, item.text)

    def draw_lamp(self, item: Item) -> None:
        """A lamp: a circle with a cross in it."""
        from matplotlib.patches import Circle
        wire = wire_of(item)
        size = 0.3 * wire.length
        self.shape(Circle(wire.middle, size))
        reach = size / wire.length * math.sqrt(0.5)
        self.stroke([wire.at(-reach, -reach), wire.at(reach, reach)], 1.1)
        self.stroke([wire.at(-reach, reach), wire.at(reach, -reach)], 1.1)
        self.symbol_labels(item, wire, 0.3, 0.3)

    def draw_capacitor(self, item: Item) -> None:
        """Two plates of the same length, across the wire, with a gap between them."""
        wire = wire_of(item)
        self.gap(wire, 0.08)
        for at in (-0.08, 0.08):
            self.stroke([wire.at(at, -0.45), wire.at(at, 0.45)], 2.2)
        self.symbol_labels(item, wire, 0.08, 0.45)

    def draw_battery(self, item: Item) -> None:
        """Two cells, one after the other: long and short plates, then again."""
        wire = wire_of(item)
        self.gap(wire, 0.3)
        for at, half, width in ((-0.24, 0.45, 1.3), (-0.12, 0.22, 3.0), (0.12, 0.45, 1.3), (0.24, 0.22, 3.0)):
            self.stroke([wire.at(at, -half), wire.at(at, half)], width)
        self.stroke([wire.at(-0.12), wire.at(0.12)], 1.0, linestyle=(0, (2, 2)))
        self.symbol_labels(item, wire, 0.24, 0.45)

    def box(self, wire: Wire, half_along: float, half_across: float) -> None:
        from matplotlib.patches import Polygon
        self.shape(Polygon([wire.at(-half_along, -half_across), wire.at(half_along, -half_across),
                            wire.at(half_along, half_across), wire.at(-half_along, half_across)]))

    def diode(self, wire: Wire) -> None:
        """A triangle pointing the way the current goes (from a to b), and a bar at its tip."""
        from matplotlib.patches import Polygon
        self.shape(Polygon([wire.at(-0.2, -0.2), wire.at(-0.2, 0.2), wire.at(0.2)]))
        self.stroke([wire.at(0.2, -0.2), wire.at(0.2, 0.2)], 1.6)

    def draw_diode(self, item: Item) -> None:
        wire = wire_of(item)
        self.diode(wire)
        self.symbol_labels(item, wire, 0.2, 0.2)

    def draw_led(self, item: Item) -> None:
        """A diode, with two little arrows of light going out from it."""
        wire = wire_of(item)
        self.diode(wire)
        style = {"color": self.colours.ink, "linewidth": 1.0}
        for at in (-0.08, 0.08):
            self.arrow(wire.at(at, 0.25), wire.at(at + 0.15, 0.42), style)
        x, y = wire.across                                 # its name: away from the arrows
        away = ("left" if x > 0 else "right") if abs(x) > abs(y) else ("below" if y > 0 else "above")
        self.symbol_labels(item, wire, 0.2, 0.45, away)

    def draw_switch(self, item: Item) -> None:
        """Two contacts, and a lever from one: up and away (open), or down onto the
        other (closed)."""
        from matplotlib.patches import Circle
        wire = wire_of(item)
        self.gap(wire, 0.3)
        end = wire.at(0.3) if "closed" in item.flags else wire.at(0.28, 0.3)
        self.stroke([wire.at(-0.3), end], 1.3)
        for at in (-0.3, 0.3):
            self.shape(Circle(wire.at(at), 0.04 * wire.length))
        self.symbol_labels(item, wire, 0.3, 0.3)

    def draw_inductor(self, item: Item) -> None:
        """A coil: four bumps along the wire."""
        wire = wire_of(item)
        self.gap(wire, 0.35)
        bumps, half = 4, 0.35
        size = 2 * half / bumps / 2                         # each bump's radius
        points = []
        for bump in range(bumps):
            centre = -half + size * (2 * bump + 1)
            for step in range(13):
                turn = math.pi * (1 - step / 12)
                points.append(wire.at(centre + size * math.cos(turn), size * math.sin(turn) * 1.2))
        self.stroke(points, 1.3)
        self.symbol_labels(item, wire, 0.35, 0.2)

    def draw_variable_resistor(self, item: Item) -> None:
        """A resistor with an arrow across it, slanting up."""
        wire = wire_of(item)
        self.box(wire, 0.3, 0.12)
        self.arrow(wire.at(-0.3, -0.3), wire.at(0.3, 0.35), {"color": self.colours.ink, "linewidth": 1.1})
        self.symbol_labels(item, wire, 0.3, 0.4)

    def draw_fuse(self, item: Item) -> None:
        """A narrow box with the wire going on through it."""
        wire = wire_of(item)
        self.box(wire, 0.3, 0.1)
        self.stroke([wire.at(-0.3), wire.at(0.3)], 1.0)
        self.symbol_labels(item, wire, 0.3, 0.1)

    def draw_ground(self, item: Item) -> None:
        """Earth: a short line down from the point, then three lines across, each shorter."""
        x, y = item.points[0]
        self.stroke([(x, y), (x, y - 0.25)], 1.3)
        for number, half in enumerate((0.25, 0.16, 0.07)):
            self.stroke([(x - half, y - 0.25 - 0.09 * number), (x + half, y - 0.25 - 0.09 * number)], 1.3)
