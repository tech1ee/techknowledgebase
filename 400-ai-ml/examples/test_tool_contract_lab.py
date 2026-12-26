import unittest
from tool_contract_lab import (BudgetExceeded, ContractError, FinalAnswer, Identity,
                               ToolCall, execute, parse_order_arguments, run_loop, scripted_model)


class ToolContractTests(unittest.TestCase):
    identity = Identity("shop-a", "alice")

    def test_success_records_actual_tool_result(self):
        answer, events = run_loop(scripted_model, self.identity)
        self.assertEqual(answer, "Order ORD-100 is delivered.")
        self.assertEqual(events[0]["call_id"], "call_1")
        self.assertTrue(events[0]["result"]["ok"])

    def test_shape_does_not_authorize_access(self):
        for order in ['ORD-200', 'ORD-300', 'ORD-999']:
            call = ToolCall('c', 'read_order', '{"order_id":"'+order+'"}')
            self.assertEqual(execute(call, self.identity),
                             {"ok": False, "error": "not_found_or_not_allowed"})

    def test_invalid_json_and_contracts_are_rejected(self):
        for raw in ['{}', '[]', '{"order_id":3}', '{"order_id":"ORD-1"}',
                    '{"order_id":"ORD-100","tenant":"shop-b"}',
                    '{"order_id":"ORD-100","order_id":"ORD-200"}',
                    '{"order_id":NaN}', '{"order_id":', 'x'*2049]:
            with self.subTest(raw=raw[:80]), self.assertRaises(ContractError):
                parse_order_arguments(raw)

    def test_unknown_tool_is_not_dispatched(self):
        self.assertEqual(execute(ToolCall('c', 'refund_payment', '{}'), self.identity),
                         {"ok": False, "error": "unknown_tool"})

    def test_invalid_arguments_produce_safe_tool_result(self):
        self.assertEqual(execute(ToolCall('c', 'read_order', '{}'), self.identity),
                         {"ok": False, "error": "invalid_arguments"})

    def test_duplicate_call_id_rejected(self):
        def model(events): return ToolCall('same', 'read_order', '{"order_id":"ORD-100"}')
        with self.assertRaises(ContractError):run_loop(model, self.identity)

    def test_loop_stops_at_call_budget(self):
        def model(events): return ToolCall(str(len(events)), 'read_order', '{"order_id":"ORD-100"}')
        with self.assertRaises(BudgetExceeded):run_loop(model, self.identity, max_calls=1)

    def test_loop_stops_at_turn_budget(self):
        with self.assertRaises(BudgetExceeded):run_loop(scripted_model, self.identity, max_turns=1)

    def test_invalid_envelope_rejected(self):
        for result in [None, FinalAnswer(''), ToolCall('', 'read_order', '{}')]:
            with self.subTest(result=result), self.assertRaises(ContractError):
                run_loop(lambda events: result, self.identity)

    def test_final_text_is_not_execution_evidence(self):
        answer, events = run_loop(lambda events: FinalAnswer('Your order was refunded.'), self.identity)
        self.assertEqual(events, [])
        self.assertIn('refunded', answer)

    def test_model_cannot_rewrite_previous_tool_evidence(self):
        def model(events):
            if not events:return ToolCall('c', 'read_order', '{"order_id":"ORD-100"}')
            events[0]['result']['status'] = 'refunded'
            return FinalAnswer('Done')
        _, events = run_loop(model, self.identity)
        self.assertEqual(events[0]['result']['status'], 'delivered')


if __name__ == '__main__':unittest.main()
