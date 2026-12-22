"""LaTeX that matplotlib's mathtext can't read, written in a form it can (formula.py).

    a \\over b,  {n \\choose k}           \\frac{a}{b},  \\binom{n}{k}
    \\genfrac{(}{)}{0pt}{}{n}{k}         \\genfrac{(}{)}{0}{1}{n}{k}
    \\hspace{1cm}, \\kern 2pt, \\mspace{18mu}   a space so many em wide: \\hspace{2.845}
    \\rule{2cm}{0.4pt}                   a line to write on
    \\raisebox{2pt}{x}, \\mbox{x}, \\colorbox{yellow}{x}, \\ensuremath{x}
    \\cancelto{0}{x}                     x struck through, with the 0 at its corner
    \\begin{subarray}{l} .. \\end{subarray}   \\substack{..}
    \\mathop{Res}_{z=0}, \\operatorname*{argmax}_x, \\varlimsup_n   a word with limits under it

Only how a formula is drawn changes: the web page (KaTeX) and the LaTeX file get the
LaTeX as it was written, which they know.
"""
import re

from marklatex.markup.formulas.base import group_end

# How many em each of LaTeX's lengths is, with letters 10 points tall.
EMS = {"em": 1.0, "ex": 0.43, "pt": 0.1, "bp": 0.1004, "pc": 1.2, "mm": 0.2845, "cm": 2.845,
       "in": 7.227, "mu": 1 / 18, "dd": 0.107, "sp": 0.1 / 65536}
LENGTH = re.compile(r"\s*(-?\s*\d*\.?\d+)\s*(em|ex|pt|bp|pc|mm|cm|in|mu|dd|sp)\b")
SPACE = re.compile(r"\\(?:hspace\*?|mspace)\s*\{")
KERN = re.compile(r"\\(?:kern|mkern|hskip|mskip)" + LENGTH.pattern)
INFIX = re.compile(r"\\(over|choose|atop|brack|brace)(?![a-zA-Z])")
INFIX_FORMS = {"over": r"\frac{%s}{%s}", "choose": r"\binom{%s}{%s}",
               "atop": r"\genfrac{}{}{0}{%d}{%s}{%s}", "brack": r"\genfrac{[}{]}{0}{%d}{%s}{%s}",
               "brace": r"\genfrac{\{}{\}}{0}{%d}{%s}{%s}"}
SUBARRAY = re.compile(r"\\begin\{subarray\}\s*\{[lcr]\}(.*?)\\end\{subarray\}", re.DOTALL)
# Commands with words in them, which are drawn as the words: \mbox{x} -> \text{x}.
AS_TEXT = re.compile(r"\\(?:mbox|hbox|colorbox\s*\{[^{}]*\})\s*\{")
AS_BOX = re.compile(r"\\fcolorbox\s*\{[^{}]*\}\s*\{[^{}]*\}\s*\{")
AS_ITSELF = re.compile(r"\\(?:ensuremath|raisebox\s*\{[^{}]*\}(?:\s*\[[^\]]*\]){0,2})\s*\{")
CANCEL_TO = re.compile(r"\\cancelto\s*\{")
RULE = re.compile(r"\\rule\s*(?:\[[^\]]*\])?\s*\{([^{}]*)\}\s*\{([^{}]*)\}")
GENFRAC = re.compile(r"\\genfrac\s*\{")
# Words with their limits under them in a formula on its own line (\mathop, \operatorname*)
# and LaTeX's \varlimsup ...: mathtext only does that for its own (\lim, \max ...).
OPERATOR = re.compile(r"\\(mathop|operatorname\*|varlimsup|varliminf|varinjlim|varprojlim|limsup|liminf"
                      r"|inf|det|gcd|Pr|injlim|projlim)(?![a-zA-Z])\s*")
VAR_LIMITS = {"varlimsup": r"\overline{\lim}", "varliminf": r"\underline{\lim}",
              "varinjlim": r"\underset{\longrightarrow}{\lim}",
              "varprojlim": r"\underset{\longleftarrow}{\lim}",
              # and these, which mathtext has as words but with their limits at the side
              "limsup": r"{\mathrm{lim\,sup}}", "liminf": r"{\mathrm{lim\,inf}}", "inf": r"{\mathrm{inf}}",
              "det": r"{\mathrm{det}}", "gcd": r"{\mathrm{gcd}}", "Pr": r"{\mathrm{Pr}}",
              "injlim": r"{\mathrm{inj\,lim}}", "projlim": r"{\mathrm{proj\,lim}}"}
