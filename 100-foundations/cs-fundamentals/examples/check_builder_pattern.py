"""Compile the published builder examples and exercise Kotlin/JVM contracts."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
CHAPTER = ROOT / "100-foundations/programming/02-design-patterns/builder-pattern.md"
SOURCE = ROOT / "100-foundations/programming/02-design-patterns/BuilderExamples.kt"
JAVA_SOURCE = ROOT / "100-foundations/programming/02-design-patterns/BuilderJavaInterop.java"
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
    chapter_hash, source_hash, java_hash = digest(CHAPTER), digest(SOURCE), digest(JAVA_SOURCE)
    markdown = CHAPTER.read_text()
    excerpts = re.findall(r"```kotlin\n(.*?)```", markdown, re.S)
    assert len(excerpts) == 8 and all(block.strip() in SOURCE.read_text() for block in excerpts)
    java_blocks = re.findall(r"```java\n(.*?)```", markdown, re.S)
    assert len(java_blocks) == 1 and java_blocks[0].strip() in JAVA_SOURCE.read_text()
    paths = [Path(d["dependency_path"]) for d in cached.CACHED_DEPENDENCIES]
    assert all(digest(d["dependency_path"]) == d["sha256"] for d in cached.CACHED_DEPENDENCIES)
    compiler = ["/usr/bin/java", "-Xmx768m", "-cp", os.pathsep.join(map(str, paths)), "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler"]
    version = run([*compiler, "-version", "-no-stdlib", "-no-reflect"])
    runtime = os.pathsep.join(str(p) for p in paths if p.name in ("kotlin-stdlib-2.4.21.jar", "annotations-13.0.jar"))
    with tempfile.TemporaryDirectory(prefix="tech-builder-pattern-") as temp:
        temp = Path(temp)
        output = temp / "builder.jar"
        compiled = run([*compiler, "-Werror", "-no-stdlib", "-no-reflect", "-jvm-target", "17", "-classpath", runtime, "-d", output, SOURCE])
        assert not compiled.stdout and not compiled.stderr
        assert len(re.findall(r"\bcheck\(", SOURCE.read_text())) == 20
        kotlin_run = run(["/usr/bin/java", "-cp", os.pathsep.join((str(output), runtime)), "BuilderExamplesKt"])
        assert kotlin_run.stdout == "Builder contract checks: 19\n" and not kotlin_run.stderr
        java_classes = temp / "java-classes"
        java_classes.mkdir()
        javac = run(["/usr/bin/javac", "-Werror", "-cp", os.pathsep.join((str(output), runtime)), "-d", java_classes, JAVA_SOURCE])
        assert not javac.stdout and not javac.stderr
        java_run = run(["/usr/bin/java", "-cp", os.pathsep.join((str(java_classes), str(output), runtime)), "BuilderJavaInterop"])
        assert java_run.stdout == "Builder Java interop checks: 3\n" and not java_run.stderr
        # @DslMarker should reject an unqualified call to a same-marker outer receiver.
        invalid = temp / "InvalidDsl.kt"
        invalid.write_text('fun invalidPage() = page { body { title("outer") } }\n')
        rejected = subprocess.run([*compiler, "-Werror", "-no-stdlib", "-no-reflect", "-jvm-target", "17", "-classpath", os.pathsep.join((runtime, str(output))), "-d", temp / "invalid.jar", invalid], capture_output=True, text=True, timeout=60)
        assert rejected.returncode != 0 and "implicit receiver" in rejected.stderr, rejected.stderr
    assert all(digest(d["dependency_path"]) == d["sha256"] for d in cached.CACHED_DEPENDENCIES)
    assert (chapter_hash, source_hash, java_hash) == (digest(CHAPTER), digest(SOURCE), digest(JAVA_SOURCE))
    print(json.dumps({"Kotlin_compiler": (version.stdout + version.stderr).strip(), "runtime": "Oracle Java SE 17.0.12", "jvm_target": 17, "warnings_as_errors": True, "published_Kotlin_excerpts_compiled_verbatim": len(excerpts), "published_Java_excerpt_compiled_verbatim": len(java_blocks), "Kotlin_contract_assertions": 20, "Java_interop_assertions": 3, "DslMarker_expected_compiler_refusal": True, "cached_dependencies_unchanged": True, "scope": "Offline construction, validation, defensive collection copy, bound SQL data, receiver DSL, shallow-copy, and Java-overload examples. No database execution, Android/Ktor/Gradle/Compose runtime, benchmark, or production API certification."}, indent=2))


if __name__ == "__main__":
    main()
