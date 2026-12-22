"""A whole LaTeX file as a note ("Import LaTeX..."): what is in it as Markdown, and how it is
set (its preamble) as the note's settings.

    \\documentclass[12pt,a5paper,twocolumn]{article}     font-size: 12, paper: a5, columns: 2
    \\usepackage[margin=2cm]{geometry}                   margin: 2cm
    \\lhead{Maths} \\rfoot{\\thepage}                      header: Maths | |     footer: | | {page}
    \\setlength{\\parindent}{0pt} \\onehalfspacing         indent: 0pt, line-spacing: 1.25
    \\section{Forces}                                    ## Forces, section-numbers: yes
    \\input{chapter1}                                    that file, in its place
    \\includegraphics{cart}                              its picture, copied to the project
    \\bibliography{refs}                                 bibliography: refs.bib, copied too

text.py does most of the words (it also reads LaTeX pasted in a note). Here is what only a whole
file has, and what pasted LaTeX is better left alone for: comments, ~ and -- and \\'e, answer
lines (\\rule, \\hrulefill), boxes, and commands with no meaning in a note. What isn't understood
stays as it was written, and is in the list of what to check (Imported.left).
"""
import re
import unicodedata
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Protocol

from marklatex.markup.formulas import units
from marklatex.markup.formulas.base import group_end
from marklatex.markup.formulas.macros import formula_pieces, with_macros
from marklatex.markup.latex.citations import LATEX_CITE
from marklatex.markup.latex.references import REFERENCE
from marklatex.markup.latex.text import FENCED, OTHERS, PICTURE, with_latex_text
from marklatex.markup.spacing import evaluate, latex_length, lengths_in

DEEPEST = 8                                   # files in files in files ... at most this deep
PICTURE_ENDINGS = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".bmp")
OTHER_ENDINGS = (".pdf", ".eps", ".ps")       # pictures the app can't show
TEXT_ENDINGS = (".tex", ".ltx", ".txt", ".tikz", ".pgf")


class Files(Protocol):
    """The files next to the LaTeX file, by the names it gives them."""
    def read(self, name: str) -> str | None: ...       # a text file's words
    def has(self, name: str) -> bool: ...
    def add_picture(self, name: str) -> str: ...        # copied: gives "images/cart.png"
    def add_drawing(self, name: str) -> tuple[str, float] | None: ...    # a PDF: as a PNG, and its width (cm)
    def add_bibliography(self, name: str) -> str: ...   # copied: gives "refs.bib"


@dataclass
class Imported:
    text: str                                 # the note
    left: list[str] = field(default_factory=list)      # what to check, a line for each


# ---------- pieces of LaTeX that the changes below must not touch
VERBATIM = r"\\begin\{(?P<verbatim>verbatim|lstlisting|minted)\}.*?\\end\{(?P=verbatim)\}"
VERB = r"\\(?:verb|lstinline)\*?(?P<bar>[^\w\s*{])(?P<code>[^\n]*?)(?P=bar)"
FORMULA = (r"\$\$.*?\$\$|(?<!\\)\$(?:\\.|[^$\\])*\$|\\\[.*?\\\]|\\\(.*?\\\)"
           r"|\\begin\{(?P<formula>(?:" + "|".join(name for name in OTHERS if name not in (
               "thebibliography", "filecontents")) + r"|displaymath)\*?)\}.*?\\end\{(?P=formula)\}"
           r"|\\begin\{(?P<drawing>tikzpicture|circuitikz|pgfpicture|forest|filecontents)\*?\}.*?"
           r"\\end\{(?P=drawing)\*?\}")
NAMES = (r"\\(?:label|url|path|include|input|includegraphics|bibliography|bibitem|index|usepackage|"
         r"begin|end|[a-zA-Z]*[rR]ef|[a-zA-Z]*cite[a-zA-Z]*)\*?\s*(?:\[[^\]]*\]\s*)*\{[^{}]*\}"
         r"|\\href\s*\{[^{}]*\}")
KEPT = re.compile(rf"{VERBATIM}|{VERB}|{FORMULA}|{NAMES}", re.DOTALL)
CODE = re.compile(rf"{VERBATIM}|{VERB}", re.DOTALL)


PLACE = "\ue008"                               # round a piece's number, while it is taken out


def outside(kept: re.Pattern[str], change: Callable[[str], str], text: str) -> str:
    """The text with a change made to all of it but these pieces (a { } may have one inside)."""
    pieces: list[str] = []

    def take(found: re.Match[str]) -> str:
        pieces.append(found[0])
        return f"{PLACE}{len(pieces) - 1}{PLACE}"
    text = change(kept.sub(take, text.replace(PLACE, "")))
    return re.sub(f"{PLACE}(\\d+){PLACE}", lambda found: pieces[int(found[1])], text)


