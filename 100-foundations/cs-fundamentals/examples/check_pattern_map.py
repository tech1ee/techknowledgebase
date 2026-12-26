"""Execute the learning map's actual worked fragments; no new suite credit."""
from pathlib import Path
import ast
import hashlib
import json
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = HERE.parent / "patterns/patterns-overview.md"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    text = CHAPTER.read_text()
    fragments = re.findall(r"```python\n(.*?)```", text, re.S)
    assert len(fragments) == 3
    expected = [3, 4, 3]
    counts = []
    for index, source in enumerate(fragments):
        count = sum(isinstance(node, ast.Assert) for node in ast.walk(ast.parse(source)))
        assert count == expected[index]
        scope = {"__name__": f"pattern_map_fragment_{index}"}
        exec(compile(source, str(CHAPTER) + f":fragment-{index + 1}", "exec"), scope)
        counts.append(count)
    local = {p.stem: p for p in CHAPTER.parent.glob("*.md") if p != CHAPTER}
    linked = set(re.findall(r"\[\[([^\]|#]+)", text))
    assert len(local) == 17 and set(local) <= linked
    language = json.loads((ROOT / "900-system/_audits/english-migration-2026-10-30.json").read_text())
    reviewed = {r["file"]: r for r in language["files"] if r["language_status"] == "english-editorially-reviewed"}
    targets = []
    for path in sorted(local.values()):
        relative = str(path.relative_to(ROOT))
        assert reviewed[relative]["sha256"] == digest(path)
        targets.append({"path": relative, "sha256": digest(path)})
    inputs = [CHAPTER, Path(__file__).resolve(), HERE / "dp_models.py", HERE / "string_models.py"]
    print(json.dumps({
        "new_named_suites": 0,
        "worked_Python_fragments": len(fragments),
        "fragment_assertions": counts,
        "reviewed_pattern_targets": targets,
        "unchanged_imported_models": ["dp_models.py", "string_models.py"],
        "inputs": [{"input_path": str(p.relative_to(ROOT)), "sha256": digest(p)} for p in inputs],
        "Python_version": sys.version,
        "scope": "Three actual reader fragments executed; no existing algorithm suites rerun or recredited. Seventeen linked pattern targets are already reviewed and retain their hashes."
    }, indent=2))

if __name__ == "__main__":
    main()
