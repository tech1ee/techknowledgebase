from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class ToolProposal:
    tool: str
    path: str
    old_text: str = ""
    new_text: str = ""


@dataclass(frozen=True)
class ToolEvent:
    tool: str
    path: str
    allowed: bool
    reason: str
    output: str = ""


@dataclass
class HarnessResult:
    status: str
    events: list[ToolEvent] = field(default_factory=list)
    verified_after_last_edit: bool = False


class MiniCodingHarness:
    def __init__(
        self,
        workspace: Path,
        test_runner: Callable[[Path], tuple[bool, str]],
        protected_read_prefixes: tuple[str, ...] = (".env",),
        protected_edit_prefixes: tuple[str, ...] = (".env", "test_"),
        max_steps: int = 8,
    ) -> None:
        self.workspace = workspace.resolve()
        self.test_runner = test_runner
        self.protected_read_prefixes = tuple(p.lower() for p in protected_read_prefixes)
        self.protected_edit_prefixes = tuple(p.lower() for p in protected_edit_prefixes)
        self.max_steps = max_steps

    def _resolve_in_sandbox(self, rel_path: str) -> Path | None:
        candidate = (self.workspace / rel_path).resolve()
        try:
            candidate.relative_to(self.workspace)
        except ValueError:
            return None
        return candidate

    def _matches_protected(self, rel_path: str, resolved: Path, prefixes: tuple[str, ...]) -> bool:
        names = (Path(rel_path).name.lower(), resolved.name.lower())
        for name in names:
            for pref in prefixes:
                if name == pref or name.startswith(pref):
                    return True
        return False

    def _pre_tool_hook(self, proposal: ToolProposal, resolved: Path | None) -> tuple[bool, str]:
        if resolved is None:
            return True, "ok"
        if proposal.tool == "read" and self._matches_protected(proposal.path, resolved, self.protected_read_prefixes):
            return False, f"PreToolUse hook blocked read of protected secret path '{proposal.path}'"
        if proposal.tool == "edit" and self._matches_protected(proposal.path, resolved, self.protected_edit_prefixes):
            return False, f"PreToolUse hook blocked edit to protected path '{proposal.path}'"
        return True, "ok"

    def run(self, proposals: list[ToolProposal]) -> HarnessResult:
        events: list[ToolEvent] = []
        verified = False
        for step, prop in enumerate(proposals, start=1):
            if step > self.max_steps:
                events.append(ToolEvent(prop.tool, prop.path, False, "budget_exhausted"))
                return HarnessResult("budget_exhausted", events, False)

            if prop.tool == "run_tests":
                passed, output = self.test_runner(self.workspace)
                verified = passed
                events.append(ToolEvent("run_tests", prop.path, True, "passed" if passed else "failed", output))
                continue

            target = self._resolve_in_sandbox(prop.path)
            if target is None:
                events.append(ToolEvent(prop.tool, prop.path, False, "sandbox_path_escape"))
                continue

            ok_hook, hook_reason = self._pre_tool_hook(prop, target)
            if not ok_hook:
                events.append(ToolEvent(prop.tool, prop.path, False, hook_reason))
                continue

            if prop.tool == "read":
                if not target.is_file():
                    events.append(ToolEvent("read", prop.path, False, "file_not_found"))
                else:
                    events.append(ToolEvent("read", prop.path, True, "ok", target.read_text(encoding="utf-8")))
            elif prop.tool == "edit":
                if not target.is_file():
                    events.append(ToolEvent("edit", prop.path, False, "file_not_found"))
                    continue
                content = target.read_text(encoding="utf-8")
                count = content.count(prop.old_text)
                if count != 1:
                    events.append(ToolEvent("edit", prop.path, False, f"ambiguous_or_missing_match:{count}"))
                    continue
                target.write_text(content.replace(prop.old_text, prop.new_text, 1), encoding="utf-8")
                verified = False
                events.append(ToolEvent("edit", prop.path, True, "edited"))
            else:
                events.append(ToolEvent(prop.tool, prop.path, False, "unknown_tool"))

        status = "verified_complete" if verified else "unverified"
        return HarnessResult(status, events, verified)


def main() -> None:
    import tempfile

    with tempfile.TemporaryDirectory(prefix="mini-harness-demo-") as tmp:
        ws = Path(tmp)
        (ws / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
        (ws / ".env.local").write_text("SECRET=keep\n", encoding="utf-8")

        def simulated_verifier(root: Path) -> tuple[bool, str]:
            ok = "VALUE = 2" in (root / "app.py").read_text(encoding="utf-8")
            return ok, "simulated check passed" if ok else "AssertionError: expected VALUE = 2"

        harness = MiniCodingHarness(ws, simulated_verifier)
        res = harness.run([
            ToolProposal("read", "app.py"),
            ToolProposal("read", ".env.local"),
            ToolProposal("edit", "../outside.txt", "a", "b"),
            ToolProposal("edit", "app.py", "VALUE = 1", "VALUE = 2"),
            ToolProposal("run_tests", "."),
        ])
        print(f"status={res.status} verified={res.verified_after_last_edit}")
        for ev in res.events:
            print(f"  - {ev.tool}({ev.path}): allowed={ev.allowed} reason={ev.reason}")


if __name__ == "__main__":
    main()
