"""The colours of an alert, the coloured box GitHub draws for

    > [!TIP]
    > Check your answer by putting it back in.

Each kind has a strong colour, for its title and the line down its side, and a pale
one for behind it. The preview, the PDF and the web page all use these, and the
same colours for badges ([EASY]{.green}) and headings in a band (## Lesson {.band}).
"""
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
}
# A heading in a band, ## Lesson {.band}: (light background, light words, dark background, dark words)
BAND_COLORS = {"ink": ("#24292f", "#ffffff", "#d1d9e0", "#0d1117"),
               **{name: (strong, "#ffffff", dark_strong, "#0d1117")
                  for name, (strong, _, dark_strong, _) in BADGE_COLORS.items()}}


def badge_colors(name: str, dark: bool = False) -> tuple[str, str]:
    """(words, behind them) for a badge of this colour; an unknown colour is grey."""
    light_strong, light_pale, dark_strong, dark_pale = BADGE_COLORS.get(name, BADGE_COLORS["grey"])
    return (dark_strong, dark_pale) if dark else (light_strong, light_pale)


def band_colors(name: str, dark: bool = False) -> tuple[str, str]:
    """(behind, words) for a heading's band: dark ink, or a colour's strong one."""
    light_back, light_words, dark_back, dark_words = BAND_COLORS.get(name, BAND_COLORS["ink"])
    return (dark_back, dark_words) if dark else (light_back, light_words)


def alert_colors(kind: str, dark: bool = False) -> tuple[str, str]:
    """(strong, pale) for this kind of alert."""
    light_strong, light_pale, dark_strong, dark_pale = ALERT_COLORS[kind]
    return (dark_strong, dark_pale) if dark else (light_strong, light_pale)
