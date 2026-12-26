"""Cached-only Kotlin/JVM compilation and behavior checks for SOLID examples."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = ROOT / "100-foundations/programming/01-principles/solid-principles.md"
SOURCE = ROOT / "100-foundations/programming/01-principles/SolidExamples.kt"
HELPER = HERE / "check_interview_contracts_kotlin.py"
spec = importlib.util.spec_from_file_location("cached_kotlin", HELPER)
cached_kotlin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cached_kotlin)
DEPENDENCIES = cached_kotlin.CACHED_DEPENDENCIES


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(args, timeout=90):
    result = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise AssertionError({"args": list(map(str, args)), "stdout": result.stdout, "stderr": result.stderr})
    return result


def main():
    paths = [Path(item["dependency_path"]) for item in DEPENDENCIES]
    assert len(paths) == 8 and all(digest(item["dependency_path"]) == item["sha256"] for item in DEPENDENCIES)
    chapter_before = digest(CHAPTER)
    source_before = digest(SOURCE)
    chapter_text = CHAPTER.read_text()
    source_text = SOURCE.read_text()
    excerpts = re.findall(r"```kotlin\n(.*?)```", chapter_text, re.S)
    assert len(excerpts) == 7 and all(excerpt in source_text for excerpt in excerpts)
    classpath = os.pathsep.join(str(path) for path in paths if path.name in ("kotlin-stdlib-2.4.21.jar", "annotations-13.0.jar"))
    compiler = ["/usr/bin/java", "-Xmx768m", "-cp", os.pathsep.join(map(str, paths)), "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler"]
    version = run([*compiler, "-version", "-no-stdlib", "-no-reflect"])
    assert "2.4.21" in version.stdout + version.stderr
    with tempfile.TemporaryDirectory(prefix="tech-solid-principles-") as directory:
        output = Path(directory) / "solid.jar"
        compiled = run([*compiler, "-Werror", "-no-stdlib", "-no-reflect", "-jvm-target", "17", "-classpath", classpath, "-d", output, SOURCE])
        assert not compiled.stdout and not compiled.stderr
        actual = run(["/usr/bin/java", "-cp", str(output) + os.pathsep + classpath, "SolidExamplesKt"], 20).stdout
        runtime = run(["/usr/bin/java", "-version"]).stderr
        assert "17.0.12" in runtime
        assert actual.splitlines()[-1] == "SOLID contract checks: 12"
    assert all(digest(item["dependency_path"]) == item["sha256"] for item in DEPENDENCIES)
    assert digest(CHAPTER) == chapter_before and digest(SOURCE) == source_before
    print(json.dumps({
        "result": actual.strip(),
        "Kotlin_compiler": (version.stdout + version.stderr).strip(),
        "Java_runtime": runtime.splitlines()[0],
        "target": "JVM 17",
        "warnings_as_errors": True,
        "published_excerpts_compiled_verbatim": len(excerpts),
        "source_sha256": digest(SOURCE),
        "chapter_sha256": digest(CHAPTER),
        "cached_dependencies_unchanged": True,
        "scope": "Deterministic in-memory language and contract examples only; not a production architecture, finance, payment, security, or performance certification.",
    }, indent=2))


if __name__ == "__main__":
    main()