# ---------- comments, and files put in
COMMENTS = re.compile(r"\\begin\{comment\}.*?\\end\{comment\}[ \t]*\n?"
                      r"|\\iffalse(?![a-zA-Z]).*?\\fi(?![a-zA-Z])", re.DOTALL)
COMMENT = re.compile(r"(?P<kept>\\[\\%]|\\(?:url|href|path)\s*\{[^{}\n]*\})|^[ \t]*%.*\n?|[ \t]*%.*",
                     re.MULTILINE)
INPUT = re.compile(r"\\(input|include|subfile)\s*\{([^{}\n]+)\}|\\input\s+([\w./-]+)")


def without_comments(text: str) -> str:
    return outside(CODE, lambda words: COMMENT.sub(lambda found: found["kept"] or "",
                                                   COMMENTS.sub("", words)), text)


def with_files(text: str, files: Files, left: list[str], inside: tuple[str, ...] = ()) -> str:
    """The text without its comments, and with each \\input{file} put in its place."""
    text = without_comments(text.replace("\r\n", "\n").replace("\r", "\n").replace("\t", " "))
    if "Verbatim" in text:                                 # (fancyvrb's)
        text = re.sub(r"\\(begin|end)\{B?Verbatim\*?\}", r"\\\1{verbatim}", text)

    def put_in(found: re.Match[str]) -> str:
        name = (found[2] or found[3]).strip().strip('"')
        if PurePosixPath(name).suffix.lower() not in TEXT_ENDINGS:
            name += ".tex"
        words = None if name in inside or len(inside) >= DEEPEST else files.read(name)
        if words is None:
            left.append(f"“{name}” was not found, so it isn't in the note.")
            return ""
        words = with_files(words, files, left, (*inside, name))
        return ("\n\\newpage\n" if found[1] == "include" else "") + document(words)[1]
    return outside(CODE, lambda words: INPUT.sub(put_in, words), text)


def document(text: str) -> tuple[str, str]:
    """The preamble, and what is in the document."""
    before, begin, rest = text.partition(r"\begin{document}")
    return (before, rest.partition(r"\end{document}")[0]) if begin else ("", text)


# ---------- commands with { }
def command(names: str) -> re.Pattern[str]:
    return re.compile(rf"\\(?P<name>{names})(?![a-zA-Z])\*?")


def arguments(text: str, at: int, most: int) -> tuple[list[str], list[str], int]:
    """The [options] and up to this many {arguments} at a place, and where they end."""
    options: list[str] = []
    found: list[str] = []
    while True:
        start = at
        while start < len(text) and text[start] in " \n" and not text.startswith("\n\n", start):
            start += 1
        if text.startswith("[", start) and (end := group_end(text, start, "[", "]")) > start + 1:
            options.append(text[start + 1:end - 1])
        elif text.startswith("{", start) and len(found) < most:
            end = group_end(text, start)
            found.append(text[start + 1:end - 1])
        else:
            return options, found, at
        at = end
        if len(found) == most:
            return options, found, at


def replaced(text: str, names: str, count: int, write: Callable[[str, list[str], list[str]], str]) -> str:
    """Each of these commands, with its [options] and {arguments}, as write(its name, the options,
    the arguments) gives it. What it gives is looked at again, for one inside another."""
    pattern, at = command(names), 0
    while (found := pattern.search(text, at)) is not None:
        if count:
            options, inside, end = arguments(text, found.end(), count)
        else:
            options, inside, end = [], [], found.end()
        if len(inside) < count:                            # (not used as it should be)
            at = found.end()
            continue
        written = write(found["name"], options, inside)
        text = text[:found.start()] + written + text[end:]
        at = found.start()
        if written.startswith(found[0]):
            at += len(found[0])
    return text


# ---------- the preamble
DEFINITION = re.compile(r"\\(?:(?:re)?newcommand|providecommand|DeclareRobustCommand|DeclareMathOperator"
                        r"|(?:re)?newenvironment|definecolor|newtheorem|def)(?![a-zA-Z])\*?")
# \renewcommand of how LaTeX itself writes things: not for a note
LAYOUT = re.compile(r"\s*\{?\s*\\(?:the[a-zA-Z]+|label[a-zA-Z]+|[a-zA-Z]+(?:width|name|stretch|symbol|mark|"
                    r"default|font|sep|skip)|baselinestretch|maketitle|section|headrule|footrule)\s*\}?")


def definitions(preamble: str, gone: list[tuple[int, int]] | None = None) -> str:
    """The preamble's own commands, environments, theorems and colours, for text.py to read.
    gone gets where the ones are that a note has no use for."""
    out, at = [], 0
    while (found := DEFINITION.search(preamble, at)) is not None:
        at = found.end()
        while (more := re.match(r"\s*(?:\\[a-zA-Z@]+|#\d|(?=[\[{]))", preamble[at:])) is not None:
            at += more.end()
            if preamble[at:at + 1] == "{":
                at = group_end(preamble, at)
            elif preamble[at:at + 1] == "[":
                at = group_end(preamble, at, "[", "]")
            if preamble[at - 1] == "}" and re.match(r"\s*\\", preamble[at:]):
                break                                      # the next line's command, not this one's
        written = preamble[found.start():at].replace(r"\DeclareRobustCommand", r"\newcommand")
        if "@" not in written and not LAYOUT.match(preamble[found.end():]):
            out.append(written)
        elif gone is not None:
            gone.append((found.start(), at))
    return "\n".join(out)


