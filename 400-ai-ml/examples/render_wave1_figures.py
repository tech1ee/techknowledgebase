from __future__ import annotations

import shutil
import subprocess
from html import escape
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "figures"

BG = "#FCFBF8"
INK = "#16202A"
MUTED = "#3F4E5C"
GRID = "#E2E7EC"
BORDER = "#CBD5E1"

C_USER = ("#FFF4ED", "#C2410C")
C_HARNESS = ("#ECFDF5", "#047857")
C_CONTEXT = ("#EFF6FF", "#1D4ED8")
C_API = ("#F5F3FF", "#6D28D9")
C_MODEL = ("#EEF2FF", "#3730A3")
C_HW = ("#F8FAFC", "#334155")
C_WARN = ("#FEF2F2", "#B91C1C")
C_OBS = ("#FFFBEB", "#B45309")

FONT = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"


def _channel_lum(c: int) -> float:
    s = c / 255.0
    return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4


def contrast_ratio(fg: tuple[int, int, int], bg: tuple[int, int, int]) -> float:
    l1 = 0.2126 * _channel_lum(fg[0]) + 0.7152 * _channel_lum(fg[1]) + 0.0722 * _channel_lum(fg[2])
    l2 = 0.2126 * _channel_lum(bg[0]) + 0.7152 * _channel_lum(bg[1]) + 0.0722 * _channel_lum(bg[2])
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def svg_header(w: int, h: int, title: str, subtitle: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        "<defs>",
        '<marker id="arrow" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">',
        f'<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{INK}"/>',
        "</marker>",
        '<marker id="arrow-muted" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">',
        f'<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{MUTED}"/>',
        "</marker>",
        '<marker id="arrow-warn" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">',
        f'<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{C_WARN[1]}"/>',
        "</marker>",
        '<marker id="arrow-obs" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">',
        f'<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{C_OBS[1]}"/>',
        "</marker>",
        '<marker id="arrow-ok" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">',
        f'<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{C_HARNESS[1]}"/>',
        "</marker>",
        '<marker id="arrow-ctx" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">',
        f'<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{C_CONTEXT[1]}"/>',
        "</marker>",
        "</defs>",
        f'<rect width="{w}" height="{h}" rx="12" fill="{BG}" stroke="{BORDER}" stroke-width="1.5"/>',
        f'<text x="32" y="40" font-family="{FONT}" font-size="22" font-weight="700" fill="{INK}">{escape(title)}</text>',
        f'<text x="32" y="62" font-family="{FONT}" font-size="13.5" fill="{MUTED}">{escape(subtitle)}</text>',
    ]


def box(
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    lines: list[str],
    palette: tuple[str, str],
    rx: int = 10,
    title_size: int = 14.5,
    body_size: int = 12.2,
    line_step: float = 18.0,
    mono_body: bool = False,
) -> str:
    fill, stroke = palette
    parts = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>',
        f'<text x="{x + 14}" y="{y + 24}" font-family="{FONT}" font-size="{title_size}" font-weight="700" fill="{INK}">{escape(title)}</text>',
    ]
    bf = MONO if mono_body else FONT
    for idx, line in enumerate(lines):
        stripped = line.lstrip(" ")
        indent_px = (len(line) - len(stripped)) * 5.5
        ly = y + 45 + idx * line_step
        parts.append(
            f'<text x="{x + 14 + indent_px}" y="{ly}" font-family="{bf}" font-size="{body_size}" fill="{MUTED}">{escape(stripped)}</text>'
        )
    return "\n".join(parts)


def pill(x: float, y: float, w: float, h: float, text: str, palette: tuple[str, str]) -> str:
    fill, stroke = palette
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>'
        f'<text x="{x + w/2}" y="{y + h/2 + 4.5}" text-anchor="middle" font-family="{FONT}" font-size="11.5" font-weight="600" fill="{stroke}">{escape(text)}</text>'
    )


