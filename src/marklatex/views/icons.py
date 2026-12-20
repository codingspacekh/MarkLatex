"""The buttons' icons, drawn here with lines, so no icon font or picture files are
needed. Each is drawn on a 24 x 24 grid (like most icon sets), 4 times bigger than
it is shown and then made smaller, so its edges are smooth, also on a Retina screen.

    icon("trash", colour=DANGER) -> a CTkImage, in the colour for light and dark mode
"""
import math
from functools import lru_cache

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont

from marklatex.assets import TEXT as TEXT_FONT
from marklatex.assets import font_file
from marklatex.views.theme import TEXT

K = 4                                   # drawn this many times bigger
GRID = 24
STROKE = 1.8                            # the lines' width, on the grid


class Pen:
    """Lines on the grid, with round ends and corners."""

    def __init__(self, mask):
        self.draw = ImageDraw.Draw(mask)
        self.width = round(STROKE * K)

    def line(self, *points, closed=False):
        points = [(x * K, y * K) for x, y in points]
        if closed:
            points.append(points[0])
        self.draw.line(points, fill=255, width=self.width, joint="curve")
        radius = self.width / 2
        for x, y in points if closed else (points[0], points[-1]):   # round ends; a closed
            self.draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=255)  # shape's joint

    def box(self, left, top, right, bottom, radius=2.5):
        self.draw.rounded_rectangle((left * K, top * K, right * K, bottom * K), radius=radius * K,
                                    outline=255, width=self.width)

    def circle(self, x, y, radius, filled=False):
        box = ((x - radius) * K, (y - radius) * K, (x + radius) * K, (y + radius) * K)
        if filled:
            self.draw.ellipse(box, fill=255)
        else:
            self.draw.ellipse(box, outline=255, width=self.width)

    def arc(self, x, y, radius, start, end):
        box = ((x - radius) * K, (y - radius) * K, (x + radius) * K, (y + radius) * K)
        self.draw.arc(box, start, end, fill=255, width=self.width)

    def letter(self, text, size=17, y=12):
        font = ImageFont.truetype(str(font_file(TEXT_FONT, "B")), size * K)
        self.draw.text((12 * K, y * K), text, font=font, fill=255, anchor="mm")


def sidebar(pen):
    pen.box(3, 4, 21, 20)
    pen.line((9, 4), (9, 20))


def link(pen):
    """Two links of a chain, drawn level and then turned."""
    pen.box(0.5, 8.2, 14.5, 15.8, radius=3.8)
    pen.box(9.5, 8.2, 23.5, 15.8, radius=3.8)
    return 45


def picture(pen):
    pen.box(3, 3, 21, 21)
    pen.circle(9, 9, 2)
    pen.line((21, 15), (16, 10), (5, 21))


def logo(pen):
    """A seal with ribbons: the logo at the top of each page."""
    pen.circle(12, 9, 6)
    pen.line((8.5, 13.8), (7, 21.5), (12, 19), (17, 21.5), (15.5, 13.8))


def history(pen):
    pen.arc(12, 12, 9, 270, 540)                 # from the top, round to the left
    pen.line((3, 7), (3, 12), (8, 12))
    pen.line((12, 7), (12, 12), (15.5, 14))


def help_icon(pen):
    pen.circle(12, 12, 9.5)
    pen.letter("?", size=14, y=12.3)


def settings(pen):
    """A cog: eight teeth round a hole."""
    points = []
    for tooth in range(8):
        middle = tooth * 45
        for angle, radius in ((-15, 7.4), (-8, 10.3), (8, 10.3), (15, 7.4)):
            a = math.radians(middle + angle)
            points.append((12 + radius * math.cos(a), 12 + radius * math.sin(a)))
    pen.line(*points, closed=True)
    pen.circle(12, 12, 3)


def eye(pen):
    pen.arc(12, 20.5, 13.5, 218, 322)            # the top lid ...
    pen.arc(12, 3.5, 13.5, 38, 142)              # ... and the bottom one
    pen.circle(12, 12, 3)


def export(pen):
    """An arrow going up, out of a tray."""
    pen.line((12, 15), (12, 3))
    pen.line((7, 8), (12, 3), (17, 8))
    pen.line((3, 15), (3, 20), (21, 20), (21, 15))


def search(pen):
    pen.circle(10.5, 10.5, 6.5)
    pen.line((15.3, 15.3), (20.5, 20.5))