def without_layout(body: str) -> str:
    """The text without its \\renewcommand{\\headrule}{..} and the like."""
    gone: list[tuple[int, int]] = []
    definitions(body, gone)
    for start, end in reversed(gone):
        body = body[:start] + body[end:]
    return body


CLASS = re.compile(r"\\documentclass\s*(?:\[([^\]]*)\])?\s*\{([^{}]*)\}")
PACKAGE = re.compile(r"\\usepackage\s*(?:\[([^\]]*)\])?\s*\{([^{}]*)\}")
GEOMETRY = re.compile(r"\\(?:geometry|newgeometry)\s*\{([^{}]*)\}")
PAPERS = ("a3", "a4", "a5", "a6", "b5", "letter", "legal", "executive")
MARGINS = {"margin": ("margin",), "top": ("margin-top",), "tmargin": ("margin-top",),
           "bottom": ("margin-bottom",), "bmargin": ("margin-bottom",), "left": ("margin-left",),
           "lmargin": ("margin-left",), "right": ("margin-right",), "rmargin": ("margin-right",),
           "hmargin": ("margin-left", "margin-right"), "vmargin": ("margin-top", "margin-bottom"),
           "inner": ("margin-inside",), "outer": ("margin-outside",)}


def settings_in(preamble: str, whole: str, plain: Callable[[str], str]) -> dict[str, str]:
    """The note's settings: what the preamble says of the page, the letters and the spaces.
    plain: LaTeX as words with no marks."""
    settings: dict[str, str] = {}
    options, name = "", ""
    if found := CLASS.search(preamble):
        options, name = found[1] or "", found[2]
    said = [option.strip() for option in options.split(",")]
    packages: dict[str, str] = {}
    for given, called in PACKAGE.findall(preamble):
        packages |= dict.fromkeys((each.strip() for each in called.split(",")), given)
    page = [*said, *packages.get("geometry", "").split(",")]
    for inside in GEOMETRY.findall(preamble):
        page += inside.split(",")
    for option in said:
        if size := re.fullmatch(r"(\d+)pt", option):
            settings["font-size"] = size[1]
    if "twocolumn" in said:
        settings["columns"] = "2"
    if "fullpage" in packages:
        settings["margin"] = "1in"
    landscape = False
    for option in page:
        key, _, value = (part.strip() for part in option.partition("="))
        value = value.strip("{} ")
        paper = (value if key == "paper" else key).removesuffix("paper")
        if paper in PAPERS and (key == "paper" or key.endswith("paper")):
            settings["paper"] = paper
        landscape = landscape or key == "landscape"
        if key in MARGINS and re.fullmatch(r"[\d.]+\s*(?:mm|cm|in|pt|bp|pc)", value):
            settings |= dict.fromkeys(MARGINS[key], value.replace(" ", ""))
    if landscape:
        settings["orientation"] = "landscape"
    for key, value in lengths_in(whole).items():
        if key == "line-spacing" or evaluate(value, {**settings}) is not None:
            settings[key] = value
    first = re.search(r"\\thispagestyle\s*\{(\w+)\}", whole)
    styles: dict[str, str] = {}

    def style(name: str, options: list[str], inside: list[str]) -> str:
        styles[inside[0].strip()] = inside[1]
        return ""
    fancy = "fancyhdr" in packages
    main = replaced(whole, "fancypagestyle", 2, style)
    settings |= headers(main, fancy, name == "exam", plain)
    if first and first[1] in styles:                       # page 1's own
        own = headers(styles[first[1]], fancy, False, plain)
        settings |= {f"first-{key}": own.get(key, "|") for key in ("header", "footer")}
    if r"\pagestyle{empty}" not in whole and "footer" not in settings and "header" not in settings:
        settings["footer"] = "{page}"                      # LaTeX's own: in the middle, under the page
    for key, fonts in (("font", "setmainfont"), ("khmer-font", r"newfontfamily\s*\{?\\khmerfont\}?")):
        if chosen := re.search(rf"\\{fonts}\s*(?:\[[^\]]*\])?\s*\{{([^{{}}]*)\}}", preamble):
            settings[key] = chosen[1].strip()
    return settings


WRITTEN_LINE = (r"\\underline\s*\{\s*(?:\\[,;: ]|~|\u00a0)*\\hspace\*?\s*\{([^{}]*)\}"      # to write on
                r"(?:\\[,;: ]|~|\u00a0)*\s*\}")


