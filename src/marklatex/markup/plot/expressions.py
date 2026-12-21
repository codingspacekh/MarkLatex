"""Little formulas in a drawing, like 3 (1 - exp(-x / 2)) or 5 pi/2: turned into
Python, checked to use only numbers, x (or t, θ, y) and maths functions, then worked
out: for one x, or for a whole grid of x and y at once (a region, x^2 + y^2 <= 4)."""
import ast
import math
import re
from functools import lru_cache

# ---------------------------------------------------------------- formulas for curves

FUNCTIONS = {
    "sin": math.sin, "cos": math.cos, "tan": math.tan, "asin": math.asin, "acos": math.acos,
    "atan": math.atan, "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh,
    "sqrt": math.sqrt, "cbrt": lambda v: math.copysign(abs(v) ** (1 / 3), v),
    "exp": math.exp, "ln": math.log, "log": math.log10, "log10": math.log10,
    "abs": abs, "max": max, "min": min, "floor": math.floor, "sign": lambda v: (v > 0) - (v < 0),
}


NAMES = {"pi": math.pi, "e": math.e, "deg": math.pi / 180}     # 40° is 40 deg: in radians


KEYWORDS = {"if", "else", "and", "or", "not"}


VARIABLES = {"x", "y", "t", "theta"}       # x, and t or θ along a curve, y in a region


# A function and what it is of, without brackets: "sin 2t" is sin(2t), "cos θ" cos(θ).
BARE_CALL = re.compile(r"\b(" + "|".join(sorted(FUNCTIONS, key=len, reverse=True))
                       + r")\s+(\d*\.?\d+\s*[A-Za-z]\w*|\d*\.?\d+|[A-Za-z]\w*)")


TOKEN = re.compile(r"\s*(\d+\.?\d*(?:e[-+]?\d+)?|\.\d+|[A-Za-z_]\w*|\*\*|[-+*/%^(),<>=!]=?|.)")


# The parts of Python a formula may use: numbers, x, + - * / ^, functions, and "a if b else c".
ALLOWED = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Load, ast.Constant,
           ast.IfExp, ast.Compare, ast.BoolOp, ast.operator, ast.unaryop, ast.cmpop, ast.boolop)


class PlotError(ValueError):
    """A line of the block we can't understand."""


def python_formula(text: str) -> str:
    """Write a formula the way Python wants it: 3 pi -> 3*pi, x^2 -> x**2,
    2 (x - 1) -> 2*(x - 1). Functions keep their brackets: sin(x)."""
    text = text.replace("−", "-").replace("×", "*").replace("·", "*").replace("π", "pi").replace("°", "*deg")
    text = text.replace("θ", " theta ").replace("≤", "<=").replace("≥", ">=")
    text = BARE_CALL.sub(lambda found: f"{found[1]}({found[2]})"
                         if found[2] not in FUNCTIONS and found[2] not in KEYWORDS else found[0], text)
    tokens = [token for token in TOKEN.findall(text) if token.strip()]
    out: list[str] = []
    for token in tokens:
        if out:
            before = out[-1]
            value_before = (before[0].isdigit() or before[0] == "." or before == ")"
                            or (before[0].isalpha() and before not in FUNCTIONS and before not in KEYWORDS))
            value_next = (token[0].isdigit() or token[0] == "." or token == "("
                          or (token[0].isalpha() and token not in KEYWORDS))
            if value_before and value_next:
                out.append("*")                            # side by side means times
        out.append("**" if token == "^" else token)
    return " ".join(out)


@lru_cache(maxsize=1024)
def compiled(text: str, letters: tuple[str, ...] = ("x",)):  # type: ignore[no-untyped-def]
    """The formula, checked and ready to work out. Only the safe parts of Python
    (ALLOWED), our own functions and names, and the letters it is of can be in it:
    x for a curve's y = ..., t for a curve of t, x and y for a region ..."""
    source = python_formula(text)
    try:
        tree = ast.parse(source, mode="eval")
    except SyntaxError:
        raise PlotError(f"can't read the formula {text!r}") from None
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED):
            raise PlotError(f"can't use {type(node).__name__} in {text!r}")
        if isinstance(node, ast.Name) and node.id not in {*FUNCTIONS, *NAMES, *letters}:
            raise PlotError(f"don't know {node.id!r} in {text!r}")
        if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS):
            raise PlotError(f"can't call that in {text!r}")
    return compile(tree, "<plot>", "eval")


def value(text: str, x: float = 0.0, **more: float) -> float:
    """Work out a formula, for one x: value("3 pi / 2"), value("x^2", 3); or for t,
    θ (theta) or y: value("cos t", t=1). A letter it isn't given can't be in it."""
    known = {"x": x} | more
    code = compiled(text, tuple(sorted(known)))
    try:
        result = eval(code, {"__builtins__": {}}, {**FUNCTIONS, **NAMES, **known})
    except (ArithmeticError, ValueError, TypeError) as problem:
        if isinstance(problem, PlotError):
            raise
        return math.nan                                   # sqrt(-1), 1/0: no point here
    return float(result)


def letters(text: str) -> set[str]:
    """The variables a formula uses: "x^2 + y^2" -> {"x", "y"}."""
    tree = ast.parse(python_formula(text), mode="eval")
    return {node.id for node in ast.walk(tree) if isinstance(node, ast.Name) and node.id in VARIABLES}


def grid_values(text: str, xs, ys):  # type: ignore[no-untyped-def]
    """The formula at every point of a grid (numpy arrays of x and y), all at once;
    point by point if it can't be worked out that way (it says "if", or 0 < x < 2)."""
    import numpy
    code = compiled(text, ("x", "y"))
    arrays = {"sin": numpy.sin, "cos": numpy.cos, "tan": numpy.tan, "asin": numpy.arcsin,
              "acos": numpy.arccos, "atan": numpy.arctan, "sinh": numpy.sinh, "cosh": numpy.cosh,
              "tanh": numpy.tanh, "sqrt": numpy.sqrt, "cbrt": numpy.cbrt, "exp": numpy.exp,
              "ln": numpy.log, "log": numpy.log10, "log10": numpy.log10, "abs": numpy.abs,
              "max": numpy.maximum, "min": numpy.minimum, "floor": numpy.floor, "sign": numpy.sign}
    try:
        with numpy.errstate(all="ignore"):
            found = eval(code, {"__builtins__": {}}, {**arrays, **NAMES, "x": xs, "y": ys})
        return numpy.broadcast_to(numpy.asarray(found, dtype=float), xs.shape)
    except (ArithmeticError, ValueError, TypeError):
        one = numpy.vectorize(lambda x, y: value(text, x, y=y), otypes=[float])
        return one(xs, ys)
