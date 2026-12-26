from __future__ import annotations

import json
import unittest
from llm_provider_adapter import (
    AdapterError,
    generate_grounded_answer,
    parse_anthropic_messages,
    parse_openai_compatible_chat,
    parse_openai_responses,
)


class ProviderAdapterTests(unittest.TestCase):
    def test_mock_grounded_and_empty_evidence(self) -> None:
        with_ev = generate_grounded_answer(
            "mock",
            "rules",
            json.dumps({"question": "days?", "evidence": [{"id": "doc-1", "text": "Opened: 7 days."}]}),
        )
        parsed = json.loads(with_ev.text)
        self.assertEqual(parsed["status"], "answered")
        self.assertEqual(parsed["citations"], ["doc-1"])

        empty_ev = generate_grounded_answer(
            "mock",
            "rules",
            json.dumps({"question": "warranty?", "evidence": []}),
        )
        parsed_empty = json.loads(empty_ev.text)
        self.assertEqual(parsed_empty["status"], "insufficient_evidence")
        self.assertEqual(parsed_empty["citations"], [])

    def test_openai_parser_handles_completed_incomplete_and_refusal(self) -> None:
        ok = parse_openai_responses(
            {
                "status": "completed",
                "model": "gpt-6.2-sol",
                "output": [
                    {"type": "reasoning", "summary": []},
                    {"type": "message", "content": [{"type": "output_text", "text": "7 days."}]},
                ],
                "usage": {"input_tokens": 20, "output_tokens": 5},
            },
            "gpt-6.2-sol",
        )
        self.assertEqual(ok.text, "7 days.")
        self.assertEqual(ok.input_tokens, 20)

        with self.assertRaisesRegex(AdapterError, "openai_incomplete"):
            parse_openai_responses({"status": "incomplete", "output": []}, "gpt-6.2-sol")

        with self.assertRaisesRegex(AdapterError, "openai_refusal"):
            parse_openai_responses(
                {
                    "status": "completed",
                    "output": [{"type": "message", "content": [{"type": "refusal", "refusal": "policy"}]}],
                },
                "gpt-6.2-sol",
            )

    def test_anthropic_parser_handles_end_turn_and_truncation(self) -> None:
        ok = parse_anthropic_messages(
            {
                "model": "claude-sonnet-5-6",
                "stop_reason": "end_turn",
                "content": [{"type": "text", "text": "Grounded reply."}],
                "usage": {"input_tokens": 12, "output_tokens": 4},
            },
            "claude-sonnet-5-6",
        )
        self.assertEqual(ok.text, "Grounded reply.")

        with self.assertRaisesRegex(AdapterError, "anthropic_non_terminal:max_tokens"):
            parse_anthropic_messages(
                {"stop_reason": "max_tokens", "content": [{"type": "text", "text": "cut"}]},
                "claude-sonnet-5-6",
            )
        with self.assertRaisesRegex(AdapterError, "anthropic_non_terminal:model_context_window_exceeded"):
            parse_anthropic_messages(
                {"stop_reason": "model_context_window_exceeded", "content": [{"type": "text", "text": "cut"}]},
                "claude-sonnet-5-6",
            )
        with self.assertRaisesRegex(AdapterError, "anthropic_non_terminal:missing"):
            parse_anthropic_messages(
                {"content": [{"type": "text", "text": "no stop"}]},
                "claude-sonnet-5-6",
            )

    def test_local_chat_parser_handles_stop_and_length(self) -> None:
        ok = parse_openai_compatible_chat(
            {
                "model": "qwen3:32b",
                "choices": [{"finish_reason": "stop", "message": {"content": "Local answer"}}],
                "usage": {"prompt_tokens": 15, "completion_tokens": 6},
            },
            "qwen3:32b",
        )
        self.assertEqual(ok.text, "Local answer")

        with self.assertRaisesRegex(AdapterError, "local_non_terminal:length"):
            parse_openai_compatible_chat(
                {"choices": [{"finish_reason": "length", "message": {"content": "partial"}}]},
                "qwen3:32b",
            )
        with self.assertRaisesRegex(AdapterError, "local_non_terminal:content_filter"):
            parse_openai_compatible_chat(
                {"choices": [{"finish_reason": "content_filter", "message": {"content": "blocked"}}]},
                "qwen3:32b",
            )
        with self.assertRaisesRegex(AdapterError, "local_empty_text"):
            parse_openai_compatible_chat(
                {"choices": [{"finish_reason": "stop", "message": {"content": None}}]},
                "qwen3:32b",
            )

    def test_unsupported_provider_raises(self) -> None:
        with self.assertRaisesRegex(AdapterError, "unsupported_provider"):
            generate_grounded_answer("unknown", "sys", "{}")


if __name__ == "__main__":
    unittest.main()
