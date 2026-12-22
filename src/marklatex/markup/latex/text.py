"""LaTeX written in a note's words, outside its formulas, read as the Markdown it means:

    \\section{Forces}\\label{sec:f}      ## Forces {#sec:f}        (\\section* : {-}, no number)
    \\subsection{..}, \\subsubsection    ###, ####                 (\\chapter: #)
    \\textbf{x} \\emph{x} \\texttt{x}     **x** *x* `x`
    \\underline{x} \\textcolor{red}{x}   [x]{.underline} [x]{color=red}
    \\sout{x} \\textsuperscript{2}       ~~x~~ ^2^                  (\\textsubscript: ~2~)
    \\href{url}{words} \\url{url}        [words](url)
    \\footnote{words}                   a footnote, [^1]
    itemize, enumerate, description     - lists, 1. lists (a) with [label=(\\alph*)]), definitions
    theorem, lemma, definition ...      an alert box: > [!IMPORTANT] Theorem 1 (Name)
    proof                               > [!QUOTE] Proof ... ∎
    quote, quotation, abstract          > quoted
    verbatim, lstlisting, minted        ``` code ```
    tabular (in a table, with \\caption)  a Markdown table, and "Table: words {#tab:name}"
    longtable, tabularx                 the same
    \\newtheorem{thm}{Theorem}          then \\begin{thm} is a theorem's box
    questions, parts, choices           the exam class's: 1. a) A.
    minipage, titlepage, your own       what is in them
    tikzpicture                         its code (the LaTeX file draws it)
    {\\bf x} {\\it x} {\\Large x}         **x** *x*, bigger words
    \\hl{x} \\marginpar{x}               ==x==, a footnote
    figure, \\includegraphics, \\caption  a picture, and "Figure: words {#fig:name}"
    \\includegraphics[width=4cm]{a.png}   ![](a.png){width=4cm}
    subfigure, \\subfloat                pictures side by side (::: grid)
    \\tableofcontents                   [TOC]
    \\quad \\qquad                      a wide space (one or two ems)
    \\hspace{2cm} \\hfill \\enspace \\,     {space 2cm} {space} ...  (spacing.py: names too)
    \\vspace{1cm} \\bigskip \\medskip      {vspace 1cm} ...
    \\indent \\noindent \\newline           {indent} {noindent} <br>
    center, flushright                  ::: center, ::: right
    ``quoted''  \\ldots  \\LaTeX  \\%  \\&  ~\\ref   “quoted”  …  LaTeX  %  &  (a space that doesn't break)

so a teacher can paste LaTeX they already have. It is done when the note is read, before
anything else, so every output shows the same. Formulas and code are left as they are.
The note's own commands (\\newcommand) are written out first. Commands for the look of all that
follows (\\centering, \\small not in { } ...) and a whole LaTeX file's preamble (\\documentclass,
\\usepackage, \\begin{document}) are left out.
"""
import re
from collections.abc import Callable

from marklatex.markup.formulas.base import group_end, plain_colour
from marklatex.markup.formulas.grid import BRACKETS
from marklatex.markup.formulas.macros import FENCE, defines, formula_pieces, with_macros
from marklatex.markup.front_matter import today
from marklatex.markup.latex.blocks import (
    argument,
    leading_option,
    list_kind,
    list_mark,
    long_table,
    quoted,
    table,
    words_of,
)
from marklatex.markup.spacing import NUMBER, UNIT, latex_length

# Environments of formulas (left as they are, for whoever reads the note to see what is missing:
# a $ $ around them), and the ones other parts of the app read.
OTHERS = ("equation", "align", "alignat", "gather", "multline", "flalign", "eqnarray", "math", "subequations",
          "CD", "subarray", "thebibliography", "filecontents", *BRACKETS)
BEGIN = r"begin\{(?!(?:" + "|".join(OTHERS) + r")\*?\})([a-zA-Z]+)(\*?)\}"
# Lines of a whole LaTeX file that say how it is set, not what is in it.
SETUP = (r"documentclass|usepackage|RequirePackage|geometry|pagestyle|thispagestyle|setlength|setcounter"
         r"|newlength|newcounter|addtolength|linespread|onehalfspacing|doublespacing|singlespacing|newtheorem"
         r"|theoremstyle|graphicspath|hypersetup|captionsetup|lstset|tikzset|usetikzlibrary|pgfplotsset"
         r"|rowcolors|allowdisplaybreaks|raggedbottom|sloppy|onecolumn|twocolumn|frontmatter|mainmatter"
         r"|backmatter|makeatletter|makeatother|selectlanguage|setmainfont|setsansfont|setmonofont|setmathfont"
         r"|newfontfamily|titleformat|titlespacing|fancyhf|fancyhead|fancyfoot|lhead|chead|rhead|lfoot|cfoot"
         r"|rfoot|printanswers|noprintanswers")
