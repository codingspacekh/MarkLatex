"""The PDF's sizes and colours, shared by every part of it."""





SIZE = 11.5                     # points


LINE = 6.2                      # mm from one line of text to the next


DPI = 300                       # formulas are drawn this sharp


MM = 25.4                       # mm in an inch


BULLET = "•"


# Colours, the same as the preview's light theme.
TEXT_COLOR = (31, 35, 40)


MUTED = (87, 96, 106)           # a quote's words


ACCENT = (207, 34, 46)          # bullets


CODE_BACKGROUND = (234, 238, 242)


RULE_COLOR = (208, 215, 222)


LINK_BLUE = (9, 105, 218)


def rgb(color: str) -> tuple[int, int, int]:
    """"#1a7f37" -> (26, 127, 55)"""
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
