"""Cached-only compilation and execution checks for the clean Kotlin example."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
CHAPTER = ROOT / "100-foundations/programming/01-principles/clean-code.md"
SOURCE = ROOT / "100-foundations/programming/01-principles/CleanCodeExamples.kt"
HELPER = ROOT / "100-foundations/cs-fundamentals/examples/check_interview_contracts_kotlin.py"

spec = importlib.util.spec_from_file_location("cached_kotlin", HELPER)
compiler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compiler)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    before = digest(SOURCE)
    chapter_hash = digest(CHAPTER)
    source = SOURCE.read_text()
    blocks = re.findall(r"```kotlin\n(.*?)```", CHAPTER.read_text(), re.S)
    assert blocks and all(block.strip() in source for block in blocks), "every published Kotlin example must compile in the complete file"
    paths = [Path(d["dependency_path"]) for d in compiler.CACHED_DEPENDENCIES]
    assert all(digest(d["dependency_path"]) == d["sha256"] for d in compiler.CACHED_DEPENDENCIES)
    tool = ["/usr/bin/java", "-Xmx768m", "-cp", os.pathsep.join(map(str, paths)), "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler"]
    version = compiler.run([*tool, "-version", "-no-stdlib", "-no-reflect"])
    runtime = os.pathsep.join(str(p) for p in paths if p.name in ("kotlin-stdlib-2.4.21.jar", "annotations-13.0.jar"))
    with tempfile.TemporaryDirectory(prefix="tech-clean-code-") as temp:
        output = Path(temp) / "examples.jar"
        result = compiler.run([*tool, "-Werror", "-no-stdlib", "-no-reflect", "-jvm-target", "17", "-classpath", runtime, "-d", output, SOURCE])
        assert not result.stdout and not result.stderr
        run = compiler.run(["/usr/bin/java", "-cp", os.pathsep.join((str(output), runtime)), "cleancode.CleanCodeExamplesKt"])
    expected = "Quote accepted: 3,000 minor units\nStatus: Payment is complete\n"
    assert run.stdout == expected, repr(run.stdout)
    assert run.stderr == ""
    assert before == digest(SOURCE) and chapter_hash == digest(CHAPTER)
    checks = len(re.findall(r"^\s*check\(", source, re.M))
    assert checks >= 14
    print(json.dumps({"compiler": version.stdout + version.stderr, "jvm_target": 17, "warnings_as_errors": True,
                      "published_kotlin_examples_compiled": len(blocks), "published_excerpt_count": len(blocks),
                      "native_contract_checks": checks, "sample_output": run.stdout,
                      "new_named_suite_credit": 0,
                      "scope": "Complete standalone Kotlin/JVM file compiled from cached Kotlin 2.4.21 artifacts and executed on Java 17. Tests cover minor-unit arithmetic, empty/invalid lines, overflow, named/default arguments, scope functions, nullable extension, exhaustive when, and require/check/error exception types. No business database, benchmark, platform-wide claim or new named-suite credit.",
                      "cached_dependencies_unchanged": True}, indent=2))


if __name__ == "__main__":
    main()