# {\bf words}, {\Large words}: what a command at the start of a group makes of it.
DECLARED = {"bf": "**{}**", "bfseries": "**{}**", "it": "*{}*", "itshape": "*{}*", "em": "*{}*",
            "sl": "*{}*", "slshape": "*{}*", "tt": "`{}`", "ttfamily": "`{}`", "sc": "{}", "scshape": "{}",
            "rm": "{}", "rmfamily": "{}", "sf": "{}", "sffamily": "{}", "normalfont": "{}", "mdseries": "{}",
            "upshape": "{}", "selectfont": "{}", "centering": "{}", "raggedright": "{}", "raggedleft": "{}"}
# LaTeX's sizes, next to the text's own (SIZES in formulas/grid.py).
DECLARED_SIZES = {"tiny": 0.5, "scriptsize": 0.7, "footnotesize": 0.8, "small": 0.9, "normalsize": 1.0,
                  "large": 1.2, "Large": 1.44, "LARGE": 1.73, "huge": 2.07, "Huge": 2.49}
DECLARATIONS = "|".join(sorted([*DECLARED, *DECLARED_SIZES], key=len, reverse=True))

# A note with any of these, outside formulas and code, has LaTeX in its words.
LATEX_WORDS = re.compile(
    r"\\(?:text(?:bf|it|tt|sl|sc|rm|sf|up|md|normal|color|superscript|subscript|backslash|ascii(?:tilde|circum)"
    r"|bar|less|greater|bullet|registered|trademark|quotedbl(?:left|right)|degree|(?:en|em)dash|sterling|euro"
    r"|underscore)|emph|underline|uline|sout|hl|ul|st|marginpar|marginnote|sidenote|todo|colorbox|appendix"
    r"|section|subsection|subsubsection|chapter|part|paragraph|subparagraph|footnote|href|url|includegraphics"
    r"|LaTeX|TeX|tableofcontents|maketitle|noindent|indent|item|ldots|q?quad|today|title|author"
    r"|hspace|vspace|hskip|vskip|addvspace|hfill|vfill|smallskip|medskip|bigskip|enspace|thinspace|newline"
    rf"|linebreak|{SETUP}|{DECLARATIONS}"
    rf"|{BEGIN})(?![a-zA-Z])|\\(?!:[a-z][a-z-]*:)[,;:](?![^\s]*\\)")
PAGE_OF_ITS_OWN = "\ue006"            # where a titlepage starts
PRIVATE = "\ue000"                     # marks where a formula or code was taken out
PLACE = re.compile(PRIVATE + r"(\d+)" + PRIVATE)

# Code: its lines stay exactly as they are.
CODE_ENV = re.compile(r"^[ \t]*\\begin\{(verbatim|lstlisting|minted)\}"
                      r"(?:\[([^\]\n]*)\])?(?:\{([^}\n]*)\})?[ \t]*\n"
                      r"(.*?)^[ \t]*\\end\{\1\}[ \t]*$", re.MULTILINE | re.DOTALL)
# Drawings in TikZ: the app can't draw them, so they are shown as their code.
DRAWING_ENV = re.compile(r"[ \t]*(\\begin\{(tikzpicture|circuitikz|pgfpicture|forest)\}.*?\\end\{\2\})[ \t]*",
                         re.DOTALL)
DISPLAY_ENV = re.compile(r"\\(begin|end)\{displaymath\}")
QUOTES = re.compile(r"``([^`\n]*?)''")
PREAMBLE = re.compile(rf"^[ \t]*\\(?:(?:{SETUP})(?![a-zA-Z])|(?:begin|end)\{{document\}}).*$\n?",
                      re.MULTILINE)
COMMENT_LINE = re.compile(r"^[ \t]*%.*$\n?", re.MULTILINE)
NEW_PAGE = re.compile(r"^[ \t]*\\clear(?:double)?page[ \t]*$", re.MULTILINE)      # alone: a new page
PARAGRAPH_END = re.compile(r"[ \t]*\\par(?![a-zA-Z])[ \t]*(\})?")
# Commands for the look of all that follows them: left out.
DROPPED = re.compile(rf"\\(?:{DECLARATIONS}|vfill|clearpage|cleardoublepage|maketitle|appendix|protect)"
                     r"(?![a-zA-Z])[ \t]*")
GROUP = re.compile(rf"(?<![\\\w}}\]])\{{\s*(?=\\(?:(?:{DECLARATIONS})(?![a-zA-Z])|color\s*[\[{{]))")
DECLARATION = re.compile(rf"\s*\\(?:({DECLARATIONS})(?![a-zA-Z])\s*"
                         r"|color\s*(?:\[(\w*)\])?\s*\{([^{}]*)\}\s*)")
LEFT_LABEL = re.compile(r"[ \t]*\\label\{[^{}]*\}")
TAKES_LABEL = re.compile(r"[ \t]*(?:#|(?:Figure|Fig\.|Table|រូប|រូបភាព|តារាង)\s*:)")
SPACING = re.compile(r"\\(vspace|hspace|addvspace)\*?\s*\{([^{}]*)\}[ \t]*"
                     r"|\\([vh])skip\s*(-?[\d.]+\s*[a-z]{2})[ \t]*")
