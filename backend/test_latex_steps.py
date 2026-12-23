import unittest

from latex_steps import latex_to_sympy_str
from validation_engine import validate_steps


class LatexStepsTest(unittest.TestCase):
    def test_equations(self):
        self.assertEqual(latex_to_sympy_str(r"P(A)=\frac{4}{52}=\frac{1}{13}"), "P(A)=4/52=1/13")
        self.assertEqual(latex_to_sympy_str("dy/dx = 2x"), "dy/dx=2x")

    def test_integral(self):
        for numerator, expected in [(1, "Correct"), (3, "Incorrect")]:
            with self.subTest(numerator=numerator):
                step = latex_to_sympy_str(r"F(x)=\frac{%d}{2}x^{2}+C" % numerator)
                self.assertEqual(validate_steps([step], "x", "integral")["verdict"], expected)

    def test_continuation(self):
        step = latex_to_sympy_str(r"=\frac{1}{2}")
        self.assertEqual(step, "=1/2")
