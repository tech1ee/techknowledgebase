---
title: "Standards for Explanatory Depth and Coherent Teaching"
created: 2026-02-10
modified: 2026-12-26
type: reference
status: published
tags:
  - topic/learning
  - type/reference
  - system/guidelines
related:
  - "[[content-levels]]"
  - "[[anti-ai-boilerplate]]"
  - "[[frontmatter-standard]]"
lang: en
---

# Standards for Explanatory Depth and Coherent Teaching

A good chapter changes what a reader can explain, predict, and build. After reading it, they should be able to trace how a system behaves step by step, investigate a failure, or defend a tradeoff in a new example. Length, link counts, and diagram quotas do not establish those outcomes.

This standard replaces legacy mechanical quotas (word counts, compulsory analogies in every section, comments on every line, fixed visual intervals). At the same time, removing quotas is not permission to compress a teaching chapter into a dry, defensive compliance memo. Every concept and deep-dive chapter must meet the positive teaching floor below. Use natural English under [English Language and Translation Standard](english-language-standard.md).

## Define what the chapter teaches

A chapter needs a central question, explicit prerequisites, and an observable outcome. "Understand RAG" is too vague. "Distinguish a retrieval failure from a generation failure and demonstrate both on one query" defines content and practice. Express prerequisites as capabilities and link directly to the chapters that teach them.

Difficulty and quality are independent. An introductory chapter can be precise and deep; a difficult chapter can be poorly explained. The levels in [content-levels](content-levels.md) describe required independence.

## Four-rung escalation inside every concept or deep-dive chapter

1. **Plain-English answer upfront (first 100 words):** Lead with what the concept or tool *is*, what problem it solves, and where the reader feels it in real software (for example, watching tokens stream in ChatGPT or running a coding agent in Claude Code / Codex). Explain what something *does* before listing what it does *not* guarantee.
2. **Visual architecture or geometric blueprint with a beginner legend:** Include at least one canonical visual (Mermaid diagram, dark-mode-safe SVG blueprint, or deterministic quantitative plot) paired with a short **How to read this diagram** legend explaining shapes, arrows, trust boundaries, and one concrete walkthrough.
3. **Concrete mechanism and worked trace:** Show exact numbers, tensor shapes, wire JSON/HTTP frames, SQL schedules, or small runnable code rather than black-box hand-waving. Introduce each technical term at first substantive use with a plain-English definition and/or a link to the glossary or canonical deep dive.
4. **Grouped verification boundaries and transfer practice:** Consolidate caveats, failure modes, and experimental limits into a dedicated **Where this breaks** or **Verification boundaries** section instead of interrupting every paragraph with defensive negations. Never write "phantom rebuttals" debating claims from deleted earlier drafts.

## Build explanations through causes and consequences

Begin with a concrete system behavior, observation, or worked problem. Reveal the mechanism: what enters, what transformation occurs, what comes out, and what determines the result. Diversify domain examples across chapters (coding agents, search engines, multimodal apps, GPU serving, backend services) instead of repeating one fictional store scenario everywhere.

State where an analogy stops applying once the reader has grasped the positive mental model. Cite shared architectural invariants (such as tenant authorization, idempotency, or schema-vs-truth separation) in one crisp link to their authoritative chapters rather than re-litigating the same checklist in every file.

## Make examples executable and useful for diagnosis

Before code, explain the problem and simplifications. After code, explain the significant state change or result, then show where the solution is insufficient. Add comments where the reason for a decision is not evident from the code.

For executable examples, give the exact Python/runtime floor, dependencies, command, and expected result. Distinguish offline contract tests from live-model or deployed-service integrations. End-to-end tutorials should provide both a real pluggable model/runtime path (hosted or local) and a deterministic offline test mode so learners can both verify invariants cleanly and build a real working system.

## Choose visuals for the question being answered

Use a four-tier visual strategy matched to the question:

- **Mermaid** for request sequences, agent loops, state machines, and decision flows (keep graphs focused, use unique node IDs, and add a beginner legend).
- **Hand-crafted SVGs** (with solid dark-mode-safe backgrounds) for canonical layered system architectures, Transformer blocks, memory layouts, and trust boundaries.
- **Deterministic Python plots (SVG + PNG)** for mathematical geometry, probability distributions, attention heatmaps, scaling curves, and roofline models.
- **Generated conceptual illustrations** selectively for chapter-opening visual metaphors where no dense text labels are required.

Keep essential meaning available in prose so screen readers and text-only viewers lose nothing.

## Portable Markdown, math, and knowledge-graph links

For new and revised chapters (especially in the AI track), ensure clean rendering in **both Obsidian and GitHub**:

- Use **standard relative Markdown links** (`[KV cache](../ai-glossary.md#kv-cache)`, `[LLM Fundamentals](llm-fundamentals.md)`) in body prose so links work natively on GitHub as well as in Obsidian. Keep YAML `related:` / `prerequisites:` lists valid for vault tooling.
- Use **standard HTML `<details><summary>...</summary>...</details>`** blocks for collapsible self-check answers so answers stay hidden on both GitHub and Obsidian.
- Use **`$...$` and `$$...$$`** for MathJax/LaTeX math (never `\(...\)` or `\[...\]`), insert a blank line before indented `$$` blocks inside lists, prefer `\mathrm{...}` or standard macros (`\cos`, `\log`) over `\operatorname{...}`, and use `\lVert...\rVert` / `\thinspace` instead of `\|` / `\,` for reliable GitHub rendering.
- Give every link a clear purpose (prerequisite, glossary term, comparison, limitation, or next step) and link the first substantive mention of every non-obvious term.

## Distinguish verified facts from editorial choices

Research primary sources *before* writing each chapter: official specifications, vendor docs, original papers, and authoritative engineering references. Place inline links beside the claims they support, record structured `primary_sources` (`title`, `url`, `accessed`) in frontmatter, and include an annotated **Sources and further reading** section explaining *what* each source teaches and *why* to read it.

Never invent benchmarks, prices, latency targets, or closed-model internals. Label illustrative arithmetic explicitly as worked teaching examples. Keep `modified`, `sources_checked`, and `review_date` accurate and distinct.

## Test transfer to a new situation

Provide a worked example, then change its conditions in an exercise. Each collapsible answer should explain the reasoning and a typical mistake. Automated linters verify frontmatter, local links, heading anchors, math syntax heuristics, and duplicate Mermaid node labels; editorial and cross-model reviews verify truth, native rendering, clarity, and pedagogical value.
