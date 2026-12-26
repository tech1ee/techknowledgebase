"""Compile and execute the published composition/inheritance Kotlin excerpts."""
from pathlib import Path
import hashlib
import importlib.util
import os
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
CHAPTER = ROOT / "100-foundations/programming/01-principles/composition-vs-inheritance.md"
SOURCE = ROOT / "100-foundations/programming/01-principles/CompositionExamples.kt"
HELPER = ROOT / "100-foundations/cs-fundamentals/examples/check_interview_contracts_kotlin.py"

spec = importlib.util.spec_from_file_location("cached_kotlin", HELPER)
compiler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compiler)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    source_hash = digest(SOURCE)
    chapter_hash = digest(CHAPTER)
    blocks = re.findall(r"```kotlin\n(.*?)```", CHAPTER.read_text(), re.S)
    assert blocks and all(block.strip() in SOURCE.read_text() for block in blocks), (
        "every published Kotlin excerpt must compile as part of the complete source"
    )
    dependencies = [Path(d["dependency_path"]) for d in compiler.CACHED_DEPENDENCIES]
    assert all(digest(d["dependency_path"]) == d["sha256"] for d in compiler.CACHED_DEPENDENCIES)
    tool = [
        "/usr/bin/java", "-Xmx768m", "-cp", os.pathsep.join(map(str, dependencies)),
        "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler",
    ]
    version = compiler.run([*tool, "-version", "-no-stdlib", "-no-reflect"])
    runtime = os.pathsep.join(
        str(p) for p in dependencies if p.name in ("kotlin-stdlib-2.4.21.jar", "annotations-13.0.jar")
    )
    with tempfile.TemporaryDirectory(prefix="tech-composition-") as temp:
        jar = Path(temp) / "composition.jar"
        compiled = compiler.run([
            *tool, "-Werror", "-no-stdlib", "-no-reflect", "-jvm-target", "17",
            "-classpath", runtime, "-d", jar, SOURCE,
        ])
        assert compiled.returncode == 0 and not compiled.stderr, compiled.stderr
        execution = compiler.run([
            "/usr/bin/java", "-cp", os.pathsep.join([str(jar), runtime]),
            "composition.CompositionExamplesKt",
        ])
    expected = (
        "Java 17 inherited counter: 6 for 3 inserted values\n"
        "Composed counter: 2 successful additions\n"
        "Delegated printAll header: === Header ===\n"
        "Contract assertions: 25\n"
    )
    assert execution.returncode == 0 and execution.stdout == expected, execution.stdout
    assert not execution.stderr, execution.stderr
    assert digest(SOURCE) == source_hash and digest(CHAPTER) == chapter_hash
    print({
        "compiler": (version.stdout or version.stderr).strip(),
        "jvm_target": 17,
        "warnings_as_errors": True,
        "published_kotlin_excerpts_compiled": len(blocks),
        "published_excerpt_count": len(blocks),
        "contract_assertions": 25,
        "sample_output": execution.stdout,
        "new_named_suite_credit": 0,
        "scope": (
            "Kotlin/JVM examples compile and execute on the local Oracle Java SE 17.0.12 runtime. "
            "The inherited HashSet behavior is observed for that JDK build only, not promised by the Set contract. No OpenJDK runtime is separately tested. "
            "No benchmark, Android runtime, network service, or production framework is exercised."
        ),
        "cached_dependencies_unchanged": True,
    })


if __name__ == "__main__":
    main()