def headers(preamble: str, fancy: bool, exam: bool, plain: Callable[[str], str]) -> dict[str, str]:
    """fancyhdr's \\lhead{..} and \\fancyhead[L]{..}, and the exam class's \\header{..}{..}{..}."""
    parts = {"header": ["", "", ""], "footer": ["", "", ""], "first-header": ["", "", ""],
             "first-footer": ["", "", ""]}
    given: set[str] = set()

    def words(latex: str) -> str:
        latex = re.sub(r"\\pageref\*?\s*\{LastPage\}|\\numpages(?![a-zA-Z])", "PAGES", latex)
        latex = re.sub(r"(\\[a-zA-Z]+)\{\}", r"\1 ", latex)
        latex = re.sub(r"\\(?:arabic\s*\{page\}|thepage(?![a-zA-Z]))", "PAGE", latex)
        latex = re.sub(r"\\today(?![a-zA-Z])", "DATE", latex)
        latex = re.sub(WRITTEN_LINE + r"|\\hrulefill(?![a-zA-Z])", "LINE", latex)
        latex = re.sub(r"\\(?:left|right|section|chapter)mark(?![a-zA-Z])|\\nouppercase", "", latex)
        latex = re.sub(r"\\color\s*(?:\[\w*\])?\s*\{[^{}]*\}", "", PICTURE.sub("", latex))
        latex = re.sub(r"\\\\(?:\[[^\]]*\])?", " ", latex)
        return plain(latex).replace("|", "/").replace("PAGES", "{pages}").replace("PAGE", "{page}") \
            .replace("DATE", "{date}").replace("LINE", "_" * 16)

    pattern = command("[lcr](?:head|foot)|fancy(?:head|foot|hf)|(?:firstpage|running)?(?:header|footer)")
    for found in pattern.finditer(preamble):
        name = found["name"]
        if name.endswith(("header", "footer")):            # the exam class
            _, three, _ = arguments(preamble, found.end(), 3)
            if exam and len(three) == 3:
                where = name.removeprefix("running").replace("firstpage", "first-")
                parts[where] = [words(each) for each in three]
                given.add(where)
            continue
        options, one, _ = arguments(preamble, found.end(), 1)
        if not one or not fancy:
            continue
        kinds = ["header"] if name.endswith("head") else ["footer"] if name.endswith("foot") else [
            "header", "footer"]
        places = name[0] if name[0] in "lcr" else "".join(options).lower() or "lcr"
        for kind in kinds:
            for at, side in enumerate("lcr"):
                # (on facing pages [LE,RO]: the outer side, which here is the right)
                if side in re.sub(r"[ehf,\s]", "", places.replace("le", "").replace("re", "")
                                  if "o" in places else places):
                    parts[kind][at] = words(one[0])
                    given.add(kind)
    out = {}
    for kind in ("header", "footer", "first-header", "first-footer"):
        if kind in given and (any(parts[kind]) or kind.startswith("first")):
            left, middle, right = parts[kind]
            out[kind] = " ".join(f"{left} | {middle} | {right}".split())
    if fancy and "header" in out:
        rule = re.search(r"\\headrulewidth\s*\}?\s*\{\s*([\d.]+)", preamble)
        if rule is None or float(rule[1].strip(".") or 0) > 0:
            out["header-rule"] = "line"
    return out


# ---------- the words
ACCENTS = {"'": "\u0301", "`": "\u0300", "^": "\u0302", '"': "\u0308", "~": "\u0303", "=": "\u0304",
           ".": "\u0307", "u": "\u0306", "v": "\u030c", "H": "\u030b", "c": "\u0327", "d": "\u0323",
           "b": "\u0331", "r": "\u030a", "k": "\u0328"}
ACCENT = re.compile(r"""\\(?:(['`^"~=.])\s*|([uvHcdbrk])(?:\s+|(?=\{)))"""
                    r"(?:\{\s*(\\?[a-zA-Z])\s*\}|(\\[ij](?![a-zA-Z])|[a-zA-Z]))")
LETTERS = {"ss": "ß", "ae": "æ", "AE": "Æ", "oe": "œ", "OE": "Œ", "o": "ø", "O": "Ø", "aa": "å", "AA": "Å",
           "l": "ł", "L": "Ł", "i": "ı", "j": "ȷ", "pounds": "£", "checkmark": "✓", "P": "¶",
           "textquestiondown": "¿", "textexclamdown": "¡", "textdagger": "†", "textperiodcentered": "·",
           "textcopyright": "©", "textsection": "§", "textquoteright": "’", "textquoteleft": "‘",
           "guillemotleft": "«", "guillemotright": "»", "textendash": "–", "textemdash": "—"}
LETTER = re.compile(r"\\(" + "|".join(sorted(LETTERS, key=len, reverse=True))
                    + r")(?![a-zA-Z])(?:\{\}|[ ]+)?")
