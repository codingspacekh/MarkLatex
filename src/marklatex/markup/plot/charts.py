"""Where a probability tree's branches go, and the chance of each outcome at its end."""
from dataclasses import dataclass
from fractions import Fraction

from marklatex.markup.plot.parts import Branch

Point = tuple[float, float]

LEVEL = 3.0                                                # across: from one column of a tree to the next
GAP = 1.0                                                  # up: between two outcomes at the end


@dataclass
class Placed:
    """One branch of a tree, placed: from start to at, with its name at its end."""
    name: str
    chance: str
    start: Point
    at: Point
    path: list[str]                                        # the names on the way here: A, B
    chances: list[str]                                     # and their chances: 0.3, 0.6
    last: bool                                             # no branches after it: an outcome


def placed(tree: list[Branch]) -> list[Placed]:
    """The branches of a tree, left to right: the outcomes at the end one under the
    other, each branch in the middle of the ones after it, and the start at (0, y)."""
    out: list[Placed] = []
    count = [0]                                            # outcomes placed so far

    def place(branches: list[Branch], depth: int, path: list[str], chances: list[str]) -> float:
        """Places the branches (and all after them); the middle of their ends, up."""
        firsts, heights = [], []
        for branch in branches:
            firsts.append(len(out))
            mine = Placed(branch.name, branch.chance, (0, 0), (0, 0), [*path, branch.name],
                          [*chances, branch.chance], not branch.after)
            out.append(mine)
            if branch.after:
                y = place(branch.after, depth + 1, mine.path, mine.chances)
            else:
                y = -count[0] * GAP
                count[0] += 1
            mine.at = (depth * LEVEL, y)
            heights.append(y)
        middle = sum(heights) / len(heights)
        for first in firsts:
            out[first].start = ((depth - 1) * LEVEL, middle)
        return middle

    place(tree, 1, [], [])
    return out


def product(chances: list[str]) -> str:
    """The chance of an outcome: its branches' chances times each other. 0.3 and 0.6
    -> "0.18"; 1/3 and 1/2 -> "1/6"; with a letter in one (p) -> "p × 0.6"."""
    try:
        found = Fraction(1)
        for chance in chances:
            found *= Fraction(chance.replace("−", "-").replace(" ", ""))
    except (ValueError, ZeroDivisionError):
        return " × ".join(chances)
    if any("/" in chance for chance in chances):
        return str(found)
    return f"{float(found):.6g}"


def outcome(branch: Placed) -> str:
    """What goes after an outcome, with products: P(A ∩ B) = 0.18."""
    return f"P({' ∩ '.join(branch.path)}) = {product(branch.chances)}"
