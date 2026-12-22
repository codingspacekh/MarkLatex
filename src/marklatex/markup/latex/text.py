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
    figure, \\includegraphics, \\caption  a picture, and "Figure: words {#fig:name}"
    \\tableofcontents                   [TOC]
    \\quad \\qquad                      a wide space (one or two ems)
    \\hspace{2cm} \\hfill \\enspace \\,     {space 2cm} {space} ...  (spacing.py: names too)
    \\vspace{1cm} \\bigskip \\medskip      {vspace 1cm} ...
    \\indent \\noindent \\newline           {indent} {noindent} <br>
    center, flushright                  ::: center, ::: right
    ``quoted''  \\ldots  \\LaTeX  \\%  \\&  ~\\ref   “quoted”  …  LaTeX  %  &  (a space that doesn't break)

so a teacher can paste LaTeX they already have. It is done when the note is read, before
anything else, so every output shows the same. Formulas and code are left as they are.
Commands for the look of all that follows (\\centering, \\small ...) and a whole LaTeX file's preamble
(\\documentclass, \\usepackage, \\begin{document}) are left out.
"""
import re

from marklatex.markup.formulas.base import group_end
from marklatex.markup.formulas.macros import FENCE, formula_pieces
from marklatex.markup.front_matter import today
from marklatex.markup.spacing import latex_length

# A note with any of these, outside formulas and code, has LaTeX in its words.
LATEX_WORDS = re.compile(
    r"\\(?:text(?:bf|it|tt|sl|sc|rm|sf|up|md|normal|color|superscript|subscript)|emph|underline|uline|sout"
    r"|section|subsection|subsubsection|chapter|paragraph|footnote|href|url|includegraphics|LaTeX|TeX"
    r"|tableofcontents|maketitle|noindent|indent|item|ldots|q?quad|today|documentclass|usepackage|title|author"
    r"|hspace|vspace|hskip|vskip|addvspace|hfill|vfill|smallskip|medskip|bigskip|enspace|thinspace|newline"
    r"|linebreak|setlength|newlength|linespread|onehalfspacing|doublespacing"
    r"|begin\{(?:itemize|enumerate|description|tabular|table|figure|center|flushleft|flushright|quote"
    r"|quotation|verbatim|lstlisting|minted|abstract|document|multicols|theorem|lemma|proposition"
    r"|corollary|definition|example|exercise|problem|question|solution|remark|note|proof|claim"
    r"|conjecture|hint|answer)\})(?![a-zA-Z])|\\(?!:[a-z][a-z-]*:)[,;:](?![^\s]*\\)")
PRIVATE = "\ue000"                     # marks where a formula or code was taken out
PLACE = re.compile(PRIVATE + r"(\d+)" + PRIVATE)

# Code: its lines stay exactly as they are.
CODE_ENV = re.compile(r"^[ \t]*\\begin\{(verbatim|lstlisting|minted)\}"
                      r"(?:\[([^\]\n]*)\])?(?:\{([^}\n]*)\})?[ \t]*\n"
                      r"(.*?)^[ \t]*\\end\{\1\}[ \t]*$", re.MULTILINE | re.DOTALL)
QUOTES = re.compile(r"``([^`\n]*?)''")
PREAMBLE = re.compile(r"^[ \t]*\\(?:documentclass|usepackage|geometry|pagestyle|thispagestyle|setlength"
                      r"|setcounter|newlength|addtolength|linespread|onehalfspacing|doublespacing|singlespacing"
                      r"|renewcommand[ \t]*\{?[ \t]*\\baselinestretch|newtheorem|theoremstyle|graphicspath"
                      r"|begin\{document\}|end\{document\}"
                      r"|maketitle)(?![a-zA-Z]).*$\n?", re.MULTILINE)
COMMENT_LINE = re.compile(r"^[ \t]*%.*$\n?", re.MULTILINE)
# Commands for the look of all that follows them: left out.
DROPPED = re.compile(r"\\(?:centering|raggedright|raggedleft|par|vfill|clearpage|cleardoublepage"
                     r"|small|large|Large|LARGE"
                     r"|normalsize|footnotesize|scriptsize|tiny|huge|Huge|bfseries|itshape|normalfont"
                     r"|selectfont)(?![a-zA-Z])[ \t]*")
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
    "url": "[{}]({})", "colorbox": "=={}==",
}
STYLE = re.compile(r"\\(" + "|".join(sorted(STYLES, key=len, reverse=True)) + r")(?![a-zA-Z])\s*")
SYMBOLS = {r"\LaTeX": "LaTeX", r"\TeX": "TeX", r"\ldots": "…", r"\dots": "…", r"\textbackslash": "\\",
           r"\%": "%", r"\&": "&", r"\_": "_", r"\{": "{", r"\}": "}", r"\textdegree": "°",
           r"\copyright": "©", r"\S": "§", r"\textendash": "–", r"\textemdash": "—", r"\slash": "/"}
SYMBOL = re.compile("(" + "|".join(re.escape(name) + (r"(?![a-zA-Z])" if name[-1].isalpha() else "")
                                   for name in sorted(SYMBOLS, key=len, reverse=True))
                    + r"|\\today(?![a-zA-Z]))(?:\{\})?")                # \ldots{}: the {} too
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
ENVIRONMENT = re.compile(r"\\begin\{(" + "|".join([*THEOREMS, "itemize", "enumerate", "description", "quote",
                                                    "quotation", "center", "flushleft", "flushright",
                                                    "multicols", "figure", "table", "tabular"])
                         + r")(\*?)\}")


def with_latex_text(body: str) -> str:
    """The note with the LaTeX in its words written as Markdown (see above)."""
    if LATEX_WORDS.search(body) is None:
        return body
    body = quotes(CODE_ENV.sub(code_block, body))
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
    text = PLACE.sub(lambda found: kept[int(found[1])], text).strip("\n")
    return text + "\n" if body.endswith("\n") else text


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

    def read(self, text: str) -> str:
        text = COMMENT_LINE.sub("", PREAMBLE.sub("", text))
        text = text.replace(r"\tableofcontents", "[TOC]")
        text = re.sub(r"~(?=\\(?:ref|eqref|cite|pageref)\b)", "\u00a0", text)
        text = self.environments(text)
        text = self.headings(text)
        text = self.titles(text)
        text = self.inline(text)
        text = re.sub(r"[ \t]*\\\\(?:\[[^\]]*\])?[ \t]*$", "\\\\", text, flags=re.MULTILINE)   # a line break
        if self.footnotes:
            text = text.rstrip("\n") + "\n\n" + "".join(
                f"[^latex{number}]: {words}\n" for number, words in enumerate(self.footnotes, start=1))
        return text

    # ---------- commands in a sentence
    def inline(self, text: str) -> str:
        text = SPACING.sub(self.space, DROPPED.sub("", text))
        text = SPACE.sub(lambda found: SPACES[found[1] or found[2]], text)
        text = QUAD.sub(lambda found: "&emsp;" * (2 if found[1] else 1), text)
        text = SYMBOL.sub(lambda found: today() if found[1] == r"\today" else SYMBOLS[found[1]], text)
        text = self.commands(text, re.compile(r"\\footnote\s*\{"), self.footnote)
        text = self.commands(text, re.compile(r"\\href\s*\{"), self.link)
        text = self.commands(text, re.compile(r"\\textcolor\s*\{"), self.coloured)
        text = self.commands(text, re.compile(r"\\includegraphics\s*(?:\[[^\]]*\])?\s*\{"),
                             lambda inside, rest: (f"![]({inside.strip()})", rest))
        text = re.sub(r"\\color\s*\{[^{}]*\}", "", text)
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
            written = form.format(inside, inside.strip()) if found[1] == "url" else form.format(inside)
            if found[1] in ("textsuperscript", "textsubscript") and " " in inside.strip():
                written = inside                                     # (the marks hold no spaces)
            text = text[:found.start()] + written + text[end:]
            at = found.start() + len(written)
        return text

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
        length = latex_length(found[2] or found[4])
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
                if found[2]:
                    classes.append("-")
                written = f"\n{marks} {words}" + (" {" + " ".join(classes) + "}" if classes else "") + "\n\n"
            rest = text[end:].lstrip(" \t") if marks else text[end:].lstrip()
            text = text[:found.start()] + written + rest.removeprefix("\n")
            at = found.start() + len(written)
        return text

    def titles(self, text: str) -> str:
        """\\title{..}, \\author{..} and \\date{..}: the title as a heading, the others under it."""
        for command, form in (("title", "# {}\n\n"), ("author", "*{}*\n\n"), ("date", "{}\n\n")):
            text = self.commands(text, re.compile(r"\\" + command + r"\s*\{"),
                                 lambda inside, rest, form=form: (form.format(" ".join(inside.split()))
                                                                  if inside.strip() else "", rest.lstrip()))
        return text

    # ---------- environments
    def environments(self, text: str) -> str:
        """Each environment, the innermost first, written as Markdown."""
        while True:
            found = innermost(text)
            if found is None:
                return text
            start, inside_start, inside_end, end, name, star = found
            option, inside = leading_option(text[inside_start:inside_end])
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
        if name in ("itemize", "enumerate", "description"):
            return self.list_of(name, option, inside)
        if name in THEOREMS:
            return self.theorem(name, star, option, inside)
        if name in ("quote", "quotation"):
            return quoted(inside.strip())
        if name == "tabular":
            return table(inside)
        if name in ("figure", "table"):
            return self.float_with_caption(name, inside)
        if name == "multicols":
            return re.sub(r"^\s*\{[^{}]*\}", "", inside)          # \begin{multicols}{2}: its words
        return inside                                              # flushleft, or center among words

    def theorem(self, name: str, star: str, option: str, inside: str) -> str:
        title = name.capitalize()
        if name not in UNNUMBERED and not star:
            self.counts[name] = self.counts.get(name, 0) + 1
            title += f" {self.counts[name]}"
        if option:
            title += f" ({option})"
        body = inside.strip()
        if name == "proof":
            body += " ∎"
        return f"> [!{THEOREMS[name]}] {title}\n" + quoted(body)

    def list_of(self, name: str, option: str, inside: str) -> str:
        """\\item ... as list items; what is under an item (a list inside it) moved in."""
        lines: list[str] = []
        kind = list_kind(option)
        for number, item in enumerate(re.split(r"\\item(?![a-zA-Z])\s*", inside)[1:], start=1):
            label = ""
            if item.startswith("["):                               # \item[word]
                end = group_end(item, 0, "[", "]")
                label, item = item[1:end - 1].strip(), item[end:]
            first, _, more = item.strip().partition("\n")
            if name == "description":                              # word, then ": what it means"
                lines += [label or first.strip(), ": " + (first.strip() if label else "")]
                mark = "  "
            else:
                mark = "- " if name == "itemize" else list_mark(kind, number)
                lines.append(mark + (f"**{label}** " if label else "") + first.strip())
            lines += [" " * len(mark) + line for line in more.split("\n") if more and line.strip()]
            if name == "description":
                lines.append("")
        return re.sub(r"\n{3,}", "\n\n", "\n".join(lines))

    def float_with_caption(self, name: str, inside: str) -> str:
        """A figure or table: what it holds, and its caption as "Figure: words {#name}"."""
        caption = ""
        found = re.search(r"\\caption\s*(?:\[[^\]]*\])?\s*\{", inside)
        if found:
            end = group_end(inside, found.end() - 1)
            words = " ".join(self.inline(inside[found.end():end - 1]).split())
            label = LABEL.match(inside, end) or re.search(r"\\label\{([^{}]*)\}", inside)
            caption = ("Figure" if name == "figure" else "Table") + ": " + words
            if label:
                caption += " {#" + label[1] + "}"
            inside = inside[:found.start()] + inside[end:]
            inside = re.sub(r"\\label\{[^{}]*\}", "", inside)
        inside = re.sub(r"^\s*\[[^\]\n]*\]", "", inside)         # \begin{figure}[h]
        inside, placed = re.subn(r"^[ \t]*:::.*$|\\centering(?![a-zA-Z])", "", inside, flags=re.MULTILINE)
        body = "\n".join(line for line in inside.strip().split("\n") if line.strip())
        if name == "figure":
            body = re.sub(r"\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^{}]*)\}",
                          lambda image: f"![{words_of(caption)}]({image[1].strip()})",
                          body)
        if caption:
            body = f"{body}\n{caption}" if name == "figure" else f"{caption}\n{body}"
        return f"::: center\n{body}\n:::" if placed else body       # \centering, or a center in it


def words_of(caption: str) -> str:
    """ "Figure: A cart {#fig:c}" -> "A cart": a picture's words, for those who can't see it."""
    return caption.partition(": ")[2].split(" {#")[0]


def argument(text: str) -> tuple[str, str]:
    """The {argument} at the start of text (after spaces), and the text after it."""
    stripped = text.lstrip()
    if not stripped.startswith("{"):
        return "", text
    end = group_end(stripped, 0)
    return stripped[1:end - 1], stripped[end:]


def leading_option(inside: str) -> tuple[str, str]:
    """\\begin{theorem}[Pythagoras]: the option, and what is inside without it."""
    if inside.startswith("["):
        end = group_end(inside, 0, "[", "]")
        return inside[1:end - 1].strip(), inside[end:]
    return "", inside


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


def quoted(text: str) -> str:
    return "\n".join("> " + line if line.strip() else ">" for line in text.split("\n"))


def list_kind(option: str) -> str:
    """enumerate's [label=(\\alph*)], [a)], [(i)] ...: which kind of number: 1, a, A, i or I."""
    for kind, pattern in (("a", r"\\alph|^\(?a[.)]?$"), ("A", r"\\Alph|^\(?A[.)]?$"),
                          ("i", r"\\roman|^\(?i[.)]?$"), ("I", r"\\Roman|^\(?I[.)]?$")):
        if re.search(pattern, option.strip()):
            return kind
    return "1"


def list_mark(kind: str, number: int) -> str:
    """The item's number, as the app writes it: 3. c) C. iii. III."""
    if kind == "a":
        return chr(96 + number) + ") " if number <= 26 else f"{number}. "
    if kind == "A":
        return chr(64 + number) + ". " if number <= 26 else f"{number}. "
    if kind in "iI":
        numeral = roman(number)
        return (numeral if kind == "I" else numeral.lower()) + ". "
    return f"{number}. "


def roman(number: int) -> str:
    out = ""
    for value, letters in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
                           (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while number >= value:
            out, number = out + letters, number - value
    return out


def table(inside: str) -> str:
    """tabular: rows cut at \\\\, cells at &; its columns' letters say how they line up.
    \\hline and the like are left out; the first row is the header."""
    found = re.match(r"\s*(?:\[[^\]]*\])?\s*\{", inside)
    columns = ""
    if found:
        end = group_end(inside, found.end() - 1)
        columns, inside = inside[found.end():end - 1], inside[end:]
    letters = [letter for letter in re.sub(r"\{[^{}]*\}|@|!|>|<|\|", "", columns) if letter in "lcrpmbX"]
    align = [{"l": ":--", "c": ":-:", "r": "--:"}.get(letter, ":--") for letter in letters]
    inside = re.sub(r"\\(?:hline|toprule|midrule|bottomrule|cline\{[^{}]*\}"
                    r"|cmidrule(?:\([^)]*\))?\{[^{}]*\})",
                    "", inside)
    rows = []
    for row in re.split(r"\\\\(?:\[[^\]]*\])?", inside):
        if not row.strip():
            continue
        cells = [" ".join(cell.split()).replace("|", r"\|") for cell in split_cells(row)]
        rows.append(cells)
    if not rows:
        return ""
    count = max(len(align), *(len(row) for row in rows))
    align += [":--"] * (count - len(align))
    lines = ["| " + " | ".join(row + [""] * (count - len(row))) + " |" for row in rows]
    lines.insert(1, "|" + "|".join(align[:count]) + "|")
    return "\n".join(lines)


def split_cells(row: str) -> list[str]:
    """A row's cells, cut at & (not \\& nor one inside { })."""
    cells, depth, start, at = [], 0, 0, 0
    while at < len(row):
        letter = row[at]
        if letter == "\\":
            at += 2
            continue
        depth += {"{": 1, "}": -1}.get(letter, 0)
        if letter == "&" and depth == 0:
            cells.append(row[start:at])
            start = at + 1
        at += 1
    cells.append(row[start:])
    return cells