LINE_MARK = re.compile(r"^(?:([-+>#])(?=\s)|(\d+)([.)])(?=\s))", re.MULTILINE)   # Markdown's, not meant here


def letters(text: str) -> str:
    """LaTeX's ways to write a letter, and the letters Markdown would take for marks."""
    def accent(found: re.Match[str]) -> str:
        letter = (found[3] or found[4]).lstrip("\\")
        return unicodedata.normalize("NFC", letter + ACCENTS[found[1] or found[2]])
    text = re.sub(r"^[ ]+", "", text, flags=re.MULTILINE)
    text = text.replace(r"\^{}", r"\^").replace(r"\~{}", r"\~").replace("``", "“").replace("''", "”")
    text = LETTER.sub(lambda found: LETTERS[found[1]], ACCENT.sub(accent, text))
    text = re.sub(r"\\[-/@]", "", text.replace("---", "—").replace("--", "–"))
    text = re.sub(r"(?<!\\)~", "\u00a0", text)
    text = re.sub(r"(?<!\\)((?:\\\\)*)\\ ", r"\1 ", text)                # "\ ": a space
    text = text.replace("`", "‘")                                        # `quoted'
    text = LINE_MARK.sub(lambda found: f"\\{found[1]}" if found[1] else f"{found[2]}\\{found[3]}", text)
    return re.sub(r"(?<![\\a-zA-Z*])\*(?![\s*])", r"\\*", text)


# Commands with no meaning in a note, and how many { } each has.
NOTHING = {0: "phantomsection|leavevmode|null|strut|ignorespaces|relax|begingroup|endgroup|bgroup|egroup"
              "|frenchspacing|nonfrenchspacing|columnbreak|FloatBarrier|raggedcolumns|justifying|balance"
              "|nopagebreak|nolinebreak|samepage|sloppy|fussy|onehalfspacing|doublespacing|singlespacing"
              "|makeindex|frontmatter|mainmatter|backmatter|raggedbottom|flushbottom|listoffigures|listoftables"
              "|makeatletter|makeatother|normalcolor|boldmath|unboldmath|allowbreak|break|par(?=\\s*\\})"
              "|addpoints|noaddpoints|qedhere",
           1: "[lcr](?:head|foot)|fancy(?:head|foot|hf)|pagestyle|thispagestyle|pagenumbering"
              "|bibliographystyle|addbibresource|markright|hypersetup"
              "|fontfamily|fontseries|fontshape|pagecolor|needspace|enlargethispage|stepcounter"
              "|refstepcounter|newgeometry|usetikzlibrary|captionsetup|graphicspath|lstset|tikzset"
              "|selectlanguage|pointsinmargin|vphantom|vspace\\*?(?=\\s*\\{\\s*\\\\(?:stretch|fill))",
           2: "fancypagestyle|setcounter|addtocounter|markboth|fontsize|setlist|setlength|addtolength",
           3: "addcontentsline"}
# Commands that change how what is in them is set: only what is in them stays (its place).
AROUND = {"resizebox": (3, 2), "scalebox": (2, 1), "rotatebox": (2, 1), "parbox": (2, 1), "raisebox": (2, 1),
          "makebox": (1, 0), "hbox": (1, 0), "vbox": (1, 0), "centerline": (1, 0), "adjustbox": (2, 1),
          "texorpdfstring": (2, 0), "uppercase": (1, 0), "MakeUppercase": (1, 0), "foreignlanguage": (2, 1),
          "ensuremath": (1, 0), "enquote": (1, 0), "nohyphens": (1, 0),
          "textquote": (1, 0), "framebox": (1, 0), "textlatin": (1, 0), "textkh": (1, 0)}
QUOTED = {"ensuremath": "${}$", "enquote": "“{}”", "textquote": "“{}”"}
FRAMES = "framed|mdframed|tcolorbox|shaded|shadedbox|oframed|leftbar"


