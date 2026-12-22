"""Numbers and units written as with LaTeX's siunitx package:

    \\SI{9.81}{\\metre\\per\\second\\squared}    9.81 m s⁻²       (\\qty is the same)
    \\si{\\kilo\\gram\\metre\\per\\second}       kg m s⁻¹         (\\unit is the same)
    \\SI{3}{m/s}                                 3 m/s            (units as letters, upright)
    \\num{6.02e23}                               6.02 × 10²³
    \\ang{30}                                    30°
    \\SIrange{10}{20}{\\celsius}                 10 °C to 20 °C   (\\qtyrange the same)

in a formula or in a sentence (where it becomes a formula). They are written as plain
LaTeX when the note is read, so the preview, the PDF, the web page (KaTeX has no siunitx)
and the LaTeX file all show the same. Code is left as it is.
"""
import re

from marklatex.markup.formulas.base import group_end
from marklatex.markup.formulas.macros import formula_pieces

COMMAND = re.compile(r"\\(SI|qty|si|unit|num|ang|SIrange|qtyrange)(?![a-zA-Z])")
PREFIXES = {
    "yocto": "y", "zepto": "z", "atto": "a", "femto": "f", "pico": "p", "nano": "n",
    "micro": r"\mu ", "milli": "m", "centi": "c", "deci": "d", "deca": "da", "deka": "da",
    "hecto": "h", "kilo": "k", "mega": "M", "giga": "G", "tera": "T", "peta": "P", "exa": "E",
}
UNITS = {
    "metre": "m", "meter": "m", "gram": "g", "second": "s", "ampere": "A", "kelvin": "K",
    "mole": "mol", "candela": "cd", "hertz": "Hz", "newton": "N", "pascal": "Pa", "joule": "J",
    "watt": "W", "coulomb": "C", "volt": "V", "farad": "F", "ohm": r"\Omega", "siemens": "S",
    "weber": "Wb", "tesla": "T", "henry": "H", "lumen": "lm", "lux": "lx", "becquerel": "Bq",
    "gray": "Gy", "sievert": "Sv", "katal": "kat", "litre": "L", "liter": "L", "tonne": "t",
    "hour": "h", "minute": "min", "day": "d", "hectare": "ha", "electronvolt": "eV", "bar": "bar",
    "dalton": "Da", "atomicmassunit": "u", "astronomicalunit": "au", "decibel": "dB", "bel": "B",
    "neper": "Np", "angstrom": r"\mathring{A}", "kilogram": "kg", "degreeCelsius": r"{}^{\circ}\mathrm{C}",
    "celsius": r"{}^{\circ}\mathrm{C}",
}
WRITTEN = {r"\mathring{A}", r"{}^{\circ}\mathrm{C}"}      # already as they are drawn: not in \mathrm
# Units written right after the number, with no space: 30°, 5′.
CLOSE = {"degree": r"^{\circ}", "arcminute": r"^{\prime}", "arcsecond": r"^{\prime\prime}",
         "percent": r"\%"}
POWERS = {"squared": 2, "cubed": 3, "square": 2, "cubic": 3}


def with_units(body: str) -> str:
    """The note's text with its \\SI{..}{..} and the rest written as plain LaTeX."""
    if COMMAND.search(body) is None:
        return body
    out = []
    for kind, text in formula_pieces(body):
        if kind == "math":
            text = in_latex(text)
        elif kind == "text":                               # in a sentence: as a formula
            text = in_latex(text, sentence=True)
        out.append(text)
    return "".join(out)


def in_latex(latex: str, sentence: bool = False) -> str:
    out, at = [], 0
    while (found := COMMAND.search(latex, at)) is not None:
        arguments, end = read_arguments(latex, found.end(), 3 if "range" in found[1] else
                                        2 if found[1] in ("SI", "qty") else 1)
        if arguments is None:
            out.append(latex[at:found.end()])
            at = found.end()
            continue
        written = write(found[1], arguments)
        out += [latex[at:found.start()], f"${written}$" if sentence else f"{{{written}}}"]
        at = end
    return "".join(out) + latex[at:]


