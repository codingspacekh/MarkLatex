"""How the answers of a ::: grid go into rows: across (A B / C D), as you read, or down each
column (A C / B D) with ::: grid down."""
from typing import TypeVar

C = TypeVar("C")                                        # an answer: its words, or how wide it is


def arrange(cells: list[C], columns: int, blank: C, down: bool = False) -> list[list[C]]:
    """The answers in rows of this many columns, the places left over blank."""
    count = -(-len(cells) // columns)                   # (rows, rounded up)
    padded = cells + [blank] * (count * columns - len(cells))
    if down:
        return [padded[row::count] for row in range(count)]
    return [padded[start:start + columns] for start in range(0, len(padded), columns)]


def in_order(rows: list[list[C]], down: bool = False) -> list[C]:
    """The answers of a grid's rows one after another again (blanks too)."""
    if down:
        return [row[column] for column in range(len(rows[0]) if rows else 0) for row in rows]
    return [cell for row in rows for cell in row]
