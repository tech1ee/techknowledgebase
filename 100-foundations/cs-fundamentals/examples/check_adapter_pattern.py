"""Compile the published adapter examples and exercise boundary contracts offline."""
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
CHAPTER = ROOT / "100-foundations/programming/02-design-patterns/adapter-pattern.md"
SOURCE = ROOT / "100-foundations/programming/02-design-patterns/AdapterExamples.kt"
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
    chapter_before, source_before = digest(CHAPTER), digest(SOURCE)
    excerpts = re.findall(r"```kotlin\n(.*?)```", CHAPTER.read_text(), re.S)
    assert len(excerpts) == 7 and all(excerpt in SOURCE.read_text() for excerpt in excerpts)
    classpath = os.pathsep.join(str(path) for path in paths if path.name in (
        "kotlin-stdlib-2.4.21.jar", "annotations-13.0.jar", "kotlinx-coroutines-core-jvm-1.8.0.jar"
    ))
    assert "kotlinx-coroutines-core-jvm-1.8.0.jar" in classpath
    compiler = ["/usr/bin/java", "-Xmx768m", "-cp", os.pathsep.join(map(str, paths)), "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler"]
    version = run([*compiler, "-version", "-no-stdlib", "-no-reflect"])
    assert "2.4.21" in version.stdout + version.stderr
    with tempfile.TemporaryDirectory(prefix="tech-adapter-pattern-") as directory:
        output = Path(directory) / "adapter.jar"
        compiled = run([*compiler, "-Werror", "-no-stdlib", "-no-reflect", "-jvm-target", "17", "-classpath", classpath, "-d", output, SOURCE])
        assert not compiled.stdout and not compiled.stderr
        actual = run(["/usr/bin/java", "-cp", str(output) + os.pathsep + classpath, "AdapterExamplesKt"], 20)
        runtime = run(["/usr/bin/java", "-version"]).stderr
        assert "17.0.12" in runtime
        assert actual.stdout.splitlines()[-1] == "Adapter contract checks: 10"
    assert all(digest(item["dependency_path"]) == item["sha256"] for item in DEPENDENCIES)
    assert digest(CHAPTER) == chapter_before and digest(SOURCE) == source_before
    print(json.dumps({
        "output": actual.stdout.strip(),
        "Kotlin_compiler": (version.stdout + version.stderr).strip(),
        "Java_runtime": runtime.splitlines()[0],
        "target": "JVM 17",
        "warnings_as_errors": True,
        "published_Kotlin_excerpts_compiled_verbatim": len(excerpts),
        "chapter_sha256": chapter_before,
        "module_sha256": source_before,
        "cached_dependencies_unchanged": True,
        "scope": "Offline temperature, interface, callback, cancellation, and flow lifecycle examples. No Android/Retrofit runtime, production device, exact sensor, finance, or performance claim.",
    }, indent=2))


if __name__ == "__main__":
    main()