SPACES = {"smallskip": "{vspace 3pt}", "medskip": "{vspace 6pt}", "bigskip": "{vspace 12pt}",
          "hfill": "{space}", "enspace": "{space 0.5em}", "thinspace": "{space 0.17em}",
          ",": "{space 0.17em}",
          ":": "{space 0.22em}", ";": "{space 0.28em}", "indent": "{indent}", "noindent": "{noindent}",
          "newline": "<br>", "linebreak": "<br>"}
SPACE = re.compile(r"\\(?:(" + "|".join(name for name in SPACES if name.isalpha())
                   + r")(?![a-zA-Z])(?:\{\})?[ \t]*|([,:;]))")
QUAD = re.compile(r"\\(q?)quad(?![a-zA-Z])(?:\{\})?[ \t]*")      # (&emsp;: at a line's start it stays)
# One {argument}: the Markdown it becomes ({} is the words).
STYLES = {
    "textbf": "**{}**", "textit": "*{}*", "emph": "*{}*", "textsl": "*{}*", "texttt": "`{}`",
    "underline": "[{}]{{.underline}}", "uline": "[{}]{{.underline}}", "sout": "~~{}~~",
    "textrm": "{}", "textsf": "{}", "textup": "{}", "textmd": "{}", "textnormal": "{}", "textsc": "{}",
    "mbox": "{}", "text": "{}", "textsuperscript": "^{}^", "textsubscript": "~{}~",
    "fbox": "${{\\fbox{{{}}}}}$",
    "url": "[{}]({})", "colorbox": "=={}==", "hl": "=={}==", "ul": "[{}]{{.underline}}", "st": "~~{}~~",
}
STYLE = re.compile(r"\\(" + "|".join(sorted(STYLES, key=len, reverse=True)) + r")(?![a-zA-Z])\s*")
SYMBOLS = {r"\LaTeX": "LaTeX", r"\TeX": "TeX", r"\ldots": "…", r"\dots": "…", r"\textbackslash": "&#92;",
           r"\%": "%", r"\&": "&", r"\_": "_", r"\{": "{", r"\}": "}", r"\textdegree": "°",
           r"\copyright": "©", r"\S": "§", r"\textendash": "–", r"\textemdash": "—", r"\slash": "/",
           r"\textasciitilde": r"\~", r"\textasciicircum": r"\^", r"\textbar": r"\|", r"\textless": r"\<",
           r"\textgreater": r"\>", r"\textunderscore": r"\_", r"\textbullet": "•", r"\textregistered": "®",
           r"\texttrademark": "™", r"\textquotedblleft": "“", r"\textquotedblright": "”",
           r"\textsterling": "£", r"\texteuro": "€", r"\dag": "†", r"\ddag": "‡"}
IN_CODE = (("&#92;", "\\"), (r"\~", "~"), (r"\^", "^"), (r"\<", "<"), (r"\>", ">"), (r"\_", "_"),
           (r"\|", "|"))
SYMBOL = re.compile("(" + "|".join(re.escape(name) + (r"(?![a-zA-Z])" if name[-1].isalpha() else "")
                                   for name in sorted(SYMBOLS, key=len, reverse=True))
                    + r"|\\today(?![a-zA-Z]))(?:\{\})?")                # \ldots{}: the {} too
PICTURE = re.compile(r"\\includegraphics\*?\s*(?:\[([^\]]*)\])?\s*(?:\[[^\]]*\])?\s*\{([^{}]*)\}")
PICTURE_WIDTH = re.compile(rf"(?:^|,)\s*width\s*=\s*(?:({NUMBER})?\s*"
                           rf"\\(?:text|line|column|paper|h)(?:width|size)|({NUMBER})\s*({UNIT}))")
SHARE = re.compile(rf"\s*({NUMBER})?\s*\\(?:text|line|column)width\s*")       # {0.45\textwidth}
SUBFLOAT = re.compile(r"\\(?:subfloat|subfigure|subcaptionbox)\s*(?=[\[{])")
PART = "\ue007"                                 # round what a subfigure becomes, for its figure to find
BETWEEN = (r"(?:\s|~|%.*|\\(?:hfill|hfil|quad|qquad|hspace\*?\{[^{}]*\}|\\(?:\[[^\]]*\])?|[,;:!]"
           r"|par(?![a-zA-Z])))*")
PARTS = re.compile(rf"(?:{BETWEEN}{PART}\d+\|[^{PART}]*{PART}{BETWEEN})+")
HEADINGS = {"part": "#", "chapter": "#", "section": "##", "subsection": "###", "subsubsection": "####",
            "paragraph": "", "subparagraph": ""}
HEADING = re.compile(r"\\(" + "|".join(HEADINGS) + r")(\*?)\s*(?:\[[^\]]*\])?\s*\{")
LABEL = re.compile(r"\s*\\label\{([^{}]*)\}")
# Theorems and the like, and the alert each becomes.
THEOREMS = {"theorem": "IMPORTANT", "lemma": "IMPORTANT", "proposition": "IMPORTANT",
            "corollary": "IMPORTANT", "claim": "IMPORTANT", "conjecture": "IMPORTANT",
            "definition": "NOTE", "example": "EXAMPLE", "exercise": "NOTE", "problem": "NOTE",
            "question": "NOTE", "remark": "TIP", "note": "TIP", "hint": "TIP", "solution": "TIP",
            "answer": "TIP", "proof": "QUOTE", "abstract": "QUOTE"}
