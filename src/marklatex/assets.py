"""The files that come with the app (the assets folder), and the fonts among them.

Every part of the app that needs a font file or the Khmer word list asks here, so a
file is named in one place only.
"""
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"
FONTS = ASSETS / "fonts"                  # free fonts: see the README in that folder
ICONS = ASSETS / "icons"                  # :book: ... (markup/icons.py), and emoji in colour
ICON_FONT, EMOJI_FONT = ICONS / "MarkLatexIcons.ttf", ICONS / "TwemojiMozilla.ttf"
WORDS = ASSETS / "words"                  # the Khmer word list, and English hyphenation patterns
GUIDES = ASSETS / "guides"                # the cheat sheets and example notes
STYLES = ASSETS / "styles"                # ready-made styles (style: exam)
SAMPLES = ASSETS / "samples"              # whole documents made with the app (the Samples tab)

# The app's fonts, by the names they give themselves.
TEXT = "Source Sans 3"                    # the words
HEADING = "Sora"                          # the headings
CODE = "Source Code Pro"                  # `code`
KHMER = "Kantumruy Pro"                   # a note in Khmer: its words and headings
# More Khmer fonts, only where a note asks for them: for text, and for titles
KHMER_TEXT = ("Battambang", "Siemreap", "Hanuman", "Nokora", "Suwannaphum", "Noto Sans Khmer",
              "Noto Serif Khmer")
KHMER_TITLES = ("Moul", "Moulpali", "Bokor", "Koulen", "Bayon", "Angkor", "Dangrek", "Odor Mean Chey",
                "Preahvihear", "Kdam Thmor Pro", "Metal", "Freehand", "Fasthand", "Taprom")
# More English fonts, the same way, by what they are good for
ENGLISH = {
    "textbook": ("Crimson Text", "Libre Baskerville", "Lora", "STIX Two Text", "Bitter"),
    "clean": ("Poppins", "Open Sans", "Nunito", "Lexend"),
    "punchy": ("Anton", "Bebas Neue", "Oswald", "Archivo Black", "Alfa Slab One", "Bangers", "Russo One",
               "Titan One"),
    "stylish": ("Playfair Display", "Abril Fatface", "Cinzel", "Josefin Sans", "Raleway", "Righteous",
                "Poiret One", "Limelight"),
    "fancy": ("Great Vibes", "Pacifico", "Lobster", "Dancing Script", "Parisienne", "Pinyon Script",
              "UnifrakturCook"),
    "handwriting": ("Caveat", "Patrick Hand", "Indie Flower", "Architects Daughter", "Comic Neue"),
    "typewriter": ("Courier Prime",),
}
ONE_WEIGHT = ("Anton", "Bebas Neue", "Archivo Black", "Alfa Slab One", "Bangers", "Russo One", "Titan One",
              "Abril Fatface", "Righteous", "Poiret One", "Limelight", "Great Vibes", "Pacifico", "Lobster",
              "Parisienne", "Pinyon Script", "Patrick Hand", "Indie Flower", "Architects Daughter",
              "Siemreap", *KHMER_TITLES)
NO_ITALIC = ("Lexend", "Oswald", "Cinzel", "Dancing Script", "Caveat", *KHMER_TEXT)
NO_LATIN = ("Siemreap",)                  # it has no a, b, c: those are in Kantumruy Pro


def styles_of(name: str) -> dict[str, str]:
    """The files of one of the fonts above, all named alike: Lora-BoldItalic.ttf."""
    styles = {"": "Regular", "B": "Bold", "I": "Italic", "BI": "BoldItalic"}
    if name == "UnifrakturCook":
        styles = {"B": "Bold"}
    elif name in ONE_WEIGHT:
        styles = {"": "Regular"}
    elif name in NO_ITALIC:
        styles = {"": "Regular", "B": "Bold"}
    return {style: f"{name.replace(' ', '')}-{ending}.ttf" for style, ending in styles.items()}


# Each font's files, by style: "" regular, "B" bold, "I" italic, "BI" both.
MORE_FONTS = (*KHMER_TEXT, *KHMER_TITLES, *(name for names in ENGLISH.values() for name in names))
FONT_FILES: dict[str, dict[str, str]] = {
    TEXT: {"": "SourceSans3-Regular.ttf", "I": "SourceSans3-It.ttf", "B": "SourceSans3-Bold.ttf",
           "BI": "SourceSans3-BoldIt.ttf"},
    HEADING: {"B": "Sora-Bold.ttf"},       # only bold: a heading is always bold
    CODE: {"": "SourceCodePro-Regular.ttf"},
    KHMER: {"": "KantumruyPro-Regular.ttf", "I": "KantumruyPro-Italic.ttf", "B": "KantumruyPro-Bold.ttf",
            "BI": "KantumruyPro-BoldItalic.ttf"},
    **{name: styles_of(name) for name in MORE_FONTS},
}


def font_file(family: str, style: str = "") -> Path:
    """The file of one of the app's fonts, in this style or the nearest it has."""
    files = FONT_FILES[family]
    for wanted in (style, style.replace("I", ""), ""):
        if wanted in files:
            return FONTS / files[wanted]
    return FONTS / next(iter(files.values()))
