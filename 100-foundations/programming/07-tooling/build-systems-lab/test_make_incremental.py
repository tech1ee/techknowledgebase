from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class MakeIncrementalBehaviorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="make-build-example-")
        self.root = Path(self.temp.name)
        shutil.copy(HERE / "Makefile", self.root / "Makefile")
        shutil.copytree(HERE / "src", self.root / "src")
        version = subprocess.run(["make", "--version"], text=True, capture_output=True, check=True)
        if "GNU Make" not in version.stdout:
            self.skipTest("This example uses GNU Make syntax.")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def run_make(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["make", *args], cwd=self.root, text=True, capture_output=True, check=check)

    def test_declared_source_is_copied_and_noop_build_stays_up_to_date(self) -> None:
        self.run_make("all")
        target = self.root / "build/message.txt"
        self.assertEqual("A source value flows into one declared output.\n", target.read_text())
        question = self.run_make("-q", "all", check=False)
        self.assertEqual(0, question.returncode)
        second = self.run_make("-n", "all")
        self.assertNotIn("cp ", second.stdout)

    def test_source_change_invalidates_output_but_order_only_directory_does_not(self) -> None:
        self.run_make("all")
        source = self.root / "src/message.txt"
        target = self.root / "build/message.txt"
        marker = self.root / "build/unrelated.marker"
        marker.write_text("new directory entry\n")
        self.assertEqual(0, self.run_make("-q", "all", check=False).returncode)

        source.write_text("A changed source value.\n")
        future = max(source.stat().st_mtime, target.stat().st_mtime) + 2
        source.touch()
        import os
        os.utime(source, (future, future))
        stale = self.run_make("-q", "all", check=False)
        self.assertEqual(1, stale.returncode)
        self.run_make("all")
        self.assertEqual("A changed source value.\n", target.read_text())


if __name__ == "__main__":
    unittest.main(verbosity=2)
