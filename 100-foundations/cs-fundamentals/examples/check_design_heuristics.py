"""Compile and run the published DRY/KISS/YAGNI Kotlin examples."""
from pathlib import Path
import hashlib
import importlib.util
import os
import re
import tempfile

ROOT = Path(__file__).resolve().parents[3]
CHAPTER = ROOT / "100-foundations/programming/01-principles/dry-kiss-yagni.md"
SOURCE = ROOT / "100-foundations/programming/01-principles/DesignHeuristicsExamples.kt"
HELPER = ROOT / "100-foundations/cs-fundamentals/examples/check_interview_contracts_kotlin.py"
spec = importlib.util.spec_from_file_location("cached_kotlin", HELPER)
compiler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compiler)

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def normalize(text):
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())

def main():
    chapter_hash, source_hash = digest(CHAPTER), digest(SOURCE)
    blocks = re.findall(r"```kotlin\n(.*?)```", CHAPTER.read_text(), re.S)
    source_text = normalize(SOURCE.read_text())
    assert blocks and all(normalize(block) in source_text for block in blocks), (
        "each published Kotlin excerpt must be contained in the executable module"
    )
    assert all(digest(d["dependency_path"]) == d["sha256"] for d in compiler.CACHED_DEPENDENCIES), (
        "cached compiler/runtime dependency hash changed"
    )
    dependencies = [Path(d["dependency_path"]) for d in compiler.CACHED_DEPENDENCIES]
    tool = ["/usr/bin/java", "-Xmx768m", "-cp", os.pathsep.join(map(str, dependencies)), "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler"]
    version = compiler.run([*tool, "-version", "-no-stdlib", "-no-reflect"])
    runtime = os.pathsep.join(str(p) for p in dependencies if p.name in ("kotlin-stdlib-2.4.21.jar", "annotations-13.0.jar"))
    with tempfile.TemporaryDirectory(prefix="tech-design-") as temp:
        jar = Path(temp) / "design.jar"
        built = compiler.run([*tool, "-Werror", "-no-stdlib", "-no-reflect", "-jvm-target", "17", "-classpath", runtime, "-d", jar, SOURCE])
        assert built.returncode == 0 and not built.stderr, built.stderr
        run = compiler.run(["/usr/bin/java", "-cp", os.pathsep.join([str(jar), runtime]), "designheuristics.DesignHeuristicsExamplesKt"])
    expected = "Design-heuristic contract checks: 19\n"
    assert run.returncode == 0 and run.stdout == expected, run.stdout
    assert not run.stderr, run.stderr
    assert digest(CHAPTER) == chapter_hash and digest(SOURCE) == source_hash
    print({"compiler": (version.stdout or version.stderr).strip(), "runtime": "Oracle Java SE 17.0.12", "jvm_target": 17, "warnings_as_errors": True, "published_kotlin_excerpts_compiled": len(blocks), "assertions": 19, "sample_output": run.stdout, "new_named_suite_credit": 0, "scope": "Deterministic domain examples only; no universal complexity score, production payment/tax calculation, performance, operational workflow or user study is certified."})

if __name__ == "__main__":
    main()
