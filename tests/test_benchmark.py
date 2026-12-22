"""The benchmark (tools/benchmark.py): how it scores LaTeX, and how it times a note."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class BenchmarkTest(unittest.TestCase):

    def setUp(self):
        sys.path.insert(0, str(ROOT / "tools"))
        self.addCleanup(sys.path.remove, str(ROOT / "tools"))
        import benchmark
        import benchmark_cases
        self.benchmark, self.cases = benchmark, benchmark_cases

    def test_the_lists(self):
        self.assertEqual(len(self.cases.FORMULAS), len(set(self.cases.FORMULAS)))
        self.assertGreater(len(self.cases.FORMULAS), 200)
        self.assertTrue(all(len(pair) == 2 for pair in self.cases.SAME + self.cases.DIFFERENT))
        self.assertTrue(all(r"\begin{" in note or r"\newtheorem" in note
                            for note in self.cases.ENVIRONMENTS.values()))

    def test_a_formula_passes_or_says_what_is_wrong(self):
        self.assertEqual(self.benchmark.formula_problems(r"\frac{a}{b} + \text{at 20 °C}"), [])
        self.assertEqual(self.benchmark.formula_problems(r"D: \tag{1} a = b"), [])
        self.assertEqual(self.benchmark.formula_problems(r"\frac{a}{"), ["not drawn on its own line",
                                                                         "not drawn in a sentence"])

    def test_two_formulas_look_the_same_or_not(self):
        self.assertTrue(self.benchmark.same_picture(r"\le", r"\leq"))
        self.assertFalse(self.benchmark.same_picture("x", "y"))
        self.assertIsNone(self.benchmark.same_picture(r"\frac{a}{", "x"))

    def test_commands_left_showing_in_the_words(self):
        shown = self.benchmark.shown_commands
        self.assertEqual(shown(r"\textbf{bold} and $\alpha$ and `\code`"), [])
        self.assertEqual(shown(r"\rotatebox{90} words"), [r"\rotatebox"])

    def test_what_stopped_working_is_found(self):
        now = {"words": {"a": r"\x", "b": ""}}
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            broken = self.benchmark.report_latex(now, {"words": {"a": "", "b": r"\y"}})
        self.assertEqual(broken, ["words: a"])
        self.assertIn("Working now", printed.getvalue())

    def test_a_note_is_timed(self):
        with tempfile.TemporaryDirectory() as folder:
            note = Path(folder) / "Note.md"
            note.write_text("# Note\n\nA formula $x^2$.\n\n$$\n\\frac{1}{2}\n$$\n", encoding="utf-8")
            (Path(folder) / "cache").mkdir()
            first = self.benchmark.time_note(note, Path(folder) / "cache", first=True)
            again = self.benchmark.time_note(note, Path(folder) / "cache", first=False)
        self.assertEqual(list(first), ["first PDF"])
        self.assertEqual(sorted(again), ["LaTeX file", "PDF", "preview", "web page"])
        self.assertTrue(all(seconds > 0 for seconds in [*first.values(), *again.values()]))


if __name__ == "__main__":
    unittest.main()
