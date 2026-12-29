"""Finds a font's files by its name, for a note that chooses its own fonts:

    ---
    font: Georgia               the note's words (and headings)
    khmer-font: Battambang      its Khmer letters
    ---
    [សាលារៀន]{font="Moul"}      a few words in a font of their own

The preview can use any font the computer knows by its name. The PDF and the LaTeX
file need the font's file itself, to put it in. So we look for it, in this order:
  1. a fonts folder next to the notes (notes/fonts/Moul-Regular.ttf), for fonts
     that aren't installed: drop the files there;
  2. the fonts that come with the app (assets/fonts);
  3. the computer's own fonts.
A file's font name is read from inside it (its "name" table, with fontTools), so
"Times New Roman Bold.ttf" is found as Times New Roman, bold. A .ttc file is a
collection of fonts in one file (the Mac's Palatino, Baskerville, Khmer MN): each
font in it is found by its own name, with its number in the file (its "face").
"""
import re
import sys
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

from marklatex.assets import FONTS
from marklatex.markup.front_matter import FONT_SETTINGS
from marklatex.markup.note import read_note
from marklatex.markup.parser import Block, every_block, spans_of
from marklatex.markup.styles import look_of

APP_FONTS = FONTS


@dataclass(frozen=True)
class FontFiles:
    family: str                                     # its name, as the font says it
    files: dict[str, Path] = field(default_factory=dict)   # style -> file; "" is always there
    faces: dict[str, int] = field(default_factory=dict)    # style -> its number in a .ttc (else 0)

    def nearest(self, style: str) -> str:
        """The style it has that is nearest this one: a font without italics writes
        italic words upright."""
        for wanted in (style, style.replace("I", ""), style.replace("B", ""), ""):
            if wanted in self.files:
                return wanted
        return ""

    def file(self, style: str) -> Path:
        """The file for this style, or for the nearest it has."""
        return self.files[self.nearest(style)]

    def face(self, style: str) -> int:
        """Which font in its file is this style: 0, but for a collection (.ttc)."""
        return self.faces.get(self.nearest(style), 0)


def system_folders() -> list[Path]:
    home = Path.home()
    if sys.platform == "darwin":
        return [home / "Library/Fonts", Path("/Library/Fonts"), Path("/System/Library/Fonts")]
    if sys.platform == "win32":
        return [home / "AppData/Local/Microsoft/Windows/Fonts", Path("C:/Windows/Fonts")]
    return [home / ".local/share/fonts", home / ".fonts", Path("/usr/local/share/fonts"),
            Path("/usr/share/fonts")]


def key(name: str) -> str:
    """ "Khmer OS Battambang" and "khmer-os battambang" are the same font."""
    return re.sub(r"[\W_]+", "", name).lower()


def style_of(subfamily: str) -> str | None:
    """ "Bold Italic" -> "BI". None for weights we don't use, like Light or Black."""
    words = subfamily.lower()
    bold = "bold" in words and not any(other in words for other in ("semi", "demi", "extra", "ultra"))
    italic = "italic" in words or "oblique" in words
    plain = re.sub(r"bold|italic|oblique|regular|normal|book|roman|\s", "", words)
    if plain:                                       # light, medium, black, condensed ...
        return None
    return ("B" if bold else "") + ("I" if italic else "")


@cache
def fonts_in(folder: Path) -> dict[str, FontFiles]:
    """Every font in a folder (and the folders in it): key(name) -> its files.
    Read once: a folder full of fonts takes a moment."""
    from fontTools.ttLib import TTCollection, TTFont  # (only needed here: loaded when used)

    found: dict[str, FontFiles] = {}
    if not folder.is_dir():
        return found
    for path in sorted(folder.rglob("*")):
        suffix = path.suffix.lower()
        if suffix not in (".ttf", ".otf", ".ttc"):
            continue
        try:                                        # a .ttc holds several fonts
            fonts = TTCollection(path, lazy=True).fonts if suffix == ".ttc" else [TTFont(path, lazy=True)]
            names = [(font["name"].getBestFamilyName(), font["name"].getBestSubFamilyName())
                     for font in fonts]
        except Exception:                           # a broken file, or not a font: skip it
            continue
        for face, (family, subfamily) in enumerate(names):
            style = style_of(subfamily or "")
            if not family or style is None:
                continue
            font = found.setdefault(key(family), FontFiles(family))
            if style not in font.files:
                font.files[style] = path
                if suffix == ".ttc":
                    font.faces[style] = face
    for font in found.values():                     # only bold (Sora): that is its regular too
        if "" not in font.files:
            first = next(iter(font.files))
            font.files[""] = font.files[first]
            if first in font.faces:
                font.faces[""] = font.faces[first]
    return found


