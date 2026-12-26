"""Compile and run the Singleton chapter's verbatim Kotlin/JVM examples offline."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
MODULE = ROOT / "100-foundations/programming/02-design-patterns/SingletonExamples.kt"
ARTICLE = ROOT / "100-foundations/programming/02-design-patterns/singleton-pattern.md"
HELPER_PATH = ROOT / "100-foundations/cs-foundations/03-concurrency/examples/check_kotlin_concurrency.py"
spec = importlib.util.spec_from_file_location("existing_kotlin_toolchain", HELPER_PATH)
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


def run(args):
    return subprocess.run(args, capture_output=True, text=True, timeout=60)


def main():
    version = "2.4.21"
    compiler = helper.jar("org.jetbrains.kotlin", "kotlin-compiler-embeddable", version)
    poms = list(compiler.parent.parent.glob(f"*/kotlin-compiler-embeddable-{version}.pom"))
    assert len(poms) == 1
    ns = {"m": "http://maven.apache.org/POM/4.0.0"}
    deps = []
    for dep in ET.parse(poms[0]).getroot().findall("m:dependencies/m:dependency", ns):
        deps.append(helper.jar(*[dep.find(f"m:{field}", ns).text for field in ("groupId", "artifactId", "version")]))
    annotations = helper.jar("org.jetbrains", "annotations", "13.0")
    stdlib = helper.jar("org.jetbrains.kotlin", "kotlin-stdlib", version)
    compile_jars = [compiler, *deps, annotations]
    runtime_jars = [stdlib, annotations]
    all_jars = sorted(set(compile_jars + runtime_jars))
    before = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in all_jars}
    article = ARTICLE.read_text(encoding="utf-8")
    module = MODULE.read_text(encoding="utf-8")
    snippets = re.findall(r"```kotlin\n(.*?)\n```", article, re.DOTALL)
    matches = [i + 1 for i, snippet in enumerate(snippets) if snippet in module]
    assert len(snippets) == 7 and matches == list(range(1, 8)), (len(snippets), matches)
    compiler_cmd = ["java", "-cp", os.pathsep.join(map(str, compile_jars)), "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler"]
    version_result = run(compiler_cmd + ["-version", "-no-stdlib", "-no-reflect"])
    version_result.check_returncode()
    with tempfile.TemporaryDirectory(prefix="tech-singleton-") as tmp:
        output = Path(tmp) / "singleton-examples.jar"
        cp = os.pathsep.join(map(str, runtime_jars))
        compiled = run(compiler_cmd + ["-no-stdlib", "-no-reflect", "-Werror", "-jvm-target", "17", "-classpath", cp, str(MODULE), "-d", str(output)])
        compiled.check_returncode()
        executed = run(["java", "-cp", os.pathsep.join([str(output), cp]), "SingletonExamplesKt"])
        executed.check_returncode()
        assert executed.stdout.strip() == "Singleton contract checks: 19", executed.stdout
    after = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in all_jars}
    assert before == after
    print(json.dumps({
        "compiler": (version_result.stdout + version_result.stderr).strip(),
        "runtime": run(["java", "-version"]).stderr.strip().splitlines()[0],
        "target": 17,
        "warnings_as_errors": True,
        "published_kotlin_excerpts": len(snippets),
        "verbatim_companion_excerpt_numbers": matches,
        "deterministic_contract_assertions": 19,
        "runtime_stdout": executed.stdout.strip(),
        "build_diagnostics": compiled.stdout + compiled.stderr,
        "dependency_hashes_unchanged": True,
        "dependencies": [{"path": key, "sha256": value} for key, value in before.items()],
        "limits": "Checks the included Kotlin examples for object and companion use, lazy property timing and retry, sequential atomic increment, hidden global access, and constructor-injected fake isolation. No concurrent stress test, Android/Hilt runtime, Java bytecode ABI certification, distributed process coordination, resource lifecycle, benchmark or production app is tested.",
        "cleanup": "Compiler exited and its temporary jar was removed. Cached public jars were read and hashes stayed unchanged; no Gradle task, daemon, network resolution, package install or cache write occurred."
    }, indent=2))


if __name__ == "__main__":
    main()