PLACED = {"center": "center", "flushright": "right"}
UNNUMBERED = ("proof", "abstract", "solution", "answer", "hint", "note")
OWN_THEOREM = re.compile(r"\\newtheorem(\*?)\s*\{([a-zA-Z]+)\*?\}\s*(?:\[([a-zA-Z]+)\])?\s*\{([^{}]*)\}")
ENVIRONMENT = re.compile(r"\\" + BEGIN)
# Environments with {arguments} before what is in them, which are left out: how many.
SKIPPED = {"tabularx": 1, "tabulary": 1, "tabular*": 1, "wrapfigure": 2, "wraptable": 2,
           "multicols": 1, "adjustwidth": 2, "spacing": 1}
TABLES = ("tabular", "tabularx", "tabulary", "longtable", "supertabular")
FLOATS = {"figure": "figure", "wrapfigure": "figure", "SCfigure": "figure",
          "table": "table", "wraptable": "table", "sidewaystable": "table", "sidewaysfigure": "figure"}
# Lists: the command that starts each item, and the kind of its numbers ("" for bullets).
LISTS = {"itemize": ("item", ""), "enumerate": ("item", "1"), "description": ("item", ""),
         "questions": ("question", "1"), "parts": ("part", "a"), "subparts": ("subpart", "i"),
         "choices": ("(?:choice|CorrectChoice)", "A"), "oneparchoices": ("(?:choice|CorrectChoice)", "A"),
         "checkboxes": ("(?:choice|CorrectChoice)", "")}


INNER_LISTS = ("1", "a)", "i.", "A.")            # LaTeX's own numbers for a list, one in it ...
SAID_KIND = re.compile(r"\\arabic|^\s*\(?1")


BEFORE_WORDS = re.compile(r"[ >]*(?:(?:[-*+]|\w{1,9}[.)])[ ]+)?")          # a quote's > and a list's mark


def with_latex_text(body: str) -> str:
    """The note with the LaTeX in its words written as Markdown (see above)."""
    own_commands = defines(body)
    if LATEX_WORDS.search(body) is None and not own_commands:
        return body
    body = outside_fences(lambda words: CODE_ENV.sub(code_block, words), body)
    if own_commands:
        body = with_macros(body)
    body = DISPLAY_ENV.sub(lambda found: r"\[" if found[1] == "begin" else r"\]", body)
    body = quotes(outside_fences(
        lambda words: DRAWING_ENV.sub(lambda found: f"\n```tikz\n{found[1]}\n```\n", words), body))
    pieces = formula_pieces(body)
    kept: list[str] = []
    words = []
    for kind, text in pieces:
        if kind == "text":
            words.append(text)
        else:                                              # (a line's end stays: ^ still finds
            ending = "\n" if text.endswith("\n") else ""   # the start of the next line)
            words.append(f"{PRIVATE}{len(kept)}{PRIVATE}{ending}")
            kept.append(text.removesuffix(ending))
    text = "".join(words)
    if LATEX_WORDS.search(text) is None and "``" not in text:
        return body
    text = re.sub(r"\n[ \t]*\n(?:[ \t]*\n)+", "\n\n", Reader().read(text))   # (code is taken out)

    def put_back(found: re.Match[str]) -> str:
        """A formula of more lines: each as far in as its list item's or quote's words."""
        piece = kept[int(found[1])]
        before = text[text.rfind("\n", 0, found.start()) + 1:found.start()]
        if "\n" in piece and BEFORE_WORDS.fullmatch(before):
            return piece.replace("\n", "\n" + re.sub(r"[^>\s]", " ", before))
        return piece
    text = PLACE.sub(put_back, text).strip("\n")
    return text + "\n" if body.endswith("\n") else text


