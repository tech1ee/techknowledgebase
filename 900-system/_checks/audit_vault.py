"""Structural audit, not a semantic/pedagogical score. Requires PyYAML 6.x."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
import yaml


def without_code(text):
    lines, fence = [], None
    for line in text.splitlines():
        match = re.match(r"^\s*(`{3,}|~{3,})", line)
        if match:
            marker = match.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            lines.append("")
        else:
            lines.append(line if fence is None else "")
    return re.sub(r"`+[^`\n]*`+", "", "\n".join(lines))


def extract_mermaid_blocks(text):
    blocks, current, fence = [], [], None
    for line in text.splitlines():
        match = re.match(r"^\s*(`{3,}|~{3,})\s*(\S*)", line)
        if match:
            marker, lang = match.group(1), match.group(2).lower()
            if fence is None:
                fence = (marker, lang)
                if lang == "mermaid":
                    current = []
            elif marker[0] == fence[0][0] and len(marker) >= len(fence[0]):
                if fence[1] == "mermaid":
                    blocks.append("\n".join(current))
                fence, current = None, []
        elif fence is not None and fence[1] == "mermaid":
            current.append(line)
    return blocks


def find_mermaid_duplicate_labels(block):
    first_line = next(
        (ln.strip() for ln in block.splitlines() if ln.strip() and not ln.strip().startswith("%%")),
        "",
    )
    if not re.match(r"^(flowchart|graph)\b", first_line):
        return []
    node_pattern = re.compile(
        r'(?:^|[\s>|-])([A-Za-z_][A-Za-z0-9_]*)\s*(\["[^"]*"\]|\[[^\]"]+\]|\{"[^"]*"\}|\{[^}"]+\}|\(\("[^"]*"\)\)|\(\([^)"]+\)\)|\("[^"]*"\)|\([^)"]+\))'
    )
    seen = {}
    conflicts = []
    for raw_line in block.splitlines():
        line = raw_line.strip()
        if not line or line == "end" or line.startswith(("%%", "flowchart", "graph", "sequenceDiagram", "stateDiagram", "subgraph", "style ", "classDef ", "class ", "linkStyle ", "click ")):
            continue
        for node_id, label_expr in node_pattern.findall(line):
            norm = re.sub(r"\s+", " ", label_expr.strip())
            if node_id in seen and seen[node_id] != norm:
                conflicts.append(f"{node_id}: {seen[node_id]} vs {norm}")
            else:
                seen[node_id] = norm
    return conflicts


def gh_slug(heading):
    s = heading.strip().lower()
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"[^\w\s-]", "", s)
    return re.sub(r" ", "-", s)


def extract_heading_anchors(text):
    anchors, counts, fence = set(), {}, None
    for line in text.splitlines():
        m = re.match(r"^\s*(`{3,}|~{3,})", line)
        if m:
            marker = m.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            continue
        if fence is not None:
            continue
        hm = re.match(r"^#{1,6}\s+(.*)$", line)
        if hm:
            base = gh_slug(hm.group(1))
            n = counts.get(base, 0)
            counts[base] = n + 1
            anchors.add(base if n == 0 else f"{base}-{n}")
    return anchors


def has_escaped_underscore_in_text(expr):
    pos = 0
    while True:
        idx = expr.find(r"\text{", pos)
        if idx == -1:
            return False
        depth, i = 1, idx + 6
        while i < len(expr) and depth > 0:
            if expr[i] == "\\" and i + 1 < len(expr):
                if expr[i + 1] == "_":
                    return True
                i += 2
                continue
            if expr[i] == "{":
                depth += 1
            elif expr[i] == "}":
                depth -= 1
            i += 1
        pos = i


def find_github_math_issues(body):
    issues = []
    lines = body.splitlines()
    in_display = False
    for idx, line in enumerate(lines):
        if re.match(r"^\s*\$\$\s*$", line):
            if not in_display:
                if re.match(r"^\s+\$\$\s*$", line):
                    prev = lines[idx - 1] if idx > 0 else ""
                    if prev.strip():
                        issues.append(("indented_display_math_no_blank_line", f"line {idx + 1}: add a blank line before indented $$"))
                in_display = True
            else:
                in_display = False
    display_exprs = [m.group(0) for m in re.finditer(r"\$\$[\s\S]*?\$\$", body)]
    scrubbed = re.sub(r"\$\$[\s\S]*?\$\$", " ", body)
    scrubbed = re.sub(r"<span[^>]*>\$</span>", " ", scrubbed, flags=re.IGNORECASE)
    scrubbed = scrubbed.replace(r"\$", "  ")
    inline_exprs = [m.group(0) for m in re.finditer(r"(?<!\$)\$(?!\s|\$)([^$\n]*?(?<!\s))\$(?!\$|\d)", scrubbed)]
    for expr in display_exprs + inline_exprs:
        if re.search(r"\\(\||,|%|;|!|:)", expr):
            issues.append(("github_math_escaped_punctuation", f"Replace escaped punctuation (\\|, \\,, \\%, \\;, \\!, \\:) inside math with TeX macros or plain text: {expr[:48]}"))
        if has_escaped_underscore_in_text(expr):
            issues.append(("github_math_text_underscore", f"Avoid \\_ inside \\text{{}} for GitHub math rendering: {expr[:48]}"))
    return issues


def audit(root, selected=None):
    root = Path(root).resolve()
    files = sorted(p for p in root.rglob("*.md") if not any(
        part.startswith(".") or part in {"node_modules"}
        for part in p.relative_to(root).parts))
    by_name = defaultdict(list)
    meta, bodies, raw_bodies, problems = {}, {}, {}, []
    def issue(path, kind, detail):
        problems.append({"file": str(path.relative_to(root)), "kind": kind, "detail": detail})
    for p in files:
        text = p.read_text(encoding="utf-8")
        m = re.match(r"\A---\n(.*?)\n---\s*\n", text, re.S)
        body, data = text, {}
        if m:
            body = text[m.end():]
            try:
                data = yaml.safe_load(m.group(1))
                if not isinstance(data, dict):
                    raise ValueError("frontmatter must be a mapping")
            except (yaml.YAMLError, ValueError) as error:
                issue(p, "invalid_frontmatter", str(error)); data = {}
        elif p.name != "README.md":
            issue(p, "missing_frontmatter", "No leading YAML block")
        if m:
            for field in ("title", "created", "modified", "type", "tags"):
                if not data.get(field):
                    issue(p, "missing_field", field)
        meta[p], bodies[p], raw_bodies[p] = data, without_code(body), body
        by_name[p.stem].append(p)
        aliases = data.get("aliases", [])
        if isinstance(aliases, str): aliases = [aliases]
        if isinstance(aliases, list):
            for alias in aliases:
                if isinstance(alias, str) and p not in by_name[alias]: by_name[alias].append(p)
    anchors_by_file = {p: extract_heading_anchors(raw_bodies[p]) for p in files}
    for p in files:
        references = bodies[p] + "\n" + str(meta[p].get("related", [])) + "\n" + str(meta[p].get("prerequisites", []))
        for raw in sorted(set(re.findall(r"\[\[([^\]]+)\]\]", references))):
            target = raw.replace("\\|", "|").split("|", 1)[0].split("#", 1)[0].strip()
            if not target: continue
            if Path(target).suffix and Path(target).suffix != ".md":
                candidates = [f for f in root.rglob(Path(target).name) if f.is_file()]
            elif "/" in target:
                target = target.removesuffix(".md") + ".md"
                local = (p.parent / target).resolve()
                exact = (root / target).resolve()
                candidates = [local] if local in files else ([exact] if exact in files else
                             [f for f in files if str(f.relative_to(root)).endswith("/" + target)])
            else:
                candidates = by_name.get(target.removesuffix(".md"), [])
            if not candidates: issue(p, "unresolved_wikilink", raw)
            elif len(candidates) > 1: issue(p, "ambiguous_wikilink", raw)
        for raw in re.findall(r"\]\(([^)]+)\)", bodies[p]):
            target = raw.strip().split(' "', 1)[0].strip("<>")
            if urlsplit(target).scheme: continue
            rel_part, anchor = (target.split("#", 1) + [""])[:2]
            rel_part = unquote(rel_part)
            resolved_target = p if not rel_part else (p.parent / rel_part).resolve()
            if rel_part and not resolved_target.exists():
                issue(p, "missing_local_link", rel_part)
            elif anchor and resolved_target in anchors_by_file and anchor not in anchors_by_file[resolved_target]:
                issue(p, "missing_heading_anchor", f"{rel_part}#{anchor}")
        if re.search(r"\\\[|\\\(", bodies[p]):
            issue(p, "unsupported_math_delimiter", "Use $...$ or $$...$$ instead of \\(...\\) or \\[...\\]")
        if re.search(r"\\operatorname\b", bodies[p]):
            issue(p, "github_operatorname_math", "Replace \\operatorname with \\mathrm or standard LaTeX operator for GitHub rendering")
        for kind, detail in find_github_math_issues(bodies[p]):
            issue(p, kind, detail)
        for block in extract_mermaid_blocks(raw_bodies[p]):
            for conflict in find_mermaid_duplicate_labels(block):
                issue(p, "mermaid_duplicate_node_label", conflict)
    if selected is not None:
        chosen = {str(Path(s).resolve().relative_to(root)) for s in selected}
        problems = [i for i in problems if i["file"] in chosen]
    return {
        "generated": str(date.today()),
        "scope": "Markdown excluding hidden directories and node_modules",
        "limits": "No fact checking, HTTP checks, full Mermaid rendering, or learning-quality score; links inside code fences are excluded",
        "file_count": len(files),
        "zones": dict(sorted(Counter(str(p.relative_to(root).parts[0]) for p in files).items())),
        "duplicate_stems": {n: [str(p.relative_to(root)) for p in ps] for n, ps in by_name.items()
                            if len(ps) > 1 and all(p.stem == n for p in ps)},
        "issue_counts": dict(Counter(i["kind"] for i in problems)),
        "issues": problems,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--files", nargs="*")
    parser.add_argument("--strict", action="store_true", help="Fail if selected scope has structural issues")
    args = parser.parse_args()
    result = audit(args.root, args.files)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.strict and result["issues"]: raise SystemExit(1)
