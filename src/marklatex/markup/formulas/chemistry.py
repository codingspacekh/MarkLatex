"""Chemical equations written the mhchem way, \\ce{2H2 + O2 -> 2H2O}, turned into
plain LaTeX that every part of the app can draw: the preview and the PDF (mathtext),
the web page (KaTeX) and the LaTeX export.

    \\ce{Fe2(SO4)3}           Fe₂(SO₄)₃: the numbers after an element or a bracket go down
    \\ce{4Fe + 3O2}           a number in front stays a number; " + " is a plus
    \\ce{Ag+}  \\ce{SO4^2-}    a charge goes up: + or - at the end, or after ^
    \\ce{AgCl v}  \\ce{CO2 ^}  v: it falls out (a precipitate, ↓); ^: a gas comes off (↑)
    \\ce{NaCl(aq)}  \\ce{Ag+(aq)}   (s), (l), (g), (aq): the state, upright (with or
                              without a space before it)
    \\ce{CuSO4*5H2O}          * or . : the dot of a hydrate
    \\ce{^{14}_{6}C}          an isotope: its mass number and atomic number in front
    ->  <-  <->  <=>          the arrows; <=> is an equilibrium (⇌)
    ->[MnO2]  ->[heat][Fe]    words over the arrow, and under it

It is a useful part of mhchem, not all of it. Try it:
    python -m marklatex.markup.formulas.chemistry "Fe + O2 -> Fe2O3"
"""
import re

from marklatex.markup.formulas.base import group_end

CE = re.compile(r"\\ce\s*\{")
# The arrows, longest first, each with up to two [words]: over it, then under it.
ARROW = re.compile(r"(<=>>|<<=>|<=>|<-->|<->|->|<-|=)(?:\[([^\]]*)\])?(?:\[([^\]]*)\])?")
ARROWS = {"->": "rightarrow", "<-": "leftarrow", "<->": "leftrightarrow", "<-->": "leftrightarrow",
          "<=>": "rightleftharpoons", "<=>>": "rightleftharpoons", "<<=>": "rightleftharpoons",
          "=": "="}
STATE = re.compile(r"\((?:s|l|g|aq|cr|ppt)\)")
STATE_AT_END = re.compile(r"(?<=\S)(" + STATE.pattern + r")$")   # NaCl(aq): the state, joined on
ISOTOPE = re.compile(r"\^\{?(\d+)\}?_\{?(-?\d+)\}?")
RAISED = re.compile(r"\^\{?([0-9]*[+-]*)\}?$")              # ^2-  ^{3+}  ^+
SIGNS = re.compile(r"[+-]+$")                               # a + or - at the end
COEFFICIENT = re.compile(r"^(\d+(?:/\d+)?|\d*\.\d+)(?=[A-Z(\[])")
ELEMENT = re.compile(r"[A-Z][a-z]?")


def chemistry_latex(latex: str) -> str:
    """The LaTeX with each \\ce{...} in it written out in plain LaTeX."""
    out, at = [], 0
    while (found := CE.search(latex, at)) is not None:
        end = group_end(latex, found.end() - 1)
        out += [latex[at:found.start()], "{" + equation(latex[found.end():end - 1]) + "}"]
        at = end
    return "".join(out) + latex[at:]


def equation(text: str) -> str:
    """What is inside one \\ce{...}."""
    parts, at = [], 0
    for arrow in ARROW.finditer(text):
        if arrow[1] == "=" and (arrow[2] is None):       # "=" alone is an equals sign
            parts += [species_list(text[at:arrow.start()]), " = "]
        else:
            parts += [species_list(text[at:arrow.start()]), " " + arrow_latex(arrow) + " "]
        at = arrow.end()
    parts.append(species_list(text[at:]))
    return "".join(parts).strip()


def arrow_latex(arrow: re.Match[str]) -> str:
    name, over, under = ARROWS[arrow[1]], arrow[2], arrow[3]
    over_latex = words(over) if over else ""
    under_latex = words(under) if under else ""
    if name in ("rightarrow", "leftarrow") and (over or under):
        command = r"\xrightarrow" if name == "rightarrow" else r"\xleftarrow"
        return command + (f"[{under_latex}]" if under else "") + "{" + over_latex + "}"
    arrow_text = "\\" + name
    if over:
        arrow_text = r"\overset{" + over_latex + "}{" + arrow_text + "}"
    if under:
        arrow_text = r"\underset{" + under_latex + "}{" + arrow_text + "}"
    return arrow_text