FENCED = re.compile(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n(?:.*?\n)??[ \t]*\1[`~]*[ \t]*$", re.MULTILINE | re.DOTALL)


def outside_fences(change: Callable[[str], str], body: str) -> str:
    """The note with a change made to all but its ``` code (which may show LaTeX itself)."""
    out, at = [], 0
    for found in FENCED.finditer(body):
        out += [change(body[at:found.start()]), found[0]]
        at = found.end()
    return "".join(out) + change(body[at:])


def quotes(body: str) -> str:
    """``LaTeX's quotes'' as “these”, outside ``` code (before `code` is looked for, which
    `` would start)."""
    if "``" not in body:
        return body
    out, fence = [], ""
    for line in body.splitlines(keepends=True):
        opening = FENCE.match(line)
        if fence:
            if opening and opening[1][0] == fence[0] and len(opening[1]) >= len(fence):
                fence = ""
        elif opening:
            fence = opening[1]
        else:
            line = QUOTES.sub(lambda found: "“" + found[1] + "”", line)
        out.append(line)
    return "".join(out)


def code_block(found: re.Match[str]) -> str:
    """verbatim, lstlisting[language=Python], minted{python}: a ``` block."""
    language = found[3] or ""
    if found[2] and (option := re.search(r"language\s*=\s*([\w+#-]+)", found[2])):
        language = option[1]
    code = found[4] if found[4].endswith("\n") else found[4] + "\n"
    return f"```{language.lower()}\n{code}```"


class Reader:
    """Reads one note's words, keeping count of its footnotes and theorems."""

    def __init__(self) -> None:
        self.footnotes: list[str] = []
        self.counts: dict[str, int] = {}
        self.theorems: dict[str, tuple[str, str]] = {}    # \\newtheorem: its title, and what counts it
        self.pictures = 0                                  # the subfigures in this figure so far

    def read(self, text: str) -> str:
        for star, name, counter, title in OWN_THEOREM.findall(text):
            self.theorems[name] = (title.strip(), "" if star else counter or name)
        text = NEW_PAGE.sub(r"\\newpage", COMMENT_LINE.sub("", without_preamble(text)))
        text = PARAGRAPH_END.sub(lambda found: found[1] or "\n\n", text)
        text = text.replace(r"\tableofcontents", "[TOC]")
        text = re.sub(r"~(?=\\(?:ref|eqref|cite\w*|pageref|autoref|[cC]ref)\b)", "\u00a0", text)
        text = self.environments(text)
        text = self.headings(text)
        text = self.titles(text)
        text = self.inline(text)
        text = re.sub(r"[ \t]*\\\\(?:\[[^\]]*\])?[ \t]*$", "\\\\", text, flags=re.MULTILINE)   # a line break
        if r"\label" in text:                              # (a heading's and a caption's are read later)
            text = "\n".join(line if TAKES_LABEL.match(line) else LEFT_LABEL.sub("", line)
                             for line in text.split("\n"))
        if self.footnotes:
            text = text.rstrip("\n") + "\n\n" + "".join(
                f"[^latex{number}]: {words}\n" for number, words in enumerate(self.footnotes, start=1))
        return text

    # ---------- commands in a sentence
    def inline(self, text: str) -> str:
        text = self.groups(text)
        text = SPACING.sub(self.space, DROPPED.sub("", text))
        text = SPACE.sub(lambda found: SPACES[found[1] or found[2]], text)
        text = QUAD.sub(lambda found: "&emsp;" * (2 if found[1] else 1), text)
        text = SYMBOL.sub(lambda found: today() if found[1] == r"\today" else SYMBOLS[found[1]], text)
        text = self.commands(text, re.compile(r"\\(?:footnote|thanks|marginpar|marginnote|sidenote|todo)"
                                              r"\s*(?:\[[^\]]*\])?\s*\{"), self.footnote)
        text = self.commands(text, re.compile(r"\\href\s*\{"), self.link)
        text = re.sub(r"\\(textcolor|colorbox)\s*(?:\[(\w*)\])?\s*\{([^{}]*)\}",
                      lambda found: f"\\{found[1]}{{{plain_colour(found[3], found[2] or '')}}}", text)
        text = self.commands(text, re.compile(r"\\textcolor\s*\{"), self.coloured)
        text = PICTURE.sub(lambda image: self.picture(image, ""), text)
        text = re.sub(r"\\color\s*(?:\[\w*\])?\s*\{[^{}]*\}", "", text)
        at = 0
        while (found := STYLE.search(text, at)) is not None:
            start = found.end()
            if text[start:start + 1] == "{" and found[1] == "colorbox":       # \colorbox{c}{words}
                start = group_end(text, start)
                while start < len(text) and text[start] == " ":
                    start += 1
            if text[start:start + 1] != "{":
                at = start
                continue
            end = group_end(text, start)
            inside = self.inline(text[start + 1:end - 1])
            form = STYLES[found[1]]
            if found[1] == "texttt":
                for written, letter in IN_CODE:
                    inside = inside.replace(written, letter)
            written = form.format(inside, inside.strip()) if found[1] == "url" else form.format(inside)
            if found[1] in ("textsuperscript", "textsubscript") and " " in inside.strip():
                written = inside                                     # (the marks hold no spaces)
            text = text[:found.start()] + written + text[end:]
            at = found.start() + len(written)
        return text

    def groups(self, text: str) -> str:
        """{\\bf words}, {\\Large\\it words}, {\\color{red} words}: words with that look, a line at
        a time. A group with paragraphs, lists ... in it only loses its braces."""
        at = 0
        while (found := GROUP.search(text, at)) is not None:
            end = group_end(text, found.start())
            inside = text[found.end():end - 1]
            forms, look = [], {}
            while (said := DECLARATION.match(inside)) is not None:
                if said[1] in DECLARED_SIZES:
                    look["size"] = f"{DECLARED_SIZES[said[1]]}em"
                elif said[1]:
                    forms.append(DECLARED[said[1]])
                else:
                    look["color"] = plain_colour(said[3], said[2] or "")
                inside = inside[said.end():]
            inside = self.groups(inside)
            if re.search(r"\n[ \t]*\n|\n[ \t]*(?:[-*+>|#]|:::|\d+[.)])|\\item(?![a-zA-Z])", inside.strip()):
                written = inside.strip()
            else:
                lines = [" ".join(self.inline(line).split()) for line in
                         re.split(r"\\\\(?:\[[^\]]*\])?", inside)]
                written = "\\\\\n".join(self.dressed(line, forms, look) if line else "" for line in lines)
                written += " " * inside.endswith(" ")
            text = text[:found.start()] + written + text[end:]
            at = found.start() + len(written)
        return text

    @staticmethod
    def dressed(words: str, forms: list[str], look: dict[str, str]) -> str:
        for form in sorted(set(forms), key=len):            # code inside, then italic, then bold
            words = form.format(words)
        look = {name: value for name, value in look.items() if value != "1.0em"}
        if not look or "]" in words:                       # ([ ] can't hold another [ ])
            return words
        if list(look) == ["color"]:
            return f"[{words}]{{color={look['color']}}}"
        return f"[{words}]{{style=\"{'; '.join(f'{name}: {value}' for name, value in look.items())}\"}}"

    @staticmethod
    def commands(text: str, command: re.Pattern[str], write) -> str:  # type: ignore[no-untyped-def]
        """Each command{inside}... written by write(inside, what follows) -> (words, the rest)."""
        at = 0
        while (found := command.search(text, at)) is not None:
            end = group_end(text, found.end() - 1)
            written, rest = write(text[found.end():end - 1], text[end:])
            text = text[:found.start()] + written + rest
            at = found.start() + len(written)
        return text

    @staticmethod
    def space(found: re.Match[str]) -> str:
        """\\hspace{2\\answer}: {space 2*answer}; \\vspace: {vspace ...}. One of the whole line's
        \\fill is \\hfill; down the page that has no meaning here."""
        across = "h" in (found[1] or found[3])[:1]
        length = latex_length(found[2] or found[4] or "0pt")
        if length in ("fill", "stretch"):
            return "{space}" if across else ""
        return f"{{{'space' if across else 'vspace'} {length}}}"

    def footnote(self, inside: str, rest: str) -> tuple[str, str]:
        self.footnotes.append(" ".join(self.inline(inside).split()))
        return f"[^latex{len(self.footnotes)}]", rest

    def link(self, address: str, rest: str) -> tuple[str, str]:
        words, rest = argument(rest)
        return f"[{self.inline(words) if words else address}]({address.strip()})", rest

    def coloured(self, colour: str, rest: str) -> tuple[str, str]:
        words, rest = argument(rest)
        return f"[{self.inline(words)}]{{color={colour.strip()}}}", rest

    # ---------- headings and titles
    def headings(self, text: str) -> str:
        at = 0
        while (found := HEADING.search(text, at)) is not None:
            end = group_end(text, found.end() - 1)
            words = " ".join(self.inline(text[found.end():end - 1]).split())
            label = LABEL.match(text, end)
            if label:
                end = label.end()
            marks = HEADINGS[found[1]]
            if not marks:                                  # \paragraph{Words}: bold, then its words
                written = f"**{words}** "
            else:
                classes = [f"#{label[1]}"] if label else []
                if found[2] or found[1] == "part":         # (a part doesn't count in 1.2)
                    classes.append("-")
                written = f"\n{marks} {words}" + (" {" + " ".join(classes) + "}" if classes else "") + "\n\n"
            rest = text[end:].lstrip(" \t") if marks else text[end:].lstrip()
            text = text[:found.start()] + written + rest.removeprefix("\n")
            at = found.start() + len(written)
        return text

    def titles(self, text: str) -> str:
        """\\title{..}, \\author{..} and \\date{..}: the title as a heading, the others under it."""
        for command, form in (("title", "# {} {{-}}\n\n"), ("author", "*{}*\n\n"), ("date", "{}\n\n")):
            text = self.commands(text, re.compile(r"\\" + command + r"\s*\{"),
                                 lambda inside, rest, form=form: (form.format(names(inside))
                                                                  if inside.strip() else "", rest.lstrip()))
        return text

    # ---------- environments
    def environments(self, text: str) -> str:
        """Each environment, the innermost first, written as Markdown."""
        text = subfloats(text)
        while True:
            found = innermost(text)
            if found is None:                    # a titlepage: on a new page, if anything is above it
                above, mark, below = text.partition(PAGE_OF_ITS_OWN)
                return above + (r"\newpage" * bool(above.strip()) + below if mark else "")
            start, inside_start, inside_end, end, name, star = found
            option, inside = leading_option(text[inside_start:inside_end])
            if name == "enumerate" and list_kind(option) == "1" and not SAID_KIND.search(option):
                option = INNER_LISTS[min(text.count(r"\begin{enumerate}", 0, start), 3)]
            for _ in range(SKIPPED.get(name + star, SKIPPED.get(name, 0))):
                inside = argument(leading_option(inside.lstrip())[1])[1]
            before, after = text[:start], text[end:]
            pad = before[before.rfind("\n") + 1:]                      # (what is before it on its line)
            if name in PLACED and inside.strip() and not pad.strip():  # ::: center, in its list item
                text = f"{before}::: {PLACED[name]}\n{pad}{inside.strip()}\n{pad}:::\n" + \
                    after.lstrip(" \t").removeprefix("\n")
                continue
            written = self.environment(name, star, option, inside)
            if "\n" in written.strip("\n") or name not in ("center", "flushleft", "flushright"):
                before = before.rstrip(" \t")
                written = "\n" + written.strip("\n") + "\n\n"
                written = written if not before or before.endswith("\n") else "\n" + written
                after = after.lstrip(" \t").removeprefix("\n")
            text = before + written + after

    def environment(self, name: str, star: str, option: str, inside: str) -> str:
        if name in LISTS:
            return self.list_of(name, option, inside)
        if name in THEOREMS or name in self.theorems:
            return self.theorem(name, star, option, inside)
        if name in ("quote", "quotation", "verse"):
            return quoted(inside.strip())
        if name in TABLES:
            words, inside = self.caption_of("table", inside)
            rows = table(long_table(inside) if name == "longtable" else inside)
            return f"{words}\n{rows}" if words else rows
        if name in FLOATS:
            inside = r"\centering" * name.startswith("wrap") + inside
            return self.float_with_caption(FLOATS[name], inside)
        if name in ("subfigure", "subtable", "minipage"):
            while (more := re.match(r"\s*\[[^\]]*\]", inside)) is not None:       # [b][3cm]
                inside = inside[more.end():]
            width, inside = argument(inside)
            share = SHARE.fullmatch(width)
            part = float(share[1] or 1) if share else 1.0
            inside = PICTURE.sub(lambda image: self.picture(image, "", part), inside)
            return inside if name == "minipage" and r"\caption" not in inside else \
                self.part_of_figure(inside, part)
        if name == "titlepage":                                    # a page of its own
            return f"{PAGE_OF_ITS_OWN}\n\n::: center\n{inside.strip()}\n:::\n\n\\newpage"
        return inside                      # flushleft, minipage, an environment of the note's own

    def theorem(self, name: str, star: str, option: str, inside: str) -> str:
        title, counter = self.theorems.get(name, (name.capitalize(), "" if name in UNNUMBERED else name))
        kind = THEOREMS.get(title.lower()) or THEOREMS.get(name, "NOTE")
        if counter and not star:
            self.counts[counter] = self.counts.get(counter, 0) + 1
            title += f" {self.counts[counter]}"
        if option:
            title += f" ({option})"
        if label := LEFT_LABEL.search(inside):                      # \\label{thm:a}: for \\ref
            inside = inside[:label.start()] + inside[label.end():]
            title += " {#" + label[0].strip()[len(r"\label{"):-1].strip() + "}"
        body = inside.strip()
        if name == "proof":
            body += " ∎"
        return f"> [!{kind}] {title}\n" + quoted(body)

    def list_of(self, name: str, option: str, inside: str) -> str:
        """\\item ... as list items; what is under an item (a list inside it) moved in."""
        lines: list[str] = []
        command, kind = LISTS[name]
        if name == "enumerate":
            kind = list_kind(option)
        first_number = re.search(r"(?:^|,)\s*start\s*=\s*(\d{1,4})\s*(?:,|$)", option)
        for number, item in enumerate(re.split(rf"\\{command}(?![a-zA-Z])\s*", inside)[1:],
                                      start=int(first_number[1]) if first_number else 1):
            label = ""
            if item.startswith("["):                               # \item[word]
                end = group_end(item, 0, "[", "]")
                label, item = item[1:end - 1].strip(), item[end:]
            first, _, more = item.strip().partition("\n")
            if command != "item" and label:                        # \question[5]: worth 5 points
                first, label = f"({label} point{'s' * (label != '1')}) {first}", ""
            if name == "description":                              # word, then ": what it means"
                lines += [label or first.strip(), ": " + (first.strip() if label else "")]
                mark = "  "
            else:
                mark = "- " if not kind else list_mark(kind, number)
                box = "[ ] " if name == "checkboxes" else ""
                lines.append(mark + box + (f"**{label}** " if label else "") + first.strip())
            lines += [" " * len(mark) + line for line in more.split("\n") if more and line.strip()]
            if name == "description":
                lines.append("")
        return re.sub(r"\n{3,}", "\n\n", "\n".join(lines))

    @staticmethod
    def picture(found: re.Match[str], alt: str, part: float = 1.0) -> str:
        """\\includegraphics[width=0.5\\textwidth]{a.png}: ![](a.png){width=50%}. part: how much of
        the line what holds it takes (a subfigure's 0.45)."""
        said = PICTURE_WIDTH.search(found[1] or "")
        width = ""
        if said and said[3]:
            width = said[2] + said[3]
        elif said:
            width = f"{100 * part * float(said[1] or 1):.3g}%"
        elif part < 1:
            width = f"{100 * part:.3g}%"
        return f"![{alt}]({found[2].strip()})" + f"{{width={width}}}" * bool(width)

    def part_of_figure(self, inside: str, part: float) -> str:
        """A subfigure: its picture, and "(a) its caption" under it, marked with how many of them
        go side by side."""
        self.pictures += 1
        words, inside = self.caption_of("figure", inside)
        inside = re.sub(r"\\centering(?![a-zA-Z])", "", LEFT_LABEL.sub("", inside)).strip()
        said = words_of(words)
        inside = inside.replace("![](", f"![{said}](")
        words = f"({chr(96 + min(self.pictures, 26))}) {said}".rstrip()
        if "\n" in inside:                                 # more than a picture: one under another
            return f"{inside}\n\n{words}\n"
        if part == 1 and (wide := re.search(r"\{width=([\d.]+)(%|\w+)\}", inside)):   # (its picture says it)
            part = min(1.0, float(wide[1]) / (100 if wide[2] == "%" else 17 if wide[2] == "cm" else 170))
        return f"{PART}{max(1, int(1.04 / max(part, 0.04)))}|{inside} \\\n{words}{PART}"

    def caption_of(self, name: str, inside: str) -> tuple[str, str]:
        """The \\caption in a figure or table as "Figure: words {#name}" ("" if there is none), and
        what else is in it."""
        found = re.search(r"\\caption\*?\s*(?:\[[^\]]*\])?\s*\{", inside)
        if found is None:
            return "", inside
        end = group_end(inside, found.end() - 1)
        words = " ".join(self.inline(inside[found.end():end - 1]).split())
        label = LABEL.match(inside, end) or re.search(r"\\label\{([^{}]*)\}", inside)
        words = f"{name.capitalize()}: {words}" + (f" {{#{label[1]}}}" if label else "")
        inside = inside[:found.start()] + re.sub(r"^\s*\\\\", "", LEFT_LABEL.sub("", inside[end:], count=1))
        return words, re.sub(r"\\label\{[^{}]*\}", "", inside)

    def float_with_caption(self, name: str, inside: str) -> str:
        """A figure or table: what it holds, and its caption as "Figure: words {#name}"."""
        caption, inside = self.caption_of(name, inside)
        inside = re.sub(r"^\s*\[[^\]\n]*\]", "", inside)         # \begin{figure}[h]
        inside, placed = re.subn(r"^[ \t]*:::.*$|\\centering(?![a-zA-Z])", "", inside, flags=re.MULTILINE)
        lines = [line for line in inside.strip().split("\n") if line.strip()]
        body = "\n".join(lines)
        if name == "figure":
            body = PICTURE.sub(lambda image: self.picture(image, words_of(caption)), body)
            body = PARTS.sub(side_by_side, body)
        if caption:
            body = f"{body}\n{caption}" if name == "figure" else f"{caption}\n{body}"
        self.pictures = 0
        return f"::: center\n{body}\n:::" if placed else body       # \centering, or a center in it


def subfloats(text: str) -> str:
    """\\subfloat[words]{...} and \\subcaptionbox{words}{...}: written as a subfigure."""
    at = 0
    while (found := SUBFLOAT.search(text, at)) is not None:
        rest, words = text[found.end():], ""
        if found[0].startswith(r"\subcaptionbox"):
            words, rest = argument(rest)
            rest = leading_option(rest)[1]
        else:
            words, rest = leading_option(rest)
        inside, rest = argument(rest)
        picture = PICTURE.search(inside)
        said = picture and PICTURE_WIDTH.search(picture[1] or "")
        written = (rf"\begin{{subfigure}}{{{1 if said else 0.48}\textwidth}}" "\n"
                   rf"{inside}\caption{{{words}}}" "\n" r"\end{subfigure}")
        text = text[:found.start()] + written + rest
        at = found.start() + len(written)
    return text


def side_by_side(found: re.Match[str]) -> str:
    """The subfigures one after another, as a ::: grid."""
    parts = [part.partition("|") for part in found[0].split(PART)[1::2]]
    columns = min(len(parts), min(int(count) for count, _, _ in parts))
    items = "\n".join("- " + words.replace("\n", "\n  ") for _, _, words in parts)
    return f"\n::: grid {columns}\n{items}\n:::\n"


def without_preamble(text: str) -> str:
    """The text without the lines of PREAMBLE, each to where its { } close."""
    out, at = [], 0
    for found in PREAMBLE.finditer(text):
        if found.start() < at:
            continue
        end = found.end()
        while text.count("{", found.start(), end) > text.count("}", found.start(), end) and end < len(text):
            following = text.find("\n", end)
            end = len(text) if following < 0 else following + 1
        out.append(text[at:found.start()])
        at = end
    return "".join(out) + text[at:]


def names(people: str) -> str:
    """\\author{A \\and B}: A, B."""
    return " ".join(re.sub(r"\s*\\and(?![a-zA-Z])\s*", ", ", people).split())


def innermost(text: str) -> tuple[int, int, int, int, str, str] | None:
    """The first environment with none inside it: (where it starts, where its words
    start and end, where it ends, its name, its *)."""
    for found in ENVIRONMENT.finditer(text):
        name, star = found[1], found[2]
        closing = re.compile(r"\\end\{" + name + re.escape(star) + r"\}")
        end = closing.search(text, found.end())
        if end is None:
            continue
        inner = ENVIRONMENT.search(text, found.end(), end.start())
        if inner is not None:
            continue                                       # an environment inside: that one first
        return found.start(), found.end(), end.start(), end.end(), name, star
    return None
