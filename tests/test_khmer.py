"""Notes in Khmer: where a line may break, and the Kantumruy Pro font in the PDF and
the web page."""
import tempfile
import unittest
from pathlib import Path

from marklatex.exporters import EXPORTERS
from marklatex.markup.khmer import (
    COENG,
    ZERO_WIDTH_SPACE,
    clusters,
    has_khmer,
    most_clusters,
    syllables,
    word_breaks,
)

try:
    import pymupdf
except ImportError:                                    # only needed to read the PDF back
    pymupdf = None

PHRASE = "សន្លឹកសង្ខេបរូបវិទ្យាសម្រាប់ប្រឡងសិស្សពូកែថ្នាក់ជាតិ"   # no spaces, as Khmer is written


class SyllableTest(unittest.TestCase):
    def test_finds_khmer(self):
        self.assertTrue(has_khmer("ចរន្ត I"))
        self.assertFalse(has_khmer("current I"))

    def test_a_stacked_consonant_stays_with_its_syllable(self):
        self.assertEqual(syllables("ស្ត្រី"), ["ស្ត្រី"])

    def test_a_final_consonant_stays_with_its_syllable(self):
        self.assertEqual(syllables("សន្លឹកសង្ខេប"), ["សន្លឹក", "សង្ខេប"])
        self.assertEqual(syllables("ថ្នាក់ជាតិ"), ["ថ្នាក់", "ជា", "តិ"])

    def test_never_breaks_inside_a_syllable(self):
        for part in syllables(PHRASE):
            self.assertFalse("\u17b6" <= part[0] <= "\u17d3")   # no vowel sign or ្ starts a part
            self.assertNotEqual(part[-1], COENG)
        self.assertEqual("".join(syllables(PHRASE)), PHRASE)

    def test_a_zero_width_space_is_a_break(self):
        self.assertEqual(syllables(f"ចរន្ត{ZERO_WIDTH_SPACE}ឆ្លាស់"), [f"ចរន្ត{ZERO_WIDTH_SPACE}", "ឆ្លាស់"])

    def test_other_words_stay_whole(self):
        self.assertEqual(syllables("Kirchhoff៖"), ["Kirchhoff៖"])


class WordBreakTest(unittest.TestCase):
    """A line breaks between dictionary words, not inside them."""

    def test_words(self):
        self.assertEqual(word_breaks(PHRASE), ["សន្លឹក", "សង្ខេប", "រូបវិទ្យា", "សម្រាប់", "ប្រឡង", "សិស្ស",
                                               "ពូកែ", "ថ្នាក់", "ជាតិ"])
        self.assertEqual(word_breaks("ដោះស្រាយក្នុងសំណុំចំនួនកុំផ្លិច"),
                         ["ដោះស្រាយ", "ក្នុង", "សំណុំ", "ចំនួន", "កុំផ្លិច"])

    def test_marks_stay_with_their_word(self):
        self.assertEqual(word_breaks("(ចូល)។"), ["(ចូល)។"])
        self.assertEqual(word_breaks("សមីការ៖"), ["សមីការ៖"])

    def test_nothing_is_lost(self):
        text = f"ចរន្ត{ZERO_WIDTH_SPACE}ឆ្លាស់Kirchhoffគេបាន"
        self.assertEqual("".join(word_breaks(text)), text)
        self.assertEqual(word_breaks("Hello"), ["Hello"])

    def test_a_word_not_in_the_list_breaks_by_syllables(self):
        parts = word_breaks("ក្រុមហ៊ុនស៊ីសុវត្ថិឡាង")              # a made-up name at the end
        self.assertEqual("".join(parts), "ក្រុមហ៊ុនស៊ីសុវត្ថិឡាង")
        self.assertGreater(len(parts), 2)


class MostClustersTest(unittest.TestCase):
    def test_same_as_counting_every_word(self):
        words = ["ក", "សន្លឹក", "សង្ខេប", "រូបវិទ្យា", "abcdefghijklmnop", "ប្រឡងសញ្ញាបត្រ"]
        self.assertEqual(most_clusters(words), max(len(clusters(word)) for word in words))
        self.assertEqual(most_clusters([]), 0)


class WebPageTest(unittest.TestCase):
    def page(self, text: str) -> str:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "note.html"
            EXPORTERS["html"].export("Note", text, folder, path)
            return path.read_text(encoding="utf-8")

    def test_a_khmer_note_says_so(self):
        page = self.page("ចរន្តអគ្គិសនី")
        self.assertIn('<html lang="km">', page)
        self.assertIn("kantumruy-pro", page)

    def test_other_notes_stay_english(self):
        self.assertIn('<html lang="en">', self.page("Electric current"))


@unittest.skipIf(pymupdf is None, "pymupdf isn't installed")
class PdfTest(unittest.TestCase):
    def export(self, text: str) -> "pymupdf.Document":
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "note.pdf"
        EXPORTERS["pdf"].export("Note", text, folder.name, path)
        return pymupdf.open(stream=Path(path).read_bytes())

    def fonts(self, document: "pymupdf.Document") -> str:
        return " ".join(font[3] for page in document for font in page.get_fonts())

    def test_a_khmer_note_is_in_kantumruy_pro(self):
        self.assertIn("KantumruyPro", self.fonts(self.export("# ចំណងជើង\n\nចរន្តអគ្គិសនី")))

    def test_khmer_in_code_is_shown(self):
        """The code font has no Khmer letters: they are written in the text's font."""
        document = self.export("Number the parts with `ក.` and `១.`")
        self.assertIn("ក.", document[0].get_text())
        self.assertIn("KantumruyPro", self.fonts(document))

    def test_other_notes_keep_their_fonts(self):
        fonts = self.fonts(self.export("# Title\n\nElectric current"))
        self.assertNotIn("Kantumruy", fonts)
        self.assertIn("SourceSans3", fonts)

    def test_khmer_in_a_quote_is_not_slanted(self):
        fonts = self.fonts(self.export("> ចរន្តអគ្គិសនី *ចរន្ត*"))
        self.assertIn("KantumruyPro", fonts)
        self.assertNotIn("Italic", fonts)

    def test_a_long_khmer_phrase_breaks_inside_the_page(self):
        page = self.export(" ".join([PHRASE] * 6))[0]
        lines = {round(word[1]) for word in page.get_text("words")}
        self.assertGreater(len(lines), 2)                  # it went on to more lines
        words = page.get_text("words")
        left, right = min(word[0] for word in words), max(word[2] for word in words)
        self.assertLessEqual(right, page.rect.width - left + 1)   # and none ran into the margin


class PhantomTest(unittest.TestCase):
    """\\phantom{\\text{គេមាន}} lines a row up under a Khmer word: it becomes a space as wide
    as the word, since mathtext can't measure Khmer."""

    def test_khmer_in_a_phantom_becomes_a_space(self):
        from marklatex.markup.formulas.formula import hidden_khmer
        latex = hidden_khmer(r"&\text{គេមាន } x \\ &\phantom{\text{គេមាន }} y")
        self.assertIn(r"&\text{គេមាន } x", latex)                 # the word that is drawn stays
        self.assertRegex(latex, r"\\phantom\{\\hspace\{[1-9][0-9.]*\}\} y")

    def test_other_phantoms_are_left_alone(self):
        from marklatex.markup.formulas.formula import hidden_khmer
        self.assertEqual(hidden_khmer(r"\phantom{x^{2}} y"), r"\phantom{x^{2}} y")
        self.assertEqual(hidden_khmer(r"\text{ក} \phantom{\{x\}}"), r"\text{ក} \phantom{\{x\}}")


if __name__ == "__main__":
    unittest.main()
