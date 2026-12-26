import unittest
from typed_stack_vm import VerificationError, execute, verify


def branch(flag):
    return [('bool',flag),('jfalse',4),('int',20),('jump',5),('int',5),('ret',None)]


class StackVMTests(unittest.TestCase):
    def rejects(self, code, text):
        with self.assertRaisesRegex(VerificationError,text):verify(code)
    def test_trace_precedence(self):
        code=[('int',2),('int',3),('int',4),('mul',None),('add',None),('ret',None)]
        value,trace=execute(code)
        self.assertEqual(value,14)
        self.assertEqual([step[3]for step in trace],[(2,),(2,3),(2,3,4),(2,12),(14,),(14,)])
    def test_true_branch(self):self.assertEqual(execute(branch(True))[0],20)
    def test_false_branch(self):self.assertEqual(execute(branch(False))[0],5)
    def test_both_paths_checked(self):self.assertEqual(verify(branch(True))[5],('int',))
    def test_empty(self):self.rejects([], 'empty')
    def test_unknown_opcode(self):self.rejects([('wat',None)],'unknown opcode')
    def test_bad_shape(self):self.rejects([('int',)],'shape')
    def test_bool_is_not_integer(self):self.rejects([('int',True),('ret',None)],'invalid integer')
    def test_integer_is_not_bool(self):self.rejects([('bool',1)],'invalid boolean')
    def test_unexpected_operand(self):self.rejects([('ret',2)],'unexpected operand')
    def test_stack_underflow(self):self.rejects([('int',1),('add',None),('ret',None)],'underflow')
    def test_type_mismatch(self):self.rejects([('bool',True),('int',2),('mul',None),('ret',None)],'incompatible operand')
    def test_equality_mismatch(self):self.rejects([('bool',True),('int',2),('eq',None),('ret',None)],'incompatible equality')
    def test_branch_requires_bool(self):self.rejects([('int',1),('jfalse',2),('ret',None)],'incompatible operand')
    def test_invalid_target(self):self.rejects([('jump',10)],'invalid target')
    def test_negative_target(self):self.rejects([('jump',-1)],'invalid target')
    def test_bool_target_not_index(self):self.rejects([('jump',False)],'invalid target')
    def test_fallthrough(self):self.rejects([('int',2)],'falls off')
    def test_return_extra_values(self):self.rejects([('int',1),('int',2),('ret',None)],'exactly one integer')
    def test_unreachable_format_checked(self):self.rejects([('jump',0),('unknown',None)],'unknown opcode')
    def test_incompatible_join(self):
        self.rejects([('bool',True),('jfalse',4),('int',20),('jump',5),('bool',False),('ret',None)],'join|return requires')
    def test_valid_loop_is_not_termination_proof(self):
        self.assertEqual(verify([('jump',0)]),{0:()})
        with self.assertRaises(TimeoutError):execute([('jump',0)],step_limit=5)
    def test_budget_validation(self):
        with self.assertRaises(ValueError):execute([('int',1),('ret',None)],step_limit=0)
    def test_equal_controls_path(self):
        code=[('int',2),('int',2),('eq',None),('jfalse',6),('int',20),('jump',7),('int',5),('ret',None)]
        self.assertEqual(execute(code)[0],20)

if __name__=='__main__':unittest.main()
