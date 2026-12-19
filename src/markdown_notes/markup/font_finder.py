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
"Times New Roman Bold.ttf" is found as Times New Roman, bold.
"""
import re
import sys
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

APP_FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
STYLES = ("", "B", "I", "BI")                       # regular, bold, italic, bold italic
FONT_SETTINGS = ("font", "khmer-font")
# [words]{font="Moul"} (the same as parser.py's FONT)
INLINE_FONT = re.compile(r'\[[^\]\n]+\]\{\s*font\s*=\s*(?:"([^"\n]+)"|([^}\s]+))\s*\}')


@dataclass(frozen=True)
class FontFiles:
    family: str                                     # its name, as the font says it
    files: dict[str, Path] = field(default_factory=dict)   # style -> file; "" is always there

    def file(self, style: str) -> Path:
        """The file for this style, or the nearest it has: a font without italics
        writes italic words upright."""
        for wanted in (style, style.replace("I", ""), style.replace("B", ""), ""):
            if wanted in self.files:
                return self.files[wanted]
        return self.files[""]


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
    from fontTools.ttLib import TTFont  # (only needed here: loaded when used)

    found: dict[str, FontFiles] = {}
    if not folder.is_dir():
        return found
    for path in sorted(folder.rglob("*")):
        if path.suffix.lower() not in (".ttf", ".otf"):
            continue
        try:
            names = TTFont(path, lazy=True)["name"]
            family, subfamily = names.getBestFamilyName(), names.getBestSubFamilyName()
        except Exception:                           # a broken file, or not a font: skip it
            continue
        style = style_of(subfamily or "")
        if not family or style is None:
            continue
        files = found.setdefault(key(family), FontFiles(family)).files
        files.setdefault(style, path)
    for font in found.values():                     # only bold (Sora): that is its regular too
        if "" not in font.files:
            font.files[""] = next(iter(font.files.values()))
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


def fonts_named(text: str, settings: dict[str, str]) -> list[str]:
    """The fonts a note asks for: font: and khmer-font:, and [words]{font="..."}."""
    names = [settings[name].strip() for name in FONT_SETTINGS if settings.get(name, "").strip()]
    names += [(quoted or bare).strip() for quoted, bare in INLINE_FONT.findall(text)]
    return list(dict.fromkeys(names))               # each once, in order


def missing_fonts(text: str, settings: dict[str, str], notes_folder: str | Path | None) -> list[str]:
    return [name for name in fonts_named(text, settings) if find_font(name, notes_folder) is None]
