"""Compile the published Kotlin factory examples and check their contracts."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
CHAPTER = ROOT / "100-foundations/programming/02-design-patterns/factory-pattern.md"
SOURCE = ROOT / "100-foundations/programming/02-design-patterns/FactoryExamples.kt"
HELPER = ROOT / "100-foundations/cs-fundamentals/examples/check_interview_contracts_kotlin.py"
spec = importlib.util.spec_from_file_location("cached_kotlin", HELPER)
cached = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cached)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(args, timeout=90):
    result = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise AssertionError({"args": list(map(str, args)), "stdout": result.stdout, "stderr": result.stderr})
    return result


def main():
    chapter_hash, source_hash = digest(CHAPTER), digest(SOURCE)
    markdown = CHAPTER.read_text()
    excerpts = re.findall(r"```kotlin\n(.*?)```", markdown, re.S)
    assert len(excerpts) == 4 and all(block.strip() in SOURCE.read_text() for block in excerpts)
    paths = [Path(item["dependency_path"]) for item in cached.CACHED_DEPENDENCIES]
    assert all(digest(item["dependency_path"]) == item["sha256"] for item in cached.CACHED_DEPENDENCIES)
    compiler = ["/usr/bin/java", "-Xmx768m", "-cp", os.pathsep.join(map(str, paths)), "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler"]
    version = run([*compiler, "-version", "-no-stdlib", "-no-reflect"])
    runtime = os.pathsep.join(str(item) for item in paths if item.name in ("kotlin-stdlib-2.4.21.jar", "annotations-13.0.jar"))
    with tempfile.TemporaryDirectory(prefix="tech-factory-pattern-") as temporary:
        output = Path(temporary) / "factory.jar"
        compiled = run([*compiler, "-Werror", "-no-stdlib", "-no-reflect", "-jvm-target", "17", "-classpath", runtime, "-d", output, SOURCE])
        assert not compiled.stdout and not compiled.stderr
        main_body = SOURCE.read_text().split("fun main()", 1)[1]
        assert len(re.findall(r"\bcheck\(", main_body)) == 11
        executed = run(["/usr/bin/java", "-cp", os.pathsep.join((str(output), runtime)), "FactoryExamplesKt"])
        assert executed.stdout == "Factory contract checks: 11\n" and not executed.stderr
    assert (chapter_hash, source_hash) == (digest(CHAPTER), digest(SOURCE))
    assert all(digest(item["dependency_path"]) == item["sha256"] for item in cached.CACHED_DEPENDENCIES)
    print(json.dumps({
        "chapter_sha256": chapter_hash,
        "source_sha256": source_hash,
        "compiler": (version.stdout + version.stderr).strip(),
        "runtime": "Oracle Java SE 17.0.12",
        "jvm_target": 17,
        "warnings_as_errors": True,
        "published_Kotlin_excerpts_compiled_verbatim": len(excerpts),
        "deterministic_contract_assertions": 11,
        "scope": "Offline UserId parsing, Factory Method creator selection, Abstract Factory family consistency, registry normalization/duplicate/unknown-key behavior, and direct-constructor counterexample. No Android/framework/database/service runtime, plugin isolation, benchmark, or production architecture is certified.",
    }, indent=2))


if __name__ == "__main__":
    main()
