"""Where an English word may be broken between two lines, as TeX finds it: Liang's
patterns (assets/words/hyph-en-us.tex, the ones LaTeX uses for English).

    places("hyphenation")  ->  [2, 6]       hy-phen-ation

Each pattern is letters with numbers between them: "hy3ph" says the place between y
and p gets 3. Every pattern found in the word (with a dot for each end) gives its
places numbers, the biggest wins, and an odd number means a break may go there. TeX's
own rules are kept: at least 2 letters before a break and 3 after it.
"""
import re
from functools import cache

from marklatex.assets import WORDS

PATTERNS_FILE = WORDS / "hyph-en-us.tex"
LEFT, RIGHT = 2, 3                      # letters before a break, and after it, at least
WORD = re.compile(r"[A-Za-z]+")


@cache
def tables() -> tuple[dict[str, list[int]], dict[str, list[int]]]:
    """The patterns (letters -> the numbers between them) and the words written out
    whole (\\hyphenation{as-so-ciate}: the word -> its places)."""
    try:
        text = PATTERNS_FILE.read_text(encoding="utf-8")
    except OSError:
        return {}, {}
    text = re.sub(r"%.*", "", text)
    patterns: dict[str, list[int]] = {}
    found = re.search(r"\\patterns\s*\{(.*?)\}", text, re.DOTALL)
    for pattern in found[1].split() if found else []:
        letters = re.sub(r"\d", "", pattern)
        numbers = [0] * (len(letters) + 1)
        at = 0
        for sign in pattern:
            if sign.isdigit():
                numbers[at] = int(sign)
            else:
                at += 1
        patterns[letters] = numbers
    exceptions: dict[str, list[int]] = {}
    found = re.search(r"\\hyphenation\s*\{(.*?)\}", text, re.DOTALL)
    for written in found[1].split() if found else []:
        parts = written.split("-")
        places, at = [], 0
        for part in parts[:-1]:
            at += len(part)
            places.append(at)
        exceptions[written.replace("-", "")] = places
    return patterns, exceptions


@cache
def places(word: str) -> tuple[int, ...]:
    """Where the word may be broken: after this many letters. Only plain words of
    English letters; anything else (or a word shorter than 5 letters) gets none."""
    if len(word) < LEFT + RIGHT or not WORD.fullmatch(word):
        return ()
    patterns, exceptions = tables()
    lower = word.lower()
    if lower in exceptions:
        return tuple(exceptions[lower])
    dotted = f".{lower}."
    numbers = [0] * (len(dotted) + 1)
    for start in range(len(dotted)):
        for end in range(start + 1, len(dotted) + 1):
            found = patterns.get(dotted[start:end])
            if found:
                for offset, number in enumerate(found):
                    numbers[start + offset] = max(numbers[start + offset], number)
    # numbers[i + 1] is the place after the word's i-th letter (dotted has a dot first)
    return tuple(i for i in range(LEFT, len(word) - RIGHT + 1) if numbers[i + 1] % 2)


def hyphenated(word: str) -> str:
    """ "hyphenation" -> "hy-phen-ation" (to see the places)."""
    cuts = [0, *places(word), len(word)]
    return "-".join(word[a:b] for a, b in zip(cuts, cuts[1:], strict=False))
