"""The fonts put into a PDF: the app's own, a note's own (font:, khmer-font:,
[words]{font=...}), or fpdf2's built-in ones when the files can't be used."""
import dataclasses
import logging
import re
import unicodedata
import weakref
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from fpdf import FPDF, FPDFException

from marklatex import assets
from marklatex.assets import font_file
from marklatex.markup.font_finder import find_font, key, writes_khmer
from marklatex.markup.note import note_fonts


@dataclass(frozen=True)
class Fonts:
    """The fonts of one PDF: families for the text, the headings and code."""
    text: str
    heading: str
    code: str
    unicode: bool               # any letter? The PDF's built-in fonts only have cp1252's (safe())
    math_scale: float           # how much bigger than the text formulas are drawn, to match its
                                # letters: LaTeX's are smaller than most fonts' at the same size
    fallback: str = ""          # a font for the letters the others don't have, like ∈
    khmer: str = ""             # the Khmer letters' own font, if not the text's (font: Georgia
    khmer_heading: str = ""     # in a Khmer note: Georgia for Latin, Kantumruy Pro for Khmer)


# The fonts that come with the app (assets.py), by their names in a PDF. A note in Khmer
# is written in Kantumruy Pro: its text, and its headings (in bold).
STYLES = ("", "B", "I", "BI")


BUNDLED = Fonts("SourceSans3", "Sora", "SourceCodePro", unicode=True, math_scale=1.12)


KHMER_FONTS = Fonts("KantumruyPro", "KantumruyProHeading", "SourceCodePro", unicode=True, math_scale=1.12)


BUILT_IN = Fonts("Helvetica", "Helvetica", "Courier", unicode=False, math_scale=1.2)


def load_fonts(pdf: FPDF, khmer: bool = False, settings: dict[str, str] | None = None) -> Fonts:
    """Put the app's fonts into the PDF. If a file is missing or broken, the PDF uses
    its built-in fonts instead, which every PDF reader has. A note in Khmer (khmer)
    gets Kantumruy Pro, and "text shaping": in Khmer a letter's shape and place
    depend on the letters around it (្ puts the next consonant under, េ goes before
    its consonant), which fpdf2 works out with the HarfBuzz library (uharfbuzz).
    Then the note's own fonts (font:, khmer-font:), if it chooses some."""
    logging.getLogger("fontTools").setLevel(logging.ERROR)   # not "morx NOT subset" for every Mac font
    chosen = with_note_fonts(pdf, load_app_fonts(pdf, khmer), khmer, settings or {})
    if chosen.khmer:                                     # Khmer in a header, or a web picture's
        pdf.set_fallback_fonts([chosen.khmer], exact_match=False)   # paragraph: its font too
    return chosen


def with_note_fonts(pdf: FPDF, chosen: Fonts, khmer: bool, settings: dict[str, str]) -> Fonts:
    """The note's fonts (note.note_fonts: font:, khmer-font:), as the PDF's families.
    A font that can't be found, or that fpdf2 can't read, changes nothing."""
    if chosen is BUILT_IN:
        return chosen
    fonts = note_fonts(settings, khmer, lambda name: note_font(pdf, name) is not None)
    if fonts.own_heading:                                # heading-font: Moul, for all their letters
        without = {name: value for name, value in settings.items() if name != "heading-font"}
        _, own = note_font(pdf, fonts.heading) or ("", chosen.heading)
        words = with_note_fonts(pdf, chosen, khmer, without)
        letters = ""                                     # (it has no Khmer: theirs, in bold)
        if khmer and not writes_khmer(fonts.heading, getattr(pdf, "notes_folder", None)):
            letters = words.khmer_heading or words.heading
        return dataclasses.replace(words, heading=own, khmer_heading=letters)
    if not khmer and not fonts.chosen:
        return chosen                                    # the app's own: Source Sans 3 and Sora

    def families(name: str) -> tuple[str, str]:          # (for words, for headings)
        if khmer and name == assets.KHMER:
            return KHMER_FONTS.text, KHMER_FONTS.heading
        return note_font(pdf, name) or (chosen.text, chosen.heading)

    text, heading = families(fonts.text)
    if not fonts.split:
        return dataclasses.replace(chosen, text=text, heading=heading)
    letters, letters_heading = families(fonts.khmer)     # Latin in one font, Khmer in another
    return dataclasses.replace(chosen, text=text, heading=heading, khmer=letters,
                               khmer_heading=letters_heading)


