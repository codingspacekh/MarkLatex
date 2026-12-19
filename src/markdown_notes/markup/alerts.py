"""The colours of an alert, the coloured box GitHub draws for

    > [!TIP]
    > Check your answer by putting it back in.

Each kind has a strong colour, for its title and the line down its side, and a pale
one for behind it. The preview, the PDF and the web page all use these.
"""
# kind: (light strong, light pale, dark strong, dark pale)
ALERT_COLORS = {
    "note": ("#0969da", "#ddf4ff", "#4493f8", "#132339"),
    "tip": ("#1a7f37", "#dafbe1", "#3fb950", "#14261a"),
    "important": ("#8250df", "#fbefff", "#ab7df8", "#241b38"),
    "warning": ("#9a6700", "#fff8c5", "#d29922", "#2b2410"),
    "caution": ("#d1242f", "#ffebe9", "#f85149", "#301818"),
}


def alert_colors(kind: str, dark: bool = False) -> tuple[str, str]:
    """(strong, pale) for this kind of alert."""
    light_strong, light_pale, dark_strong, dark_pale = ALERT_COLORS[kind]
    return (dark_strong, dark_pale) if dark else (light_strong, light_pale)
