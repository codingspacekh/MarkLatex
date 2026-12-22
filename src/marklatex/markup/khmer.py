"""Khmer text: finding it, and where a line of it may break.

Khmer writes no spaces between words; a space ends a phrase. So a line can't wait for
a space to break, or a long phrase would run off the page. A line breaks between two
words instead, which needs a dictionary: ICU's list of Khmer words, the one browsers
use (assets/words). Words that aren't in it, like names, may break between two
syllables. A zero-width space (U+200B) is a place to break too, if a writer wants one.

A syllable is a consonant (or a vowel that stands alone) with the marks that belong
to it: the ្ sign and the consonant it puts under it ("subscript"), vowel signs, and
other signs. A break never goes between those, or the letters would fall apart.
"""
import gzip
import re
from functools import cache, lru_cache

from marklatex.assets import WORDS

KHMER_LETTER = r"[\u1780-\u17ff\u19e0-\u19ff]"           # Khmer letters, and Khmer symbols
KHMER = re.compile(KHMER_LETTER)
KHMER_RUN = re.compile(r"[\u1780-\u17ff\u19e0-\u19ff\u200b]+")                 # Khmer, no spaces
KHMER_PHRASE = re.compile(rf"{KHMER_LETTER}(?:[\u1780-\u17ff\u19e0-\u19ff\u200b ]*{KHMER_LETTER})?")
#                                     ... and Khmer words with spaces between them, as one piece
COENG = "\u17d2"                                        # ្ : the next consonant goes under
KILLER = "\u17cb"                                       # ់ : the consonant ends a syllable
ZERO_WIDTH_SPACE = "\u200b"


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


WORD_LIST = WORDS / "khmer-words.txt.gz"
SCHOOL_WORDS = WORDS / "khmer-school-words.txt"         # maths and science words it hasn't got
NOT_LETTERS = re.compile(r"^[^\u1780-\u17d3\u17dd]+|[^\u1780-\u17d3\u17dd]+$")   # ( ) ។ ៗ 1 2 ... at its ends


@cache
def dictionary() -> tuple[frozenset[str], int]:
    """The Khmer words, and the most clusters one has. Empty if the list is missing."""
    try:
        text = gzip.decompress(WORD_LIST.read_bytes()).decode("utf-8")
    except (OSError, EOFError, UnicodeDecodeError):
        return frozenset(), 0
    try:
        text += "\n" + SCHOOL_WORDS.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        pass
    lines = (line.strip() for line in text.splitlines() if not line.lstrip().startswith("#"))   # (# notes)
    found = frozenset(line for line in lines if line)
    return found, most_clusters(found)


def most_clusters(words) -> int:
    """The most clusters a word has. A word has no more clusters than letters, so the
    longest words are tried first, and once a word is shorter than the best count so
    far, no word after it can beat it: a few words are cut, not 80,000 (0.5 s)."""
    best = 0
    for word in sorted(words, key=len, reverse=True):
        if len(word) <= best:
            break
        best = max(best, len(clusters(word)))
    return best


def is_word(text: str) -> bool:
    """True for a Khmer word in the dictionary: "ចូល", or "(ចូល)" with its brackets."""
    return NOT_LETTERS.sub("", text) in dictionary()[0]


def word_breaks(text: str) -> list[str]:
    """The text cut where a line may break: between words, and after zero-width spaces.
        "សន្លឹកសង្ខេបរូបវិទ្យា" -> ["សន្លឹក", "សង្ខេប", "រូបវិទ្យា"]
    It picks the cut with the fewest letters left over that aren't in a word, then
    the fewest words (longer words are more likely right: ICU does the same). Letters
    left over, like a name, may still break between their syllables."""
    return list(cut_words(text))


@lru_cache(maxsize=4096)                 # the preview and the PDF cut the same words often
def cut_words(text: str) -> tuple[str, ...]:
    parts: list[str] = []
    for piece in re.split(f"(?<={ZERO_WIDTH_SPACE})", text):
        parts += words_in(piece)
    return tuple(part for part in parts if part)       # (a tuple: a kept answer can't be changed)


def words_in(text: str) -> list[str]:
    found = clusters(text)
    longest = dictionary()[1]
    if not longest or not has_khmer(text):
        return syllables(text)
    # best[i]: the best cut of the first i clusters, as (left-over clusters, words,
    # where its last piece starts, whether that piece is a word). Each keeps only its
    # last piece, not all of them: following "where it starts" back finds the rest.
    best: list[tuple[int, int, int, bool]] = [(0, 0, 0, False)]
    for end in range(1, len(found) + 1):
        left, count = best[end - 1][:2]                    # one cluster that isn't in a word
        choice = (left + 1, count + 1, end - 1, False)
        for start in range(max(0, end - longest), end):
            piece = "".join(found[start:end])
            if is_word(piece) or not NOT_LETTERS.sub("", piece):   # a word, or just ( or ។
                left, count = best[start][:2]
                if (left, count + 1) < choice[:2]:
                    choice = (left, count + 1, start, True)
        best.append(choice)
    cuts, end = [], len(found)
    while end > 0:                                         # the pieces, from the last back
        cuts.append((end, best[end][3]))
        end = best[end][2]
    parts, start, loose = [], 0, ""
    for end, known in reversed(cuts):
        piece = "".join(found[start:end])
        if known:
            if loose:                                      # letters that aren't a word: by syllables
                parts += syllables(loose)
                loose = ""
            if parts and not NOT_LETTERS.sub("", piece):   # ) or ។ goes with the word before it
                parts[-1] += piece
            else:
                parts.append(piece)
        else:
            loose += piece
        start = end
    return parts + (syllables(loose) if loose else [])
