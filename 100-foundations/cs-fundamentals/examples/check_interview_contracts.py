"""Run the interview guide's actual examples and compose their evidence."""
from pathlib import Path
import ast
import contextlib
import hashlib
import io
import json
import re
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = HERE.parent / "interview-prep/common-mistakes.md"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    fragments = re.findall(r"```python\n(.*?)```", CHAPTER.read_text(), re.S)
    assert len(fragments) == 2
    counts = []
    for index, source in enumerate(fragments):
        count = sum(isinstance(node, ast.Assert) for node in ast.walk(ast.parse(source)))
        assert count == [3, 6][index]
        exec(compile(source, str(CHAPTER) + f":fragment-{index + 1}", "exec"), {"__name__": f"interview_fragment_{index}"})
        counts.append(count)
    cache = HERE / "interview_cache_demo.py"
    cache_assertions = sum(isinstance(node, ast.Assert) for node in ast.walk(ast.parse(cache.read_text())))
    assert cache_assertions == 11
    captured = io.StringIO()
    with contextlib.redirect_stdout(captured):
        runpy.run_path(str(cache), run_name="__main__")
    assert captured.getvalue().strip() == "11 LRU demonstration assertions passed"
    result = subprocess.run([sys.executable, str(HERE / "check_interview_contracts_kotlin.py")], capture_output=True, text=True, timeout=150)
    assert result.returncode == 0, result.stderr
    native = json.loads(result.stdout)
    inputs = [CHAPTER, Path(__file__).resolve(), cache, HERE / "InterviewContracts.kt", HERE / "check_interview_contracts_kotlin.py"]
    print(json.dumps({
        "new_named_suites": 0,
        "actual_Python_fragments": len(fragments),
        "fragment_assertions": counts,
        "complete_Python_LRU_main_assertions": cache_assertions,
        "native_Kotlin": native,
        "inputs": [{"input_path": str(p.relative_to(ROOT)), "sha256": digest(p)} for p in inputs],
        "Python_runtime": sys.version,
        "scope": "Two actual reader fragments, a complete Python LRU main and the complete native study program. Main/fragment overlaps are separate executions, not new distinct suites. Historical original regressions are recorded separately."
    }, indent=2))

if __name__ == "__main__":
    main()
