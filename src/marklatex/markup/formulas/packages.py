"""Commands from LaTeX packages that teachers use in formulas, written as plain LaTeX:

    physics     \\abs{x}  \\norm{v}  \\dv{f}{x}  \\dv[2]{y}{t}  \\pdv{f}{x}{y}  \\eval{f}_0^1
                \\bra{a}  \\ket{b}  \\braket{a}{b}  \\expval{A}  \\mel{a}{A}{b}  \\comm{A}{B}
                \\vb{F}  \\va{a}  \\vu{n}  \\dd{x}  \\grad  \\curl  \\divergence  \\laplacian
                \\order{n^2}  \\cross  \\vdot
    braket      \\braket{a|b}
    nicefrac    \\nicefrac{1}{2}  (xfrac: \\sfrac{1}{2})    ¹⁄₂
    mhchem      \\pu{9.8 m/s^2}  \\pu{-286 kJ mol-1}
    mathtools   \\prescript{14}{6}{C}  \\coloneqq  \\eqqcolon  \\vcentcolon
    stmaryrd    \\llbracket 1, n \\rrbracket
    others      \\textdegree  \\euro

They are written out when the note is read, like \\SI in units.py, so the preview, the PDF,
the web page (KaTeX knows few of them) and the LaTeX file (which loads none of these
packages) all show the same. A note's own \\newcommand of the same name comes first
(macros.py writes those out before this). Only formulas are looked in, never code.
"""
import re

from marklatex.markup.formulas.base import group_end
from marklatex.markup.formulas.macros import argument, formula_pieces
from marklatex.markup.formulas.units import number

# Commands that become something else with no arguments.
WORDS = {
    r"\grad": r"\nabla", r"\curl": r"\nabla\times", r"\divergence": r"\nabla\cdot",
    r"\laplacian": r"\nabla^{2}", r"\cross": r"\times", r"\vdot": r"\cdot",
    r"\coloneqq": ":=", r"\Coloneqq": "::=", r"\eqqcolon": "=:", r"\coloneq": ":-",
    r"\vcentcolon": ":", r"\llbracket": r"[\![", r"\rrbracket": r"]\!]",
    r"\textdegree": r"{}^{\circ}", r"\euro": r"\text{€}",
}
# Commands with arguments: how many, and what they become (#1, #2 ... their arguments).
FIXED = {
    # \vert, not |: a | would split the cell of a table the formula is in
    r"\abs": (1, r"\left\vert #1\right\vert "), r"\norm": (1, r"\left\Vert #1\right\Vert "),
    r"\bra": (1, r"\left\langle #1\right\vert "), r"\ket": (1, r"\left\vert #1\right\rangle"),
    r"\expval": (1, r"\left\langle #1\right\rangle"),
    r"\ketbra": (2, r"\left\vert #1\right\rangle\left\langle #2\right\vert "),
    r"\mel": (3, r"\left\langle #1\right\vert #2\left\vert #3\right\rangle"),
    r"\comm": (2, r"\left[#1,#2\right]"), r"\acomm": (2, r"\left\{#1,#2\right\}"),
    r"\vb": (1, r"\mathbf{#1}"), r"\va": (1, r"\vec{\mathbf{#1}}"), r"\vu": (1, r"\hat{\mathbf{#1}}"),
    r"\order": (1, r"\mathcal{O}\left(#1\right)"),
    r"\nicefrac": (2, r"{}^{#1}\!/{}_{#2}"), r"\sfrac": (2, r"{}^{#1}\!/{}_{#2}"),
    r"\prescript": (3, r"{}^{#1}_{#2}{#3}"),
}
SPECIAL = (r"\dv", r"\pdv", r"\dd", r"\eval", r"\braket", r"\pu")
COMMAND = re.compile(r"(" + "|".join(re.escape(name) for name in
                                     sorted([*WORDS, *FIXED, *SPECIAL], key=len, reverse=True))
                     + r")(?![a-zA-Z])(\*?)")


def with_packages(body: str) -> str:
    """The note's text with these commands written out in its formulas."""
    if COMMAND.search(body) is None:
        return body
    return "".join(written(text) if kind == "math" else text for kind, text in formula_pieces(body))


BRA = re.compile(r"\\bra\s*\{")
KET = re.compile(r"\s*\\ket\s*\{")


def bra_kets(latex: str) -> str:
    """\\bra{a}\\ket{b}: one bar between them, as physics draws it: \\braket{a}{b}."""
    at = 0
    while (found := BRA.search(latex, at)) is not None:
        at = end = group_end(latex, found.end() - 1)
        if (ket := KET.match(latex, end)) is not None:
            latex = (latex[:found.start()] + r"\braket" + latex[found.end() - 1:end]
                     + latex[ket.end() - 1:])
    return latex


