"""Compile the decorator chapter's Kotlin examples and exercise wrapper contracts offline."""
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
CHAPTER = ROOT / "100-foundations/programming/02-design-patterns/decorator-pattern.md"
SOURCE = ROOT / "100-foundations/programming/02-design-patterns/DecoratorExamples.kt"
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


def normalize_excerpt(text):
    return "\n".join(line.strip() for line in text.strip().splitlines())


def main():
    paths = [Path(item["dependency_path"]) for item in DEPENDENCIES]
    assert len(paths) == 8 and all(digest(item["dependency_path"]) == item["sha256"] for item in DEPENDENCIES)
    chapter_before, source_before = digest(CHAPTER), digest(SOURCE)
    excerpts = re.findall(r"```kotlin\n(.*?)```", CHAPTER.read_text(), re.S)
    normalized_module = normalize_excerpt(SOURCE.read_text())
    assert len(excerpts) == 10
    assert all(normalize_excerpt(excerpt) in normalized_module for excerpt in excerpts)
    classpath = os.pathsep.join(str(path) for path in paths if path.name in (
        "kotlin-stdlib-2.4.21.jar", "annotations-13.0.jar"
    ))
    compiler = ["/usr/bin/java", "-Xmx768m", "-cp", os.pathsep.join(map(str, paths)), "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler"]
    version = run([*compiler, "-version", "-no-stdlib", "-no-reflect"])
    assert "2.4.21" in version.stdout + version.stderr
    with tempfile.TemporaryDirectory(prefix="tech-decorator-pattern-") as directory:
        output = Path(directory) / "decorator.jar"
        compiled = run([*compiler, "-Werror", "-no-stdlib", "-no-reflect", "-jvm-target", "17", "-classpath", classpath, "-d", output, SOURCE])
        assert not compiled.stdout and not compiled.stderr
        actual = run(["/usr/bin/java", "-cp", str(output) + os.pathsep + classpath, "DecoratorExamplesKt"], 20)
        runtime = run(["/usr/bin/java", "-version"]).stderr
        assert "17.0.12" in runtime
        assert actual.stdout.splitlines()[-1] == "Decorator contract checks: 12"
    assert all(digest(item["dependency_path"]) == item["sha256"] for item in DEPENDENCIES)
    assert digest(CHAPTER) == chapter_before and digest(SOURCE) == source_before
    print(json.dumps({
        "Kotlin_compiler": (version.stdout + version.stderr).strip(),
        "runtime": runtime.splitlines()[0],
        "jvm_target": 17,
        "warnings_as_errors": True,
        "published_Kotlin_excerpts_matched_after_indentation_normalization": len(excerpts),
        "Kotlin_contract_assertions": 12,
        "cached_dependencies_unchanged": True,
        "scope": "Offline decorator composition/order, stateful counter and memoizer, failure propagation, Kotlin by self-dispatch boundary, extension helper, and typed InputStream transformation shape. The IO function is type-checked but not run against a file fixture. No Spring, OkHttp, database, production, concurrency stress, or benchmark claim."
    }, indent=2))


if __name__ == "__main__":
    main()
