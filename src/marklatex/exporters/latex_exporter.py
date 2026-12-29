"""Save a note as a LaTeX document (.tex), for when it must look its very best:
LaTeX lays out lines, pages and formulas better than we can.

The note is read into blocks (markup/parser.py) and each block is written the
LaTeX way: a heading becomes \\section*, a list an enumerate, a table a tabular ...
Formulas are LaTeX already, so they go in as they are. Drawings (```plot) are
drawn once more, as PDF files, and the .tex file shows them with \\includegraphics.

The file is for XeLaTeX (xelatex note.tex), which can use any font: a Khmer note
needs that, and the app's Khmer font is copied next to the .tex file for it. The
pictures, drawings and fonts go in a folder next to it, like note-files/.
"""
import re
import shutil
import unicodedata
from pathlib import Path

import matplotlib

from marklatex import assets
from marklatex.assets import ICON_FONT, KHMER, font_file
from marklatex.exporters.base import Exporter
from marklatex.exporters.emoji import emoji_picture
from marklatex.exporters.html_renderer import UNCOLOURED
from marklatex.exporters.pdf.style import SIZE
from marklatex.exporters.pictures import USUAL, picture_size
from marklatex.markup import plot
from marklatex.markup.alerts import alert_colors, badge_colors, heading_look, word_color
from marklatex.markup.font_finder import APP_FONTS, find_font, writes_khmer
from marklatex.markup.formulas import equations
from marklatex.markup.front_matter import (
    NO,
    fill_in,
    font_size,
    formulas_left,
    has_header,
    has_margins,
    is_khmer_digits,
    logo_path,
    margin_look,
    margin_values,
    page_start,
    paper,
    three_parts,
)
from marklatex.markup.icons import EMOJI, PICTURED
from marklatex.markup.khmer import KHMER_PHRASE, has_khmer
from marklatex.markup.latex.references import CONTENTS_LEVELS, PAGE, label_id
from marklatex.markup.latex.table_spans import Cell, continuing, has_spans, merged, runs_of
from marklatex.markup.list_looks import shown_marker
from marklatex.markup.note import Note, NoteFonts, note_fonts
from marklatex.markup.numbering import list_marker, style_parts
from marklatex.markup.page_border import Stroke, page_border
from marklatex.markup.parser import Block, block_words, every_block, is_web_address, parse_inline, task
from marklatex.markup.shapes import BOX, shape_of
from marklatex.markup.spacing import Length, is_thin, latex_width, spacing
from marklatex.markup.styles import LETTERS, SIDES, Look, look_of, paint
from marklatex.markup.watermark import LETTER, watermark
from marklatex.models.note_store import write_text_file

Strings = list[str]     # (LatexWriter has a list() of its own, for lists in a note)

# Characters that mean something to LaTeX, and how to write them as plain letters.
SPECIAL = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "$": r"\$", "&": r"\&", "#": r"\#",
           "%": r"\%", "_": r"\_", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
SPECIAL_LETTER = re.compile(r"[\\{}$&#%_~^]")
# A list's kind of number, the enumitem way: I. II. III. is \Roman*.
COUNTERS = {"1": r"\arabic*", "I": r"\Roman*", "i": r"\roman*", "A": r"\Alph*", "a": r"\alph*"}
# The sizes of \documentclass[11pt]{article}, in points
CLASS_SIZE = 11
CLASS_SIZES = {"normalsize": 11, "tiny": 6, "scriptsize": 8, "footnotesize": 9, "small": 10, "large": 12,
               "Large": 14.4, "LARGE": 17.28, "huge": 20.74, "Huge": 24.88}
TOC_LEVELS = {1: "section", 2: "subsection", 3: "subsubsection"}
HEADINGS = {1: r"\section*", 2: r"\subsection*", 3: r"\subsubsection*", 4: r"\paragraph*",
            5: r"\subparagraph*", 6: r"\subparagraph*"}

# Khmer inside a formula: LaTeX's maths letters have none, so the words go in \text{}.
MATH_WORDS = re.compile(r"\\(mathrm|mathbf|mathit|mathsf|operatorname)\{([^{}]*)\}")
TEXT_GROUP = re.compile(r"\\(?:text|textbf|textit|textrm|textup|textnormal|textsf|texttt|emph|mbox)"
                        r"\{(?:[^{}]|\{[^{}]*\})*\}")
# The app's own short ways of writing, the standard LaTeX way.
ARC = re.compile(r"\\(?:overarc|arc|wideparen|overparen)\s*\{")

KHMER_DIGIT_MACRO = r"""\makeatletter
\newcommand\khmerdigits[1]{\expandafter\khmer@digits#1\@nil}
\def\khmer@digits#1{\ifx\@nil#1\else\ifcase#1 ០\or ១\or ២\or ៣\or ៤\or ៥\or ៦\or ៧\or ៨\or ៩\fi
  \expandafter\khmer@digits\fi}
\makeatother"""


# [1]{.circle}: a shape, its line's colour, its inside's, its words
SHAPE_MACRO = r"""\usetikzlibrary{shapes.misc}
\newcommand{\noteshape}[4]{\tikz[baseline=(shape.base)]\node[#1, draw=#2, fill=#3, line width=0.4pt,
  inner sep=2pt, minimum size=1.5em, font=\bfseries](shape){#4};}"""
TIKZ_SHAPES = {"circle": "rounded rectangle", "square": "rectangle", "diamond": "chamfered rectangle",
               "rounded": "rectangle,rounded corners=2pt"}

ALSO_COMMANDS = {"bold": "textbf", "italic": "textit", "underline": "uline", "strike": "sout"}

DEJAVU_FOLDER = Path(matplotlib.get_data_path()) / "fonts" / "ttf"   # (the PDF's fallback too)
DEJAVU = {"": "DejaVuSans.ttf", "B": "DejaVuSans-Bold.ttf", "I": "DejaVuSans-Oblique.ttf",
          "BI": "DejaVuSans-BoldOblique.ttf"}
LATIN_MODERN_PUNCTUATION = set("–—‘’‚“”„†‡•…‰‹›€™")


def latin_modern_has(letter: str) -> bool:
    """LaTeX's own fonts (Latin Modern) have this letter, in words and in code: the Latin
    alphabets, with their accents, and the usual punctuation."""
    return (ord(letter) < 0x250 or letter in LATIN_MODERN_PUNCTUATION
            or unicodedata.category(letter) in ("Cc", "Zs", "Zl", "Zp"))


# A Verbatim's own marks (fancyvrb, commandchars), in code that has an emoji
CODE_MARKS = {"\\": "\\textbackslash{}", "{": "\\{", "}": "\\}"}
# Invisible letters at a word's end. XeTeX doesn't see that the word ends there, and would never
# leave the font it went into for the word's letters (see fallback)
LEFT_OPEN = re.compile("[\u200b-\u200d\u2060\ufe0e\ufe0f]+(?=[\\s}]|$)")


def joins(letter: str) -> bool:
    """A mark that joins the letter before it, or an invisible letter like the zero-width
    space: a change of font there would pull the letters around it apart."""
    return unicodedata.category(letter) in ("Mn", "Me", "Mc", "Cf")


def if_found(command: str, spec: str | None, otherwise: str = "") -> str:
    """The line that sets a font up, like \\setmainfont{Georgia}. A font copied next to
    the .tex file (Path=...) is always there; one named from this computer may not be on
    the computer that makes the PDF, and then LaTeX's own font does instead of an error."""
    if spec is None or "Path=" in spec or not spec.startswith("{"):
        return f"{command}{spec}"
    family = spec[1:spec.index("}")]
    return f"\\IfFontExistsTF{{{family}}}{{{command}{spec}}}{{{otherwise}}}"

class LatexExporter(Exporter):
    label = "LaTeX document"
    extension = ".tex"

    def write(self, note: Note, notes_folder: Path, path: Path) -> None:
        write_text_file(path, LatexWriter(notes_folder, path).document(note))


def escape(text: str) -> str:
    """Plain words as LaTeX: 50% -> 50\\%, a_b -> a\\_b."""
    return SPECIAL_LETTER.sub(lambda found: SPECIAL[found[0]], text).replace("\u2003", r"\quad{}")


HEX_COLOUR = re.compile(r"\\(textcolor|color)\{#([0-9a-fA-F]{6})\}")     # (xcolor writes it another way)


def maths(latex: str) -> str:
    """A formula the way LaTeX wants it. The app's formulas are LaTeX already; only
    what the app allows and LaTeX doesn't is changed: Khmer words straight in a
    formula go in \\text{}, \\arc{AB} becomes \\overset{\\frown}{AB}, and ° becomes ^\\circ
    (but not in words, \\text{°C}, where ^ is not allowed)."""
    latex = MATH_WORDS.sub(lambda found: rf"\text{{{found[2]}}}" if has_khmer(found[2]) else found[0], latex)
    pieces = re.split(f"({TEXT_GROUP.pattern})", latex)   # (the words in \text{} are left alone)
    latex = "".join(piece if TEXT_GROUP.fullmatch(piece)
                    else KHMER_PHRASE.sub(lambda found: rf"\text{{{found[0]}}}", piece) for piece in pieces)
    latex = ARC.sub(r"\\overset{\\frown}{", latex)
    latex = HEX_COLOUR.sub(lambda found: rf"\{found[1]}[HTML]{{{found[2].upper()}}}", latex)
    pieces = re.split(f"({TEXT_GROUP.pattern})", latex)   # in words, \text{25 °C}, ° stays: ^ is maths only
    return "".join(piece if TEXT_GROUP.fullmatch(piece) else piece.replace("°", r"^{\circ}")
                   for piece in pieces)


