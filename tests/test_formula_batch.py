"""A note's formulas drawn ahead by helpers (formula_batch.py), for a quicker first PDF."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from marklatex.exporters.pdf.exporter import formula_requests
from marklatex.markup import formula, formula_batch
from marklatex.markup.parser import parse

FORMULAS = [(rf"x^{{{n}}} + \frac{{{n}}}{{y}}", 11.76, 300, False) for n in range(12)]


class BatchTest(unittest.TestCase):

    def setUp(self):
        made = tempfile.TemporaryDirectory()
        self.addCleanup(made.cleanup)
        self.folder = Path(made.name)
        saved = formula.CACHE["folder"]
        self.addCleanup(formula.CACHE.__setitem__, "folder", saved)
        formula.CACHE["folder"] = self.folder

    def test_a_helper_draws_what_it_reads_into_the_cache(self):
        args, environment = formula_batch.command(self.folder)
        lines = "".join(f'["{latex.replace(chr(92), chr(92) * 2)}", {size}, {dpi}, false]\n'
                        for latex, size, dpi, _ in FORMULAS[:3]) + "not json\n"
        subprocess.run(args, input=lines.encode(), env=environment, check=True, timeout=120)
        self.assertTrue(all(formula.is_cached(*request) for request in FORMULAS[:3]))
        self.assertFalse(formula.is_cached(*FORMULAS[3]))

    def test_many_formulas_are_shared_among_helpers(self):
        with mock.patch.multiple(formula_batch, ENOUGH=4, PER_HELPER=2), \
                mock.patch("os.cpu_count", return_value=8):
            self.assertEqual(formula_batch.draw_ahead(FORMULAS + FORMULAS), 4)    # each drawn once
        self.assertEqual(formula_batch.to_draw(FORMULAS), [])
        self.assertEqual(len(list(self.folder.glob("*.png"))), len(FORMULAS))
        drawn = formula.draw(*FORMULAS[0][:2], "#000000", dpi=300)
        self.assertIsNotNone(drawn)

    def test_a_few_formulas_or_no_cache_folder_no_helpers(self):
        self.assertEqual(formula_batch.helpers(formula_batch.ENOUGH - 1), 0)
        with mock.patch("os.cpu_count", return_value=1):
            self.assertEqual(formula_batch.helpers(10_000), 0)
        self.assertEqual(formula_batch.draw_ahead(FORMULAS), 0)                    # too few
        formula.CACHE["folder"] = None
        self.assertEqual(formula_batch.draw_ahead(FORMULAS * 100), 0)

    def test_the_pdf_asks_for_its_formulas_at_its_sizes(self):
        blocks = parse("A $x$ here.\n\n- $y$\n\n$$z$$\n\n| a |\n|---|\n| $t$ |\n\n# Not $h$\n")
        found = formula_requests(blocks, 1.12)
        self.assertEqual([(latex, round(size, 2), display) for latex, size, _, display in found],
                         [("x", 12.88, False), ("y", 12.88, False), ("z", 14.43, True),
                          ("t", 11.76, False)])                    # (a table's words are smaller)


if __name__ == "__main__":
    unittest.main()