def written(latex: str) -> str:
    latex = bra_kets(latex)
    out, at = [], 0
    while (found := COMMAND.search(latex, at)) is not None:
        out.append(latex[at:found.start()])
        name, end = found[1], found.end()
        if name in WORDS:
            drawn = WORDS[name]
            if re.search(r"\\[a-zA-Z]+$", drawn) and latex[end:end + 1].isalpha():
                drawn += " "                               # \nabla f, not \nablaf
        elif name in FIXED:
            count, drawn = FIXED[name]
            for number_ in range(1, count + 1):
                value, end = argument(latex, end)
                drawn = drawn.replace(f"#{number_}", value)
            drawn = "{" + drawn + "}"
        else:
            drawn, end = SPECIALS[name](latex, end)
        out.append(drawn)
        at = end
    return "".join(out) + latex[at:]


def groups(latex: str, at: int, most: int) -> tuple[list[str], int]:
    """Up to most {groups} from at, as many as there are, and where they end."""
    found: list[str] = []
    while len(found) < most:
        place = at
        while place < len(latex) and latex[place] == " ":
            place += 1
        if latex[place:place + 1] != "{":
            break
        end = group_end(latex, place)
        found.append(latex[place + 1:end - 1])
        at = end
    return found, at


def option(latex: str, at: int) -> tuple[str, int]:
    """An [option] at this place, like the 2 of \\dv[2]{y}{x}: "" if there is none."""
    place = at
    while place < len(latex) and latex[place] == " ":
        place += 1
    if latex[place:place + 1] != "[":
        return "", at
    end = group_end(latex, place, "[", "]")
    return latex[place + 1:end - 1].strip(), end


def derivative(latex: str, at: int, mark: str) -> tuple[str, int]:
    """\\dv{f}{x} = df/dx, \\dv{x} = d/dx, \\dv[n]{f}{x}; \\pdv{f}{x}{y} = ∂²f/∂x∂y."""
    order, at = option(latex, at)
    parts, at = groups(latex, at, 3 if mark == r"\partial" else 2)
    if not parts:
        return mark, at
    power = "^{" + order + "}" if order else ""
    if len(parts) == 1:                                    # \dv{x}: the operator d/dx
        return r"\frac{" + mark + power + "}{" + mark + " " + parts[0] + power + "}", at
    if len(parts) == 3:                                    # \pdv{f}{x}{y}: mixed
        return (r"\frac{" + mark + "^{2} " + parts[0] + "}{" + mark + " " + parts[1] + "\\," + mark
                + " " + parts[2] + "}", at)
    return r"\frac{" + mark + power + " " + parts[0] + "}{" + mark + " " + parts[1] + power + "}", at


def differential(latex: str, at: int) -> tuple[str, int]:
    """\\dd x and \\dd{x}: an upright d, with a thin space before it."""
    order, at = option(latex, at)
    power = "^{" + order + "}" if order else ""
    parts, end = groups(latex, at, 1)
    if parts:
        return r"\,\mathrm{d}" + power + parts[0], end
    return r"\,\mathrm{d}" + power + " ", at


def evaluated(latex: str, at: int) -> tuple[str, int]:
    """\\eval{f}_0^1: f, then a tall bar with the limits on it."""
    parts, end = groups(latex, at, 1)
    if not parts:
        return r"\Big\vert ", at
    return r"\left. " + parts[0] + r" \right\vert ", end


def bracket_ket(latex: str, at: int) -> tuple[str, int]:
    """\\braket{a}{b} (physics) or \\braket{a|b} (braket): ⟨a|b⟩."""
    parts, end = groups(latex, at, 2)
    if not parts:
        return r"\langle\rangle", at
    inside = parts[0] + r" \vert " + parts[1] if len(parts) == 2 else parts[0]
    return r"{\left\langle " + inside + r"\right\rangle}", end


UNIT_POWER = re.compile(r"([A-Za-zµΩ°]+)\^?\{?([-+]?\d+)\}?")
NUMBER = re.compile(r"\s*([-+]?(?:\d[\d.,]*|\.\d+)(?:\s*[eE]\s*[-+]?\d+)?)\s*(.*)", re.DOTALL)


def physical_unit(latex: str, at: int) -> tuple[str, int]:
    """\\pu{-286 kJ mol-1}: the number, then its units upright with their powers."""
    parts, end = groups(latex, at, 1)
    if not parts:
        return r"\pu", at
    found = NUMBER.fullmatch(parts[0])
    value, unit = (number(found[1].replace(" ", "")), found[2]) if found else ("", parts[0])
    unit = UNIT_POWER.sub(lambda power: power[1] + "^{" + power[2] + "}", unit.strip())
    unit = re.sub(r"\s*[.*·]\s*|\s+", r"\\,", unit)
    written_unit = r"\mathrm{" + unit + "}" if unit else ""
    return "{" + value + (r"\," if value and written_unit else "") + written_unit + "}", end


SPECIALS = {
    r"\dv": lambda latex, at: derivative(latex, at, r"\mathrm{d}"),
    r"\pdv": lambda latex, at: derivative(latex, at, r"\partial"),
    r"\dd": differential, r"\eval": evaluated, r"\braket": bracket_ket, r"\pu": physical_unit,
}