def display(latex: str, number: str = "") -> str:
    """A formula on its own line. Several lines (\\\\) need an environment: aligned at
    the & signs, or each one in the middle (gathered)."""
    latex = maths(latex.strip())
    if "\\\\" in latex and r"\begin" not in latex:
        kind = "aligned" if "&" in latex else "gathered"
        latex = rf"\begin{{{kind}}}{latex}\end{{{kind}}}"
    if number:
        return f"\\begin{{equation}}\n{latex}\\tag{{{number}}}\n\\end{{equation}}\n"
    return f"\\[\n{latex}\n\\]\n"


class LatexWriter:
    """Writes one note. It remembers the packages and colours the note needs, so the
    preamble at the top only has those, and copies pictures into the files folder."""

    def __init__(self, notes_folder: Path, path: Path):
        self.notes_folder, self.path = notes_folder, path
        safe = re.sub(r"[^\w-]+", "-", path.stem).strip("-") or "note"
        self.files_name = f"{safe}-files"                  # a folder name LaTeX reads well
        self.files = path.parent / self.files_name
        self.packages: set[str] = set()
        self.mathtools = False                             # dcases, rcases: loaded before unicode-math
        self.index_entries: list[str] = []                 # \\index{} entries, by their marks' numbers
        self.colours: dict[str, str] = {}                  # "#d1242f" -> "colour1"
        self.styled_boxes = False                          # a ::: theorem, or a heading in a box
        self.drawings = 0
        self.depth = 0                                     # > 0 inside a list
        self.settings: dict[str, str] = {}
        self.font_commands: dict[str, str] = {}            # [words]{font="Moul"}: "Moul" -> \notefontA
        self.font_lines: list[str] = []                    # ... and its \newfontfamily in the preamble
        self.icon_lines: dict[str, str] = {}               # how icons and emoji are drawn, if it has some
        self.split_khmer = False                           # Khmer letters in a font of their own
        self.footnotes: list[str] = []                     # the note's footnotes: [^1] is the first
        self.cells, self.grid = 0, False                   # in a table: its columns; a ::: grid's
        self.paged: set[str] = set()                       # what a \\pageref points at
        self.contents = False                              # past the note's [TOC]: its headings are listed

    # ---------- the whole document
    def document(self, note: Note) -> str:
        self.settings, title = note.settings, note.title
        self.khmer = note.khmer
        self.split_khmer = note.khmer and self.chosen_fonts(note.khmer).split
        self.footnotes = next((block.items for block in note.blocks if block.kind == "footnotes"), [])
        self.index_entries = next((block.text.split("\n") for block in note.blocks
                                   if block.kind == "index"), [])
        self.paged = {label for block in every_block(note.blocks) for words in block_words(block)
                      for label in re.findall(f"{PAGE}([^{PAGE}]*){PAGE}[^{PAGE}]*{PAGE}", words)}
        body = self.blocks(note.blocks)
        if re.search(r"\\(?:[bx]?cancel|cancelto)\b", body):
            self.packages.add("cancel")                    # \cancel{x}: a slash through x
        if re.search(r"\\(?:uline|sout|xout|uwave)\b", body):
            self.packages.add("ulem")                      # (in a formula: \uline{x}, \sout{x})
        self.mathtools = re.search(r"\\begin\{(?:dcases|rcases|drcases|multlined)\*?\}", body) is not None
        if "\\begin{CD}" in body:
            self.packages.add("amscd")                     # commutative diagrams
        margins = self.margins(title) + self.watermark(title) + self.page_border()
        preamble = self.preamble(title, note.khmer)        # (after those: they add packages)
        if self.split_khmer:
            body, margins = self.khmer_letters(body), self.khmer_letters(margins)
        body, margins = self.pictured(body), self.pictured(margins)     # 📚 and :book:
        body, margins = LEFT_OPEN.sub("", body), LEFT_OPEN.sub("", margins)
        if self.icon_lines:
            preamble += "\n".join(self.icon_lines.values()) + "\n\n"
        star = ""
        if re.search(r"\\bigstar(?![a-zA-Z])", margins + body):     # LaTeX's formula font has no ★
            star = r"\AtBeginDocument{\def\bigstar{\text{★}}}" "\n\n"
        preamble += self.fallback(margins + body + star) + star
        return preamble + "\\begin{document}\n" + margins + body + "\\end{document}\n"

    def pictured(self, latex: str) -> str:
        """:book: in the app's icon font, and each emoji as a small picture (XeLaTeX can't draw
        letters in colour), both copied next to the .tex file. Not in a verbatim, which is as it is."""
        def draw(found: re.Match[str]) -> str:
            if found["verbatim"]:
                return found[0]
            if letter := found["icon"]:
                if "icon" not in self.icon_lines:
                    self.copy_to("fonts", ICON_FONT.name, ICON_FONT.read_bytes())
                    self.icon_lines["icon"] = (
                        rf"\newfontfamily\iconface{{{ICON_FONT.name}}}[Path=./{self.files_name}/fonts/]" "\n"
                        r"\newcommand\icon[1]{{\iconface\symbol{#1}}}")
                return rf"\icon{{{ord(letter)}}}"
            self.icon_lines["emoji"] = (r"\newcommand\emoji[1]{\raisebox{-0.17em}{"
                                        r"\includegraphics[height=1.05em]"
                                        rf"{{{self.files_name}/emoji/#1.pdf}}}}}}")
            name = "-".join(f"{ord(letter):x}" for letter in found["emoji"] if letter != "\ufe0f")
            self.copy_to("emoji", f"{name}.pdf", emoji_picture(found["emoji"]))
            return rf"\emoji{{{name}}}"
        return re.sub(rf"(?P<verbatim>\\begin\{{verbatim\}}.*?\\end\{{verbatim\}})|{PICTURED.pattern}", draw,
                      latex, flags=re.DOTALL)

    def copy_to(self, folder: str, name: str, data: bytes) -> None:
        (self.files / folder).mkdir(parents=True, exist_ok=True)
        (self.files / folder / name).write_bytes(data)

    def fallback(self, text: str) -> str:
        r"""LaTeX's fonts have no α, ≤, ₁, ▸ or ★ in words, and its code font no Khmer: XeLaTeX
        would leave a gap. As the app's PDF does, each such letter of the note's is put in
        DejaVu Sans, copied next to the .tex file, and Khmer in Kantumruy Pro where the font
        has no Khmer. XeTeX switches the font itself when the letters change
        (\XeTeXinterchartoks), in words and in code but not in formulas, which have them."""
        letters = sorted({letter for letter in text if not latin_modern_has(letter)})
        khmer = [letter for letter in letters if has_khmer(letter)]          # (with its vowel signs)
        joining = [letter for letter in letters if letter not in khmer and joins(letter)]
        symbols = [letter for letter in letters if letter not in khmer and letter not in joining]
        if not symbols and not khmer:
            return ""
        lines = ["% Letters LaTeX's fonts don't have: in a font that has them",
                 r"\XeTeXinterchartokenstate=1"]
        groups = []
        if symbols:
            fonts = self.files / "fonts"
            fonts.mkdir(parents=True, exist_ok=True)
            for face in DEJAVU.values():
                shutil.copyfile(DEJAVU_FOLDER / face, fonts / face)
            lines += [r"\newXeTeXintercharclass\marklatexsymbols",
                      rf"\newfontfamily\marklatexsymbolfont{{{DEJAVU['']}}}[Path=./{self.files_name}/fonts/, "
                      + ", ".join(f"{option}Font={DEJAVU[style]}" for style, option in
                                  (("B", "Bold"), ("I", "Italic"), ("BI", "BoldItalic"))) + "]"]
            lines += [rf'\XeTeXcharclass "{ord(letter):04X}=\marklatexsymbols' for letter in symbols]
            groups.append((r"\marklatexsymbols", r"\marklatexsymbolfont"))
        if khmer:
            spec = self.khmer_font()[0].replace(r"\setmainfont", "", 1)
            lines += [r"\newXeTeXintercharclass\marklatexkhmer", rf"\newfontfamily\marklatexkhmerfont{spec}"]
            lines += [rf'\XeTeXcharclass "{ord(letter):04X}=\marklatexkhmer' for letter in khmer]
            groups.append((r"\marklatexkhmer", r'\iffontchar\font"1780 \else\marklatexkhmerfont\fi'))
        # A joining mark or an invisible letter (the zero-width space between Khmer words) is
        # passed over (class 4096): it stays in the font of the letters around it
        lines += [rf'\XeTeXcharclass "{ord(letter):04X}=4096' for letter in joining]
        for name, switch in groups:                        # into the font, and out of it again
            for other in ("0", "4095"):                    # (4095: the start or end of the words)
                lines += [rf"\XeTeXinterchartoks {other} {name}={{\begingroup{switch}}}",
                          rf"\XeTeXinterchartoks {name} {other}={{\endgroup}}"]
            for other, other_switch in groups:
                if other != name:
                    between = rf"\endgroup\begingroup{other_switch}"
                    lines.append(rf"\XeTeXinterchartoks {name} {other}={{{between}}}")
        return "\n".join(lines) + "\n\n"

    def geometry(self) -> str:
        """paper: a5 landscape and margin: 1cm 2cm, for the geometry package (2cm all
        round on A4 if the note says nothing)."""
        sheet = paper(self.settings)
        border = page_border(self.settings)
        if not sheet.chosen and border is None:
            return r"\usepackage[margin=2cm]{geometry}"
        options = [f"{sheet.name}paper"] + (["landscape"] if sheet.landscape else [])
        sides = self.sides()
        names = {"left": "inner", "right": "outer"} if sheet.facing else {}      # margin-inside:
        options += [f"{names.get(side, side)}={size:.4g}mm" for side, size in sides.items()]
        if border is not None and border.around_text:      # the header is above it, the footer below
            out = border.gap + border.thick
            options += [f"headsep={out + 2.5:.4g}mm", f"footskip={out + 6:.4g}mm"]
        return rf"\usepackage[{','.join(options)}]{{geometry}}"

    def sides(self) -> dict[str, float]:
        """The page's margins, in mm (a page border makes them wider if it has to)."""
        sheet, border = paper(self.settings), page_border(self.settings)
        sides = {side: sheet.margins.get(side, 20.0) for side in ("top", "right", "bottom", "left")}
        return sides if border is None else border.margins(sides, has_header(self.settings), True)

    def page_border(self) -> str:
        """page-border: double blue, drawn by TikZ behind every page (eso-pic puts it there)."""
        border = page_border(self.settings)
        if border is None:
            return ""
        self.packages |= {"eso-pic", "tikz"}
        sheet, sides, colour = paper(self.settings), self.sides(), self.colour(border.colour)

        def drawn(sides: dict[str, float]) -> str:
            lines = [tikz_path(stroke, colour) for stroke in border.strokes(sheet.width, sheet.height, sides)]
            return "\n".join([r"\AtPageUpperLeft{\begin{tikzpicture}[overlay, x=1mm, y=-1mm]", *lines,
                              r"\end{tikzpicture}}"])
        picture = drawn(sides)
        if sheet.facing and border.around_text:            # (left and right swap on each page)
            other = drawn({**sides, "left": sides["right"], "right": sides["left"]})
            picture = f"\\ifodd\\value{{page}}%\n{picture}\n\\else\n{other}\n\\fi"
        if border.pages != "all":
            first = rf"\ifnum\value{{page}}={page_start(self.settings) or 1} "
            picture = first + ("" if border.pages == "first" else "\\else\n") + picture + "\n\\fi"
        return rf"\AddToShipoutPictureBG{{{picture}}}" "\n\n"

    def text_size(self) -> float:
        """font-size: 9 (points), as big and as small as the PDF lets it be; or the class's own."""
        size = font_size(self.settings)
        return CLASS_SIZE if size is None else min(max(size, SIZE * 0.5), SIZE * 1.5)

    def text_sizes(self) -> list[str]:
        """font-size: 9, for LaTeX, whose classes only know 10, 11 and 12: all of its sizes
        (\\small, \\Large ...) are made again, as much bigger or smaller, with the gaps that go with them."""
        size = self.text_size()
        if size == CLASS_SIZE:
            return []
        lines = [r"\makeatletter" + f"                        % font-size: {size:g}"]
        for name, points in CLASS_SIZES.items():
            own = points * size / CLASS_SIZE
            gaps = (r"\abovedisplayskip .9em plus .2em minus .5em\belowdisplayskip\abovedisplayskip"
                    r"\abovedisplayshortskip 0pt plus .3em\belowdisplayshortskip .6em plus .3em minus .3em"
                    r"\let\@listi\@listI") if name == "normalsize" else ""
            lines.append(rf"\renewcommand\{name}{{\@setfontsize\{name}{{{own:.4g}pt}}"
                         rf"{{{own * 1.24:.4g}pt}}{gaps}}}")
        return [*lines, r"\normalsize", r"\setlength\leftmargini{2.5em}\setlength\leftmarginii{2.2em}",
                r"\setlength\labelsep{.5em}", r"\makeatother"]

    def preamble(self, title: str, khmer: bool) -> str:
        left, facing = formulas_left(self.settings), paper(self.settings).facing
        lines = ["% Made by MarkLatex. Compile it with XeLaTeX:  xelatex " + self.path.name,
                 f"\\documentclass[11pt,a4paper{',twoside' * facing}{',fleqn' * left}]{{article}}",
                 self.geometry(),
                 *self.text_sizes(),
                 r"\usepackage{amsmath}",
                 *([r"\usepackage{mathtools}"] if self.mathtools else []),   # (before unicode-math)
                 r"\usepackage{fontspec}",
                 r"\usepackage[mathrm=sym, mathbf=sym, mathit=sym]{unicode-math}",   # maths that can
                 # hold any letter: \mathrm{k\Omega}, \mathbf{\Delta} in its own letters, not the text font's
                 r"\usepackage{graphicx}",
                 r"\usepackage{xcolor}",
                 r"\usepackage{enumitem}",
                 r"\usepackage{array}"]
        options = {"ulem": "[normalem]"}                  # ulem: \sout, but \emph stays italic
        lines += [rf"\usepackage{options.get(name, '')}{{{name}}}" for name in sorted(self.packages)]
        if self.index_entries:                             # \\printindex: imakeidx runs makeindex
            lines += [r"\usepackage{imakeidx}", r"\makeindex[intoc]"]
        lines.append(r"\usepackage[hidelinks]{hyperref}")
        lines += self.note_fonts(khmer)
        if left:
            lines.append(r"\setlength{\mathindent}{1.5em}")
        if facing:
            lines.append(r"\raggedbottom")                 # (twoside would stretch each page's gaps)
        lines += [r"\tcbuselibrary{skins,breakable}"] if self.styled_boxes else []
        if colour := word_color(self.settings.get("text-color", "")):
            lines.append(rf"\AtBeginDocument{{\color{{{self.colour(colour)}}}}}")
        lines += [SHAPE_MACRO] if "tikz" in self.packages else []
        lines += [rf"\definecolor{{{name}}}{{HTML}}{{{colour.lstrip('#').upper()}}}"
                  for colour, name in self.colours.items()]
        said = self.settings.get("align", self.settings.get("text-align", "")).strip().lower()
        if said in ("left", "ragged"):                     # align: left (LaTeX justifies by itself)
            lines.append(r"\AtBeginDocument{\raggedright}")
        hyphens = self.settings.get("hyphenate", self.settings.get("hyphens", "")).strip().lower()
        if hyphens in NO:                                  # hyphenate: no
            lines.append(r"\hyphenpenalty=10000 \exhyphenpenalty=10000")
        spaces = spacing(self.settings)                    # indent:, paragraph-gap:, line-spacing: ...
        gap = "0.5em" if spaces.paragraph_gap is None else spaces.paragraph_gap.latex()
        if spaces.line != 1:
            lines.append(rf"\linespread{{{spaces.line:g}}}")
        if spaces.list_indent is not None:
            lines.append(rf"\setlist{{leftmargin={{{spaces.list_indent.latex()}}}}}")
        if spaces.indent is not None:                        # (not \parindent: it would move tables too)
            lines += [r"\newlength{\firstlineindent}",
                      rf"\AtBeginDocument{{\setlength{{\firstlineindent}}{{{spaces.indent.latex()}}}}}"]
        lines += [r"\setlength{\parindent}{0pt}", rf"\setlength{{\parskip}}{{{gap}}}",
                  rf"\hypersetup{{pdftitle={{{escape(title)}}}}}"]
        return "\n".join(lines) + "\n\n"

    def chosen_fonts(self, khmer: bool) -> NoteFonts:
        return note_fonts(self.settings, khmer, lambda name: find_font(name, self.notes_folder) is not None)

    def note_fonts(self, khmer: bool) -> list[str]:
        r"""The fonts: the note's own (font: Georgia, khmer-font: Moul), or Kantumruy Pro
        for a Khmer note, and the ones its words choose ([សាលា]{font="Moul"}).
        With font: in a Khmer note, the Khmer letters keep a font of their own: each
        piece of Khmer goes in {\khmerfont ...} (khmer_letters)."""
        fonts = self.chosen_fonts(khmer)
        if not khmer:                                      # LaTeX's own font, or the note's
            main = [if_found(r"\setmainfont", self.font_spec(fonts.text))] if fonts.chosen else []
            return main + self.font_lines
        kantumruy = self.khmer_font()                      # (the line breaks, the digits, too)
        if fonts.text == assets.KHMER and not fonts.split:
            plain = [r"\newcommand\khmerfont{}"] * self.split_khmer    # (a style's khmer-font: sets it)
            return kantumruy + plain + self.font_lines
        lines = [if_found(r"\setmainfont", self.font_spec(fonts.text, khmer=not fonts.split))]
        if fonts.split:                                    # Latin in one, Khmer in another
            letters = (kantumruy[0].replace(r"\setmainfont", "", 1) if fonts.khmer == assets.KHMER
                       else self.font_spec(fonts.khmer, khmer=True))
            lines.append(if_found(r"\newfontfamily\khmerfont", letters, r"\newcommand\khmerfont{}"))
        elif self.split_khmer:
            lines.append(r"\newcommand\khmerfont{}")
        return lines + kantumruy[1:] + self.font_lines

    def font_spec(self, name: str, khmer: bool = False) -> str | None:
        """fontspec's way to name a font: {Georgia} for one the computer has, or
        {Moul-Regular.ttf}[Path=...] for a file from the notes' fonts folder, copied
        next to the .tex like Kantumruy Pro. None if there is no such font."""
        name = name.strip()
        font = find_font(name, self.notes_folder) if name else None
        if font is None:
            return None
        script = ", Script=Khmer" if khmer or name.lower() == "kantumruy pro" else ""
        own = Path(self.notes_folder) / "fonts"
        if not any(folder in font.file("").parents for folder in (own, APP_FONTS)):
            return f"{{{font.family}}}" + (f"[{script[2:]}]" if script else "")   # installed: by name
        fonts = self.files / "fonts"
        fonts.mkdir(parents=True, exist_ok=True)
        for path in set(font.files.values()):
            shutil.copyfile(path, fonts / path.name)
        options = [f"Path=./{self.files_name}/fonts/"]
        if "" in font.faces:                               # a collection (.ttc): which font in it
            options.append(f"FontIndex={font.faces['']}")
        for style, option in (("B", "Bold"), ("I", "Italic"), ("BI", "BoldItalic")):
            if style in font.files:
                options.append(f"{option}Font={font.files[style].name}")
                if style in font.faces:
                    options.append(f"{option}Features={{FontIndex={font.faces[style]}}}")
        return f"{{{font.files[''].name}}}[{', '.join(options)}{script}]"

    def font_command(self, name: str, khmer: bool) -> str | None:
        """\notefontA for [words]{font="Moul"}: a command that writes its words in Moul.
        (khmer: its words are Khmer, so the font is set up for Khmer's shapes.)"""
        if name not in self.font_commands:
            khmer = khmer or self.khmer and writes_khmer(name, self.notes_folder)   # (later words may be)
            spec = self.font_spec(name, khmer=khmer)
            if spec is None:
                return None
            command = "\\notefont" + "".join("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[int(digit)]
                                              for digit in str(len(self.font_commands)))
            family = if_found(rf"\newfontfamily{command}face", spec, rf"\newcommand{command}face{{}}")
            self.font_lines += [family,
                                rf"\newcommand{{{command}}}[1]{{{{{command}face #1}}}}"]
            self.font_commands[name] = command
        return self.font_commands[name]

    def font_face(self, name: str, khmer: bool) -> str:
        """\\notefontAface: from here on in this font ("" if there is none called name); its
        Khmer letters too, if it has some."""
        command = self.font_command(name, khmer) if name else None
        if command is None:
            return ""
        both = self.split_khmer and writes_khmer(name, self.notes_folder)
        return f"{command}face " + (rf"\let\khmerfont{command}face " if both else "")

    def in_font(self, name: str, words: str, khmer: bool) -> str:
        """Words in the font called name: \\notefontA{...}. Khmer ones in a font that has only
        English letters keep the note's Khmer font."""
        command = self.font_command(name, khmer) if name else None
        if command is None:
            return words
        if khmer and self.split_khmer and not writes_khmer(name, self.notes_folder):
            return f"{{{command}face {words}}}"            # (khmer_letters looks inside this one)
        return f"{command}{{{words}}}"

    @staticmethod
    def khmer_letters(latex: str) -> str:
        r"""Each piece of Khmer in {\khmerfont ...}, but not inside \notefontA{...},
        whose words chose their font."""
        def wrap(found: re.Match[str]) -> str:
            return found[0] if found[1] else rf"{{\khmerfont {found[0]}}}"
        inside = r"(?:\\.|[^{}]|\{(?:\\.|[^{}]|\{[^{}]*\})*\})*"      # (with { } in it, 2 deep)
        return re.sub(rf"(\\notefont[A-Z]+\{{{inside}\}})|{KHMER_PHRASE.pattern}", wrap, latex)

    def khmer_font(self) -> list[str]:
        """Kantumruy Pro, copied from the app next to the .tex file, for every word
        (it has Latin letters too). XeTeX breaks Khmer lines between words (its ICU
        knows the words), like the app does."""
        fonts = self.files / "fonts"
        fonts.mkdir(parents=True, exist_ok=True)
        for style in ("", "B"):
            source = font_file(KHMER, style)
            if source.is_file():
                shutil.copyfile(source, fonts / source.name)
        return [rf"\setmainfont{{KantumruyPro}}[Path=./{self.files_name}/fonts/, Extension=.ttf,"
                r" UprightFont=*-Regular, BoldFont=*-Bold, Script=Khmer]",
                '\\XeTeXlinebreaklocale "km"',
                r"\XeTeXlinebreakskip = 0pt plus 1pt",
                KHMER_DIGIT_MACRO]

    def colour(self, hex_colour: str) -> str:
        """The name of a colour, defined in the preamble: "#d1242f" -> "colour1"."""
        if hex_colour not in self.colours:
            self.colours[hex_colour] = f"colour{len(self.colours) + 1}"
        return self.colours[hex_colour]

    # ---------- headers and footers
    def margins(self, title: str) -> str:
        """header:, footer:, first-header:, page-start:, page-digits: and logo:, with
        the fancyhdr package."""
        settings = self.settings
        lines = []
        if page_start(settings) is not None:
            lines.append(rf"\setcounter{{page}}{{{page_start(settings)}}}")
        if is_khmer_digits(settings):
            lines.append(r"\renewcommand{\thepage}{\expandafter\khmerdigits\expandafter{\number\value{page}}}")
        if not has_margins(settings):
            return "\n".join(lines) + "\n" if lines else ""
        self.packages |= {"fancyhdr", "lastpage"}
        values = margin_values(settings, title)
        logo = self.logo()
        lines.append(r"\pagestyle{fancy}")
        lines += self.page_style(settings.get("header", ""), settings.get("footer", ""), values, logo)
        if "first-header" in settings or "first-footer" in settings:
            header = settings.get("first-header", settings.get("header", ""))
            footer = settings.get("first-footer", settings.get("footer", ""))
            first_logo = logo if header or "first-header" not in settings else ""
            lines.append(r"\fancypagestyle{firstpage}{")
            lines += self.page_style(header, footer, values, first_logo)
            lines += ["}", r"\thispagestyle{firstpage}"]
        if "last-header" in settings or "last-footer" in settings:   # the page the document ends on
            header = settings.get("last-header", settings.get("header", ""))
            footer = settings.get("last-footer", settings.get("footer", ""))
            lines.append(r"\fancypagestyle{lastpage}{")
            lines += self.page_style(header, footer, values, logo if header else "")
            lines += ["}", r"\AtEndDocument{\thispagestyle{lastpage}}"]
        return "\n".join(lines) + "\n\n"

    def page_style(self, header: str, footer: str, values: dict[str, str], logo: str) -> list[str]:
        """The \\fancyhead and \\fancyfoot lines of one page style: left | centre | right."""
        lines = [r"\fancyhf{}"]
        for which, line, command in (("header", header, r"\fancyhead"), ("footer", footer, r"\fancyfoot")):
            own = self.settings.get(f"{which}-font", "").strip()
            face = self.letters(Look((("font", own),)), has_khmer(line)) if own else ""    # header-font: Moul
            colour = margin_look(self.settings, which).ink_alone()
            ink = face + (rf"\color{{{self.colour(colour)}}}" if colour else "")
            parts = list(three_parts(line)) if line else ["", "", ""]
            if which == "header" and logo:
                parts[0] = rf"\raisebox{{-0.3\height}}{{\includegraphics[height=7mm]{{{logo}}}}}\ " + \
                    self.margin_words(parts[0], values)
            else:
                parts[0] = self.margin_words(parts[0], values)
            parts[1], parts[2] = self.margin_words(parts[1], values), self.margin_words(parts[2], values)
            shown = [bool(words) for words in parts]
            if margin_look(self.settings, which).rule == "bar" and any(shown):    # a thick line beside
                strong = self.colour(colour) if colour else "black"                       # the words
                bar = rf"\textcolor{{{strong}}}{{\rule[0.35ex]{{0.2\headwidth}}{{2.5pt}}}}"
                at = shown.index(True) if shown[0] or shown[1] else 2
                parts[at] = rf"{bar}\ {parts[at]}" if at == 2 else rf"{parts[at]}\ {bar}"
            for place, words in zip("LCR", parts, strict=True):
                if words:
                    lines.append(f"{command}[{place}]{{{ink}{words}}}")
            lines.append(self.rule(which, colour, any(shown)))
        return lines

    def margin_words(self, text: str, values: dict[str, str]) -> str:
        """A header's words: {page} and {pages} are LaTeX's own, the rest filled in."""
        text = fill_in(text, {**values, "page": "\x00page\x00", "pages": "\x00pages\x00"})
        words = self.inline(text).replace("\x00page\x00", r"\thepage{}")   # {}: a space after it stays
        return words.replace("\x00pages\x00", r"\pageref*{LastPage}")

    def rule(self, which: str, colour: str, words: bool = True) -> str:
        """The line under a header (or over a footer): header-rule: line, double, thick, both
        (one on the words' other side too) or none. With no words there is none."""
        kind = margin_look(self.settings, which).rule if words else "none"
        command = r"\headrule" if which == "header" else r"\footrule"
        width = {"none": "0pt", "bar": "0pt", "thick": "1pt"}.get(kind, "0.4pt")
        ink = rf"\color{{{self.colour(colour)}}}" if colour else ""
        if kind == "double":
            return (rf"\renewcommand{{{command}}}{{{{{ink}\hrule height 0.8pt\vspace{{1pt}}"
                    r"\hrule height 0.4pt}\vspace{-1.2pt}}")
        if kind == "both":                                 # (the second one takes no room)
            away = "-16pt" if which == "header" else "16pt"
            return (rf"\renewcommand{{{command}}}{{{{{ink}\hrule height 0.4pt\nointerlineskip"
                    rf"\vbox to 0pt{{\vskip{away}\hrule height 0.4pt\vss}}\vskip-0.4pt}}}}")
        name = "headrulewidth" if which == "header" else "footrulewidth"
        coloured = rf"\renewcommand{{{command}}}{{{{{ink}\hrule height \{name}}}}}"
        plain = rf"\renewcommand{{{command}}}{{\hrule width\headwidth height \{name}\vskip-\{name}}}"
        said = self.settings.get(f"{which}-rule", "").strip().lower() in ("double", "both")
        look = coloured if ink and width != "0pt" else plain if said else ""   # (not page 1's, "double")
        return rf"\renewcommand{{\{name}}}{{{width}}}" + look

    def watermark(self, title: str) -> str:
        """watermark: DRAFT, on every page: eso-pic puts it there, TikZ turns it and makes it pale."""
        mark = watermark(self.settings, margin_values(self.settings, title))
        if mark is None:
            return ""
        sheet = paper(self.settings)
        width = f"{mark.width(sheet.width, sheet.height):.4g}mm"
        ink = ""
        if mark.picture:
            source = self.notes_folder / mark.picture
            if not source.is_file():
                return ""
            wide = f"{mark.points:g}pt" if mark.points else width
            inside = rf"\includegraphics[width={wide}]{{{self.copy(source)}}}"
        else:
            ink = f", text={self.colour(mark.colour)}"
            own = self.letters(Look((("font", mark.font),)), has_khmer(mark.words)) if mark.font else ""
            inside = rf"{own}\bfseries {self.inline(mark.words)}"
            most = LETTER * min(sheet.width, sheet.height)     # (a short word isn't made huge)
            if mark.points:
                inside = rf"\fontsize{{{mark.points:g}pt}}{{{mark.points:g}pt}}\selectfont {inside}"
            elif len(mark.words) < 4:
                inside = rf"\resizebox{{!}}{{{most:.4g}mm}}{{{inside}}}"
            else:
                inside = rf"\resizebox{{{width}}}{{!}}{{{inside}}}"
        self.packages |= {"eso-pic", "tikz"}
        ground = "FG" if mark.over else "BG"
        return (rf"\AddToShipoutPicture{ground}{{\AtPageCenter{{\begin{{tikzpicture}}[overlay]" "\n"
                rf"\node[rotate={mark.angle:g}, opacity={mark.opacity:g}, inner sep=0pt{ink}] "
                rf"{{{inside}}};" "\n"
                r"\end{tikzpicture}}}" "\n\n")

    def logo(self) -> str:
        """logo: images/logo.png, copied into the files folder; "" if there is none."""
        source = logo_path(self.settings, self.notes_folder)
        return self.copy(source) if source is not None else ""

    def copy(self, source: Path) -> str:
        """Copy a picture into the files folder; the path to write in the .tex file."""
        folder = self.files / "pictures"
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / re.sub(r"[^\w.-]+", "-", source.name)
        shutil.copyfile(source, target)
        return f"{self.files_name}/pictures/{target.name}"

    # ---------- blocks
    def blocks(self, blocks: list[Block]) -> str:
        """Blocks one after another. A formula follows the words above it with no empty
        line between: in LaTeX an empty line would add a paragraph's space above it."""
        written = ""
        for block in blocks:
            if block.kind == "math" and written:
                written = written.rstrip("\n") + "\n"
            written += self.block(block)
        return written

    def block(self, block: Block) -> str:
        written = self.block_itself(block)
        for label in (block.label, *block.row_labels):
            if label in self.paged:                        # \\pageref points at it
                words = written.rstrip("\n")
                written = f"{words}\\label{{{label_id(label)}}}" + (written[len(words):] or "\n")
        if block.small:                                    # ::: small: small grey words
            return f"{{\\small\\color{{gray}}\n{written}\\par}}\n\n"
        return written

    def block_itself(self, block: Block) -> str:
        if block.kind == "heading":
            # \section* isn't in LaTeX's contents by itself: with a [TOC] it is put there
            if not (self.contents and block.level <= CONTENTS_LEVELS):
                return self.heading(block)
            listed = f"\\addcontentsline{{toc}}{{{TOC_LEVELS[block.level]}}}{{{self.inline(block.text)}}}"
            return self.heading(block).rstrip("\n") + f"\n{listed}\n\n"
        if block.kind == "toc":                            # [TOC] (it needs xelatex twice)
            self.contents = True
            return "\\tableofcontents\n\n"
        if block.kind == "paragraph":
            return (r"\hspace*{\firstlineindent}" if block.first else "") + self.inline(block.text) + "\n\n"
        if block.kind == "space":                          # {vspace 1cm}
            return f"\\vspace*{{{Length.read(block.style).latex()}}}\n\n"
        if block.kind == "placed":                         # ::: center, ::: right
            name = "flushright" if block.style == "right" else "center"
            return f"\\begin{{{name}}}\n{self.blocks(block.blocks).rstrip()}\n\\end{{{name}}}\n\n"
        if block.kind == "styled":                         # ::: theorem: a style of the note's own
            return self.styled(block, block.look or Look())
        if block.kind == "indented":                       # ::: indent 1cm
            self.packages.add("changepage")
            return (f"\\begin{{adjustwidth}}{{{Length.read(block.style).latex()}}}{{0pt}}\n"
                    f"{self.blocks(block.blocks).rstrip()}\n\\end{{adjustwidth}}\n\n")
        if block.kind == "caption":                        # Figure 1: words (numbered already)
            return f"\\begin{{center}}\\small {self.inline(block.text)}\n\\end{{center}}\n\n"
        if block.kind in ("list", "numbered"):
            return self.list(block)
        if block.kind == "math" and block.environment:     # \begin{align} ...: as it was written
            return maths(equations.written_out(block.text, block.environment, block.row_numbers,
                                               block.number, web=False)) + "\n"
        if block.kind == "math":
            return display(block.text, block.number)
        if block.kind == "table":
            return self.table(block)
        if block.kind == "quote":
            return self.quote(block)
        if block.kind == "frame":
            self.packages.add("tcolorbox")
            colour = self.colour("#57606a" if block.style == "plain" else badge_colors(block.style)[0])
            inside = self.blocks(block.blocks)
            return (f"\\begin{{tcolorbox}}[colback=white, colframe={colour}, sharp corners, "
                    f"boxrule=0.6pt]\n{inside}\\end{{tcolorbox}}\n\n")
        if block.kind == "rule":
            return "\\noindent\\rule{\\linewidth}{0.4pt}\n\n"
        if block.kind == "pagebreak":
            return "\\newpage\n\n"
        if block.kind == "index":                          # \\printindex (made by makeindex)
            return "\\printindex\n\n"
        if block.kind == "bibliography" and block.style:   # citation-style: author-year
            items = "\n".join(rf"\item {self.inline(words)}" for words in block.items)
            return ("\\begin{list}{}{\\setlength{\\leftmargin}{1.5em}\\setlength{\\itemindent}{-1.5em}}\n"
                    f"{items}\n\\end{{list}}\n\n")
        if block.kind == "bibliography":                   # the references: [1] its words
            items = "\n".join(f"\\item[{{[{number}]}}] {self.inline(words)}"
                              for number, words in enumerate(block.items, start=1))
            return ("\\begin{list}{}{\\setlength{\\leftmargin}{2.5em}\\setlength{\\labelwidth}{2em}"
                    f"\\setlength{{\\labelsep}}{{0.5em}}}}\n{items}\n\\end{{list}}\n\n")
        if block.kind == "footnotes":                      # each is a \footnote{} where it is marked
            return ""
        if block.kind == "definitions":                    # Catalyst / : speeds up a reaction
            rows = [f"\\item[{self.inline(word)}] {self.inline(meaning)}" for word, meaning in block.rows]
            return "\\begin{description}\n" + "\n".join(rows) + "\n\\end{description}\n\n"
        if block.kind == "code" and block.language == "plot":
            return self.drawing(block.text)
        if block.kind == "code" and block.language == "tikz":   # LaTeX's own drawings: it draws them
            needs = (("circuitikz", "{circuitikz}"), ("forest", "{forest}"), ("pgfplots", "{axis}"))
            self.packages |= {name for name, sign in needs if sign in block.text} or {"tikz"}
            return f"{block.text}\n\n"
        if block.kind == "code":
            note = "% A Mermaid diagram: LaTeX can't draw it, so here is its text.\n" \
                if block.language == "mermaid" else ""
            if EMOJI.search(block.text):                   # each a picture, which a verbatim can't have
                self.packages.add("fancyvrb")
                code = re.sub(r"[\\{}]", lambda found: CODE_MARKS[found[0]], block.text)
                return (f"{note}\\begin{{Verbatim}}[commandchars=\\\\\\{{\\}}]\n"
                        f"{code}\n\\end{{Verbatim}}\n\n")
            code = block.text.replace("\\end{verbatim}", "\\end {verbatim}")
            return f"{note}\\begin{{verbatim}}\n{code}\n\\end{{verbatim}}\n\n"
        return ""

    # ---------- a style of the note's own (styles.py)
    def letters(self, look: Look, khmer: bool, font: str = "font") -> str:
        """The commands that make the words after them look so: their size, font, colour."""
        commands = ""
        if times := look.times(self.text_size()):
            size = self.text_size() * times
            commands += rf"\fontsize{{{size:.4g}pt}}{{{size * 1.25:.4g}pt}}\selectfont "
        commands += self.font_face(look.get(font), khmer)
        if font == "font" and self.khmer and (command := self.font_command(look.get("khmer-font"), True)):
            self.split_khmer = True                        # only the Khmer letters (khmer_letters)
            commands += rf"\let\khmerfont{command}face "
        for name, yes, no in (("bold", r"\bfseries ", r"\mdseries "), ("italic", r"\itshape ", r"\upshape ")):
            if (said := look.yes(name)) is not None:
                commands += yes if said else no
        if look.colour():
            commands += rf"\color{{{self.colour(look.colour())}}}"
        return commands

    def styled_words(self, text: str, look: Look) -> str:
        """[words]{.key}: words (Markdown too) as a style says."""
        words = self.inline(text)
        if look.yes("underline"):
            self.packages.add("ulem")
            words = rf"\uline{{{words}}}"
        if commands := self.letters(look, has_khmer(text)):
            words = f"{{{commands}{words}}}"
        return rf"\colorbox{{{self.colour(look.back())}}}{{{words}}}" if look.back() else words

    def box(self, look: Look, inside: str, title: str = "", usual: tuple[str, str] = ("2mm", "3mm")) -> str:
        """What is inside, in a style's box: its background and each of its borders (tcolorbox)."""
        self.packages.add("tcolorbox")
        self.styled_boxes = True
        back = look.back()
        options = ["enhanced", "breakable", "frame hidden", "boxrule=0pt",
                   f"colback={self.colour(back)}" if back else "opacityback=0, colback=white",
                   f"arc={(look.length('radius') or Length()).latex()}"]
        for side, name in zip(SIDES, ("top", "right", "bottom", "left"), strict=True):
            border = look.border(side)
            room = look.padding(side, usual).plus(Length(mm=(border.width if border else 0) * 25.4 / 72))
            options.append(f"{name}={room.latex()}")
        borders = look.borders()
        if len(borders) == 4 and len(set(borders.values())) == 1:
            line = borders["top"]
            options.append(f"borderline={{{line.width:g}pt}}{{0pt}}{{{self.pen(line.paint(), line.style)}}}")
        else:
            ways = {"top": "north", "right": "east", "bottom": "south", "left": "west"}
            options += [f"borderline {ways[side]}={{{line.width:g}pt}}{{0pt}}"
                        f"{{{self.pen(line.paint(), line.style)}}}" for side, line in borders.items()]
        for name, wanted in (("indent", "left skip"), ("space-above", "before skip"),
                             ("space-below", "after skip")):
            length = look.length(name)
            if length is not None:
                options.append(f"{wanted}={length.latex()}")
        if title:                                          # (on a band of its own)
            options += [f"title={{{title}}}", "toptitle=1mm", "bottomtitle=1mm", "titlerule=0pt",
                        f"colbacktitle={self.colour(look.back(name='title-background'))}"]
        return f"\\begin{{tcolorbox}}[{', '.join(options)}]\n{inside.rstrip()}\n\\end{{tcolorbox}}\n\n"

    def pen(self, colour: str, style: str) -> str:
        return self.colour(colour) + {"dashed": ", dashed", "dotted": ", dotted", "double": ", double"}.get(
            style, "")

    def styled(self, block: Block, look: Look) -> str:
        """::: theorem ... :::, a style of the note's own."""
        place = {"center": r"\centering ", "right": r"\raggedleft ", "left": r"\raggedright "}
        start = place.get(look.get("align"), "") + self.letters(look, has_khmer(block.title))
        inside = self.blocks(block.blocks)
        title = ""
        if block.title:
            band = look.back(name="title-background")
            own = Look((("color", look.get("title-color")), ("background", look.get("title-background"))))
            title = "{" + self.letters(look.only(("title-font",)), has_khmer(block.title), "title-font") + \
                r"\bfseries" + (rf"\color{{{self.colour(own.colour())}}}" if own.colour() else "") + \
                f" {self.inline(block.title)}}}"
            if not band or not look.is_box():
                inside, title = f"{title}\\par\n{inside}", ""
        inside = start + ("\n" if start else "") + inside
        if look.is_box():
            return self.box(look, inside, title)
        above, after = (look.length(name) for name in ("space-above", "space-below"))
        moved = look.length("indent")
        if moved is not None:
            self.packages.add("changepage")
            inside = (f"\\begin{{adjustwidth}}{{{moved.latex()}}}{{0pt}}\n{inside.rstrip()}\n"
                      "\\end{adjustwidth}\n")
        return (rf"\vspace{{{above.latex()}}}" + "\n" if above is not None else "") + \
            f"{{{inside.rstrip()}\\par}}\n" + \
            (rf"\vspace{{{after.latex()}}}" + "\n" if after is not None else "") + "\n"

    def styled_heading(self, block: Block, look: Look) -> str:
        """A heading as the note's style says; in a tcolorbox if it has a background or a line."""
        words = self.inline(block.text)
        if look.yes("underline"):
            words = rf"\underline{{{words}}}"
        commands = {"center": r"\centering ", "right": r"\raggedleft "}.get(look.get("align"), "") + \
            self.letters(look, has_khmer(block.text))
        own = self.settings.get("heading-font", "").strip()
        if own and not look.get("font"):                   # headings { font: Moul }, or heading-font:
            commands = self.font_face(own, has_khmer(block.text)) + commands
        if look.is_box():
            size = "" if look.get("size") else {1: r"\LARGE", 2: r"\Large", 3: r"\large"}.get(block.level, "")
            bold = "" if look.yes("bold") is False else r"\bfseries "
            return self.box(look, f"{size}{bold}{commands}{words}", usual=("1mm", "2.5mm"))
        above = look.length("space-above")
        return (rf"\vspace{{{above.latex()}}}" + "\n" if above is not None else "") + \
            f"{HEADINGS[block.level]}{{{commands}{words}}}\n\n"

    def heading(self, block: Block) -> str:
        if block.look:
            return self.styled_heading(block, block.look)
        look = heading_look(block.style)
        words = self.inline(block.text)
        own = self.settings.get("heading-font", "").strip()
        words = self.in_font(own, words, has_khmer(block.text))    # heading-font: Moul
        if look.underline:
            words = rf"\underline{{{words}}}"
        back, colour = look.colors()
        if colour and not look.band:
            words = rf"\textcolor{{{self.colour(colour)}}}{{{words}}}"
        if look.band:                                      # ## Lesson {.band}: in a band of colour
            self.packages.add("tcolorbox")
            size = {1: r"\LARGE", 2: r"\Large", 3: r"\large"}.get(block.level, "")
            centre = r"\centering" if look.center else ""
            ink = rf"\color{{{self.colour(colour)}}}" if colour else ""
            return (f"\\begin{{tcolorbox}}[colback={self.colour(back)}, colframe={self.colour(back)}, "
                    f"boxrule=0pt, arc=1mm]\n{centre}{ink}{size}\\bfseries {words}\n\\end{{tcolorbox}}\n\n")
        command = HEADINGS[block.level]
        if look.center:
            return f"{command}{{\\centering {words}}}\n\n"
        return f"{command}{{{words}}}\n\n"

    def list(self, block: Block) -> str:
        """- and 1. lists. I. A. a. i. go to enumitem's counters; Khmer ones (ក. ១.)
        write each item's marker themselves."""
        look = block.look or Look()                        # list 2 { indent: 1cm; gap: 2mm }
        spaces = [f"{name}={said.latex()}" for name, said in (
            ("leftmargin", look.length("indent")), ("itemsep", look.length("gap"))) if said is not None]
        if block.kind == "list":
            environment, options = "itemize", ""
        else:
            environment = "enumerate"
            kind, bracket = style_parts(block.style)
            counter = COUNTERS.get(kind)
            mark = ")" if bracket else "."
            options = f"[label={counter}{mark}, start={block.start}]" if counter else ""
        given = ", ".join([options[1:-1]] * bool(options) + spaces)
        lines = [f"\\begin{{{environment}}}{f'[{given}]' if given else ''}"]
        self.depth += 1
        for number, item in enumerate(block.items, start=1):
            own = block.kind == "numbered" and (not options or bool(block.numbers))   # Khmer, or 1. 7.
            head = f"\\item[{list_marker(block, number)}]" if own else r"\item"
            if block.mark:                                 # list-numbers:, bullets:
                head = f"\\item[{{{self.inline(shown_marker(block, number))}}}]"
            ticked, item = task(item)
            if ticked is not None:                         # - [ ] / - [x]: a box, as the letters
                head = "\\item[$⊠$]" if ticked else "\\item[$□$]"   # themselves (unicode-math has
                                                           # no \square; amssymb clashes with it)
            lines.append(f"{head} {self.inline(item)}")
            for inner in block.nested.get(number - 1, []):   # under the item: a new paragraph
                if inner.kind not in ("list", "numbered", "math"):   # (a list goes straight on,
                    lines.append("")                           # so VI. ក. stays on one line)
                lines.append(self.block(inner).rstrip("\n"))
        self.depth -= 1
        lines.append(f"\\end{{{environment}}}")
        if letters := self.letters(look.only(LETTERS), any(map(has_khmer, block.items))):
            lines = [f"{{{letters}%", *lines, "}"]         # list 1 { font: Battambang }
        return "\n".join(lines) + "\n\n"

    def table(self, block: Block) -> str:
        """A table, with the lines ::: table asks for: no-lines, box (all-lines: as usual)."""
        written = self.table_itself(block)
        if block.look:
            coloured = self.table_lines(self.coloured_rows(written, block), block)
            return self.styled_table(coloured, block.look)
        return self.table_lines(written, block)

    def coloured_rows(self, written: str, block: Block) -> str:
        """The table's rows (a line each) in the colours of its style: table { stripe: ... }."""
        look = block.look or Look()
        header = not block.style.startswith("headless")
        head = Look((("color", look.get("header-color")), ("background", look.get("header-background"))))
        lines, row = [], 0
        for line in written.split("\n"):
            if re.search(r" \\\\(?: \\hline.*| \\cline.*)?$", line):
                first = header and row == 0
                striped = row % 2 == (0 if header else 1) and look.back(name="stripe")
                back = head.back() if first else striped or look.back()
                if first and head.colour():
                    line = line.replace(r"\textbf{", rf"\textbf{{\color{{{self.colour(head.colour())}}}")
                if back:
                    self.packages.add("colortbl")
                    line = rf"\rowcolor{{{self.colour(back)}}}{line}"
                row += 1
            lines.append(line)
        return "\n".join(lines)

    def styled_table(self, written: str, look: Look) -> str:
        """The table in a group of its own, with its style's letters, line colour and room."""
        start = self.letters(look, khmer=False)
        if colour := look.get("line-color"):
            self.packages.add("colortbl")
            start += rf"\arrayrulecolor{{{self.colour(paint(colour))}}}"
        beside = look.length("padding-left") or look.length("padding-right")
        if beside is not None:
            start += rf"\setlength{{\tabcolsep}}{{{beside.latex()}}}"
        above, below = look.length("padding-top"), look.length("padding-bottom")
        if above is not None or below is not None:         # (as much more than a line as they are)
            room = (above or Length()).plus(below or Length()).size(4, 160)
            start += rf"\renewcommand{{\arraystretch}}{{{1 + room / 5:.2f}}}"
        name = {"center": "center", "right": "flushright"}.get(look.get("align"), "")
        inside = written.rstrip() + r"\par" * (not name)
        if name:
            inside = f"\\begin{{{name}}}\n{inside}\n\\end{{{name}}}"
        return f"{{{start}\n{inside}}}\n\n"

    def table_lines(self, written: str, block: Block) -> str:
        """... with the lines it asks for, in place of one round every cell."""
        asked = block.style.split()
        begin = re.compile(r"(\\begin\{tabular[^\n]*\{)([|lcrX]+)(\}\n)")
        across = re.compile(r"(\\multicolumn\{\d+\})\{\|?([lcr])\|?\}")
        if "row-lines" in asked and not block.plain:       # (only a style can say it: lines: rows)
            written = across.sub(r"\1{\2}", written)
            return begin.sub(lambda found: found[1] + found[2].replace("|", "") + found[3], written)
        if "no-lines" not in asked or block.plain:
            return written
        written = re.sub(r"\n\\hline(?=\n)| ?\\hline| ?\\cline\{[\d-]+\}", "", written)
        written = across.sub(r"\1{\2}", written)
        if "box" in asked:                                 # only round it
            written = begin.sub(lambda found: f"{found[1]}|{found[2].replace('|', '')}|{found[3]}"
                                "\\hline\n", written)
            return written.replace("\n\\end{tabular", "\n\\hline\n\\end{tabular")
        return begin.sub(lambda found: found[1] + found[2].replace("|", "") + found[3], written)

    def table_itself(self, block: Block) -> str:
        self.cells, self.grid = max(len(row) for row in block.rows), block.plain
        try:
            return self.rows_of(block, self.cells)
        finally:
            self.cells, self.grid = 0, False

    def rows_of(self, block: Block, count: int) -> str:
        """A table. A ::: grid (plain) has no lines; a form (headless) fills the width."""
        if block.plain or block.style.startswith("headless"):
            self.packages.add("tabularx")
            lines = "" if block.plain else "|"
            column = "X"
            if block.plain and block.align[0]:             # a grid of pictures: in the middle
                self.packages.add("array")
                column = r">{\centering\arraybackslash}X"
            columns = lines + lines.join(column for _ in range(count)) + lines
            if has_spans(block.rows) and not block.plain:
                body = "\n".join([r"\hline", *self.spanned_rows(block, count, ["l"] * count, bold=False)])
            else:
                rows = [" & ".join(self.inline(cell) for cell in row) + r" \\" for row in block.rows]
                rule = [] if block.plain else [r"\hline"]
                body = "\n".join(rule + [line for row in rows for line in [row, *rule]])
            return f"\\noindent\\begin{{tabularx}}{{\\linewidth}}{{{columns}}}\n{body}\n\\end{{tabularx}}\n\n"
        align = [{"left": "l", "center": "c", "right": "r"}.get(side, "l") for side in block.align]
        align += ["l"] * (count - len(align))
        rows = []
        if has_spans(block.rows):                          # \multicolumn, \multirow
            rows = self.spanned_rows(block, count, align, bold=True)
        for number, row in enumerate(block.rows if not rows else []):
            cells = [self.inline(cell) for cell in row]
            if number == 0:
                cells = [rf"\textbf{{{cell}}}" if cell else "" for cell in cells]
            rows.append(" & ".join(cells) + r" \\ \hline")
        columns = "|" + "|".join(align[:count]) + "|"
        return f"\\begin{{tabular}}{{{columns}}}\n\\hline\n" + "\n".join(rows) + "\n\\end{tabular}\n\n"

    def spanned_rows(self, block: Block, count: int, align: Strings, bold: bool) -> Strings:
        """A table's rows with cells across columns (\\multicolumn) and down rows (\\multirow),
        each with the line under it: \\cline under all but where a cell goes on down."""
        cells = merged(block.rows, count)
        above: dict[int, Cell] = {}                        # column -> a \multirow cell going on
        lines = []
        for number, row in enumerate(cells):
            starts = {cell.column: cell for cell in row}
            parts, column = [], 0
            while column < count:
                cell = starts.get(column)
                if cell is None:                           # under a \multirow: an empty place
                    covering = above.get(column)
                    width = covering.columns if covering else 1
                    parts.append(self.across(width, "", column, covering.align if covering else "", align)
                                 if width > 1 else "")
                    column += width
                    continue
                words = self.inline(cell.text)
                if number == 0 and bold and words:
                    words = rf"\textbf{{{words}}}"
                if cell.rows > 1:
                    self.packages.add("multirow")
                    words = rf"\multirow{{{cell.rows}}}{{*}}{{{words}}}"
                for said, command in ((cell.fill, "cellcolor"), (cell.row_fill, "rowcolor")):
                    if back := paint(said, behind=True) if said else "":
                        self.packages.add("colortbl")
                        words = rf"\{command}{{{self.colour(back)}}}{words}"
                parts.append(self.across(cell.columns, words, column, cell.align, align)
                             if cell.columns > 1 or cell.align else words)
                column += cell.columns
            going_on = continuing(cells, number)
            above = {place: cell for earlier in cells[:number + 1] for cell in earlier
                     for place in range(cell.column, cell.column + cell.columns) if place in going_on}
            if going_on:
                ruled = [place for place in range(count) if place not in going_on]
                rule = " ".join(rf"\cline{{{start + 1}-{end + 1}}}" for start, end in runs_of(ruled))
            else:
                rule = r"\hline"
            lines.append(" & ".join(parts) + r" \\ " + rule)
        return lines

    @staticmethod
    def across(width: int, words: str, column: int, own: str, align: Strings) -> str:
        """\\multicolumn{2}{c|}{words}, with the lines the table's columns have."""
        letter = {"left": "l", "center": "c", "right": "r"}.get(own) or \
            (align[column] if column < len(align) else "l")
        return rf"\multicolumn{{{width}}}{{{'|' if column == 0 else ''}{letter}|}}{{{words}}}"

    def quote(self, block: Block) -> str:
        inside = self.blocks(block.blocks)
        if not block.alert:
            return f"\\begin{{quote}}\\itshape\n{inside}\\end{{quote}}\n\n"
        self.packages.add("tcolorbox")
        strong, pale = (self.colour(colour) for colour in alert_colors(block.alert))
        title = self.inline(block.title or block.alert.title())
        return (f"\\begin{{tcolorbox}}[colback={pale}, colframe={strong}, title={{{title}}}, "
                f"fonttitle=\\bfseries, boxrule=0.6pt, leftrule=3pt, sharp corners]\n"
                f"{inside}\\end{{tcolorbox}}\n\n")

    def drawing(self, source: str) -> str:
        """A ```plot drawing, saved as a PDF file (sharp at any size) and shown with
        \\includegraphics. place: right puts it beside the words (wrapfigure). The lines it
        couldn't read are named under it, in red."""
        problems = "".join(rf"\noindent\textcolor{{red}}{{\footnotesize plot: {escape(problem)}}}" + "\n\n"
                           for problem in plot.problems(source))
        return self.picture_of(source) + problems

    def picture_of(self, source: str) -> str:
        panels, _ = plot.read(source)
        if not panels:
            return ""
        try:
            data = plot.render(panels, 300, plot.Colours(False, "#ffffff"), "pdf")
        except (ValueError, RuntimeError, OverflowError):   # matplotlib refused
            return ""
        self.drawings += 1
        folder = self.files / "drawings"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"drawing-{self.drawings}.pdf").write_bytes(data)
        name = f"{self.files_name}/drawings/drawing-{self.drawings}.pdf"
        found = re.search(rb"/MediaBox\s*\[\s*[\d.]+\s+[\d.]+\s+([\d.]+)\s+([\d.]+)\s*\]", data)
        width = float(found[1]) / 72 * 2.54 if found else 10.0           # cm, as matplotlib drew it
        side = plot.placement(source)
        if side and self.depth:                            # wrapfig can't work in a list: at
            picture = f"\\includegraphics[width={plot.share(source):.2f}\\linewidth]{{{name}}}"   # that side
            return f"\\hfill{picture}\n\n" if side == "right" else f"\\noindent{picture}\n\n"
        if side:
            self.packages.add("wrapfig")
            share = plot.share(source)
            return (f"\\begin{{wrapfigure}}{{{side[0]}}}{{{share:.2f}\\linewidth}}\n\\centering\n"
                    f"\\includegraphics[width=\\linewidth]{{{name}}}\n\\end{{wrapfigure}}\n\n")
        size = f"width={width:.1f}cm" if width < 16 else r"width=\linewidth"
        picture = f"\\includegraphics[{size}]{{{name}}}"
        align = plot.alignment(source)
        if align == "left":
            return f"\\noindent{picture}\n\n"
        if align == "right":
            return f"\\hfill{picture}\n\n"
        return f"\\begin{{center}}\n{picture}\n\\end{{center}}\n\n"

    # ---------- words
    def inline(self, text: str) -> str:
        """One block's words: bold, italic, code, formulas, links, pictures, badges."""
        parts = []
        for span in parse_inline(text.replace("\n", " ")):
            words = escape(span.text)
            if span.kind == "bold":
                parts.append(rf"\textbf{{{words}}}")
            elif span.kind == "italic":
                parts.append(rf"\textit{{{words}}}")
            elif span.kind == "code":
                parts.append(rf"\texttt{{{words}}}")
            elif span.kind == "math":
                parts.append(f"${maths(span.text)}$")
            elif span.kind == "break":
                parts.append("\\newline\n")
            elif span.kind == "fill":                      # {fill}, {fill 4cm}
                line = r"\hrulefill" if "solid" in span.also else r"\dotfill"
                parts.append(rf"\makebox[{latex_width(span.target)}]{{{line}}}" if span.target
                             else line + "{}")
            elif span.kind == "space":                     # {space 2cm}, {space} (\hfill)
                star = "" if is_thin(span.target) else "*"   # (*: at a line's start too)
                width = latex_width(span.target) if span.target else r"\fill"
                parts.append(rf"\hspace{star}{{{width}}}")
            elif span.kind == "link":
                parts.append(rf"\href{{{escape_address(span.target)}}}{{{words}}}")
            elif span.kind == "image":
                parts.append(self.picture(span.text, span.target, span.width))
            elif span.kind == "tag":
                parts.append(rf"\textcolor{{gray}}{{{words}}}")
            elif span.kind == "styled":                    # [words]{.key}, as its style says
                parts.append(self.styled_words(span.text, look_of(span.target)))
            elif span.kind == "font":                      # [សាលា]{font="Moul"}
                parts.append(self.in_font(span.target, words, has_khmer(span.text)))
            elif span.kind == "strike":                    # ~~gone~~
                self.packages.add("ulem")
                parts.append(rf"\sout{{{words}}}")
            elif span.kind == "underline":                 # [words]{.underline}
                self.packages.add("ulem")
                parts.append(rf"\uline{{{words}}}")
            elif span.kind == "color":                     # [words]{color=red}
                colour = word_color(span.target)
                parts.append(rf"\textcolor{{{self.colour(colour)}}}{{{words}}}" if colour else words)
            elif span.kind == "mark":                      # ==marked==
                parts.append(rf"\colorbox{{{self.colour('#fff3a3')}}}{{{words}}}")
            elif span.kind == "kbd":                       # <kbd>Ctrl</kbd>
                parts.append(rf"\fbox{{\footnotesize\texttt{{{words}}}}}")
            elif span.kind == "sub":                       # H~2~O
                parts.append(rf"\textsubscript{{{words}}}")
            elif span.kind == "sup":                       # x^2^
                parts.append(rf"\textsuperscript{{{words}}}")
            elif span.kind == "index":                     # \\index{wave}, as it was written
                number = int(span.target)
                if number < len(self.index_entries):
                    parts.append(rf"\index{{{self.index_entries[number]}}}")
            elif span.kind == "page":                      # \\pageref{fig:a}
                parts.append(rf"\pageref{{{label_id(span.target)}}}")
            elif span.kind == "footnote":                  # [^1]: LaTeX puts it at the page's foot
                number = int(span.text) if span.text.isdigit() else 0
                text = self.footnotes[number - 1] if 0 < number <= len(self.footnotes) else span.text
                parts.append(rf"\footnote{{{self.inline(text)}}}")
            elif span.kind == "badge":                     # [EASY]{.green}
                strong, pale = badge_colors(span.target)
                parts.append(rf"\colorbox{{{self.colour(pale)}}}{{\textcolor{{{self.colour(strong)}}}"
                             rf"{{\textbf{{{self.inline(span.text)}}}}}}}")
            elif span.kind == "shape":                     # [1]{.circle .blue}, [words]{.box}
                parts.append(self.shape(span.text, span.target))
            else:                                          # text, and links to other notes
                parts.append(words)
            for look in span.also:                         # **bold *and italic***
                command = ALSO_COMMANDS.get(look)
                if command:
                    parts[-1] = rf"\{command}{{{parts[-1]}}}"
                    self.packages |= {"ulem"} if look in ("underline", "strike") else set()
            if span.color and span.kind not in UNCOLOURED and (colour := word_color(span.color)):
                parts[-1] = rf"\textcolor{{{self.colour(colour)}}}{{{parts[-1]}}}"
        return "".join(parts)

    def shape(self, text: str, look: str) -> str:
        """A number in a circle, a square ... (\\noteshape, drawn by TikZ), or words in a box."""
        shape, words = shape_of(look), self.inline(text)
        if shape is None:
            return words
        inside, edge, ink = (self.colour(colour) if colour else "" for colour in shape.colors())
        words = rf"\textcolor{{{ink}}}{{{words}}}" if shape.colour else words
        if shape.name == BOX:
            return (rf"\fcolorbox{{{edge}}}{{{inside}}}{{{words}}}" if inside
                    else rf"{{\color{{{edge}}}\fbox{{{words}}}}}" if shape.colour else rf"\fbox{{{words}}}")
        self.packages.add("tikz")
        return rf"\noteshape{{{TIKZ_SHAPES[shape.name]}}}{{{edge}}}{{{inside or 'none'}}}{{{words}}}"

    def picture(self, alt: str, src: str, width: str = "") -> str:
        """![alt](images/cat.png): the picture, copied into the files folder. It is in its
        line like a word; a big one with no {width=45%} has a line of its own."""
        if is_web_address(src):                            # LaTeX can't fetch it: a link instead
            return rf"\href{{{escape_address(src)}}}{{{escape(alt) or 'picture'}}}"
        source = self.notes_folder / src
        if not source.is_file():
            return f"[{escape(alt)}]"
        name = self.copy(source)
        size = picture_size(source) or (USUAL, USUAL)
        wide = ""
        if width.endswith("%"):                            # (of the column, in a cell too)
            wide = rf"{float(width[:-1]) / 100:.4g}\columnwidth"
        elif width:
            wide = latex_width(width)
        elif self.cells:                                   # its own size, or what its column can hold
            wide = rf"{min(size[0] / 170, 0.9 / self.cells):.3g}\columnwidth"
        elif size[0] < USUAL - 1:
            wide = f"{size[0]:.1f}mm"
        if wide:
            drawn = f"\\includegraphics[width={wide},height=0.85\\textheight,keepaspectratio]{{{name}}}"
            if self.cells and not self.grid:               # level with the middle of its row's words
                room = r"[\dimexpr0.5\height+3pt\relax]"
                drawn = rf"\raisebox{{-0.5\height}}{room}{room}{{{drawn}}}"
            return drawn
        return (f"\\par\\noindent\\includegraphics[width=0.6\\linewidth,height=0.4\\textheight,"
                f"keepaspectratio]{{{name}}}\\par\n")


def escape_address(address: str) -> str:
    """A web address inside \\href: only % and # need a backslash there."""
    return address.replace("\\", "/").replace("%", r"\%").replace("#", r"\#")


def tikz_path(stroke: Stroke, colour: str) -> str:
    """A line of a page border, or a small filled shape, for TikZ."""
    path = ""
    for name, numbers in stroke.path:
        points = [f"({x:.3f},{y:.3f})" for x, y in zip(numbers[::2], numbers[1::2], strict=True)]
        path += {"M": "", "L": " -- ", "C": " .. controls ", "Z": " -- cycle"}[name]
        path += f"{points[0]} and {points[1]} .. {points[2]}" if name == "C" else "".join(points)
    if not stroke.width:
        return rf"\fill[{colour}] {path};"
    look = f"{colour}, line width={stroke.width:.3f}mm"
    if stroke.dash:
        on, off = stroke.dash
        look += f", dash pattern=on {on:.3f}mm off {off:.3f}mm" + ("" if on else ", line cap=round")
    return rf"\draw[{look}] {path};"
