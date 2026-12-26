"""Compile and run the documented Observer chapter's Kotlin/JVM contract module.

Reads only existing immutable Kotlin/coroutines jars. Compiler output and its
working jar live in a temporary directory; no Gradle/network/cache writes occur.
"""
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
MODULE = ROOT / "100-foundations/programming/02-design-patterns/ObserverExamples.kt"
ARTICLE = ROOT / "100-foundations/programming/02-design-patterns/observer-pattern.md"
HELPER_PATH = ROOT / "100-foundations/cs-foundations/03-concurrency/examples/check_kotlin_concurrency.py"
spec = importlib.util.spec_from_file_location("existing_kotlin_toolchain", HELPER_PATH)
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


def run(args):
    return subprocess.run(args, capture_output=True, text=True, timeout=60)


def main():
    version = "2.4.21"
    compiler = helper.jar("org.jetbrains.kotlin", "kotlin-compiler-embeddable", version)
    pom = list(compiler.parent.parent.glob(f"*/kotlin-compiler-embeddable-{version}.pom"))
    assert len(pom) == 1, "one cached compiler POM required"
    ns = {"m": "http://maven.apache.org/POM/4.0.0"}
    dependencies = []
    for dependency in ET.parse(pom[0]).getroot().findall("m:dependencies/m:dependency", ns):
        coordinates = [dependency.find(f"m:{field}", ns).text for field in ("groupId", "artifactId", "version")]
        dependencies.append(helper.jar(*coordinates))
    annotations = helper.jar("org.jetbrains", "annotations", "13.0")
    stdlib = helper.jar("org.jetbrains.kotlin", "kotlin-stdlib", version)
    coroutines = helper.jar("org.jetbrains.kotlinx", "kotlinx-coroutines-core-jvm", "1.10.2")
    compiler_jars = [compiler, *dependencies, annotations]
    runtime_jars = [stdlib, coroutines, annotations]
    all_jars = sorted(set(compiler_jars + runtime_jars))
    before = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in all_jars}

    article = ARTICLE.read_text(encoding="utf-8")
    module_text = MODULE.read_text(encoding="utf-8")
    published = re.findall(r"```kotlin\n(.*?)\n```", article, re.DOTALL)
    matching = [index + 1 for index, block in enumerate(published) if block in module_text]
    assert len(published) == 5 and matching == [1, 2, 3, 4], (len(published), matching)
    assert "viewLifecycleOwner.lifecycleScope.launch" in published[4], "AndroidX-only example should remain separately scoped"

    compiler_cmd = ["java", "-cp", os.pathsep.join(map(str, compiler_jars)), "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler"]
    compiler_version = run(compiler_cmd + ["-version", "-no-stdlib", "-no-reflect"])
    compiler_version.check_returncode()
    with tempfile.TemporaryDirectory(prefix="tech-observer-") as folder:
        output = Path(folder) / "observer-contracts.jar"
        classpath = os.pathsep.join(map(str, runtime_jars))
        compiled = run(compiler_cmd + ["-no-stdlib", "-no-reflect", "-Werror", "-jvm-target", "17", "-classpath", classpath, str(MODULE), "-d", str(output)])
        compiled.check_returncode()
        executed = run(["java", "-cp", os.pathsep.join([str(output), classpath]), "ObserverExamplesKt"])
        executed.check_returncode()
        assert executed.stdout.strip() == "Observer contract checks: 15", executed.stdout

    after = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in all_jars}
    assert before == after, "cached dependencies changed during check"
    result = {
        "compiler": (compiler_version.stdout + compiler_version.stderr).strip(),
        "runtime": run(["java", "-version"]).stderr.strip().splitlines()[0],
        "coroutines": "1.10.2",
        "target": 17,
        "warnings_as_errors": True,
        "published_kotlin_jvm_excerpts": len(matching),
        "platform_specific_kotlin_excerpts": len(published) - len(matching),
        "verbatim_companion_excerpt_numbers": matching,
        "AndroidX_platform_excerpt_compiled": False,
        "deterministic_contract_assertions": 15,
        "runtime_stdout": executed.stdout.strip(),
        "build_diagnostics": compiled.stdout + compiled.stderr,
        "dependency_hashes_unchanged": True,
        "dependencies": [{"path": path, "sha256": digest} for path, digest in before.items()],
        "limits": "Checks the documented single-threaded observer contract, assignment delegates, private MutableStateFlow exposure, sequential state, SharedFlow zero-replay behavior and callbackFlow listener cleanup with a fake source. The AndroidX lifecycle snippet is intentionally not compiled because AndroidX is not part of this Kotlin/JVM module. No Android runtime, concurrent callback race, UI lifecycle, durable delivery, benchmark or production application is tested.",
        "cleanup": "Compiler process exited and temporary output jar was removed. Existing cached public jars were read and their hashes stayed unchanged; no Gradle task, daemon, network resolution, package install, cache write or global setting was used.",
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
