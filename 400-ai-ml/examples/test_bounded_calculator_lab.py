from decimal import Decimal
import unittest
from bounded_calculator_lab import calculate


class CalculatorTests(unittest.TestCase):
    def test_precedence_and_decimal_literals(self):
        self.assertEqual(calculate('0.1 + 0.2'), Decimal('0.3'))
        self.assertEqual(calculate('(19.90 + 5.00) * 2'), Decimal('49.80'))
        self.assertEqual(calculate(' -2 + +3 * 4 '), Decimal('10'))

    def test_language_rejects_calls_names_attributes_and_booleans(self):
        for expression in ['abs(-2)', '__import__("os")', '(1).__class__', 'True', 'x', '[1][0]', '2 ** 100']:
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                calculate(expression)

    def test_length_literal_and_result_bounds(self):
        for expression in ['1' * 129, '1234567890123', '999999999999 * 2', '1e3', '0x10', '1_000']:
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                calculate(expression)

    def test_undefined_and_invalid_input(self):
        for expression in ['1 / 0', '', ' ', '2 +', None, 123]:
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                calculate(expression)

    def test_operation_budget(self):
        with self.assertRaises(ValueError):
            calculate('+'.join(['1'] * 20))
        with self.assertRaises(ValueError):
            calculate('-' * 14 + '1')

    def test_division_uses_declared_precision(self):
        self.assertEqual(str(calculate('1 / 3')), '0.' + '3' * 28)


if __name__ == '__main__':
    unittest.main()