def read_arguments(latex: str, at: int, count: int) -> tuple[list[str] | None, int]:
    """count {arguments} from at (an [option] first is passed over), and where they end."""
    arguments = []
    while at < len(latex) and latex[at] == " ":
        at += 1
    if at < len(latex) and latex[at] == "[":                # \SI[per-mode=symbol]{..}{..}
        at = group_end(latex, at, "[", "]")
    for _ in range(count):
        while at < len(latex) and latex[at] == " ":
            at += 1
        if at >= len(latex) or latex[at] != "{":
            return None, at
        end = group_end(latex, at)
        arguments.append(latex[at + 1:end - 1].strip())
        at = end
    return arguments, at


def write(command: str, arguments: list[str]) -> str:
    if command in ("num",):
        return number(arguments[0])
    if command == "ang":
        return number(arguments[0]) + r"^{\circ}"
    if command in ("si", "unit"):
        return units(arguments[0])
    if command in ("SI", "qty"):
        return quantity(arguments[0], arguments[1])
    low, high, unit = arguments                            # \SIrange{10}{20}{\celsius}
    return quantity(low, unit) + r"\ \text{to}\ " + quantity(high, unit)


def quantity(value: str, unit: str) -> str:
    written = units(unit)
    close = unit.strip().lstrip("\\") in ("degree", "arcminute", "arcsecond")   # 30°: no space
    return number(value) + ("" if close or not written else r"\,") + written


def number(value: str) -> str:
    """6.02e23 -> 6.02 \\times 10^{23}; 3+-0.1 -> 3 \\pm 0.1."""
    value = value.replace("+-", r"\pm ").replace(" ", "")
    found = re.fullmatch(r"([-+]?[\d.,]*)[eE]([-+]?\d+)", value)
    if found:
        mantissa, power = found[1], found[2].lstrip("+")
        return (mantissa + r"\times " if mantissa not in ("", "1") else "") + f"10^{{{power}}}"
    return value


def units(unit: str) -> str:
    r"""\kilo\metre\per\second\squared -> \mathrm{km\,s^{-2}}; letters as they are, m/s ->
    \mathrm{m/s}."""
    unit = unit.strip()
    if not unit.startswith("\\") or not re.fullmatch(r"(?:\\[a-zA-Z]+\s*(?:\{[^{}]*\})?\s*)+", unit):
        return rf"\mathrm{{{unit}}}" if unit else ""
    parts: list[tuple[str, int]] = []                      # (the unit's letters, its power)
    prefix, per, power_next = "", False, 1
    for found in re.finditer(r"\\([a-zA-Z]+)\s*(?:\{([^{}]*)\})?", unit):
        name, argument = found[1], found[2]
        if name in CLOSE:
            parts.append((CLOSE[name], 0))
        elif name in PREFIXES:
            prefix += PREFIXES[name]
        elif name == "per":
            per = True
        elif name in ("square", "cubic"):                  # \square\metre: before the unit
            power_next = POWERS[name]
        elif name in ("squared", "cubed", "tothe", "raiseto") and parts:   # after the unit
            letters, power = parts[-1]
            times = POWERS.get(name) or int(argument or 1)
            parts[-1] = (letters, power * times)
        elif name in UNITS:
            parts.append((prefix + UNITS[name], power_next * (-1 if per else 1)))
            prefix, per, power_next = "", False, 1
        else:                                              # a unit it doesn't know: its name
            parts.append((prefix + name, power_next * (-1 if per else 1)))
            prefix, per, power_next = "", False, 1
    written = []
    for letters, power in parts:
        if power == 0:                                     # ° ′ %: as they are
            written.append(letters)
        else:
            letters = letters if letters in WRITTEN else rf"\mathrm{{{letters}}}"
            written.append(letters + (f"^{{{power}}}" if power != 1 else ""))
    return r"\,".join(written)
