"""Little formulas in a drawing, like 3 (1 - exp(-x / 2)) or 5 pi/2: turned into
Python, checked to use only numbers, x and maths functions, then worked out."""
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
def compiled(text: str):  # type: ignore[no-untyped-def]
    """The formula, checked and ready to work out. Only the safe parts of Python
    (ALLOWED) and our own functions and names can be in it."""
    source = python_formula(text)
    try:
        tree = ast.parse(source, mode="eval")
    except SyntaxError:
        raise PlotError(f"can't read the formula {text!r}") from None
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED):
            raise PlotError(f"can't use {type(node).__name__} in {text!r}")
        if isinstance(node, ast.Name) and node.id not in {*FUNCTIONS, *NAMES, "x"}:
            raise PlotError(f"don't know {node.id!r} in {text!r}")
        if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS):
            raise PlotError(f"can't call that in {text!r}")
    return compile(tree, "<plot>", "eval")


def value(text: str, x: float = 0.0) -> float:
    """Work out a formula, for one x: value("3 pi / 2"), value("x^2", 3)."""
    try:
        result = eval(compiled(text), {"__builtins__": {}}, {**FUNCTIONS, **NAMES, "x": x})
    except (ArithmeticError, ValueError, TypeError) as problem:
        if isinstance(problem, PlotError):
            raise
        return math.nan                                   # sqrt(-1), 1/0: no point here
    return float(result)
