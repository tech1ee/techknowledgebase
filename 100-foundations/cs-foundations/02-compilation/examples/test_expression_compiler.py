import unittest
from expression_compiler import CompileError, compile_expression, lex, parse, evaluate


class CompilerTests(unittest.TestCase):
    def rejected(self, source, stage, offset, declarations=None):
        with self.assertRaises(CompileError) as caught:
            compile_expression(source, declarations)
        self.assertEqual((caught.exception.stage, caught.exception.offset), (stage, offset))

    def test_whitespace_and_offsets(self):
        self.assertEqual([(t.text,t.offset) for t in lex('  x + 12')], [('x',2),('+',4),('12',6),('',8)])

    def test_keyword_boundary(self):
        self.assertEqual(lex('trueValue')[0].kind, 'name')

    def test_invalid_character(self): self.rejected('2 @ 3', 'lexical', 2)
    def test_missing_operand(self): self.rejected('2 +', 'syntax', 3)
    def test_missing_parenthesis(self): self.rejected('(2 + 3', 'syntax', 6)
    def test_trailing_operand(self): self.rejected('2 3', 'syntax', 2)
    def test_empty(self): self.rejected('', 'syntax', 0)
    def test_chained_equality(self): self.rejected('1 == 1 == true', 'syntax', 7)
    def test_unknown_name(self): self.rejected('missing + 2', 'semantic', 0)
    def test_boolean_arithmetic(self): self.rejected('true + 1', 'semantic', 5)
    def test_equality_requires_same_type(self): self.rejected('1 == true', 'semantic', 2)
    def test_no_optimization_bypass(self): self.rejected('missing * 0', 'semantic', 0)
    def test_unsupported_declared_type(self): self.rejected('x', 'semantic', 0, {'x':'float'})

    def test_precedence(self): self.assertEqual(compile_expression('2 + 3 * 4').run({}), 14)
    def test_parentheses(self): self.assertEqual(compile_expression('(2 + 3) * 4').run({}), 20)
    def test_same_precedence_left_tree(self):
        ast = parse('a + b + c')
        self.assertEqual((ast.op, ast.children[0].op, ast.children[1].value), ('+', '+', 'c'))

    def test_constant_fold_reduces_instruction_count(self):
        plain = compile_expression('2 + 3 * 4', optimize=False)
        folded = compile_expression('2 + 3 * 4')
        self.assertEqual((len(plain.instructions), len(folded.instructions)), (5,1))
        self.assertEqual(folded.instructions, (('const',14),))

    def test_partial_folding_preserves_input(self):
        p = compile_expression('x + 3 * 4', {'x':'int'})
        self.assertEqual(p.instructions, (('load','x'),('const',12),('+',None)))
        self.assertEqual(p.run({'x':5}), 17)

    def test_boolean_results_and_types(self):
        p = compile_expression('x + 2 == 5', {'x':'int'})
        self.assertEqual(p.result_type, 'bool')
        self.assertIs(p.run({'x':3}), True)
        self.assertIs(p.run({'x':4}), False)

    def test_boolean_equality(self):
        self.assertIs(compile_expression('flag == false', {'flag':'bool'}).run({'flag':False}), True)

    def test_runtime_boolean_not_python_integer(self):
        with self.assertRaises(ValueError): compile_expression('x + 1', {'x':'int'}).run({'x':True})

    def test_runtime_missing_binding(self):
        with self.assertRaises(ValueError): compile_expression('x', {'x':'int'}).run({})

    def test_mathematical_integer_contract(self):
        self.assertEqual(compile_expression('999999999999999999999999 * 2').run({}), 1999999999999999999999998)

    def test_ast_plain_and_folded_equivalence(self):
        # One finite equivalence test, not one reported case per generated input.
        expressions = ['x + y * 3', '(x + 2) * (y + 4)', 'x * 0 + y', 'x + 2 == y * 3']
        for source in expressions:
            ast = parse(source)
            plain = compile_expression(source, {'x':'int','y':'int'}, optimize=False)
            folded = compile_expression(source, {'x':'int','y':'int'})
            for x in range(-4,5):
                for y in range(-4,5):
                    with self.subTest(source=source,x=x,y=y):
                        expected = evaluate(ast, {'x':x,'y':y})
                        self.assertEqual(plain.run({'x':x,'y':y}), expected)
                        self.assertEqual(folded.run({'x':x,'y':y}), expected)

if __name__ == '__main__': unittest.main()