def commands(text: str) -> str:
    """The commands only a whole file has: left out, or as what a note has for them."""
    text = re.sub(r"\\begin\{(?:" + FRAMES + r")\*?\}[ \t]*(\[(?:[^\[\]]|\[[^\[\]]*\])*\])?",
                  lambda found: framed(found[1] or ""), text)
    text = re.sub(r"\\end\{(?:" + FRAMES + r")\*?\}", "\n:::\n", text)
    text = re.sub(r"\\end\{frame\}", "\n", re.sub(r"\\begin\{frame\}", r"\\ownslide", text))
    text = re.sub(r"\\ownslide(?:\s*\[[^\]]*\])*(?!\s*[\[{])", "", text)
    text = replaced(text, "ownslide|frametitle", 1, lambda name, options, inside:
                    f"\n\\subsection*{{{inside[0]}}}\n" if inside[0].strip() else "")
    text = re.sub(r"\\pagebreak(?:\s*\[\d\])?(?![a-zA-Z])", "\n\\\\newpage\n", text)
    text = re.sub(r"\\newpage(?![a-zA-Z])", "\n\n\\\\newpage\n\n", text)
    # lines to write an answer on
    text = re.sub(r"\\colorbox\s*\{([^{}]*)\}\s*\{\s*\\textcolor\s*\{[^{}]*\}"
                  r"\s*(\{(?:[^{}]|\{[^{}]*\})*\})\s*\}", r"\\colorbox{\1}\2", text)
    text = re.sub(WRITTEN_LINE, r"\\rule{\1}{1pt}", text)
    text = re.sub(r"\\makebox\s*\[([^\]]*)\]\s*(?:\[\w\]\s*)?\{\s*\\hrulefill\s*\}", r"\\rule{\1}{1pt}", text)
    text = re.sub(r"\\hrulefill(?![a-zA-Z])(?:\{\})?", "{fill solid}", text)
    text = re.sub(r"\\dotfill(?![a-zA-Z])(?:\{\})?", "{fill}", text)
    text = re.sub(r"[ ]*\\hrule(?![a-zA-Z])(?:\s*(?:height|width|depth)\s*[\d.]+\s*[a-z]{2})*[ ]*"
                  r"|^[ ]*(?:\\noindent\s*)?\\rule\s*(?:\[[^\]]*\])?\s*\{\\(?:line|text|column)width\}"
                  r"\s*\{[^{}]*\}[ ]*$", "\n\n---\n\n", text, flags=re.MULTILINE)
    text = replaced(text, "rule", 2, lambda name, options, inside: answer_line(inside[0]))
    text = re.sub(r"\\fillin(?![a-zA-Z])\s*(?:\[[^\]]*\]\s*)?(?:\[([^\]]*)\])?",
                  lambda found: answer_line(found[1] or "2.5cm"), text)
    text = replaced(text, "fillwithlines|fillwithdottedlines|makeemptybox", 1,
                    lambda name, options, inside: f"\n\\vspace{{{inside[0]}}}\n")
    text = re.sub(r"\\item\s*\[\s*(?:\\textbullet|\\labelitemi+|\\bullet|[-–—•*])\s*(?:\{\})?\]",
                  r"\\item ", text)
    for count, names in NOTHING.items():
        text = replaced(text, names, count, lambda name, options, inside: "")
    for count in (1, 2, 3):
        text = replaced(text, "|".join(name for name, (each, _) in AROUND.items() if each == count), count,
                        lambda name, options, inside:
                        QUOTED.get(name, "{}").replace("{}", inside[AROUND[name][1]]))
    return text


def framed(options: str) -> str:
    title = re.search(r"[\[,]\s*(?:frame)?title\s*=\s*(\{[^{}]*\}|[^,\]]*)", options)
    return "\n::: frame\n\n" + (f"\\textbf{{{title[1].strip('{} ')}}}\n\n" if title else "")


def answer_line(length: str) -> str:
    """\\rule{3cm}{0.4pt}: a line that long; one as wide as the text takes all of its line."""
    length = latex_length(length)
    if evaluate(length, {}) is None or length.endswith("line") and not length.startswith("0"):
        return "{fill solid}"
    size = evaluate(length, {})
    return "" if size is None or size.size(4, 170) < 3 else f"{{fill solid {length}}}"


def titled(text: str, preamble: str) -> tuple[str, str]:
    """The title, and the text with it (and who wrote it, and when) where \\maketitle is."""
    said: dict[str, str] = {}

    def take(name: str, options: list[str], inside: list[str]) -> str:
        said[name] = inside[0].strip()
        return ""
    replaced(preamble, "title|author|date", 1, take)
    text = replaced(text, "title|author|date", 1, take)
    thanks: list[str] = []

    def under(name: str, options: list[str], inside: list[str]) -> str:
        thanks.append(inside[0])                           # \\thanks{..}: a line under them
        return ""
    for name, words in said.items():
        said[name] = replaced(words, "thanks", 1, under)
    lines = "\n".join(f"\\{name}{{{said[name]}}}" for name in ("title", "author", "date") if said.get(name))
    if said.get("title"):
        lines = lines.replace("\\\\", " ")
        lines += "".join(f"\n\n{words}" for words in thanks)
    text = re.sub(r"\\maketitle(?![a-zA-Z])", lambda found: f"\n\n{lines}\n\n", text, count=1)
    return said.get("title", ""), text


# ---------- pictures and references
GRAPHICS_PATH = re.compile(r"\\graphicspath\s*\{((?:\s*\{[^{}]*\})+)\s*\}")


