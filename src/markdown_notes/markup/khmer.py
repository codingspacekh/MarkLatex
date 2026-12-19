"""Khmer text: finding it, and where a line of it may break.

Khmer writes no spaces between words; a space ends a phrase. So a line can't wait for
a space to break, or a long phrase would run off the page. Finding the words needs a
dictionary, so here a line may break between two syllables instead, the way many
programs do it. A writer who wants it to break between words only can put a
zero-width space (U+200B) between them: a line breaks there first.

A syllable is a consonant (or a vowel that stands alone) with the marks that belong
to it: the ្ sign and the consonant it puts under it ("subscript"), vowel signs, and
other signs. A break never goes between those, or the letters would fall apart.
"""
import re
from pathlib import Path

KHMER = re.compile(r"[\u1780-\u17ff\u19e0-\u19ff]")    # Khmer letters, and Khmer symbols
COENG = "\u17d2"                                        # ្ : the next consonant goes under
KILLER = "\u17cb"                                       # ់ : the consonant ends a syllable
ZERO_WIDTH_SPACE = "\u200b"
FONT_FAMILY = "Kantumruy Pro"                           # our font for Khmer (assets/fonts)
FONT_FOLDER = Path(__file__).resolve().parent.parent / "assets" / "fonts"


def font_file(bold: bool = False) -> Path:
    return FONT_FOLDER / ("KantumruyPro-Bold.ttf" if bold else "KantumruyPro-Regular.ttf")


def has_khmer(text: str) -> bool:
    return KHMER.search(text) is not None


def starts_syllable(text: str, i: int) -> bool:
    """True if a new syllable starts at text[i]: a consonant or a vowel that stands
    alone (U+1780 to U+17B3), not put under the letter before it by ្."""
    return "\u1780" <= text[i] <= "\u17b3" and i > 0 and text[i - 1] != COENG


def has_vowel(cluster: str) -> bool:
    """True if the letters have a vowel sign (ា ិ ុ េ ំ ះ ...). A consonant without
    one, or with ់ (which takes its vowel away), may end the syllable before it."""
    return any("\u17b6" <= letter <= "\u17c8" for letter in cluster)


def clusters(word: str) -> list[str]:
    """The word cut before every consonant that isn't under another one."""
    parts: list[str] = []
    start = 0
    for i in range(1, len(word)):
        if starts_syllable(word, i):
            parts.append(word[start:i])
            start = i
    parts.append(word[start:])
    return parts


def syllables(word: str) -> list[str]:
    """The word cut where a line may break: between Khmer syllables, and after
    zero-width spaces.
        "សន្លឹកសង្ខេប" -> ["សន្លឹក", "សង្ខេប"]      "Hello" -> ["Hello"]
    Without a dictionary some breaks still fall inside a word, but never inside a
    syllable, and a final consonant never starts a line."""
    parts: list[str] = []
    for piece in re.split(f"(?<={ZERO_WIDTH_SPACE})", word):
        found = clusters(piece)
        joined: list[str] = []
        for i, cluster in enumerate(found):
            after = found[i + 1] if i + 1 < len(found) else ""
            last = joined[-1] if joined else ""
            if not last or KHMER.match(cluster) is None or KHMER.search(last[-1]) is None:
                if last and not last.endswith(ZERO_WIDTH_SPACE):
                    joined[-1] += cluster              # not Khmer: stays with what is next to it
                else:
                    joined.append(cluster)
            elif KILLER in cluster:
                joined[-1] += cluster                  # ប់ in សម្រាប់: a final, for sure
            elif KILLER in last:
                joined.append(cluster)                 # after a final: a new syllable
            elif not has_vowel(last):
                joined[-1] += cluster                  # ស + ង្ខេ, ប្រ + ឡ: the syllable goes on
            elif not has_vowel(cluster) and COENG not in after:
                joined[-1] += cluster                  # ក after សន្លឹ: its final consonant
            else:
                joined.append(cluster)
        parts += joined
    return [part for part in parts if part]