KNOWN = ("inf", "det", "gcd", "Pr")     # mathtext's own words, but for their limits


def plain_forms(latex: str, display: bool) -> str:
    """The formula in LaTeX mathtext can read (see above)."""
    if "\\" not in latex:
        return latex
    latex = SUBARRAY.sub(lambda found: r"\substack{" + found[1] + "}", latex)
    latex = CD.sub(lambda found: diagram(found[1]), latex)
    latex = infix_fractions(latex, display)
    latex = generalised_fractions(latex, display)
    latex = spaces(latex)
    latex = RULE.sub(rule, latex)
    latex = rewritten(latex, AS_TEXT, lambda inside: r"\text{" + inside + "}")
    latex = rewritten(latex, AS_BOX, lambda inside: r"\fbox{" + inside + "}")
    latex = rewritten(latex, AS_ITSELF, lambda inside: "{" + inside + "}")
    latex = cancelled_to(latex)
    latex = operators(latex, display)
    return latex


def rewritten(latex: str, command: re.Pattern[str], form) -> str:  # type: ignore[no-untyped-def]
    """Each command{inside} (command ends at its {) written as form(inside)."""
    at = 0
    while (found := command.search(latex, at)) is not None:
        end = group_end(latex, found.end() - 1)
        drawn = form(latex[found.end():end - 1])
        latex = latex[:found.start()] + drawn + latex[end:]
        at = found.start() + 1
    return latex


def ems(length: str) -> float | None:
    """A length like 1cm, 2 pt or -3mu in em; None if it isn't one (\\fill, \\textwidth)."""
    found = LENGTH.fullmatch(length.strip())
    return None if found is None else float(found[1].replace(" ", "")) * EMS[found[2]]


def space(width: float) -> str:
    return r"\hspace{" + f"{width:.4g}" + "}" if width else ""


def spaces(latex: str) -> str:
    """\\hspace{1cm}, \\mspace{18mu}, \\kern2pt ... as mathtext's \\hspace{em}."""
    at = 0
    while (found := SPACE.search(latex, at)) is not None:
        end = group_end(latex, found.end() - 1)
        width = ems(latex[found.end():end - 1])
        if width is None:                                     # \hspace{\fill}, or em already
            at = end
            continue
        drawn = space(width)
        latex = latex[:found.start()] + drawn + latex[end:]
        at = found.start() + len(drawn)
    return KERN.sub(lambda found: space(float(found[1].replace(" ", "")) * EMS[found[2]]), latex)


def rule(found: re.Match[str]) -> str:
    """\\rule{2cm}{0.4pt}: a line, as to write an answer on; \\rule{0pt}{3ex} (a strut,
    only height): nothing."""
    width, height = ems(found[1]), ems(found[2])
    if width is None or height is None or width <= 0:
        return ""
    return r"\underline{\hspace{" + f"{width:.4g}" + "}}"


def cancelled_to(latex: str) -> str:
    """\\cancelto{0}{x}: x struck through, and what it becomes at the top right."""
    at = 0
    while (found := CANCEL_TO.search(latex, at)) is not None:
        value_end = group_end(latex, found.end() - 1)
        start = value_end
        while start < len(latex) and latex[start] == " ":
            start += 1
        if latex[start:start + 1] != "{":
            at = value_end
            continue
        end = group_end(latex, start)
        value = latex[found.end():value_end - 1]
        drawn = r"{\cancel{" + latex[start + 1:end - 1] + "}}^{" + value + "}"
        latex = latex[:found.start()] + drawn + latex[end:]
        at = found.start() + 1
    return latex