class Pictures:
    """Finds each picture the way LaTeX does (its ending can be left out), and copies it."""

    def __init__(self, preamble: str, files: Files):
        path = GRAPHICS_PATH.search(preamble)
        self.folders = ["", *(re.findall(r"\{([^{}]*)\}", path[1]) if path else [])]
        self.files = files
        self.known: dict[str, tuple[str, float]] = {}
        self.missing: list[str] = []
        self.drawings: list[str] = []                      # PDF and EPS files nothing here can draw

    def written(self, found: re.Match[str]) -> str:
        name = found[2].strip().strip('"')
        if name not in self.known:
            self.known[name] = self.copied(name)
        place, width = self.known[name]
        options = found[1] or ""
        if width and not re.search(r"(?:^|,)\s*width\s*=", options):      # as wide as the PDF is
            scale = re.search(r"(?:^|,)\s*scale\s*=\s*([\d.]+)", options)
            width *= float(scale[1].strip(".") or 1) if scale else 1
            options += f",width={width:.3g}cm"
        return rf"\includegraphics[{options}]{{{place}}}" if options else rf"\includegraphics{{{place}}}"

    def report(self) -> list[str]:
        out = []
        if self.missing:
            out.append(f"Pictures that were not found: {shown(self.missing)}.")
        if self.drawings:
            out.append(f"Pictures in PDF or EPS files, which a note can't show: {shown(self.drawings)}. "
                       "Save them as PNG files and add them with the Picture button.")
        return out

    def copied(self, name: str) -> tuple[str, float]:
        endings = ("", *PICTURE_ENDINGS, *(ending.upper() for ending in PICTURE_ENDINGS))
        places = [folder + name if not folder or folder.endswith("/") else f"{folder}/{name}"
                  for folder in self.folders]
        for place in places:
            for ending in endings:
                if (place + ending).lower().endswith(PICTURE_ENDINGS) and self.files.has(place + ending):
                    return self.files.add_picture(place + ending), 0
        stem = re.sub(r"\.\w{2,4}$", "", name)
        for place in places:                               # a.pdf: there may be an a.png beside it
            for ending in endings[1:]:
                other = place.removesuffix(name) + stem + ending
                if self.files.has(other):
                    return self.files.add_picture(other), 0
        there = [place + ending for place in places for ending in ("", *OTHER_ENDINGS)
                 if (place + ending).lower().endswith(OTHER_ENDINGS) and self.files.has(place + ending)]
        for drawing in there:
            if made := self.files.add_drawing(drawing):
                return made
        (self.drawings if there else self.missing).append(name)
        return re.sub(r"\s+", "-", name), 0


def shown(names: list[str], most: int = 6) -> str:
    more = f" and {len(names) - most} more" if len(names) > most else ""
    return ", ".join(f"“{name}”" for name in names[:most]) + more


BIBLIOGRAPHY = re.compile(r"\\(?:bibliography|addbibresource)\s*(?:\[[^\]]*\])?\s*\{([^{}]*)\}")


def bibliography(whole: str, files: Files, left: list[str]) -> str:
    """The .bib file the note's references are in (only one: the first that is there)."""
    names = [name.strip() for found in BIBLIOGRAPHY.findall(whole) for name in found.split(",")]
    names = [name if name.endswith(".bib") else name + ".bib" for name in names if name]
    there = [name for name in names if files.has(name)]
    for name in names:
        if name not in there:
            left.append(f"The references in “{name}” were not found.")
        elif name != there[0]:
            left.append(f"Only one file of references can be used: “{name}” was left out.")
    return files.add_bibliography(there[0]) if there else ""


# ---------- all of it
KNOWN = ("begin", "end", "newpage", "index", "printindex", "printbibliography", "bibliography", "bibitem",
         "nocite", "ce", "newblock", "multicolumn", "multirow", "rowcolor", "cellcolor", "rowcolors")
LEFT = re.compile(r"\\([a-zA-Z]+)")
TWO_COLUMNS = re.compile(r"\\begin\{multicols\*?\}\s*\{([23])\}(.*?)\\end\{multicols\*?\}", re.DOTALL)


