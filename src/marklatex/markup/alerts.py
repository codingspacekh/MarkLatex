"""The colours of an alert, the coloured box GitHub draws for

    > [!TIP]
    > Check your answer by putting it back in.

Each kind has a strong colour, for its title and the line down its side, and a pale
one for behind it. The preview, the PDF and the web page all use these, and the
same colours for badges ([EASY]{.green}) and headings in a band (## Lesson {.band}).
"""
import re
from dataclasses import dataclass

# kind: (light strong, light pale, dark strong, dark pale)
ALERT_COLORS = {
    "note": ("#0969da", "#ddf4ff", "#4493f8", "#132339"),
    "tip": ("#1a7f37", "#dafbe1", "#3fb950", "#14261a"),
    "important": ("#8250df", "#fbefff", "#ab7df8", "#241b38"),
    "warning": ("#9a6700", "#fff8c5", "#d29922", "#2b2410"),
    "caution": ("#d1242f", "#ffebe9", "#f85149", "#301818"),
    # Two more, from Obsidian's callouts: a plain grey box, and a teal one.
    "quote": ("#57606a", "#f2f4f6", "#9198a1", "#1f242b"),
    "example": ("#0b7285", "#e3f6f8", "#3bc9db", "#10282c"),
}
# A coloured badge, [EASY]{.green}: its colour's name -> (light strong, light pale, dark strong, dark pale)
BADGE_COLORS = {
    "blue": ALERT_COLORS["note"], "green": ALERT_COLORS["tip"], "purple": ALERT_COLORS["important"],
    "yellow": ALERT_COLORS["warning"], "red": ALERT_COLORS["caution"], "grey": ALERT_COLORS["quote"],
    "gray": ALERT_COLORS["quote"], "teal": ALERT_COLORS["example"],
    "orange": ("#bc4c00", "#fff1e5", "#f0883e", "#2d1f12"),
    "pink": ("#bf3989", "#fde7f2", "#e275ad", "#361a29"),
}
# A heading in a band, ## Lesson {.band}: (light background, light words, dark background, dark words)
BAND_COLORS = {"ink": ("#24292f", "#ffffff", "#d1d9e0", "#0d1117"),
               **{name: (strong, "#ffffff", dark_strong, "#0d1117")
                  for name, (strong, _, dark_strong, _) in BADGE_COLORS.items()}}


# Coloured words, [words]{color=red}: LaTeX's colour names too (\\textcolor{red}{words}).
WORD_COLORS = {
    **{name: (strong, dark_strong) for name, (strong, _, dark_strong, _) in BADGE_COLORS.items()},
    "black": ("#1f2328", "#dce4ee"), "white": ("#ffffff", "#ffffff"), "brown": ("#8b5a2b", "#c8946a"),
    "magenta": ("#bf3989", "#e275ad"), "cyan": ("#0b7285", "#3bc9db"), "pink": ("#d6336c", "#f783ac"),
    "violet": ALERT_COLORS["important"][::2], "lime": ("#5c940d", "#94d82d"), "olive": ("#6b6b00", "#b5b53c"),
    "darkgray": ("#3d444d", "#b7bdc8"), "lightgray": ("#8c959f", "#6e7681"),
}
HEX_COLOR = re.compile(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})")


def word_color(name: str, dark: bool = False) -> str:
    """The colour of [words]{color=...}: a name (red, blue ...) or #1a7f37. An unknown
    name is the words' own colour: ""."""
    name = name.strip().lower()
    if HEX_COLOR.fullmatch(name):
        return "#" + "".join(letter * 2 for letter in name[1:]) if len(name) == 4 else name
    light, dark_one = WORD_COLORS.get(name.replace("grey", "gray"), ("", ""))
    return dark_one if dark else light


def badge_colors(name: str, dark: bool = False) -> tuple[str, str]:
    """(words, behind them) for a badge of this colour; an unknown colour is grey."""
    light_strong, light_pale, dark_strong, dark_pale = BADGE_COLORS.get(name, BADGE_COLORS["grey"])
    return (dark_strong, dark_pale) if dark else (light_strong, light_pale)


def lightness(colour: str) -> float:
    """How light "#fff8e1" looks: 0 (black) to 1 (white)."""
    red, green, blue = (int(colour[at:at + 2], 16) / 255 for at in (1, 3, 5))
    return 0.299 * red + 0.587 * green + 0.114 * blue


def band_colors(name: str, dark: bool = False) -> tuple[str, str]:
    """(behind, words) for a heading's band: dark ink, or a colour's strong one."""
    light_back, light_words, dark_back, dark_words = BAND_COLORS.get(name, BAND_COLORS["ink"])
    return (dark_back, dark_words) if dark else (light_back, light_words)


def alert_colors(kind: str, dark: bool = False) -> tuple[str, str]:
    """(strong, pale) for this kind of alert."""
    light_strong, light_pale, dark_strong, dark_pale = ALERT_COLORS[kind]
    return (dark_strong, dark_pale) if dark else (light_strong, light_pale)


INK = ("#1f2328", "#dce4ee")            # dark words on a pale band: (light, dark)


def pale_band_colors(name: str, dark: bool = False) -> tuple[str, str]:
    """(behind, words) for a pale band, ## Title {.band .pale .orange}: the colour's
    pale one behind dark words. A pale band of ink is light grey."""
    light_strong, light_pale, dark_strong, dark_pale = BADGE_COLORS.get(name, BADGE_COLORS["grey"])
    return (dark_pale, INK[1]) if dark else (light_pale, INK[0])


@dataclass(frozen=True)
class HeadingLook:
    """How a heading looks, from its classes: ## Answer {.center .underline .blue}."""
    band: bool = False                  # in a band across the page
    pale: bool = False                  # the band pale, its words dark
    colour: str = ""                    # its colour's name: its words, or its band
    center: bool = False
    underline: bool = False

    def colors(self, dark: bool = False) -> tuple[str, str]:
        """(behind, words): behind is "" with no band, words "" for the usual colour."""
        if self.band:
            if self.pale:
                return pale_band_colors(self.colour or "ink", dark)
            return band_colors(self.colour or "ink", dark)
        if self.colour:
            return "", badge_colors(self.colour, dark)[0]
        return "", ""


def heading_look(style: str) -> HeadingLook:
    words = style.split()
    return HeadingLook(band="band" in words, pale="pale" in words,
                       colour=next((word for word in words if word in BADGE_COLORS), ""),
                       center="center" in words or "centre" in words, underline="underline" in words)
