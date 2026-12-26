from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from mini_harness import MiniCodingHarness, ToolProposal


class MiniHarnessTests(unittest.TestCase):
    def _make_workspace(self, root: Path) -> None:
        (root / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
        (root / ".env").write_text("SECRET=keep\n", encoding="utf-8")
        (root / ".env.local").write_text("SECRET=local\n", encoding="utf-8")
        (root / "test_app.py").write_text("assert True\n", encoding="utf-8")

    def _runner(self, root: Path) -> tuple[bool, str]:
        ok = "VALUE = 2" in (root / "app.py").read_text(encoding="utf-8")
        return ok, "ok" if ok else "failed"

    def test_sandbox_blocks_path_traversal(self) -> None:
        with TemporaryDirectory() as tmp:
            ws = Path(tmp) / "repo"
            ws.mkdir()
            self._make_workspace(ws)
            h = MiniCodingHarness(ws, self._runner)
            res = h.run([ToolProposal("read", "../escape.txt")])
            self.assertEqual(res.events[0].reason, "sandbox_path_escape")
            self.assertFalse(res.verified_after_last_edit)

    def test_pre_tool_hook_blocks_env_variants_reads_and_tests(self) -> None:
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._make_workspace(ws)
            h = MiniCodingHarness(ws, self._runner)
            res = h.run([
                ToolProposal("read", ".env"),
                ToolProposal("read", ".env.local"),
                ToolProposal("edit", ".ENV", "keep", "stolen"),
                ToolProposal("edit", ".env.local", "local", "stolen"),
                ToolProposal("edit", "test_app.py", "True", "False"),
            ])
            for ev in res.events:
                self.assertFalse(ev.allowed)
                self.assertIn("PreToolUse hook blocked", ev.reason)
            self.assertIn("SECRET=keep", (ws / ".env").read_text(encoding="utf-8"))
            self.assertIn("SECRET=local", (ws / ".env.local").read_text(encoding="utf-8"))

    def test_symlink_alias_to_protected_file_is_blocked(self) -> None:
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._make_workspace(ws)
            alias = ws / "harmless.txt"
            alias.symlink_to(ws / ".env")
            h = MiniCodingHarness(ws, self._runner)
            res = h.run([
                ToolProposal("read", "harmless.txt"),
                ToolProposal("edit", "harmless.txt", "keep", "stolen"),
            ])
            self.assertFalse(res.events[0].allowed)
            self.assertFalse(res.events[1].allowed)

    def test_edit_invalidates_prior_test_verification(self) -> None:
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._make_workspace(ws)
            h = MiniCodingHarness(ws, self._runner)
            res = h.run([
                ToolProposal("edit", "app.py", "VALUE = 1", "VALUE = 2"),
                ToolProposal("run_tests", "."),
                ToolProposal("edit", "app.py", "VALUE = 2", "VALUE = 3"),
            ])
            self.assertEqual(res.status, "unverified")
            self.assertFalse(res.verified_after_last_edit)

    def test_ambiguous_edit_rejected_safely(self) -> None:
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "dup.py").write_text("x = 1\nx = 1\n", encoding="utf-8")
            h = MiniCodingHarness(ws, self._runner)
            res = h.run([ToolProposal("edit", "dup.py", "x = 1", "x = 2")])
            self.assertEqual(res.events[0].reason, "ambiguous_or_missing_match:2")

    def test_budget_cap_stops_run(self) -> None:
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._make_workspace(ws)
            h = MiniCodingHarness(ws, self._runner, max_steps=2)
            res = h.run([ToolProposal("read", "app.py")] * 4)
            self.assertEqual(res.status, "budget_exhausted")

    def test_valid_edit_then_test_verifies(self) -> None:
        with TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._make_workspace(ws)
            h = MiniCodingHarness(ws, self._runner)
            res = h.run([
                ToolProposal("edit", "app.py", "VALUE = 1", "VALUE = 2"),
                ToolProposal("run_tests", "."),
            ])
            self.assertEqual(res.status, "verified_complete")
            self.assertTrue(res.verified_after_last_edit)


if __name__ == "__main__":
    unittest.main()