def enclosing_group(latex: str, at: int) -> tuple[int, int]:
    """Where the { } group around this place starts and ends (inside its braces), or the
    whole formula. A \\left( ... \\right) counts as a group, as in LaTeX."""
    depth, start = 0, 0
    tokens = re.compile(r"\\left(?![a-zA-Z])|\\right(?![a-zA-Z])|\\.|[{}]")
    for found in tokens.finditer(latex, 0, at):
        token = found[0]
        if token in ("{", r"\left"):
            depth += 1
        elif token in ("}", r"\right"):
            depth -= 1
    if depth <= 0:
        start = 0
    else:                                                     # back to the opening one
        level = 0
        opened = [(found.start(), found.end(), found[0]) for found in tokens.finditer(latex, 0, at)]
        for _, finish, token in reversed(opened):
            if token in ("}", r"\right"):
                level += 1
            elif token in ("{", r"\left"):
                if level == 0:
                    start = finish
                    if token == r"\left":                     # past its bracket: \left(
                        bracket = re.match(r"\s*(\\[a-zA-Z]+|\\.|.)", latex[finish:])
                        start = finish + (bracket.end() if bracket else 0)
                    break
                level -= 1
    level, end = 0, len(latex)
    for found in tokens.finditer(latex, at):
        token = found[0]
        if token in ("{", r"\left"):
            level += 1
        elif token in ("}", r"\right"):
            if level == 0:
                end = found.start()
                break
            level -= 1
    return start, end


def infix_fractions(latex: str, display: bool) -> str:
    """a \\over b -> \\frac{a}{b}, n \\choose k -> \\binom{n}{k}, in the group around them."""
    while (found := INFIX.search(latex)) is not None:
        start, end = enclosing_group(latex, found.start())
        top, bottom = latex[start:found.start()].strip(), latex[found.end():end].strip()
        kind = found[1]
        if kind in ("over", "choose"):
            drawn = INFIX_FORMS[kind] % (top, bottom)
        else:
            drawn = INFIX_FORMS[kind] % (0 if display else 1, top, bottom)
        latex = latex[:start] + drawn + latex[end:]
    return latex


def generalised_fractions(latex: str, display: bool) -> str:
    """\\genfrac{(}{)}{0pt}{}{n}{k}: with no line, mathtext's own \\genfrac, which wants a
    number for the line and the size (0 big, 1 in a sentence ...); with a line, a
    \\frac (or \\dfrac) between brackets."""
    at = 0
    while (found := GENFRAC.search(latex, at)) is not None:
        arguments, end = [], found.end() - 1
        for _ in range(6):
            while end < len(latex) and latex[end] == " ":
                end += 1
            if latex[end:end + 1] != "{":
                break
            close = group_end(latex, end)
            arguments.append(latex[end + 1:close - 1].strip())
            end = close
        if len(arguments) < 6:
            at = found.end()
            continue
        left, right, thickness, size, top, bottom = arguments
        size = size if size in ("0", "1", "2", "3") else ("0" if display else "1")
        thick = ems(thickness) if thickness else None
        if thickness and (thick is None or thick <= 0):            # no line
            drawn = r"\genfrac{" + left + "}{" + right + "}{0}{" + size + "}{" + top + "}{" + bottom + "}"
        else:
            drawn = (r"\dfrac" if size == "0" else r"\frac") + "{" + top + "}{" + bottom + "}"
            if left or right:
                drawn = r"\left" + (left or ".") + drawn + r"\right" + (right or ".")
            drawn = "{" + drawn + "}"
        latex = latex[:found.start()] + drawn + latex[end:]
        at = found.start() + 1
    return latex


def scripts(latex: str, at: int) -> tuple[str, str, int]:
    """The _{..} and ^{..} at this place, in either order, and where they end."""
    under = over = ""
    while True:
        place = at
        while place < len(latex) and latex[place] == " ":
            place += 1
        if latex.startswith((r"\limits", r"\nolimits"), place):
            at = latex.index("limits", place) + len("limits")
            continue
        if place >= len(latex) or latex[place] not in "_^":
            return under, over, at
        sign, place = latex[place], place + 1
        while place < len(latex) and latex[place] == " ":
            place += 1
        if latex[place:place + 1] == "{":
            end = group_end(latex, place)
            script = latex[place + 1:end - 1]
        elif (token := re.match(r"\\[a-zA-Z]+|\\.|.", latex[place:])) is not None:
            end, script = place + token.end(), token[0]
        else:
            return under, over, at
        if sign == "_":
            under = script
        else:
            over = script
        at = end


