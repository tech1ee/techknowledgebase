"""Validate the copyable authoring example with CommonMark and safe YAML parsing.

Use the existing local parser environment; no packages are installed here.
The optional legacy source records historical schema observations separately.
"""
from pathlib import Path
import argparse
import ast
import datetime
import hashlib
import importlib.metadata
import inspect
import json
import sys
from markdown_it import MarkdownIt
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = HERE.parent / "_meta/template-deep-dive.md"
POLICY = ROOT / "900-system/_meta/frontmatter-standard.md"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def strip_frontmatter_markers(content):
    lines = content.strip().splitlines()
    assert lines[0] == lines[-1] == "---"
    return "\n".join(lines[1:-1])

def main():
    arguments = argparse.ArgumentParser()
    arguments.add_argument("--legacy-source", type=Path)
    args = arguments.parse_args()
    parser = MarkdownIt("commonmark")
    tokens = parser.parse(CHAPTER.read_text())
    fences = [token for token in tokens if token.type == "fence"]
    assert sorted(token.info for token in fences) == ["markdown", "mermaid", "mermaid", "yaml"]
    assert sum(token.type == "heading_open" and token.tag == "h1" for token in tokens) == 1
    metadata_text = next(token.content for token in fences if token.info == "yaml")
    metadata = yaml.safe_load(strip_frontmatter_markers(metadata_text))
    sample = next(token.content for token in fences if token.info == "markdown")
    sample_tokens = parser.parse(sample)
    programs = [token.content for token in sample_tokens if token.type == "fence"]
    assert len(programs) == 1
    assert [token.info for token in sample_tokens if token.type == "fence"] == ["python"]
    heading_index = next(i for i, token in enumerate(sample_tokens) if token.type == "heading_open" and token.tag == "h1")
    sample_title = sample_tokens[heading_index + 1].content
    schema = {
        "mapping": isinstance(metadata, dict),
        "title_matches_sample": metadata["title"] == sample_title,
        "selected_draft_status": metadata["status"] == "draft",
        "content_type": metadata["type"] == "deep-dive",
        "language": metadata["lang"] == "en",
        "numeric_difficulty": type(metadata["difficulty"]) is int and 1 <= metadata["difficulty"] <= 10,
        "prerequisite_strings": all(isinstance(v, str) and v.startswith("[[") and v.endswith("]]") for v in metadata["prerequisites"]),
        "related_strings": all(isinstance(v, str) and v.startswith("[[") and v.endswith("]]") for v in metadata["related"]),
        "forward_strings": all(isinstance(v, str) and v.startswith("[[") and v.endswith("]]") for v in metadata["unlocks"]),
        "real_date_order": datetime.date.fromisoformat(metadata["created"]) <= datetime.date.fromisoformat(metadata["modified"]),
        "topic_and_type_tags": any(v.startswith("topic/") for v in metadata["tags"]) and any(v.startswith("type/") for v in metadata["tags"]),
    }
    assert len(schema) == 11 and all(schema.values()), schema
    program = programs[0]
    tree = ast.parse(program)
    assertions = sum(isinstance(node, ast.Assert) for node in ast.walk(tree))
    assert assertions == 6
    assert sum(isinstance(node, ast.Try) for node in ast.walk(tree)) == 1
    exec(compile(program, str(CHAPTER) + ":copyable-example", "exec"), {"__name__": "copyable_hash_example"})
    policy = POLICY.read_text()
    assert '| `draft \\| review \\| complete` | `draft` |' in policy
    assert '| `draft \\| review \\| complete` | `published` |' not in policy
    legacy = None
    if args.legacy_source:
        old_tokens = parser.parse(args.legacy_source.read_text())
        old_yaml = next(token.content for token in old_tokens if token.type == "fence" and token.info == "yaml")
        old = yaml.safe_load(strip_frontmatter_markers(old_yaml))
        assert old["status"] == "draft | review | complete"
        assert isinstance(old["prerequisites"][0], list)
        legacy = {"snapshot": str(args.legacy_source), "sha256": digest(args.legacy_source), "status_literal": old["status"], "first_prerequisite_type": type(old["prerequisites"][0]).__name__, "scope": "Original YAML parses, but status is an unselected literal and the bare wiki link has collection shape rather than string shape. Historical observations receive no new suite credit."}
    dependency_files = [Path(inspect.getfile(MarkdownIt)), Path(yaml.__file__)]
    inputs = [CHAPTER, Path(__file__).resolve(), POLICY]
    print(json.dumps({
        "new_named_suites": 0,
        "copyable_Markdown_examples": 1,
        "Python_assertions": assertions,
        "published_expected_capacity_rejections": 1,
        "metadata_conditions": schema,
        "top_level_fence_types": [token.info for token in fences],
        "inner_fence_type": "python",
        "legacy_observations": legacy,
        "inputs": [{"input_path": str(p.relative_to(ROOT)), "sha256": digest(p)} for p in inputs],
        "runtime": {"executable": sys.executable, "version": sys.version},
        "parser_versions": {name: importlib.metadata.version(name) for name in ["markdown-it-py", "PyYAML"]},
        "parser_entry_sources": [{"path": str(p), "sha256": digest(p)} for p in dependency_files],
        "scope": "CommonMark parsing verifies intact outer/inner fences; safe YAML verifies the actual example's shape. One complete published program executes. Only the narrow metadata policy patch is checked in the wider unreviewed policy chapter. Native Obsidian rendering, full CommonMark/YAML conformance, new algorithm implementations and new named suites are not claimed."
    }, indent=2))

if __name__ == "__main__":
    main()