def words(text: str) -> str:
    """The words over or under an arrow: a formula like MnO2 is a species; other
    words, like "heat" or "450 °C", stay upright words; $..$ and \\Delta stay maths."""
    text = text.strip()
    if text.startswith("$") and text.endswith("$") and len(text) > 1:
        return text[1:-1]
    return species_list(text)


def species_list(text: str) -> str:
    """Species, states, + signs and the like, between the arrows."""
    out = []
    for token in tokens(text):
        if token == "+":
            out.append("+")
        elif token == "v":                               # a precipitate
            out.append(r"\downarrow")
        elif token == "^":                               # a gas given off
            out.append(r"\uparrow")
        elif STATE.fullmatch(token):
            out.append(r"\mathrm{" + token + "}")
        elif token.startswith("\\") or token.startswith("$"):
            out.append(token.strip("$"))                 # maths: \Delta, $n$ ...
        else:
            out.append(species(token))
    joined = ""
    for token in out:
        if not joined:
            joined = token
        elif token == "+" or joined.endswith("+"):
            joined += " " + token
        elif token.startswith(r"\mathrm{(") or token in (r"\downarrow", r"\uparrow"):
            joined += r"\," + token                      # a state or an arrow sticks to its species
        else:
            joined += r"\ " + token                      # two words: a space between
    return joined


def tokens(text: str) -> list[str]:
    """The words between the arrows, with a state joined on to its species taken off:
    Ag+(aq) is Ag+ and (aq), as mhchem reads it."""
    out = []
    for token in text.split():
        if state := STATE_AT_END.search(token):
            out += [token[:state.start()], state[1]]
        else:
            out.append(token)
    return out


def species(token: str) -> str:
    """One formula: 2H2O, Fe2(SO4)3, SO4^2-, Ag+, ^{14}_{6}C, CuSO4*5H2O, heat."""
    if not re.search(r"[A-Z]", token) and not SIGNS.search(token):
        return r"\mathrm{" + token + "}" if token else ""    # a word or a number: heat, 450
    prefix = ""
    if isotope := ISOTOPE.match(token):
        prefix, token = "{}^{" + isotope[1] + "}_{" + isotope[2] + "}", token[isotope.end():]
    charge = ""
    if (raised := RAISED.search(token)) and raised.start() > 0:      # SO4^2-, Fe^{3+}
        charge, token = "^{" + raised[1] + "}", token[:raised.start()]
    elif (signs := SIGNS.search(token)) and signs.start() > 0:       # Ag+, Cl-, e-
        charge, token = "^{" + signs[0] + "}", token[:signs.start()]
    out = [prefix]
    if coefficient := COEFFICIENT.match(token):
        number = coefficient[1]
        out.append(r"\frac{" + number.replace("/", "}{") + "}" if "/" in number else number)
        token = token[coefficient.end():]
    at, last = 0, ""                                     # last: what came before (for the numbers)
    while at < len(token):
        letter = token[at]
        if element := ELEMENT.match(token, at):
            out.append(r"\mathrm{" + element[0] + "}")
            at, last = element.end(), "element"
        elif letter.isdigit():
            digits = re.match(r"\d+", token[at:])
            assert digits is not None
            number = digits[0]
            out.append("_{" + number + "}" if last in ("element", "bracket") else number)
            at += len(number)
            last = "number"
        elif letter in "([":
            out.append(letter)
            at, last = at + 1, "open"
        elif letter in ")]":
            out.append(letter)
            at, last = at + 1, "bracket"
        elif letter in "*.·":                            # CuSO4*5H2O: a hydrate's dot
            out.append(r"\cdot ")
            at, last = at + 1, "dot"
        elif letter.islower():                           # e (an electron), n ...
            out.append(r"\mathrm{" + letter + "}")
            at, last = at + 1, "element"
        else:
            out.append(letter)
            at, last = at + 1, ""
    return "".join(out) + charge


if __name__ == "__main__":
    import sys
    print(chemistry_latex(r"\ce{" + " ".join(sys.argv[1:]) + "}"))
