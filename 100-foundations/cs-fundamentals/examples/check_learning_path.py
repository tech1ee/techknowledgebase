"""Execute the learning route's actual examples; add no algorithm suite credit."""
from pathlib import Path
import ast
import hashlib
import json
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = HERE.parent / "_meta/learning-path.md"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    source = CHAPTER.read_text()
    fragments = re.findall(r"```python\n(.*?)```", source, re.S)
    assert len(fragments) == 3
    counts = []
    for index, fragment in enumerate(fragments):
        count = sum(isinstance(node, ast.Assert) for node in ast.walk(ast.parse(fragment)))
        assert count == [3, 4, 4][index]
        exec(compile(fragment, str(CHAPTER) + f":fragment-{index + 1}", "exec"), {"__name__": f"learning_fragment_{index}"})
        counts.append(count)
    modules = set()
    for module in tuple(sys.modules.values()):
        filename = getattr(module, "__file__", None)
        if filename:
            path = Path(filename).resolve()
            if path.parent == HERE and path != Path(__file__).resolve():
                modules.add(path)
    expected = {"graph_models.py", "graph_algorithm_models.py", "topological_models.py", "interval_models.py"}
    assert {p.name for p in modules} == expected
    inputs = [CHAPTER, Path(__file__).resolve(), *sorted(modules)]
    print(json.dumps({
        "worked_Python_fragments": 3,
        "fragment_assertions": counts,
        "new_named_suites": 0,
        "unchanged_imported_models": sorted(p.name for p in modules),
        "inputs": [{"input_path": str(p.relative_to(ROOT)), "sha256": digest(p)} for p in inputs],
        "Python_version": sys.version,
        "scope": "Actual loop/ownership, dependency-order/blocked-residual and interval-endpoint examples executed. Four unchanged imported models retain prior suite credit. These worked checks do not certify a learner's mastery."
    }, indent=2))

if __name__ == "__main__":
    main()
