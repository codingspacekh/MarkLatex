"""Chemical equations, \\ce{...} (markup/formulas/chemistry.py), and arrows with words over
them, \\xrightarrow{...}: in every part of the app."""
import unittest

from marklatex.exporters.html_renderer import to_html
from marklatex.markup.formulas import formula
from marklatex.markup.formulas.chemistry import chemistry_latex
from marklatex.markup.parser import parse, parse_inline


def ce(text):
    return chemistry_latex(r"\ce{" + text + "}")[1:-1]          # without the { } around it


class ChemistryTest(unittest.TestCase):

    def test_numbers_after_an_element_or_bracket_go_down(self):
        self.assertEqual(ce("Fe2(SO4)3"), r"\mathrm{Fe}_{2}(\mathrm{S}\mathrm{O}_{4})_{3}")

    def test_a_number_in_front_stays(self):
        self.assertEqual(ce("2H2O"), r"2\mathrm{H}_{2}\mathrm{O}")
        self.assertEqual(ce("1/2O2"), r"\frac{1}{2}\mathrm{O}_{2}")

    def test_charges_go_up(self):
        self.assertEqual(ce("Ag+"), r"\mathrm{Ag}^{+}")
        self.assertEqual(ce("SO4^2-"), r"\mathrm{S}\mathrm{O}_{4}^{2-}")
        self.assertEqual(ce("Fe^{3+}"), r"\mathrm{Fe}^{3+}")
        self.assertEqual(ce("e-"), r"\mathrm{e}^{-}")

    def test_plus_states_and_arrows(self):
        self.assertEqual(ce("Ag+ (aq) + Cl- (aq) -> AgCl v"),
                         r"\mathrm{Ag}^{+}\,\mathrm{(aq)} + \mathrm{Cl}^{-}\,\mathrm{(aq)} \rightarrow "
                         r"\mathrm{Ag}\mathrm{Cl}\,\downarrow")
        self.assertIn(r"\rightleftharpoons", ce("N2 + 3H2 <=> 2NH3"))
        self.assertIn(r"\uparrow", ce("CO2 ^"))

    def test_a_state_joined_on_is_still_a_state(self):
        """As in mhchem: Ag+(aq) is Ag+ and (aq), the same as with a space."""
        self.assertEqual(ce("Ag+(aq)"), ce("Ag+ (aq)"))
        self.assertEqual(ce("Ag+(aq)"), r"\mathrm{Ag}^{+}\,\mathrm{(aq)}")
        self.assertEqual(ce("NaCl(aq)"), r"\mathrm{Na}\mathrm{Cl}\,\mathrm{(aq)}")
        self.assertEqual(ce("Cu^{2+}(aq)"), r"\mathrm{Cu}^{2+}\,\mathrm{(aq)}")
        self.assertEqual(ce("Ca(OH)2(s)"), r"\mathrm{Ca}(\mathrm{O}\mathrm{H})_{2}\,\mathrm{(s)}")
        self.assertEqual(ce("Fe2(SO4)3"), r"\mathrm{Fe}_{2}(\mathrm{S}\mathrm{O}_{4})_{3}")   # not a state

    def test_words_over_and_under_an_arrow(self):
        self.assertEqual(ce("A ->[heat][Fe] B"),
                         r"\mathrm{A} \xrightarrow[\mathrm{Fe}]{\mathrm{heat}} \mathrm{B}")
        self.assertIn(r"\xrightarrow{\mathrm{Mn}\mathrm{O}_{2}}", ce("H2O2 ->[MnO2] H2O"))

    def test_hydrates_and_isotopes(self):
        self.assertEqual(ce("CuSO4*5H2O"),
                         r"\mathrm{Cu}\mathrm{S}\mathrm{O}_{4}\cdot 5\mathrm{H}_{2}\mathrm{O}")
        self.assertEqual(ce("^{14}_{6}C"), r"{}^{14}_{6}\mathrm{C}")

    def test_the_rest_of_the_formula_stays(self):
        self.assertEqual(chemistry_latex(r"x + \ce{H2} = y"), r"x + {\mathrm{H}_{2}} = y")
        self.assertEqual(chemistry_latex(r"\frac{1}{2}"), r"\frac{1}{2}")


class EverywhereTest(unittest.TestCase):
    def setUp(self):
        formula.use_cache_folder(None)

    def test_drawn_for_the_preview_and_pdf(self):
        for latex in (r"\ce{2H2O2 ->[MnO2] 2H2O + O2 ^}", r"\ce{N2 + 3H2 <=> 2NH3}",
                      r"\ce{^{14}_{6}C -> ^{14}_{7}N + e-}", r"a \xrightarrow[below]{over} b",
                      r"x \xleftarrow{f} y"):
            with self.subTest(latex=latex):
                self.assertIsNotNone(formula.draw(latex, 12, "#000000"))

    def test_a_long_arrow_reaches_across_its_words(self):
        short = formula.draw(r"a \xrightarrow{x} b", 12, "#000000")
        long = formula.draw(r"a \xrightarrow{\mathrm{heat\ to\ 450\ degrees}} b", 12, "#000000")
        self.assertGreater(long.width, short.width + 40)

    def test_the_web_page_and_latex_get_plain_latex(self):
        self.assertIn(r"\mathrm{O}_{2}", to_html(r"$\ce{O2}$"))
        self.assertNotIn(r"\ce", to_html(r"$\ce{O2}$"))
        self.assertEqual(parse_inline(r"$\ce{O2}$")[0].text, r"{\mathrm{O}_{2}}")
        self.assertEqual(parse("$$\n\\ce{O2}\n$$")[0].text, r"{\mathrm{O}_{2}}")


if __name__ == "__main__":
    unittest.main()
