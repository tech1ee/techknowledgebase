"""Compile and run the Kotlin examples published in the OOP foundations chapter."""
from pathlib import Path
import hashlib
import importlib.util
import os
import re
import tempfile

ROOT = Path(__file__).resolve().parents[3]
CHAPTER = ROOT / "100-foundations/programming/01-principles/oop-fundamentals.md"
SOURCE = ROOT / "100-foundations/programming/01-principles/ObjectOrientedExamples.kt"
HELPER = ROOT / "100-foundations/cs-fundamentals/examples/check_interview_contracts_kotlin.py"
spec = importlib.util.spec_from_file_location("cached_kotlin", HELPER)
compiler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compiler)

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def normalize(text):
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())

def main():
    blocks = re.findall(r"```kotlin\n(.*?)```", CHAPTER.read_text(), re.S)
    source_text = normalize(SOURCE.read_text())
    assert len(blocks) == 13 and all(normalize(block) in source_text for block in blocks), (
        "each published Kotlin excerpt must compile as part of the companion module"
    )
    assert all(digest(d["dependency_path"]) == d["sha256"] for d in compiler.CACHED_DEPENDENCIES)
    dependencies = [Path(d["dependency_path"]) for d in compiler.CACHED_DEPENDENCIES]
    tool = ["/usr/bin/java", "-Xmx768m", "-cp", os.pathsep.join(map(str, dependencies)), "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler"]
    version = compiler.run([*tool, "-version", "-no-stdlib", "-no-reflect"])
    runtime = os.pathsep.join(str(p) for p in dependencies if p.name in ("kotlin-stdlib-2.4.21.jar", "annotations-13.0.jar"))
    with tempfile.TemporaryDirectory(prefix="tech-oop-") as temp:
        jar = Path(temp) / "oop.jar"
        built = compiler.run([*tool, "-Werror", "-no-stdlib", "-no-reflect", "-jvm-target", "17", "-classpath", runtime, str(SOURCE), "-d", str(jar)])
        ran = compiler.run(["/usr/bin/java", "-cp", os.pathsep.join([str(jar), runtime]), "ObjectOrientedExamplesKt"])
    assert "OOP contract checks: 25" in ran.stdout
    result = {
        "compiler": (version.stdout or version.stderr).strip(),
        "runtime": compiler.run(["/usr/bin/java", "-version"]).stderr.splitlines()[0],
        "jvm_target": 17,
        "warnings_as_errors": True,
        "published_kotlin_excerpts_compiled": len(blocks),
        "assertions": 25,
        "sample_output": ran.stdout,
        "scope": "Deterministic in-memory language-contract examples; no production architecture, financial, concurrency, security, or performance result is certified.",
        "chapter_sha256": digest(CHAPTER),
        "companion_sha256": digest(SOURCE),
    }
    print(result)

if __name__ == "__main__":
    main()
