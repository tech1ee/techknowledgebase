"""Compile and run the published coupling/cohesion Kotlin examples."""
from pathlib import Path
import hashlib
import importlib.util
import os
import re
import tempfile

ROOT = Path(__file__).resolve().parents[3]
CHAPTER = ROOT / "100-foundations/programming/01-principles/coupling-cohesion.md"
SOURCE = ROOT / "100-foundations/programming/01-principles/CouplingCohesionExamples.kt"
HELPER = ROOT / "100-foundations/cs-fundamentals/examples/check_interview_contracts_kotlin.py"
spec = importlib.util.spec_from_file_location("cached_kotlin", HELPER)
compiler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compiler)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    chapter_hash, source_hash = digest(CHAPTER), digest(SOURCE)
    blocks = re.findall(r"```kotlin\n(.*?)```", CHAPTER.read_text(), re.S)
    source_text = SOURCE.read_text()
    normalize = lambda value: "\n".join(line.strip() for line in value.splitlines()).strip()
    assert blocks and all(normalize(block) in normalize(source_text) for block in blocks), (
        "each published Kotlin excerpt must be an exact part of the compiled module"
    )
    assert all(
        digest(d["dependency_path"]) == d["sha256"]
        for d in compiler.CACHED_DEPENDENCIES
    ), "cached compiler/runtime dependencies changed"
    dependencies = [Path(d["dependency_path"]) for d in compiler.CACHED_DEPENDENCIES]
    tool = [
        "/usr/bin/java", "-Xmx768m", "-cp", os.pathsep.join(map(str, dependencies)),
        "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler",
    ]
    version = compiler.run([*tool, "-version", "-no-stdlib", "-no-reflect"])
    runtime = os.pathsep.join(
        str(p) for p in dependencies
        if p.name in ("kotlin-stdlib-2.4.21.jar", "annotations-13.0.jar", "kotlinx-coroutines-core-jvm-1.8.0.jar")
    )
    with tempfile.TemporaryDirectory(prefix="tech-coupling-") as temp:
        jar = Path(temp) / "coupling.jar"
        compiled = compiler.run([
            *tool, "-Werror", "-no-stdlib", "-no-reflect", "-jvm-target", "17",
            "-classpath", runtime, "-d", jar, SOURCE,
        ])
        assert compiled.returncode == 0 and not compiled.stderr, compiled.stderr
        execution = compiler.run([
            "/usr/bin/java", "-cp", os.pathsep.join([str(jar), runtime]),
            "coupling.CouplingCohesionExamplesKt",
        ])
    expected = "Representative boundary checks: 20\n"
    assert execution.returncode == 0 and execution.stdout == expected, execution.stdout
    assert not execution.stderr, execution.stderr
    assert digest(CHAPTER) == chapter_hash and digest(SOURCE) == source_hash
    print({
        "compiler": (version.stdout or version.stderr).strip(),
        "runtime": "Oracle Java SE 17.0.12",
        "jvm_target": 17,
        "warnings_as_errors": True,
        "published_kotlin_excerpts_compiled": len(blocks),
        "coroutines_dependency": "kotlinx-coroutines-core-jvm 1.8.0 (cached and hash-verified)",
        "contract_assertions": 20,
        "sample_output": execution.stdout,
        "new_named_suite_credit": 0,
        "scope": (
            "The excerpts and illustrative in-memory examples compile/run on the local Oracle Java SE 17.0.12 runtime. "
            "They do not measure production coupling, package metrics, performance, database behavior, or a real event broker."
        ),
        "cached_dependencies_unchanged": True,
    })


if __name__ == "__main__":
    main()
