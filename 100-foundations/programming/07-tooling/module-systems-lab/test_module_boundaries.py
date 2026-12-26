"""Executable boundary checks for Gradle API/implementation and JPMS exports."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
GRADLE_PROJECT = ROOT / "gradle-modules"
JPMS_SOURCE = ROOT / "jpms" / "src"


def run(command, cwd, timeout=180):
    return subprocess.run(command, cwd=cwd, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, timeout=timeout)


class GradleModuleBoundaryTests(unittest.TestCase):
    def copy_project(self, temp):
        target = Path(temp) / "project"
        shutil.copytree(ROOT, target, ignore=shutil.ignore_patterns(".gradle", "build", "__pycache__"))
        return target

    def build(self, project):
        return run(["./gradlew", "build", "--offline", "--no-daemon", "--console", "plain"], project)

    def test_consumer_gets_public_api_type_but_not_internal_implementation(self):
        with tempfile.TemporaryDirectory() as temp:
            project = self.copy_project(temp)
            result = self.build(project)
            self.assertEqual(result.returncode, 0, result.stdout[-5000:])
            app = project / "gradle-modules/app/src/main/kotlin/sample/app/Consumer.kt"
            app.write_text('''package sample.app\nimport sample.model.UserId\nimport sample.network.UserClient\nimport sample.network.RequestPolicy\nfun requestBytes(id: UserId): ByteArray = UserClient().encode(id)\nfun policy(): RequestPolicy = RequestPolicy()\n''')
            result = self.build(project)
            self.assertNotEqual(result.returncode, 0, "Kotlin internal access unexpectedly compiled")
            self.assertIn("RequestPolicy", result.stdout)

    def test_api_dependency_is_on_consumer_compile_classpath(self):
        with tempfile.TemporaryDirectory() as temp:
            project = self.copy_project(temp)
            network = project / "gradle-modules/network/build.gradle.kts"
            network.write_text(network.read_text().replace('api(project(":model"))','implementation(project(":model"))'))
            result = self.build(project)
            self.assertNotEqual(result.returncode, 0, "consumer unexpectedly compiled with model hidden")
            self.assertIn("UserId", result.stdout)


class JPMSBoundaryTests(unittest.TestCase):
    def compile_and_run(self, source_root, out):
        compile_result = run(["javac", "--release", "17", "--module-source-path", str(source_root),
                              "-d", str(out), "-m", "org.example.core,org.example.app"], source_root.parent)
        if compile_result.returncode:
            return compile_result, None
        execution = run(["java", "--module-path", str(out), "-m", "org.example.app/com.example.app.Main"], source_root.parent)
        return compile_result, execution

    def test_exported_api_compiles_and_runs(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "src"
            shutil.copytree(JPMS_SOURCE, source)
            compile_result, execution = self.compile_and_run(source, Path(temp) / "mods")
            self.assertEqual(compile_result.returncode, 0, compile_result.stdout)
            self.assertIsNotNone(execution)
            self.assertEqual(execution.returncode, 0, execution.stdout)
            self.assertEqual(execution.stdout.strip(), "42")

    def test_unexported_package_is_not_accessible_to_requiring_module(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "src"
            shutil.copytree(JPMS_SOURCE, source)
            main = source / "org.example.app/com/example/app/Main.java"
            main.write_text('''package com.example.app;\nimport com.example.core.impl.Engine;\npublic final class Main { public static void main(String[] args) { System.out.println(Engine.add(20, 22)); } }\n''')
            compile_result, execution = self.compile_and_run(source, Path(temp) / "mods")
            self.assertNotEqual(compile_result.returncode, 0)
            self.assertIn("does not export", compile_result.stdout)
            self.assertIsNone(execution)


if __name__ == "__main__":
    unittest.main(verbosity=2)
