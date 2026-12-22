"""The files that come with the app (the assets folder), and the fonts among them.

Every part of the app that needs a font file or the Khmer word list asks here, so a
file is named in one place only.
"""
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"
FONTS = ASSETS / "fonts"                  # free fonts: see the README in that folder
WORDS = ASSETS / "words"                  # the Khmer word list, and English hyphenation patterns
GUIDES = ASSETS / "guides"                # the cheat sheets and example notes
STYLES = ASSETS / "styles"                # ready-made styles (style: exam)
SAMPLES = ASSETS / "samples"              # whole documents made with the app (the Samples tab)

# The app's fonts, by the names they give themselves.
TEXT = "Source Sans 3"                    # the words
HEADING = "Sora"                          # the headings
CODE = "Source Code Pro"                  # `code`
KHMER = "Kantumruy Pro"                   # a note in Khmer: its words and headings
MOUL, BOKOR = "Moul", "Bokor"             # Khmer titles: only where a note asks for them

# Each font's files, by style: "" regular, "B" bold, "I" italic, "BI" both.
FONT_FILES: dict[str, dict[str, str]] = {
    TEXT: {"": "SourceSans3-Regular.ttf", "I": "SourceSans3-It.ttf", "B": "SourceSans3-Bold.ttf",
           "BI": "SourceSans3-BoldIt.ttf"},
    HEADING: {"B": "Sora-Bold.ttf"},       # only bold: a heading is always bold
    CODE: {"": "SourceCodePro-Regular.ttf"},
    KHMER: {"": "KantumruyPro-Regular.ttf", "I": "KantumruyPro-Italic.ttf", "B": "KantumruyPro-Bold.ttf",
            "BI": "KantumruyPro-BoldItalic.ttf"},
    MOUL: {"": "Moul-Regular.ttf"},
    BOKOR: {"": "Bokor-Regular.ttf"},
}


def font_file(family: str, style: str = "") -> Path:
    """The file of one of the app's fonts, in this style or the nearest it has."""
    files = FONT_FILES[family]
    for wanted in (style, style.replace("I", ""), ""):
        if wanted in files:
            return FONTS / files[wanted]
    return FONTS / next(iter(files.values()))