def operators(latex: str, display: bool) -> str:
    """\\mathop{..}, \\operatorname*{..} and \\varlimsup ... with their limits under and
    over them on a line of their own (or with \\limits), at the side in a sentence."""
    at = 0
    while (found := OPERATOR.search(latex, at)) is not None:
        name, end = found[1], found.end()
        if name in VAR_LIMITS:
            word = VAR_LIMITS[name]
        elif latex[end:end + 1] == "{":
            close = group_end(latex, end)
            inside = latex[end + 1:close - 1]
            word = r"\operatorname{" + inside + "}" if name != "mathop" else "{" + inside + "}"
            end = close
        else:
            at = end
            continue
        limits = latex[end:].lstrip().startswith(r"\limits")
        under, over, after = scripts(latex, end)
        beneath = bool(under or over) and (limits or (display and not latex[end:].lstrip().startswith(
            r"\nolimits")))
        if name in KNOWN and not beneath:                      # mathtext draws it as LaTeX does
            at = end
            continue
        end = after
        if name in VAR_LIMITS and not name.startswith("var") and re.search(r"[\w)\]}|!']\s*$",
                                                                            latex[:found.start()]):
            word = r"\," + word                                 # 2 inf, not 2inf
        if beneath:
            drawn = word
            if over:
                drawn = r"\overset{" + over + "}{" + drawn + "}"
            if under:
                drawn = r"\underset{" + under + "}{" + drawn + "}"
            drawn = "{" + drawn + r"}\,"
        else:
            drawn = word + ("_{" + under + "}" if under else "") + ("^{" + over + "}" if over else "")
            drawn += r"\," if not name.startswith("operatorname") else ""
        latex = latex[:found.start()] + drawn + latex[end:]
        at = found.start() + 1
    return latex


CD = re.compile(r"\\begin\{CD\}(.*?)\\end\{CD\}", re.DOTALL)
CD_ARROW = re.compile(r"@>([^>]*)>([^>]*)>|@<([^<]*)<([^<]*)<|@V([^V]*)V([^V]*)V|@A([^A]*)A([^A]*)A"
                      r"|@(=)|@(\|)|@(\.)")
# A down or up arrow as tall as a row: a \left arrow beside a tall invisible fraction.
TALL = r"\rlap{\phantom{\dfrac{1}{1}}}\right."
LONG = r"\hspace{1.2}"                   # each side of a label: arrows across are long, like amscd's


def diagram(body: str) -> str:
    """amscd's \\begin{CD}: rows of objects with arrows between them (@>a>b>, @<<<, @=),
    and rows of arrows down and up between those rows (@VaVbV, @AAA, @|, @. for none).
    Written as an array, the arrows in its cells."""
    rows = [row for row in re.split(r"\\\\", body) if row.strip()]
    grid: list[list[str]] = []
    for row in rows:
        objects, arrows, at = [], list(CD_ARROW.finditer(row)), 0
        for found in arrows:                         # the objects between the arrows
            objects.append(row[at:found.start()].strip())
            at = found.end()
        objects.append(row[at:].strip())
        cells: list[str] = []
        upright = bool(arrows) and not "".join(objects) and all(
            found[5] is not None or found[7] is not None or found[10] or found[11] for found in arrows)
        if upright:                                  # arrows down and up, under the objects
            for number, found in enumerate(arrows):
                cells += ([""] if number else []) + [upright_arrow(found)]
        else:
            for number, found in enumerate(arrows):
                cells += [objects[number], sideways_arrow(found)]
            cells.append(objects[-1])
        grid.append(cells)
    columns = max((len(cells) for cells in grid), default=1)
    return (r"\begin{array}{" + "c" * columns + "}"
            + r" \\ ".join(" & ".join(cells) for cells in grid) + r"\end{array}")


def sideways_arrow(found: re.Match[str]) -> str:
    if found[9]:
        return "="
    if found[1] is not None:
        return r"\xrightarrow[" + padded(found[2]) + "]{" + LONG + found[1] + LONG + "}"
    if found[3] is not None:
        return r"\xleftarrow[" + padded(found[4]) + "]{" + LONG + found[3] + LONG + "}"
    return ""


def padded(label: str) -> str:
    return LONG + label + LONG if label.strip() else ""


def upright_arrow(found: re.Match[str]) -> str:
    if found[11]:                                    # @. : no arrow
        return ""
    if found[10]:                                    # @| : two lines
        return r"\left\Vert" + TALL
    left, right, arrow = ((found[5], found[6], r"\downarrow") if found[5] is not None
                          else (found[7], found[8], r"\uparrow"))
    before = r"\llap{" + left + r"\,}" if left.strip() else ""
    after = r"\rlap{\," + right + "}" if right.strip() else ""
    return before + r"\left" + arrow + TALL + after