def pdf(pen):
    """A page with its corner folded, and lines of print."""
    pen.line((14, 2.5), (5, 2.5), (5, 21.5), (19, 21.5), (19, 7.5), closed=False)
    pen.line((14, 2.5), (14, 7.5), (19, 7.5), (14, 2.5))
    pen.line((8.5, 12.5), (15.5, 12.5))
    pen.line((8.5, 16.5), (15.5, 16.5))


def globe(pen):
    pen.circle(12, 12, 9.5)
    pen.line((2.5, 12), (21.5, 12))
    pen.draw.ellipse((7.6 * K, 2.5 * K, 16.4 * K, 21.5 * K), outline=255, width=pen.width)


def sigma(pen):
    pen.line((18, 5.5), (18, 3.5), (5.5, 3.5), (12.5, 12), (5.5, 20.5), (18, 20.5), (18, 18.5))


def markdown(pen):
    """The Markdown mark: M and an arrow down, in a box."""
    pen.box(1.5, 5, 22.5, 19, radius=3)
    pen.line((5, 15.5), (5, 8.5), (8, 12), (11, 8.5), (11, 15.5))
    pen.line((17, 8.5), (17, 15.5))
    pen.line((14.5, 13), (17, 15.5), (19.5, 13))


def plus(pen):
    pen.line((12, 5), (12, 19))
    pen.line((5, 12), (19, 12))


def folder(pen):
    pen.line((3, 19.5), (3, 5), (9.5, 5), (11.5, 7.5), (21, 7.5), (21, 19.5), closed=True)


def star(pen):
    points = []
    for corner in range(10):
        a = math.radians(-90 + corner * 36)
        radius = 9.8 if corner % 2 == 0 else 4.4
        points.append((12 + radius * math.cos(a), 12.8 + radius * math.sin(a)))
    pen.line(*points, closed=True)


def pencil(pen):
    pen.line((16.8, 3.2), (20.8, 7.2), (7.5, 20.5), (3, 21), (3.5, 16.5), closed=True)
    pen.line((14.5, 5.5), (18.5, 9.5))


def trash(pen):
    pen.line((3, 6), (21, 6))
    pen.line((8.5, 6), (8.5, 3.5), (15.5, 3.5), (15.5, 6))
    pen.line((5.5, 6), (6.5, 21), (17.5, 21), (18.5, 6))
    pen.line((10, 10.5), (10, 16.5))
    pen.line((14, 10.5), (14, 16.5))


def bullets(pen):
    for y in (6, 12, 18):
        pen.circle(4, y, 1.4, filled=True)
        pen.line((9, y), (21, y))


def quote(pen):
    pen.letter("\u201c", size=34, y=17)


def code(pen):
    pen.line((8, 6), (2.5, 12), (8, 18))
    pen.line((16, 6), (21.5, 12), (16, 18))


def chevron(pen):
    pen.line((6, 9), (12, 15), (18, 9))


def back(pen):
    pen.line((15, 6), (9, 12), (15, 18))


def forward(pen):
    pen.line((9, 6), (15, 12), (9, 18))


def check(pen):
    pen.line((5, 12.5), (10, 17.5), (19, 7))


def close(pen):
    pen.line((6, 6), (18, 18))
    pen.line((18, 6), (6, 18))


DRAWINGS = {"sidebar": sidebar, "link": link, "picture": picture, "logo": logo, "history": history,
            "help": help_icon, "settings": settings, "eye": eye, "export": export, "search": search,
            "pdf": pdf, "globe": globe, "sigma": sigma, "markdown": markdown,
            "plus": plus, "folder": folder, "star": star, "pencil": pencil, "trash": trash, "list": bullets,
            "quote": quote, "code": code, "chevron": chevron, "back": back, "forward": forward,
            "check": check, "close": close}


@lru_cache(maxsize=None)
def mask(name):
    """The icon's ink: 0 (none) to 255, 4 times its size on the grid."""
    ink = Image.new("L", (GRID * K, GRID * K), 0)
    turn = DRAWINGS[name](Pen(ink))
    if turn:
        ink = ink.rotate(turn, resample=Image.BICUBIC, center=(GRID * K / 2, GRID * K / 2))
    return ink


def painted(name, colour):
    picture = Image.new("RGBA", mask(name).size, colour)
    picture.putalpha(mask(name))
    return picture


@lru_cache(maxsize=None)
def icon(name, size=18, colour=TEXT):
    """The icon as a CTkImage this many pixels big, in colour: one colour, or a pair
    (light mode, dark mode)."""
    light, dark = (colour, colour) if isinstance(colour, str) else colour
    return ctk.CTkImage(painted(name, light), painted(name, dark), size=(size, size))