def arrow(x1: float, y1: float, x2: float, y2: float, color: str = INK, dashed: bool = False, marker: str = "arrow") -> str:
    dash = ' stroke-dasharray="5,4"' if dashed else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.9"{dash} marker-end="url(#{marker})"/>'


def bi_arrow(x1: float, y1: float, x2: float, y2: float, color: str = INK, dashed: bool = False, marker: str = "arrow") -> str:
    dash = ' stroke-dasharray="5,4"' if dashed else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.9"{dash} marker-start="url(#{marker})" marker-end="url(#{marker})"/>'


def path_arrow(d: str, color: str = INK, dashed: bool = False, marker: str = "arrow") -> str:
    dash = ' stroke-dasharray="5,4"' if dashed else ""
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.9"{dash} marker-end="url(#{marker})"/>'


def render_modern_ai_stack() -> str:
    w, h = 1140, 790
    s = svg_header(
        w,
        h,
        "The 7-Layer Modern AI Stack: From Product Surface to Silicon",
        "Recurring reference map — every chapter zooms into one layer of this architecture.",
    )
    layers = [
        ("Layer 0 · Product Surface", ["ChatGPT · Claude · OpenAI Codex · Grok Build (formerly Cursor) · Custom Apps", "Streaming chat UI, diffs, voice/vision input, approval prompts, Canvas"], C_USER),
        ("Layer 1 · Harness & Control Plane", ["Agent loop, CLAUDE.md / AGENTS.md, lazy SKILL.md, deterministic Hooks, Subagents", "Enforces permissions, approval policies, budgets, and OS / MicroVM sandboxes"], C_HARNESS),
        ("Layer 2 · Context, Retrieval & Tools", ["Context builder, KV-cache prefix layout, Hybrid RAG (BM25 + dense + rerank)", "MCP servers (stdio / Streamable HTTP), shell/file/LSP tools, external APIs"], C_CONTEXT),
        ("Layer 3 · Model API & Protocol Layer", ["OpenAI Responses API · Anthropic Messages API · Google Gemini API", "SSE token streams, JSON Schema constrained decoding, retries, idempotency keys"], C_API),
        ("Layer 4 · Inference Engine & Scheduler", ["vLLM (PagedAttention) · SGLang (RadixAttention) · llama.cpp · MLX", "Continuous batching, prefill/decode disaggregation, KV cache, speculative decoding"], C_MODEL),
        ("Layer 5 · Neural Network (Transformer)", ["Tokenizer (BPE) → Token Embeddings → N × [RMSNorm, GQA/MLA Attention + RoPE, SwiGLU/MoE]", "Post-trained via SFT, DPO, and RLVR / GRPO; outputs vocabulary logits"], C_MODEL),
        ("Layer 6 · Hardware & Compute", ["GPU Tensor Cores (FP16/BF16/FP8/FP4), HBM bandwidth, NVLink / RDMA, Apple Silicon UMA", "Prefill is typically compute-bound; low-batch decode is typically memory-bandwidth-bound"], C_HW),
    ]
    lx, lw, lh, gap = 36, 768, 76, 15
    y = 84
    for idx, (title, lines, pal) in enumerate(layers):
        s.append(box(lx, y, lw, lh, title, lines, pal))
        if idx < len(layers) - 1:
            s.append(arrow(lx + 235, y + lh, lx + 235, y + lh + gap))
            s.append(arrow(lx + 520, y + lh + gap, lx + 520, y + lh, color=MUTED, marker="arrow-muted"))
        y += lh + gap

    s.append(f'<text x="{lx + 246}" y="172" font-family="{FONT}" font-size="11.5" fill="{INK}">request / prompt</text>')
    s.append(f'<text x="{lx + 532}" y="172" font-family="{FONT}" font-size="11.5" fill="{MUTED}">tokens / proposals</text>')

    rx, rw = 836, 272
    s.append(box(rx, 84, rw, 236, "Cross-Cutting Plane 1", [
        "Trust & Security Boundaries",
        "",
        "• Server AuthN / AuthZ & tenant scope",
        "• Untrusted prompt / web / file data",
        "• Model has ZERO execution authority",
        "• Sandbox + approval gate before",
        "  any external side effect",
        "• OWASP LLM & Agentic Top 10 (2026)",
    ], C_WARN))

    s.append(box(rx, 338, rw, 200, "Cross-Cutting Plane 2", [
        "Observability, Evals & Cost",
        "",
        "• OpenTelemetry gen_ai.* traces",
        "• Held-out evals & pass^k reliability",
        "• Decimal usage & cache-hit ledger",
        "• Canary rollouts & rollback bundles",
    ], C_OBS))

    s.append(box(rx, 556, rw, 168, "How to Read This Diagram", [
        "• Solid ↓ : Request moving down stack",
        "• Muted ↑ : Streamed tokens / results",
        "• Red dashed ← : Policy & sandbox checks",
        "• Amber dashed → : Traces, evals & cost",
        "• Model predicts; Harness enforces",
        "• Teaching map (closed apps vary)",
    ], C_HW))

    for ty in (122, 213, 304):
        s.append(arrow(rx, ty, lx + lw, ty, color=C_WARN[1], dashed=True, marker="arrow-warn"))
    for ty in (395, 486):
        s.append(arrow(lx + lw, ty, rx, ty, color=C_OBS[1], dashed=True, marker="arrow-obs"))

    s.append("</svg>")
    return "\n".join(s)


def render_chatgpt_anatomy() -> str:
    w, h = 1140, 646
    s = svg_header(
        w,
        h,
        "Anatomy of a ChatGPT Request: Illustrative Contract-Level Architecture",
        "From user message to context assembly, model routing, tool dispatcher, and streamed SSE tokens.",
    )
    s.append(box(52, 92, 198, 122, "1. Client Surface", [
        "Web / Desktop / Mobile",
        "Chat, Projects, Canvas",
        "Voice / Image uploads",
        "Renders live SSE stream",
    ], C_USER))

    s.append(box(280, 92, 228, 122, "2. Edge & Session Plane", [
        "Auth, plan & rate limits",
        "Loads conversation tree",
        "Selects Project scope",
        "Enforces privacy settings",
    ], C_HARNESS))

    s.append(box(538, 92, 276, 122, "3. Context Assembler", [
        "Static prefix (KV-cacheable):",
        "  System + tool definitions",
        "Dynamic suffix:",
        "  Memory + Project files + history",
    ], C_CONTEXT))

    s.append(box(844, 92, 260, 122, "4. Router & Reasoning LLM", [
        "Routes tier / reasoning effort",
        "Prefill + autoregressive decode",
        "Emits either text tokens OR",
        "structured tool call proposals",
    ], C_MODEL))

    s.append(arrow(250, 153, 280, 153))
    s.append(arrow(508, 153, 538, 153))
    s.append(arrow(814, 153, 844, 153))

    s.append(f'<rect x="52" y="256" width="1052" height="202" rx="12" fill="#F8FAFC" stroke="{BORDER}" stroke-width="1.6" stroke-dasharray="6,4"/>')
    s.append(f'<text x="68" y="280" font-family="{FONT}" font-size="13.5" font-weight="700" fill="{INK}">5. Application Tool Dispatcher &amp; Agentic Modes (triggered by model tool calls or user mode selection)</text>')

    s.append(box(70, 298, 236, 140, "Web Search & Fetch", [
        "Queries live search index",
        "Fetches pages / PDFs",
        "Returns cited snippets",
        "Untrusted external text!",
    ], C_CONTEXT))

    s.append(box(328, 298, 240, 140, "Code Interpreter VM", [
        "Sandboxed Linux container",
        "Mounts uploaded CSV/files",
        "Runs Python, inspects errors",
        "Restricted/proxied network",
    ], C_HARNESS))

    s.append(box(590, 298, 236, 140, "File Search & MCP", [
        "Searches Project uploads",
        "Queries connected MCP",
        "Enforces user permissions",
        "Returns chunk excerpts",
    ], C_API))

    s.append(box(848, 298, 238, 140, "Deep Research Mode", [
        "User-selected multi-step mode",
        "Decomposes sub-questions",
        "Combines Web + Python VM",
        "Synthesizes cited report",
    ], C_OBS))

    s.append(path_arrow("M 974 214 L 974 238 L 740 238 L 740 256", color=C_API[1]))
    s.append(path_arrow("M 640 256 L 640 232 L 676 232 L 676 214", color=C_HARNESS[1], marker="arrow-ok"))
    s.append(f'<text x="752" y="234" font-family="{FONT}" font-size="11.5" font-weight="600" fill="{C_API[1]}">tool call proposal → dispatcher</text>')
    s.append(f'<text x="410" y="229" font-family="{FONT}" font-size="11.5" font-weight="600" fill="{C_HARNESS[1]}">tool observation fed back into context</text>')

    s.append(box(52, 486, 634, 132, "6. Safety Checks, Citation Binding & SSE Stream", [
        "• Output classifiers & policy filters inspect generated content",
        "• Citations bind inline links to fetched sources; Canvas applies side-by-side diffs",
        "• Incremental text/events stream back to the client over Server-Sent Events (SSE)",
        "• Closed-product internals are proprietary; this models the public contract.",
    ], C_USER))

    s.append(box(706, 486, 398, 132, "How to Read This Diagram", [
        "• Top row = single fast chat turn (left → right)",
        "• Dashed middle box = optional multi-turn tool loop",
        "• The LLM never runs Python or browses directly;",
        "  platform services execute tools and return text.",
    ], C_HW))

    s.append(path_arrow("M 1086 214 L 1086 244 L 1120 244 L 1120 472 L 660 472 L 660 486", color=INK))
    s.append(path_arrow("M 52 550 L 24 550 L 24 153 L 52 153", color=C_USER[1], dashed=True))
    s.append(f'<text x="17" y="352" text-anchor="middle" font-family="{FONT}" font-size="11.5" font-weight="600" fill="{C_USER[1]}" transform="rotate(-90 17 352)">SSE token stream back to client</text>')

    s.append("</svg>")
    return "\n".join(s)


def render_coding_harness() -> str:
    w, h = 1140, 710
    s = svg_header(
        w,
        h,
        "Inside a Coding Agent Harness: Claude Code, OpenAI Codex & Grok Build",
        "Separating advisory instructions from deterministic hooks, isolated subagents, and OS/cloud sandboxes.",
    )
    s.append(box(32, 88, 336, 190, "1. Context & Config Plane (Advisory)", [
        "• Repo rules: CLAUDE.md / AGENTS.md",
        "  or .cursor/rules/*.mdc / .grok/rules/",
        "• Lazy Skills: index name+description,",
        "  load full SKILL.md only when triggered",
        "• Repo state: git status, open files,",
        "  LSP diagnostics, codebase index",
        "• Auto-compaction mitigates context rot",
        "• Static prefix kept stable for KV cache",
    ], C_CONTEXT))

    s.append(box(400, 88, 340, 190, "2. Agent Control Loop (Harness Core)", [
        "1. Assemble context + tool schemas",
        "2. Call Model API (stream reasoning +",
        "   proposed tool call)",
        "3. Run PreToolUse Hook (exit 2 blocks)",
        "4. Check Approval Policy (Ask/Auto/Plan)",
        "5. Dispatch tool (native or sandboxed)",
        "6. Run PostToolUse Hook (lint / format)",
        "7. Append observation → repeat or finish",
    ], C_HARNESS))

    s.append(box(772, 88, 336, 190, "3. Delegation Plane (Context Hygiene)", [
        "• Subagents (Explore / Plan / Worker):",
        "  fresh isolated context window,",
        "  narrow toolset, returns concise summary",
        "• Git Worktree Isolation:",
        "  separate working directory + branch",
        "  per parallel writer so builds & edits",
        "  never corrupt each other",
        "• Durable checkpoints for long tasks",
    ], C_API))

    s.append(arrow(368, 183, 400, 183))
    s.append(arrow(740, 160, 772, 160))
    s.append(arrow(772, 206, 740, 206, color=MUTED, marker="arrow-muted"))

    s.append(box(32, 316, 520, 212, "4. Tool Execution & Patch Surface", [
        "• Read-only discovery: Glob, Grep (ripgrep), Read, LSP definitions",
        "• Surgical edits: exact search-replace (Edit), unified patch (apply_patch),",
        "  or fast-apply diff models (avoiding whole-file line-number drift)",
        "• Shell execution: build, unit tests, git diff, static checks",
        "• External MCP Servers (JSON-RPC 2.0 over stdio / Streamable HTTP):",
        "  GitHub, Linear, Postgres, browsers — with deferred tool search",
        "• Prompts advise; deterministic hooks, permissions & tests verify!",
    ], C_MODEL))

    s.append(box(584, 316, 524, 212, "5. Security & Enforcement Planes (Hard Controls)", [
        "• Two orthogonal controls (never conflate them!):",
        "  1) Approval Policy + Hooks = WHEN humans/rules block a tool",
        "  2) OS / Cloud Sandbox = WHAT a shell process can physically reach",
        "• Local OS isolation: macOS Seatbelt (sandbox-exec), Linux bubblewrap",
        "  + seccomp-bpf (note: Claude Code Bash sandbox is opt-in; native",
        "  Read/Edit/Write tools follow permission rules + hooks)",
        "• Cloud sandboxes: ephemeral container / MicroVM, secrets outside VM",
    ], C_WARN))

    s.append(path_arrow("M 490 278 L 490 316"))
    s.append(path_arrow("M 650 278 L 650 316", color=C_WARN[1], marker="arrow-warn"))
    s.append(arrow(552, 422, 584, 422, color=C_WARN[1], marker="arrow-warn"))
    s.append(path_arrow("M 292 316 L 292 294 L 440 294 L 440 278", color=C_HARNESS[1], marker="arrow-ok"))

    s.append(box(32, 554, 1076, 126, "How to Read This Diagram & Key Takeaway", [
        "• Blue (Context) shapes what the model sees; Green (Harness Core) runs the loop; Purple (Delegation) isolates noisy transcripts.",
        "• Red (Enforcement) combines permission rules, deterministic hooks, and OS/cloud sandboxes: prose rules in CLAUDE.md or AGENTS.md",
        "  cannot stop a prompt-injected tool call by themselves.",
        "• Claude Code, OpenAI Codex CLI/Cloud, and Grok Build (formerly Cursor) implement these five planes with different defaults.",
    ], C_HW))

    s.append("</svg>")
    return "\n".join(s)


def render_transformer_exploded() -> str:
    w, h = 1160, 770
    s = svg_header(
        w,
        h,
        "Inside a Decoder-Only Transformer: Tensor Shapes & Autoregressive KV-Cache Loop",
        "Data flow from UTF-8 text to next-token ID during prefill and cached single-token decode.",
    )

    s.append(box(32, 92, 236, 94, "1. Input & BPE Tokenizer", [
        'Text: "The parcel was"',
        "Splits into subword IDs:",
        "ids: [B, T]  (int32)",
    ], C_USER, mono_body=True))

    s.append(box(32, 224, 236, 94, "2. Token Embedding Table", [
        "Lookup row per token ID",
        "W_E: [V, d_model]",
        "x_0: [B, T, d_model]",
    ], C_CONTEXT, mono_body=True))

    s.append(arrow(150, 186, 150, 224))

    s.append(f'<rect x="304" y="88" width="522" height="504" rx="14" fill="#F8FAFC" stroke="{C_MODEL[1]}" stroke-width="2"/>')
    s.append(f'<text x="322" y="114" font-family="{FONT}" font-size="14" font-weight="700" fill="{C_MODEL[1]}">3. Repeated N Times (e.g. N = 32..80+ Transformer Layers)</text>')

    s.append(f'<line x1="354" y1="138" x2="354" y2="572" stroke="{C_HARNESS[1]}" stroke-width="3.6"/>')
    s.append(f'<text x="334" y="425" font-family="{FONT}" font-size="12" font-weight="700" fill="{C_HARNESS[1]}" transform="rotate(-90 334 425)">Residual Stream x [B, T, d_model]</text>')

    s.append(box(388, 134, 422, 56, "Pre-Norm: RMSNorm", [
        "Produces normalized h = RMSNorm(x) without shifting mean",
    ], C_HW, title_size=13.5, body_size=11.8))

    s.append(box(388, 206, 422, 154, "Causal Multi-Head / GQA Self-Attention", [
        "• Project from normalized h:  Q = hW_Q,  K = hW_K,  V = hW_V",
        "• Apply RoPE rotation to Q and K (relative positions)",
        "• Read past K,V from cache & append new K,V (prefill T / decode +1)",
        "• Score = (Q K^T) / sqrt(d_k) + Causal Mask M",
        "• Weights = softmax(Score);  Out = (Weights · V) W_O",
        "• Note: MLA instead caches a compressed latent + decoupled RoPE key",
    ], C_MODEL, title_size=13.5, body_size=11.3, line_step=17.5))

    s.append(pill(510, 372, 178, 26, "Residual Add: x = x + Attn", C_HARNESS))

    s.append(box(388, 412, 422, 56, "Pre-Norm: RMSNorm", [
        "Produces normalized h_2 = RMSNorm(x) before feed-forward block",
    ], C_HW, title_size=13.5, body_size=11.8))

    s.append(box(388, 480, 422, 68, "Position-Wise SwiGLU FFN  (or MoE Top-k Router)", [
        "Non-linear per-token transform (~2/3 of dense weights)",
        "MoE routes each token to k of E expert FFNs",
    ], C_API, title_size=13.5, body_size=11.8))

    s.append(pill(510, 558, 178, 26, "Residual Add: x = x + FFN", C_HARNESS))

    s.append(path_arrow("M 268 271 L 312 271 L 312 162 L 354 162"))
    s.append(arrow(354, 162, 388, 162, color=C_HARNESS[1], marker="arrow-ok"))
    s.append(arrow(599, 190, 599, 206))
    s.append(arrow(599, 360, 599, 372))
    s.append(arrow(510, 385, 358, 385, color=C_HARNESS[1], marker="arrow-ok"))
    s.append(arrow(354, 440, 388, 440, color=C_HARNESS[1], marker="arrow-ok"))
    s.append(arrow(599, 468, 599, 480))
    s.append(arrow(599, 548, 599, 558))
    s.append(arrow(510, 571, 358, 571, color=C_HARNESS[1], marker="arrow-ok"))

    s.append(box(862, 92, 268, 102, "4. Final RMSNorm & LM Head", [
        "Last token [B, 1, d_model]",
        "projects to vocab logits:",
        "logits: [B, V] (e.g. 128k)",
    ], C_API, mono_body=True, body_size=11.5))

    s.append(box(862, 214, 268, 126, "5. Decoding & Sampler", [
        "1. Optional grammar mask (-inf)",
        "2. Divide by Temperature T",
        "3. softmax → probabilities",
        "4. Filter (top-k / top-p / min-p)",
        "5. Sample next integer token ID",
    ], C_OBS, body_size=11.8))

    s.append(box(862, 360, 268, 94, "6. Detokenizer (Output Only)", [
        "Maps sampled ID → UTF-8 text",
        'Streams " cracked" to user UI',
        "Not used in decode feedback loop",
    ], C_USER, body_size=11.8))

    s.append(box(862, 474, 268, 118, "Layer KV Cache (HBM)", [
        "Stores past K, V (or MLA latent)",
        "Prefill writes T; Decode reads",
        "all past & appends 1 new token",
    ], C_CONTEXT, body_size=11.8))

    s.append(path_arrow("M 826 143 L 862 143"))
    s.append(arrow(996, 194, 996, 214))
    s.append(arrow(996, 340, 996, 360))
    s.append(bi_arrow(810, 282, 862, 514, color=C_CONTEXT[1], dashed=True, marker="arrow-ctx"))
    s.append(
        f'<g transform="translate(836, 398) rotate(77.4)">'
        f'<rect x="-48" y="-9" width="96" height="17" rx="4" fill="{BG}"/>'
        f'<text x="0" y="3.5" text-anchor="middle" font-family="{FONT}" font-size="10.5" font-weight="600" fill="{C_CONTEXT[1]}">read / write K,V</text>'
        f'</g>'
    )

    s.append(path_arrow("M 1130 277 L 1146 277 L 1146 632 L 150 632 L 150 318", color=C_HARNESS[1], marker="arrow-ok"))
    s.append(f'<text x="640" y="622" text-anchor="middle" font-family="{FONT}" font-size="12" font-weight="700" fill="{C_HARNESS[1]}">Autoregressive Decode Loop: append sampled token ID directly → Step 2 (Token Embeddings)</text>')

    s.append(box(32, 654, 1098, 94, "How to Read This Diagram (Tensor Shapes & Key Distinctions)", [
        "• B = batch size, T = sequence length (tokens), d_model = hidden vector size (e.g., 4,096), V = vocabulary size, d_k = per-head dimension.",
        "• Green feedback arrow returns the integer token ID to Step 2 (Token Embeddings), NOT Step 1 (Tokenizer).",
        "• Blue bidirectional dashed arrow shows Attention both reading cached past K,V entries and appending the new token's K,V entry.",
    ], C_HW, body_size=12))

    s.append("</svg>")
    return "\n".join(s)


def render_vector_and_softmax() -> str:
    w, h = 1140, 540
    s = svg_header(
        w,
        h,
        "Mathematical Intuition: Dot Product vs Cosine Similarity & Softmax Temperature",
        "Exact Python/NumPy computed geometry and probabilities (drawn to scale).",
    )

    s.append(f'<rect x="32" y="84" width="522" height="366" rx="10" fill="#FFFFFF" stroke="{BORDER}" stroke-width="1.3"/>')
    s.append(f'<text x="48" y="109" font-family="{FONT}" font-size="14.5" font-weight="700" fill="{INK}">A. Why Dot Product and Cosine Can Rank Differently</text>')

    ox, oy, scale = 88, 370, 80.0
    s.append(arrow(ox, oy, ox + 412, oy, color=MUTED, marker="arrow-muted"))
    s.append(arrow(ox, oy, ox, oy - 236, color=MUTED, marker="arrow-muted"))
    s.append(f'<text x="{ox + 382}" y="{oy - 8}" font-family="{FONT}" font-size="11.5" fill="{MUTED}">dim 1</text>')
    s.append(f'<text x="{ox - 36}" y="{oy - 224}" font-family="{FONT}" font-size="11.5" fill="{MUTED}">dim 2</text>')
    s.append(f'<path d="M {ox + scale} {oy} A {scale} {scale} 0 0 0 {ox} {oy - scale}" fill="none" stroke="{GRID}" stroke-width="1.5" stroke-dasharray="4,3"/>')

    q = np.array([1.0, 0.2])
    q_unit = q / np.linalg.norm(q)
    a = np.array([0.98, 0.25])
    b = np.array([2.6, 2.2])

    dot_a = float(np.dot(q_unit, a))
    dot_b = float(np.dot(q_unit, b))
    cos_a = float(np.dot(q_unit, a) / np.linalg.norm(a))
    cos_b = float(np.dot(q_unit, b) / np.linalg.norm(b))
    assert cos_a > cos_b and dot_b > dot_a

    def vec_line(v: np.ndarray, color: str, label: str, dx: float, dy: float) -> str:
        x2, y2 = ox + v[0] * scale, oy - v[1] * scale
        return (
            f'<line x1="{ox}" y1="{oy}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="2.8" marker-end="url(#arrow)"/>'
            f'<text x="{x2 + dx:.1f}" y="{y2 + dy:.1f}" font-family="{FONT}" font-size="12" font-weight="700" fill="{color}">{escape(label)}</text>'
        )

    s.append(vec_line(q_unit, C_CONTEXT[1], "", 0, 0))
    s.append(f'<text x="{ox + 18}" y="{oy + 19}" font-family="{FONT}" font-size="12" font-weight="700" fill="{C_CONTEXT[1]}">Unit Query q (||q||=1)</text>')
    s.append(vec_line(a, C_HARNESS[1], f"Doc A (aligned): cos={cos_a:.3f}, dot={dot_a:.2f}", 10, -14))
    s.append(vec_line(b, C_WARN[1], f"Doc B (longer, angled): cos={cos_b:.3f}, dot={dot_b:.2f}", -182, -16))

    s.append(f'<rect x="48" y="402" width="490" height="34" rx="6" fill="#F8FAFC" stroke="{GRID}"/>')
    s.append(f'<text x="60" y="423" font-family="{FONT}" font-size="11.5" fill="{INK}">Cosine picks Doc A (smallest angle); raw Dot Product picks Doc B (larger norm).</text>')

    s.append(f'<rect x="582" y="84" width="526" height="366" rx="10" fill="#FFFFFF" stroke="{BORDER}" stroke-width="1.3"/>')
    s.append(f'<text x="598" y="109" font-family="{FONT}" font-size="14.5" font-weight="700" fill="{INK}">B. Softmax Temperature on Logits [2.4, 1.2, 0.3, -0.5]</text>')

    logits = np.array([2.4, 1.2, 0.3, -0.5])
    tokens = ['"cracked"', '"damaged"', '"open"', '"purple"']
    temps = [(0.3, "T = 0.3 (sharp)", C_HARNESS[1]), (1.0, "T = 1.0 (default)", C_CONTEXT[1]), (2.0, "T = 2.0 (flat)", C_USER[1])]

    base_x, base_y, chart_w, chart_h = 638, 372, 444, 200
    s.append(f'<line x1="{base_x}" y1="{base_y}" x2="{base_x + chart_w}" y2="{base_y}" stroke="{MUTED}" stroke-width="1.3"/>')
    for pct in (0.0, 0.25, 0.5, 0.75, 1.0):
        gy = base_y - pct * chart_h
        s.append(f'<line x1="{base_x}" y1="{gy:.1f}" x2="{base_x + chart_w}" y2="{gy:.1f}" stroke="{GRID}" stroke-width="1"/>')
        s.append(f'<text x="{base_x - 8}" y="{gy + 4:.1f}" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{MUTED}">{int(pct*100)}%</text>')

    for idx_t, (temp, tlabel, tcol) in enumerate(temps):
        lx = 610 + idx_t * 162
        s.append(f'<rect x="{lx}" y="124" width="12" height="12" rx="3" fill="{tcol}"/>')
        s.append(f'<text x="{lx + 18}" y="134" font-family="{FONT}" font-size="11.5" fill="{INK}">{escape(tlabel)}</text>')

    probs_by_t = []
    for temp, _, _ in temps:
        scaled = logits / temp
        ex = np.exp(scaled - np.max(scaled))
        probs = ex / np.sum(ex)
        assert abs(float(np.sum(probs)) - 1.0) < 1e-9
        probs_by_t.append(probs)

    group_w = chart_w / len(tokens)
    bar_w = 24
    for tok_i, tok_name in enumerate(tokens):
        gx = base_x + tok_i * group_w + 18
        for t_i, (_, _, tcol) in enumerate(temps):
            p = float(probs_by_t[t_i][tok_i])
            bh = p * chart_h
            bx = gx + t_i * (bar_w + 4)
            by = base_y - bh
            s.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w}" height="{bh:.1f}" rx="3" fill="{tcol}"/>')
            s.append(f'<text x="{bx + bar_w/2:.1f}" y="{by - 4:.1f}" text-anchor="middle" font-family="{MONO}" font-size="10" fill="{INK}">{p:.2f}</text>')
        s.append(f'<text x="{gx + 40:.1f}" y="{base_y + 19}" text-anchor="middle" font-family="{MONO}" font-size="11.5" fill="{INK}">{escape(tok_name)}</text>')

    s.append(f'<rect x="598" y="402" width="494" height="34" rx="6" fill="#F8FAFC" stroke="{GRID}"/>')
    s.append(f'<text x="610" y="423" font-family="{FONT}" font-size="11.5" fill="{INK}">Lower T concentrates probability on the top logit; higher T flattens the tail.</text>')

    s.append(box(32, 466, 1076, 56, "Key Takeaway", [
        "Geometry (left) governs retrieval & attention alignment; Softmax temperature (right) reshapes raw logits into next-token sampling probabilities.",
    ], C_HW, title_size=13, body_size=12))
    s.append("</svg>")
    return "\n".join(s)


def render_kv_and_attention() -> str:
    w, h = 1140, 548
    s = svg_header(
        w,
        h,
        "Causal Attention Masking & KV-Cache Memory Scaling (MHA vs GQA vs FP8)",
        "Left: illustrative masked-softmax rows (exact sum = 1.00). Right: KV-cache size in GiB across 4K–128K context.",
    )

    s.append(f'<rect x="32" y="84" width="494" height="368" rx="10" fill="#FFFFFF" stroke="{BORDER}" stroke-width="1.3"/>')
    s.append(f'<text x="48" y="109" font-family="{FONT}" font-size="14.5" font-weight="700" fill="{INK}">A. Illustrative Causal Attention Weights</text>')
    s.append(f'<text x="48" y="128" font-family="{FONT}" font-size="11.5" fill="{MUTED}">Each row sums to 1.00 (2-decimal rounding may display 1.01). Future keys masked.</text>')

    raw = np.array([
        [2.0, 0.4, 0.1, 0.2],
        [0.8, 2.2, 0.3, 0.5],
        [0.4, 1.4, 1.2, 0.6],
        [0.2, 2.3, 0.9, 1.5],
    ])
    mask = np.triu(np.ones((4, 4), dtype=bool), k=1)
    masked = np.where(mask, -1e9, raw)
    ex = np.exp(masked - np.max(masked, axis=1, keepdims=True))
    attn = np.where(mask, 0.0, ex / np.sum(ex, axis=1, keepdims=True))
    assert np.allclose(attn.sum(axis=1), np.ones(4))

    masked_bg = (241, 245, 249)
    masked_fg = (51, 65, 85)
    assert contrast_ratio(masked_fg, masked_bg) >= 7.0

    toks = ["The", "parcel", "was", "cracked"]
    gx0, gy0, cell = 136, 168, 62
    for j, t in enumerate(toks):
        s.append(f'<text x="{gx0 + j*cell + cell/2}" y="{gy0 - 10}" text-anchor="middle" font-family="{MONO}" font-size="12" font-weight="700" fill="{INK}">{t}</text>')
    for i, t in enumerate(toks):
        s.append(f'<text x="{gx0 - 10}" y="{gy0 + i*cell + cell/2 + 4}" text-anchor="end" font-family="{MONO}" font-size="12" font-weight="700" fill="{INK}">{t}</text>')
        for j in range(4):
            cx, cy = gx0 + j * cell, gy0 + i * cell
            if mask[i, j]:
                s.append(f'<rect x="{cx}" y="{cy}" width="{cell-4}" height="{cell-4}" rx="6" fill="rgb{masked_bg}" stroke="{GRID}"/>')
                s.append(f'<text x="{cx + (cell-4)/2}" y="{cy + (cell-4)/2 + 4}" text-anchor="middle" font-family="{MONO}" font-size="11" font-weight="600" fill="rgb{masked_fg}">masked</text>')
            else:
                val = float(attn[i, j])
                r = int(235 - val * 205)
                g = int(244 - val * 170)
                b = int(255 - val * 90)
                cell_rgb = (r, g, b)
                white_cr = contrast_ratio((255, 255, 255), cell_rgb)
                dark_cr = contrast_ratio((22, 32, 42), cell_rgb)
                txt_col = "#FFFFFF" if white_cr >= dark_cr else INK
                assert max(white_cr, dark_cr) >= 4.5, f"Contrast below 4.5 for val={val}: {white_cr:.2f} / {dark_cr:.2f}"
                s.append(f'<rect x="{cx}" y="{cy}" width="{cell-4}" height="{cell-4}" rx="6" fill="rgb({r},{g},{b})" stroke="{C_CONTEXT[1]}" stroke-width="1"/>')
                s.append(f'<text x="{cx + (cell-4)/2}" y="{cy + (cell-4)/2 + 4}" text-anchor="middle" font-family="{MONO}" font-size="12.5" font-weight="700" fill="{txt_col}">{val:.2f}</text>')

    s.append(f'<text x="48" y="438" font-family="{FONT}" font-size="11.5" fill="{MUTED}">Synthetic scores show higher query-key alignment concentrating weight ({attn[3, 1]:.2f}).</text>')

    s.append(f'<rect x="554" y="84" width="554" height="368" rx="10" fill="#FFFFFF" stroke="{BORDER}" stroke-width="1.3"/>')
    s.append(f'<text x="570" y="109" font-family="{FONT}" font-size="14.5" font-weight="700" fill="{INK}">B. Single-Request KV Cache Size in GiB (32 Layers, d_head=128)</text>')
    s.append(f'<text x="570" y="128" font-family="{FONT}" font-size="11.5" fill="{MUTED}">Formula: 2 × L × H_kv × d_head × T × bytes / 1024³ (illustrative 8B-class model)</text>')

    ctxs = [4096, 16384, 32768, 65536, 131072]

    def kv_gib(tokens_n: int, n_kv: int, bpe: int) -> float:
        return (2 * 32 * n_kv * 128 * tokens_n * bpe) / (1024**3)

    mha_fp16 = [kv_gib(t, 32, 2) for t in ctxs]
    gqa_fp16 = [kv_gib(t, 8, 2) for t in ctxs]
    gqa_fp8 = [kv_gib(t, 8, 1) for t in ctxs]

    assert abs(mha_fp16[-1] - 64.0) < 1e-6
    assert abs(gqa_fp16[-1] - 16.0) < 1e-6
    assert abs(gqa_fp8[-1] - 8.0) < 1e-6

    px0, py0, pw, ph = 626, 386, 452, 206
    max_gib = 68.0
    s.append(f'<line x1="{px0}" y1="{py0}" x2="{px0 + pw}" y2="{py0}" stroke="{MUTED}" stroke-width="1.3"/>')
    s.append(f'<line x1="{px0}" y1="{py0}" x2="{px0}" y2="{py0 - ph}" stroke="{MUTED}" stroke-width="1.3"/>')
    for gib in (0, 16, 32, 48, 64):
        yy = py0 - (gib / max_gib) * ph
        s.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px0 + pw}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="1"/>')
        s.append(f'<text x="{px0 - 8}" y="{yy + 4:.1f}" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{MUTED}">{gib} GiB</text>')

    def x_pos(t: int) -> float:
        return px0 + (t / 131072.0) * (pw - 24) + 12

    def y_pos(gib: float) -> float:
        return py0 - (gib / max_gib) * ph

    for t, lab in [(4096, "4K"), (16384, "16K"), (32768, "32K"), (65536, "64K"), (131072, "128K")]:
        xp = x_pos(t)
        s.append(f'<text x="{xp:.1f}" y="{py0 + 19}" text-anchor="middle" font-family="{MONO}" font-size="10.5" fill="{MUTED}">{lab}</text>')

    series = [
        (mha_fp16, C_WARN[1], "MHA (32 KV heads, FP16): 64 GiB @ 128K"),
        (gqa_fp16, C_CONTEXT[1], "GQA (8 KV heads, FP16): 16 GiB @ 128K"),
        (gqa_fp8, C_HARNESS[1], "GQA + FP8 KV Cache: 8 GiB @ 128K"),
    ]
    for idx_s, (vals, col, label) in enumerate(series):
        pts = " ".join(f"{x_pos(t):.1f},{y_pos(v):.1f}" for t, v in zip(ctxs, vals))
        s.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.6"/>')
        for t, v in zip(ctxs, vals):
            s.append(f'<circle cx="{x_pos(t):.1f}" cy="{y_pos(v):.1f}" r="4" fill="{col}"/>')
        ly = 152 + idx_s * 21
        s.append(f'<rect x="636" y="{ly - 9}" width="12" height="12" rx="3" fill="{col}"/>')
        s.append(f'<text x="654" y="{ly + 1}" font-family="{FONT}" font-size="11.5" font-weight="600" fill="{INK}">{escape(label)}</text>')

    s.append(f'<text x="570" y="438" font-family="{FONT}" font-size="11.5" fill="{MUTED}">GQA + FP8 cuts single-request KV memory 8×, allowing higher concurrency on one GPU.</text>')

    s.append(box(32, 468, 1076, 62, "How to Read These Plots", [
        "Left: upper-right grey cells are forbidden future tokens (mask = -infinity before softmax). Right: linear KV-cache growth (GiB) per active sequence multiplies by concurrent batch size.",
    ], C_HW, title_size=13, body_size=11.8))
    s.append("</svg>")
    return "\n".join(s)


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    rsvg = shutil.which("rsvg-convert")
    if not rsvg:
        raise FileNotFoundError("rsvg-convert executable not found on PATH")
    specs = {
        "modern-ai-stack-architecture": render_modern_ai_stack,
        "chatgpt-request-anatomy": render_chatgpt_anatomy,
        "coding-agent-harness-anatomy": render_coding_harness,
        "transformer-block-exploded": render_transformer_exploded,
        "vector-dot-cosine-geometry": render_vector_and_softmax,
        "kv-cache-and-attention-viz": render_kv_and_attention,
    }
    for name, fn in specs.items():
        svg_path = FIGURES / f"{name}.svg"
        png_path = FIGURES / f"{name}.png"
        svg_path.write_text(fn() + "\n", encoding="utf-8")
        subprocess.run(
            [rsvg, "-d", "144", "-p", "144", str(svg_path), "-o", str(png_path)],
            check=True,
        )
        print(f"Rendered {svg_path.name} + {png_path.name}")


if __name__ == "__main__":
    main()
