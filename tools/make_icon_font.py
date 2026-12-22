"""Makes the app's icon font, MarkLatexIcons.ttf, from the free Phosphor icons (MIT licence).

    python3 tools/make_icon_font.py <the src folder of the npm package @phosphor-icons/web>

Run it again after changing the list of icons (src/marklatex/markup/icons.py). Each icon is a
letter; it is moved so that its middle is level with the middle of the capitals beside it.
"""
import json
import sys
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from marklatex.markup.icons import FAMILY, LETTERS  # noqa: E402

# Phosphor's names, where ours are others
THEIRS = {
    "pencil": "pencil-simple", "teacher": "chalkboard-teacher", "clipboard": "clipboard-text",
    "file": "file-text", "puzzle": "puzzle-piece", "exclamation": "exclamation-mark", "pin": "push-pin",
    "seal": "seal-check", "point": "hand-pointing", "maths": "math-operations", "root": "radical",
    "dice": "dice-five", "battery": "battery-full", "wave": "wave-sine", "rain": "cloud-rain",
    "person": "user", "people": "users", "smile": "smiley", "sad": "smiley-sad", "clap": "hands-clapping",
    "home": "house", "globe": "globe-hemisphere-west", "map": "map-trifold", "chat": "chat-text",
    "speaker": "speaker-high", "music": "music-notes", "video": "video-camera", "picture": "image",
    "film": "film-strip", "computer": "desktop", "mobile": "device-mobile", "chip": "cpu",
    "wifi": "wifi-high", "download": "download-simple", "upload": "upload-simple",
    "search": "magnifying-glass", "brush": "paint-brush", "cart": "shopping-cart", "ball": "soccer-ball",
    "food": "fork-knife", "repeat": "arrows-clockwise", "hourglass": "hourglass-medium",
}
# Signs of lines: their filled ones are in a box, so these are the bold ones
LINES = {"check", "x", "plus", "minus", "pi", "sigma", "function", "divide", "infinity", "percent",
         "plus-minus", "maths", "angle", "root", "wave", "waves", "heartbeat", "question-mark", "wind",
         "exclamation", "arrow-right", "arrow-left", "arrow-up", "arrow-down", "repeat", "code", "link",
         "wifi", "chart-line", "dna", "search", "atom", "snowflake", "recycle", "download", "upload"}
UNITS, SCALE, MIDDLE = 1024, 1.1, 0.36                     # its middle: this much of a letter's height up


def main(source: Path) -> None:
    fonts = {}
    for weight in ("fill", "bold"):
        icons = json.loads((source / weight / "selection.json").read_text(encoding="utf-8"))["icons"]
        codes = {name.strip().removesuffix(f"-{weight}"): icon["properties"]["code"]
                 for icon in icons for name in icon["properties"]["name"].split(",")}
        font = TTFont(source / weight / f"Phosphor-{weight.capitalize()}.ttf")
        fonts[weight] = (codes, font.getBestCmap(), font.getGlyphSet())
    glyphs, metrics = {".notdef": TTGlyphPen(None).glyph()}, {".notdef": (UNITS, 0)}
    glyphs["space"], metrics["space"] = TTGlyphPen(None).glyph(), (UNITS // 4, 0)    # (XeLaTeX wants one)
    for name in LETTERS:
        codes, cmap, shapes = fonts["bold" if name in LINES else "fill"]
        pen = TTGlyphPen(None)
        across = (1 - SCALE) / 2 * UNITS
        up = (MIDDLE - SCALE * 448 / UNITS) * UNITS        # (Phosphor's middle is at 448)
        shapes[cmap[codes[THEIRS.get(name, name)]]].draw(TransformPen(pen, (SCALE, 0, 0, SCALE, across, up)))
        glyphs[name], metrics[name] = pen.glyph(), (UNITS, 0)
    builder = FontBuilder(UNITS, isTTF=True)
    builder.setupGlyphOrder(list(glyphs))
    builder.setupCharacterMap({ord(" "): "space", **{ord(letter): name for name, letter in LETTERS.items()}})
    builder.setupGlyf(glyphs)
    shapes = builder.font["glyf"]
    metrics = {name: (metrics[name][0], shapes[name].xMin if glyphs[name].numberOfContours else 0)
               for name in glyphs}
    builder.setupHorizontalMetrics(metrics)
    builder.setupHorizontalHeader(ascent=900, descent=-200)
    builder.setupNameTable({"familyName": FAMILY, "styleName": "Regular", "psName": "MarkLatexIcons",
                            "copyright": "Icons: Phosphor Icons, Copyright (c) 2020-2021, MIT licence",
                            "licenseDescription": "MIT licence"})
    builder.setupOS2(sTypoAscender=900, sTypoDescender=-200, usWinAscent=1000, usWinDescent=300, fsType=0)
    builder.setupPost()
    target = ROOT / "src/marklatex/assets/icons/MarkLatexIcons.ttf"
    builder.save(target)
    print(target.name, len(LETTERS), "icons", target.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