def from_latex(source: str, files: Files) -> Imported:
    """The note a LaTeX file makes, and what in it to check."""
    left: list[str] = []
    whole = with_files(source, files, left)
    preamble, body = document(whole)
    own = definitions(preamble)

    def plain(latex: str) -> str:
        latex = replaced(latex, "thanks|footnote", 1, lambda name, options, inside: "").replace("\\\\", " ")
        words = " ".join(with_latex_text(f"{own}\n{letters(latex)}").split())
        words = re.sub(r"\[([^\[\]]*)\](?:\{[^{}]*\}|\([^()]*\))", r"\1", words)
        words = re.sub(r"(?<!\\)[*`]+|\{(?:space|fill)[^{}]*\}", "", words)
        return re.sub(r"\\(?=[^\w\s])", "", words).strip()
    settings = settings_in(preamble, whole, plain)
    title, body = titled(body, preamble)
    if columns := TWO_COLUMNS.search(body):                # most of it in columns: all of it
        if len(columns[2]) > 0.6 * len(body):
            settings["columns"] = columns[1]
    if references := bibliography(whole, files, left):
        settings["bibliography"] = references
        body = re.sub(r"\\bibliography\s*\{[^{}]*\}", r"\\printbibliography", body)
    depth = re.search(r"\\setcounter\s*\{secnumdepth\}\s*\{(-?\d+)\}", whole)
    if re.search(r"\\(?:chapter|section|subsection)\s*[\[{]", body) and (depth is None or int(depth[1]) > 0):
        settings["section-numbers"] = "yes"
    pictures = Pictures(preamble, files)
    body = outside(CODE, lambda words: PICTURE.sub(pictures.written, words), body)
    left += pictures.report()
    body = without_layout(exam(body, whole, left))
    body = outside(KEPT, letters, body)
    if own:                                                # what they stand for: it may be a \\rule
        body = outside(CODE, lambda words: with_macros(f"{own}\n{words}"), body)
    body = outside(CODE_AND_FORMULAS, commands, body)
    body = outside(re.compile(VERBATIM, re.DOTALL), lambda words: re.sub(
        VERB, lambda found: f"`{found['code']}`", words), body)
    body = outside(CODE, lambda words: DISPLAYED.sub(on_its_own_line, words), body)
    if r"\begin{thebibliography}" in body:                 # LaTeX's lists them all, cited or not
        body += "\n\n\\nocite{*}\n"
    text = with_latex_text(body)
    text = outside(FENCED, lambda words: re.sub(r"^[ ]*[{}]+[ ]*\n", "", words, flags=re.MULTILINE), text)
    if "section-numbers" not in settings:
        text = re.sub(r"^(#+ .*?) \{-\}$", r"\1", text, flags=re.MULTILINE)
    left += leftovers(text)
    if title:
        settings = {"title": plain(title), **settings}
    top = "".join(f"{name}: {value}\n" for name, value in settings.items() if value)
    text = re.sub(r"\n{3,}", "\n\n", text).strip("\n")
    return Imported((f"---\n{top}---\n\n" if top else "") + text + "\n", list(dict.fromkeys(left)))


DISPLAYED = re.compile(r"\n?[ \t]*(?P<formula>\\\[.*?\\\]|\$\$.+?\$\$|\\begin\{(?P<name>(?:equation|align"
                       r"|gather|multline|flalign|alignat|eqnarray)\*?)\}.*?\\end\{(?P=name)\})[ \t]*\n?",
                       re.DOTALL)


def on_its_own_line(found: re.Match[str]) -> str:
    """A formula that LaTeX puts on a line of its own, in the middle of a line."""
    return f"\n{found['formula']}\n"


def exam(body: str, whole: str, left: list[str]) -> str:
    """The exam class's sums, and its answers, which LaTeX leaves out until they are asked for."""
    points = [int(each) for each in re.findall(r"\\(?:question|part|subpart)\s*\[(\d+)\]", body)]
    body = re.sub(r"\\numpoints(?![a-zA-Z])(?:\{\})?", str(sum(points)), body)
    questions = len(re.findall(r"\\question(?![a-zA-Z])", body))
    body = re.sub(r"\\numquestions(?![a-zA-Z])(?:\{\})?", str(questions), body)
    asked = re.search(r"\\printanswers|\\documentclass\s*\[[^\]]*\banswers\b", whole)
    if re.search(r"\\documentclass[^{}]*\{exam\}", whole) and r"\begin{solution" in body and not asked:
        left.append("The answers are in the note, though the LaTeX file doesn't print them "
                    r"(it has no \printanswers): take them out of a copy for students.")
    return re.sub(r"\\(begin|end)\{solutionor[a-z]+\}", r"\\\1{solution}", body)


CODE_AND_FORMULAS = re.compile(rf"{VERBATIM}|{VERB}|{FORMULA}", re.DOTALL)


def leftovers(text: str) -> list[str]:
    """What the note has that only LaTeX understands."""
    left = []
    if drawings := text.count("```tikz\n"):
        left.append(f"{drawings} TikZ drawing{'s are' if drawings > 1 else ' is'} kept as code, which only "
                    "the LaTeX file draws. “Cheat sheet - Drawings” shows how to draw in a note.")
    text = re.sub(r"\\begin\{thebibliography\}.*?\\end\{thebibliography\}", "", text, flags=re.DOTALL)
    counted: Counter[str] = Counter()
    for kind, words in formula_pieces(text):
        if kind == "text":
            words = units.COMMAND.sub("", REFERENCE.sub("", LATEX_CITE.sub("", words)))
            counted.update(name for name in LEFT.findall(words) if name not in KNOWN)
            counted.update("begin{" + name + "}" for name in re.findall(r"\\begin\{([^{}]*)\}", words))
    if counted:
        shown = ", ".join("\\" + name for name, _ in counted.most_common(12))
        left.append(f"These commands have no meaning in a note, and stay as they were written: {shown}"
                    + (f" and {len(counted) - 12} more." if len(counted) > 12 else "."))
    return left
