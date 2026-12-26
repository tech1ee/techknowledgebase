import unittest
from responses_client import answer_text


def response(*parts, status="completed"):
    return {"status": status, "output": [{"type": "reasoning"},
            {"type": "message", "content": list(parts)}]}


class ResponseParsingTests(unittest.TestCase):
    def test_text_is_not_assumed_to_be_first_item(self):
        self.assertEqual(answer_text(response({"type": "output_text", "text": "OK"})), "OK")

    def test_collects_text_parts(self):
        self.assertEqual(answer_text(response({"type": "output_text", "text": "A"},
                                             {"type": "output_text", "text": "B"})), "AB")

    def test_rejects_incomplete_even_with_partial_text(self):
        with self.assertRaises(ValueError):
            answer_text(response({"type": "output_text", "text": "partial"}, status="incomplete"))

    def test_refusal_is_not_an_answer(self):
        with self.assertRaises(ValueError):
            answer_text(response({"type": "refusal", "refusal": "cannot comply"}))

    def test_tool_only_empty_or_malformed_text(self):
        for payload in [{"status": "completed", "output": [{"type": "function_call"}]},
                        response(), response({"type": "output_text", "text": None})]:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                answer_text(payload)


if __name__ == "__main__":
    unittest.main()