def find_font(name: str, notes_folder: str | Path | None = None) -> FontFiles | None:
    """The files of the font called name, or None if there is none we can use."""
    wanted = key(name)
    if not wanted:
        return None
    folders = ([Path(notes_folder) / "fonts"] if notes_folder else []) + [APP_FONTS, *system_folders()]
    for folder in folders:
        if wanted in (fonts := fonts_in(folder)):
            return fonts[wanted]
    return None


# Khmer words with much above and below their line, as common in lessons as in letters.
TALL_KHMER = "ខ្ញុំ ស្ត្រី ញ្ញឹ ក្រុម ត្រឹម គ្រឿង ប៉ុន្តែ ជំរុំ វិទ្យា ម៉ែត្រ ក្បួន ទ្រឹស្តី"
KHMER_AIR = 0.1                                   # ems between one line's lowest and the next's highest


@cache
def khmer_reach(file: str, face: int = 0) -> tuple[float, float]:
    """How far a font's Khmer letters reach above and below their line, in ems, with what is
    stacked on them: 0.9 and 0.46 in Kantumruy Pro, 1.22 and 0.59 in Moul. (0, 0) if it can't be told."""
    try:
        import uharfbuzz as hb
        shape = hb.Font(hb.Face(hb.Blob.from_file_path(file), face))
        words = hb.Buffer()
        words.add_str(TALL_KHMER)
        words.guess_segment_properties()
        hb.shape(shape, words)
        above = below = 0.0
        for glyph, place in zip(words.glyph_infos, words.glyph_positions, strict=True):
            if glyph.codepoint and (box := shape.get_glyph_extents(glyph.codepoint)) is not None:
                top = place.y_offset + box.y_bearing
                above, below = max(above, top), max(below, -(top + box.height))
        return above / shape.face.upem, below / shape.face.upem
    except Exception:                             # a broken file, or no HarfBuzz: as if it were usual
        return 0.0, 0.0


@cache
def writes_khmer(name: str, notes_folder: str | Path | None = None) -> bool:
    """True if the font called name has Khmer letters."""
    from fontTools.ttLib import TTFont
    font = find_font(name, notes_folder)
    try:
        if font is None:
            return False
        with TTFont(font.file(""), lazy=True, fontNumber=font.face("")) as opened:
            return ord("ក") in opened.getBestCmap()
    except Exception:                               # a broken file: as if it had none
        return False


def fonts_named(settings: dict[str, str], blocks: list[Block]) -> list[str]:
    """The fonts a note asks for: font: and khmer-font:, and [words]{font="..."}."""
    names = [settings[name].strip() for name in FONT_SETTINGS if settings.get(name, "").strip()]
    names += [span.target for span in spans_of(blocks, "font")]   # (not ones in ``` code)
    looks = [block.look for block in every_block(blocks) if block.look]          # (a style's: styles.py)
    looks += [look_of(span.target) for span in spans_of(blocks, "styled")]
    kinds = ("font", "khmer-font", "title-font")
    names += [look.get(kind) for look in looks for kind in kinds if look.get(kind)]
    return list(dict.fromkeys(names))               # each once, in order


def khmer_only_fonts(blocks: list[Block]) -> set[str]:
    """The fonts a note's styles want only the Khmer letters of (h2 { khmer-font: Moul })."""
    looks = [block.look for block in every_block(blocks) if block.look]
    looks += [look_of(span.target) for span in spans_of(blocks, "styled")]
    return {look.get("khmer-font") for look in looks} - {""}


def missing_fonts(text: str, notes_folder: str | Path | None) -> list[str]:
    """The fonts a note asks for that can't be found."""
    note = read_note(text, "", Path(notes_folder) if notes_folder else None)
    return [name for name in fonts_named(note.settings, note.blocks)
            if find_font(name, notes_folder) is None]