def note_font(pdf: FPDF, name: str) -> tuple[str, str] | None:
    """Put the font called name into the PDF: (its family for words, for headings),
    or None if its files can't be found or used. A heading is always bold, so its
    family has the bold file for every style; a font without one stays as it is."""
    name = name.strip()
    if not name:
        return None
    font = find_font(name, getattr(pdf, "notes_folder", None))   # (a NotesPDF knows its folder)
    if font is None:
        return None
    family = f"note-{key(name)}"
    try:
        if family.lower() not in pdf.fonts:
            add_family(pdf, family, font.file, heading=f"{family}-heading", face=font.face)
    except (OSError, ValueError, FPDFException, RuntimeError, KeyError):  # a font fpdf2 can't read
        return None
    return family, f"{family}-heading"


def add_family(pdf: FPDF, family: str, file: Callable[[str], Path], heading: str = "",
               face: Callable[[str], int] = lambda style: 0) -> None:
    """Put a font into the PDF in every style: file(style) gives the file for one, and
    face(style) which font in it, for a collection (.ttc) of several. A heading family
    is always bold, so it gets the bold file for every style. (Either family can be
    "": not wanted.)"""
    for style in STYLES:
        if family:
            pdf.add_font(family, style, file(style), collection_font_number=face(style))
        if heading:
            pdf.add_font(heading, style, file("B"), collection_font_number=face("B"))


def load_app_fonts(pdf: FPDF, khmer: bool) -> Fonts:
    chosen = BUNDLED
    try:
        add_family(pdf, BUNDLED.text, lambda style: font_file(assets.TEXT, style))
        pdf.add_font(BUNDLED.code, "", font_file(assets.CODE))
        add_family(pdf, "", lambda style: font_file(assets.HEADING, "B"), heading=BUNDLED.heading)
        if khmer:
            add_family(pdf, KHMER_FONTS.text, lambda style: font_file(assets.KHMER, style),
                       heading=KHMER_FONTS.heading)
            chosen = KHMER_FONTS
            pdf.set_text_shaping(True)
    except (OSError, ValueError):
        return BUILT_IN
    except FPDFException:                                # no uharfbuzz: the letters, unshaped
        pass
    try:                                                 # for letters our fonts don't have, like ∈
        import matplotlib
        dejavu = Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf"
        pdf.add_font("DejaVuSans", "", dejavu)
    except (ImportError, OSError, ValueError):
        return chosen
    return dataclasses.replace(chosen, fallback="DejaVuSans")


def fonts(pdf: FPDF) -> Fonts:
    """The fonts put into this PDF (a NotesPDF's typefaces), or fpdf2's own."""
    return getattr(pdf, "typefaces", BUILT_IN)


WIDTHS: "weakref.WeakKeyDictionary[FPDF, dict[tuple, float]]" = weakref.WeakKeyDictionary()


def picture_font(pdf: FPDF, kind: str) -> str:
    """The PDF's family of icons (kind "icon": :book:) or of emoji: put in when one is first drawn."""
    family = f"marklatex-{kind}"
    if family not in pdf.fonts:
        pdf.add_font(family, "", assets.EMOJI_FONT if kind == "emoji" else assets.ICON_FONT)
    return family


def width_of(pdf: FPDF, text: str) -> float:
    """pdf.get_string_width(text), remembered for each font, style and size. fpdf2 runs
    the whole Unicode bidi algorithm each time it measures (with text shaping on: for
    Khmer), and a note measures the same words and spaces thousands of times."""
    known = WIDTHS.setdefault(pdf, {})
    look = (pdf.font_family, pdf.font_style, pdf.font_size_pt, pdf.font_stretching, pdf.char_spacing, text)
    width = known.get(look)
    if width is None:
        width = known[look] = pdf.get_string_width(text)
    return width


def safe(text: str, pdf: FPDF | None = None) -> str:
    """The app's fonts have every letter (or DejaVu Sans does), so with them text
    goes in as it is. The built-in PDF fonts only have the letters of Windows' "cp1252": Latin
    letters, and dashes, curly quotes and ... too. Other letters become "?" instead
    of crashing. (fpdf2's add_font() can load a font with more letters.) fpdf2 wants
    them as Latin-1 text, which keeps each one's number: – is 150 in both.
    A letter with an accent the fonts don't have loses the accent: Erdős -> Erdos."""
    if pdf is not None and fonts(pdf).unicode:
        return text
    def plain(match: re.Match[str]) -> str:
        bare = unicodedata.normalize("NFKD", match[0])[0]      # ő -> o and its accent
        return bare if bare != match[0] and bare.encode("cp1252", "ignore") else "?"
    text = re.sub(r"[^\x00-\x7f]", lambda m: m[0] if m[0].encode("cp1252", "ignore") else plain(m), text)
    return text.encode("cp1252", "replace").decode("latin-1")
