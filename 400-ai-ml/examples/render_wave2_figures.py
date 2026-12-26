from __future__ import annotations

from html import escape
from pathlib import Path
import shutil
import subprocess
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "figures"

FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"

BG = "#FCFBF8"
INK = "#16202A"
MUTED = "#475569"
BORDER = "#CBD5E1"
GRID = "#E2E8F0"

C_USER = ("#FFF7ED", "#C2410C")
C_HARNESS = ("#ECFDF5", "#047857")
C_CONTEXT = ("#EFF6FF", "#1D4ED8")
C_API = ("#F5F3FF", "#6D28D9")
C_MODEL = ("#EEF2FF", "#3730A3")
C_HW = ("#F8FAFC", "#334155")
C_WARN = ("#FEF2F2", "#B91C1C")
C_OBS = ("#FFFBEB", "#B45309")


def _rel_luminance(rgb: tuple[int, int, int]) -> float:
    def ch(v: int) -> float:
        s = v / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(rgb[0]) + 0.7152 * ch(rgb[1]) + 0.0722 * ch(rgb[2])


def contrast_ratio(fg: tuple[int, int, int], bg: tuple[int, int, int]) -> float:
    l1, l2 = _rel_luminance(fg), _rel_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def svg_header(w: int, h: int, title: str, subtitle: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        "<defs>",
        f'  <marker id="arrow" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="{INK}"/></marker>',
        f'  <marker id="arrow-muted" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="{MUTED}"/></marker>',
        f'  <marker id="arrow-warn" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="{C_WARN[1]}"/></marker>',
        f'  <marker id="arrow-ok" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="{C_HARNESS[1]}"/></marker>',
        f'  <marker id="arrow-ctx" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="{C_CONTEXT[1]}"/></marker>',
        f'  <marker id="arrow-api" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="{C_API[1]}"/></marker>',
        f'  <marker id="arrow-obs" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="{C_OBS[1]}"/></marker>',
        "</defs>",
        f'<rect x="0" y="0" width="{w}" height="{h}" rx="12" fill="{BG}" stroke="{GRID}" stroke-width="1"/>',
        f'<text x="32" y="38" font-family="{FONT}" font-size="21" font-weight="700" fill="{INK}">{escape(title)}</text>',
        f'<text x="32" y="61" font-family="{FONT}" font-size="13" fill="{MUTED}">{escape(subtitle)}</text>',
    ]


def box(
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    lines: list[str],
    palette: tuple[str, str],
    title_size: float = 13.5,
    body_size: float = 11.8,
    line_step: float = 17.5,
    mono_body: bool = False,
) -> str:
    fill, stroke = palette
    out = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>',
        f'<text x="{x + 14}" y="{y + 23}" font-family="{FONT}" font-size="{title_size}" font-weight="700" fill="{INK}">{escape(title)}</text>',
    ]
    bf = MONO if mono_body else FONT
    cy = y + 43
    for line in lines:
        if line == "":
            cy += line_step * 0.45
            continue
        indent = (len(line) - len(line.lstrip(" "))) * 6.5
        out.append(
            f'<text x="{x + 14 + indent:.1f}" y="{cy:.1f}" font-family="{bf}" font-size="{body_size}" fill="{MUTED}">{escape(line.lstrip(" "))}</text>'
        )
        cy += line_step
    return "\n".join(out)


def arrow(x1: float, y1: float, x2: float, y2: float, color: str = INK, dashed: bool = False, marker: str = "arrow") -> str:
    dash = ' stroke-dasharray="5,4"' if dashed else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.9"{dash} marker-end="url(#{marker})"/>'


def path_arrow(d: str, color: str = INK, dashed: bool = False, marker: str = "arrow") -> str:
    dash = ' stroke-dasharray="5,4"' if dashed else ""
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.9"{dash} marker-end="url(#{marker})"/>'


def render_streaming_api_and_prefix_cache() -> str:
    w, h = 1140, 678
    s = svg_header(
        w,
        h,
        "Model API Lifecycle: Streaming SSE Events, Retries & Prompt-Cache Prefix Layout",
        "Top: resilient streaming & tool-argument buffering. Bottom: why static-first prompt ordering unlocks KV prefix caching.",
    )

    s.append(f'<rect x="32" y="84" width="1076" height="252" rx="12" fill="#FFFFFF" stroke="{BORDER}" stroke-width="1.3"/>')
    s.append(f'<text x="48" y="109" font-family="{FONT}" font-size="14.5" font-weight="700" fill="{INK}">A. Streaming API Request, Partial Tool Buffering &amp; Failure Classification</text>')

    s.append(box(48, 126, 222, 148, "1. App Client & Budget", [
        "Assigns request_id +",
        "  total deadline",
        "Bounds retries (jitter)",
        "Only retries 429 / 5xx",
        "  or connection reset",
        "Separate idempotency key",
    ], C_USER, body_size=11.4, line_step=17))

    s.append(box(304, 126, 250, 148, "2. Provider SSE Stream", [
        "OpenAI Responses · Anthropic",
        "  Messages · Gemini API",
        "Emits incremental events:",
        "  text_delta (UI preview)",
        "  input_json_delta (buffer!)",
        "  usage + finish/stop reason",
    ], C_API, body_size=11.4, line_step=17))

    s.append(box(588, 126, 240, 148, "3. Terminal State Gate", [
        "HTTP 200 != success!",
        "Check terminal status:",
        "  completed → validate JSON",
        "  incomplete → truncated",
        "  refusal → explicit policy",
        "  stream drop → reconcile",
    ], C_HARNESS, body_size=11.4, line_step=17))

    s.append(box(860, 126, 232, 148, "4. Side-Effect Boundary", [
        "Never execute partial",
        "  streamed tool JSON!",
        "Wait for complete call_id",
        "Validate schema + AuthZ",
        "Reconcile before retrying",
        "  any write operation",
    ], C_WARN, body_size=11.4, line_step=17))

    s.append(arrow(270, 200, 304, 200))
    s.append(arrow(554, 200, 588, 200))
    s.append(arrow(828, 200, 860, 200))

    s.append(f'<rect x="48" y="290" width="1044" height="32" rx="6" fill="#F8FAFC" stroke="{GRID}"/>')
    s.append(f'<text x="62" y="310" font-family="{FONT}" font-size="11.5" fill="{INK}">Rule: stream text_delta to the UI for low TTFT, but buffer tool-call JSON until stream completion and verify schema + server-side AuthZ before dispatch.</text>')

    s.append(f'<rect x="32" y="354" width="1076" height="214" rx="12" fill="#FFFFFF" stroke="{BORDER}" stroke-width="1.3"/>')
    s.append(f'<text x="48" y="379" font-family="{FONT}" font-size="14.5" font-weight="700" fill="{INK}">B. Context Engineering for Prompt Caching (Exact Prefix Matching Across Turns)</text>')

    s.append(f'<text x="48" y="408" font-family="{FONT}" font-size="12" font-weight="700" fill="{C_HARNESS[1]}">Good layout (high cache hit rate):</text>')
    good_segs = [
        (48, 186, "1. Tool Schemas", C_HARNESS),
        (240, 206, "2. System / Developer", C_HARNESS),
        (452, 356, "3. Shared Docs + Append-Only History", C_CONTEXT),
        (814, 278, "4. Timestamp + New Query", C_USER),
    ]
    for sx, sw, slabel, pal in good_segs:
        s.append(f'<rect x="{sx}" y="418" width="{sw}" height="38" rx="7" fill="{pal[0]}" stroke="{pal[1]}" stroke-width="1.7"/>')
        s.append(f'<text x="{sx + sw/2:.1f}" y="441" text-anchor="middle" font-family="{FONT}" font-size="11.5" font-weight="600" fill="{INK}">{escape(slabel)}</text>')
    s.append(f'<line x1="48" y1="464" x2="808" y2="464" stroke="{C_HARNESS[1]}" stroke-width="2.4"/>')
    s.append(f'<text x="428" y="479" text-anchor="middle" font-family="{FONT}" font-size="11" font-weight="700" fill="{C_HARNESS[1]}">Cache-eligible identical prefix (subject to provider min token length, ordering &amp; TTL)</text>')

    s.append(f'<text x="48" y="505" font-family="{FONT}" font-size="12" font-weight="700" fill="{C_WARN[1]}">Anti-pattern (cache busting on every turn):</text>')
    bad_segs = [
        (48, 224, "NOW = 18:04:12 (changes!)", C_WARN),
        (278, 210, "Tool Schemas (missed)", C_HW),
        (494, 216, "System Rules (missed)", C_HW),
        (716, 376, "Docs + History + Query (entire prefix re-prefilled!)", C_HW),
    ]
    for sx, sw, slabel, pal in bad_segs:
        s.append(f'<rect x="{sx}" y="514" width="{sw}" height="38" rx="7" fill="{pal[0]}" stroke="{pal[1]}" stroke-width="1.7"/>')
        s.append(f'<text x="{sx + sw/2:.1f}" y="537" text-anchor="middle" font-family="{FONT}" font-size="11.5" font-weight="600" fill="{INK}">{escape(slabel)}</text>')

    s.append(box(32, 584, 1076, 76, "How to Read This Diagram", [
        "• Top: solid arrows trace one streamed API call through status validation and side-effect checks.",
        "• Bottom: green blocks form a stable byte-identical prefix; placing a volatile timestamp or random ID first invalidates the downstream KV prefix cache.",
    ], C_HW, title_size=12.8, body_size=11.4))

    s.append("</svg>")
    return "\n".join(s)


def render_hybrid_rag_architecture() -> str:
    w, h = 1140, 690
    s = svg_header(
        w,
        h,
        "End-to-End Hybrid RAG Architecture: Offline Ingestion & Online Grounded Retrieval",
        "Combining lexical exactness (BM25), semantic recall (Dense), Reciprocal Rank Fusion (RRF), and strict tenant/version gates.",
    )

    s.append(f'<rect x="32" y="84" width="1076" height="162" rx="12" fill="#FFFFFF" stroke="{BORDER}" stroke-width="1.3"/>')
    s.append(f'<text x="48" y="108" font-family="{FONT}" font-size="14" font-weight="700" fill="{INK}">Offline Ingestion Pipeline (Versioned &amp; Replayable)</text>')

    s.append(box(48, 122, 222, 106, "1. Parse & Clean", [
        "PDF / HTML / Code / Docs",
        "Preserve headings, tables",
        "Attach tenant_id, ACLs,",
        "  doc_id & source_version",
    ], C_HW, body_size=11.3, line_step=16.5))

    s.append(box(302, 122, 240, 106, "2. Chunk + Context", [
        "Structure-aware chunks",
        "Parent-child ID links",
        "Optional Contextual prefix",
        "  (or late chunking)",
    ], C_CONTEXT, body_size=11.3, line_step=16.5))

    s.append(box(574, 122, 242, 106, "3. Dual Indexing", [
        "Lexical: BM25 / inverted",
        "  index (SKUs, IDs, errors)",
        "Dense: Embedding vectors",
        "  pinned to encoder revision",
    ], C_API, body_size=11.3, line_step=16.5))

    s.append(box(848, 122, 244, 106, "4. Atomic Publish", [
        "Write new corpus version",
        "Switch read alias cleanly",
        "Retire/delete old vectors",
        "  & derived summaries",
    ], C_HARNESS, body_size=11.3, line_step=16.5))

    s.append(arrow(270, 175, 302, 175))
    s.append(arrow(542, 175, 574, 175))
    s.append(arrow(816, 175, 848, 175))

    s.append(f'<rect x="32" y="264" width="1076" height="332" rx="12" fill="#FFFFFF" stroke="{BORDER}" stroke-width="1.3"/>')
    s.append(f'<text x="48" y="288" font-family="{FONT}" font-size="14" font-weight="700" fill="{INK}">Online Query Pipeline (Authorization Enforced Before Ranking)</text>')

    s.append(box(48, 308, 206, 128, "1. Auth & Query Prep", [
        "Server-derived tenant_id",
        "  & ACL filter (never LLM!)",
        "Optional rewrite / split",
        "  preserving original query",
        "Embed query with same model",
    ], C_WARN, body_size=11.3, line_step=16.5))

    s.append(box(286, 304, 212, 82, "2a. Lexical (BM25)", [
        "Pre-filtered by tenant/ACL",
        "Exact codes, symbols, names",
    ], C_CONTEXT, body_size=11.3, line_step=16.5))

    s.append(box(286, 404, 212, 82, "2b. Dense Vector Search", [
        "Pre-filtered HNSW / IVF",
        "Paraphrases & concepts",
    ], C_API, body_size=11.3, line_step=16.5))

    s.append(box(532, 336, 236, 126, "3. RRF + Rerank + Pack", [
        "Deduplicate & merge via RRF:",
        "  sum 1 / (c + rank_j)",
        "Cross-encoder reranks top-K",
        "Pack bounded parent chunks",
        "  with provenance & versions",
    ], C_MODEL, body_size=11.3, line_step=16.5))

    s.append(box(804, 308, 288, 128, "4. Generate & Verify", [
        "Treat chunks as untrusted data",
        "Cite doc_id + version per claim",
        "Abstain / clarify when evidence",
        "  is missing or conflicting",
        "Check claim entailment + latency",
    ], C_HARNESS, body_size=11.3, line_step=16.5))

    s.append(path_arrow("M 254 352 L 270 352 L 270 345 L 286 345", color=C_CONTEXT[1], marker="arrow-ctx"))
    s.append(path_arrow("M 254 392 L 270 392 L 270 445 L 286 445", color=C_API[1], marker="arrow-api"))
    s.append(path_arrow("M 498 345 L 516 345 L 516 382 L 532 382", color=C_CONTEXT[1], marker="arrow-ctx"))
    s.append(path_arrow("M 498 445 L 516 445 L 516 418 L 532 418", color=C_API[1], marker="arrow-api"))
    s.append(arrow(768, 399, 804, 372))

    s.append(box(48, 502, 1044, 78, "Diagnostic Attribution Rule (Fix the Earliest Broken Stage)", [
        "Missing from index → fix parsing/chunking  |  Not in top-K candidates → fix filter, lexical/dense representation, or ANN recall",
        "In candidates but dropped → fix reranker/context packing  |  In context but misstated → fix prompt, version resolution, or generation check",
    ], C_OBS, title_size=12.5, body_size=11.3, line_step=18))

    s.append(box(32, 614, 1076, 60, "How to Read This Diagram", [
        "Top panel runs asynchronously when source documents change; bottom panel runs per user question. Red (Auth) runs BEFORE retrieval so unauthorized chunks never enter reranking or model context.",
    ], C_HW, title_size=12.8, body_size=11.4))

    s.append("</svg>")
    return "\n".join(s)


def render_vector_indexing_and_quantization() -> str:
    w, h = 1140, 604
    s = svg_header(
        w,
        h,
        "Vector Indexing & Quantization: HNSW vs IVF Traversal & Payload Footprint",
        "Left: how ANN indexes avoid scanning every vector. Right: exact NumPy payload memory for 1M × 1,024-d vectors (GiB).",
    )

    s.append(f'<rect x="32" y="84" width="538" height="412" rx="10" fill="#FFFFFF" stroke="{BORDER}" stroke-width="1.3"/>')
    s.append(f'<text x="48" y="109" font-family="{FONT}" font-size="14.5" font-weight="700" fill="{INK}">A. Two Dominant ANN Structures (HNSW &amp; IVF)</text>')

    s.append(f'<text x="48" y="135" font-family="{FONT}" font-size="12.5" font-weight="700" fill="{C_CONTEXT[1]}">HNSW: Multi-Layer Navigable Graph (skip-list intuition)</text>')
    layer_ys = [
        (168, "Layer 2 (sparse)", [110, 290, 470]),
        (214, "Layer 1 (medium)", [110, 190, 290, 385, 470]),
        (260, "Layer 0 (all docs)", [70, 110, 190, 245, 290, 340, 385, 435, 470]),
    ]
    for ly, lname, xs in layer_ys:
        s.append(f'<line x1="60" y1="{ly}" x2="544" y2="{ly}" stroke="{GRID}" stroke-width="1.4"/>')
        s.append(f'<text x="48" y="{ly - 12}" font-family="{FONT}" font-size="10.2" fill="{MUTED}">{lname}</text>')
        for idx in range(len(xs) - 1):
            s.append(f'<line x1="{xs[idx]}" y1="{ly}" x2="{xs[idx+1]}" y2="{ly}" stroke="#93C5FD" stroke-width="1.6"/>')
        for nx in xs:
            s.append(f'<circle cx="{nx}" cy="{ly}" r="5.5" fill="#EFF6FF" stroke="{C_CONTEXT[1]}" stroke-width="1.6"/>')

    s.append(path_arrow("M 116 168 L 282 168", color=C_USER[1], marker="arrow"))
    s.append(path_arrow("M 290 174 L 290 206", color=C_USER[1], dashed=True, marker="arrow"))
    s.append(path_arrow("M 296 214 L 377 214", color=C_USER[1], marker="arrow"))
    s.append(path_arrow("M 385 220 L 385 252", color=C_USER[1], dashed=True, marker="arrow"))
    s.append(path_arrow("M 391 260 L 426 260", color=C_USER[1], marker="arrow"))
    s.append(f'<circle cx="435" cy="260" r="7" fill="{C_HARNESS[0]}" stroke="{C_HARNESS[1]}" stroke-width="2.2"/>')
    s.append(f'<text x="454" y="282" text-anchor="middle" font-family="{FONT}" font-size="10.5" font-weight="700" fill="{C_HARNESS[1]}">nearest match</text>')
    s.append(f'<text x="48" y="297" font-family="{FONT}" font-size="11" fill="{MUTED}">Controls: M (edges/node), ef_construction (build breadth), ef_search (query breadth).</text>')

    s.append(f'<line x1="48" y1="312" x2="554" y2="312" stroke="{GRID}" stroke-width="1.2"/>')
    s.append(f'<text x="48" y="335" font-family="{FONT}" font-size="12.5" font-weight="700" fill="{C_API[1]}">IVF: Centroid Partitions (Voronoi cells, nlist / nprobe)</text>')

    cells = [
        (54, 350, 154, 100, "Cell 1 (skipped)", C_HW, [(88, 382), (118, 424), (168, 396)], (126, 404)),
        (218, 350, 158, 100, "Cell 2 (probed ✓)", C_API, [(246, 380), (288, 426), (344, 392)], (296, 402)),
        (386, 350, 162, 100, "Cell 3 (probed ✓)", C_API, [(416, 388), (464, 426), (512, 386)], (462, 404)),
    ]
    for cx, cy, cw, ch, clab, pal, pts, cen in cells:
        s.append(f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="8" fill="{pal[0]}" stroke="{pal[1]}" stroke-width="1.5"/>')
        s.append(f'<text x="{cx + 10}" y="{cy + 18}" font-family="{FONT}" font-size="10.8" font-weight="600" fill="{INK}">{clab}</text>')
        for px, py in pts:
            s.append(f'<circle cx="{px}" cy="{py}" r="4" fill="{pal[1]}"/>')
        s.append(f'<rect x="{cen[0]-5}" y="{cen[1]-5}" width="10" height="10" fill="{INK}" transform="rotate(45 {cen[0]} {cen[1]})"/>')
    s.append(f'<circle cx="378" cy="404" r="6" fill="{C_WARN[0]}" stroke="{C_WARN[1]}" stroke-width="2.2"/>')
    s.append(f'<text x="378" y="472" text-anchor="middle" font-family="{FONT}" font-size="10.8" font-weight="700" fill="{C_WARN[1]}">Query near boundary → needs nprobe ≥ 2 to avoid boundary miss</text>')

    s.append(f'<rect x="594" y="84" width="514" height="412" rx="10" fill="#FFFFFF" stroke="{BORDER}" stroke-width="1.3"/>')
    s.append(f'<text x="610" y="109" font-family="{FONT}" font-size="14.5" font-weight="700" fill="{INK}">B. Raw Vector Payload: 1M × 1,024-d Vectors (GiB)</text>')
    s.append(f'<text x="610" y="128" font-family="{FONT}" font-size="11.3" fill="{MUTED}">Excludes HNSW graph edges, IDs, metadata, WAL &amp; replicas.</text>')

    n_vecs = 1_000_000
    dim = 1024
    gib = 1024 ** 3
    rows = [
        ("Float32 (32-bit)", n_vecs * dim * 4 / gib, C_WARN[1], "Baseline exact payload"),
        ("Float16 / BF16", n_vecs * dim * 2 / gib, C_USER[1], "2× smaller, tiny recall shift"),
        ("Scalar Quant (SQ8)", n_vecs * dim * 1 / gib, C_CONTEXT[1], "4× smaller; pair w/ rescoring"),
        ("Binary / 1-bit packed codes", n_vecs * (dim // 8) / gib, C_HARNESS[1], "32× smaller (RaBitQ adds per-vector factors)"),
        ("PQ (64 × 8-bit)", n_vecs * 64 / gib, C_API[1], "64× smaller; codebook error"),
    ]
    assert abs(rows[0][1] - 3.814697) < 1e-4
    assert abs(rows[2][1] - 0.953674) < 1e-4
    assert abs(rows[3][1] - 0.119209) < 1e-4
    assert abs(rows[4][1] - 0.059605) < 1e-4

    bx0, bar_max_w = 616, 430.0
    max_val = 4.0
    for idx, (label, val, col, note) in enumerate(rows):
        ry = 158 + idx * 62
        bw = max(6.0, (val / max_val) * bar_max_w)
        s.append(f'<text x="{bx0}" y="{ry}" font-family="{FONT}" font-size="12" font-weight="700" fill="{INK}">{escape(label)}</text>')
        s.append(f'<text x="{bx0 + bar_max_w + 42:.1f}" y="{ry}" text-anchor="end" font-family="{MONO}" font-size="11.5" font-weight="700" fill="{col}">{val:.2f} GiB</text>')
        s.append(f'<rect x="{bx0}" y="{ry + 7}" width="{bar_max_w}" height="18" rx="4" fill="#F1F5F9"/>')
        s.append(f'<rect x="{bx0}" y="{ry + 7}" width="{bw:.1f}" height="18" rx="4" fill="{col}"/>')
        s.append(f'<text x="{bx0}" y="{ry + 40}" font-family="{FONT}" font-size="10.8" fill="{MUTED}">{escape(note)}</text>')

    s.append(f'<rect x="610" y="454" width="482" height="30" rx="6" fill="#F8FAFC" stroke="{GRID}"/>')
    s.append(f'<text x="622" y="473" font-family="{FONT}" font-size="11.2" fill="{INK}">Production pattern: search SQ8 / Binary / RaBitQ candidates → rescore top-K in FP16/FP32.</text>')

    s.append(box(32, 512, 1076, 76, "How to Read These Diagrams", [
        "• Left: HNSW hops across sparse upper layers then refines on Layer 0; IVF probes the nearest centroid partitions (diamond = centroid).",
        "• Right: payload math shows exact compression ratios before graph edges, IDs, metadata, and WAL RAM overhead.",
    ], C_HW, title_size=12.8, body_size=11.4))

    s.append("</svg>")
    return "\n".join(s)


def render_mcp_and_agent_topology() -> str:
    w, h = 1140, 686
    s = svg_header(
        w,
        h,
        "MCP (2026-07-28) & Agent Control Boundary: From Constrained Proposal to Authorized Effect",
        "Separating grammar-constrained LLM proposals from host policy, stateless MCP transports, and OAuth 2.1 resource boundaries.",
    )

    s.append(box(32, 88, 286, 212, "1. LLM + Constrained Decoder", [
        "Receives prompt + tool schemas",
        "XGrammar / llguidance masks",
        "  invalid syntax tokens (-inf)",
        "Guarantees JSON/CFG SHAPE,",
        "  NOT factual truth or AuthZ!",
        "Outputs proposed tool call:",
        "  {name, arguments, call_id}",
        "Has ZERO execution authority",
    ], C_MODEL, body_size=11.4, line_step=17))

    s.append(box(358, 88, 378, 212, "2. Host Application & Agent Controller", [
        "Owns the agent loop, turn/cost budgets & state",
        "Applies server-owned Identity (never model args)",
        "Checks allowlist, domain rules & approval policy",
        "Runs deterministic hooks & deferred tool search",
        "Isolates each MCP server via its own MCP Client:",
        "  Server A cannot read Server B's data or chat",
        "Treats tool descriptions & results as UNTRUSTED",
        "  data (defends against Tool Poisoning)",
    ], C_HARNESS, body_size=11.4, line_step=17))

    s.append(box(776, 88, 332, 212, "3. Execution Verification & Memory", [
        "Correlates call_id ↔ tool output",
        "Maps logical action → durable",
        "  idempotency key (survives retries)",
        "Distinguishes:",
        "  • protocol error (JSON-RPC)",
        "  • app failure (isError=true)",
        "  • timeout / unknown outcome",
        "Records OpenTelemetry gen_ai.* span",
    ], C_OBS, body_size=11.4, line_step=17))

    s.append(arrow(318, 174, 358, 174))
    s.append(arrow(358, 224, 318, 224, color=MUTED, marker="arrow-muted"))
    s.append(arrow(736, 194, 776, 194))

    s.append(f'<rect x="32" y="332" width="1076" height="240" rx="12" fill="#FFFFFF" stroke="{BORDER}" stroke-width="1.4" stroke-dasharray="6,4"/>')
    s.append(f'<text x="48" y="356" font-family="{FONT}" font-size="14" font-weight="700" fill="{INK}">MCP Stateless Protocol Layer (Spec 2026-07-28: per-request _meta + server/discover, no session handshake)</text>')

    s.append(box(52, 374, 318, 180, "Local MCP Server (stdio Transport)", [
        "Launched as local subprocess",
        "Newline-delimited JSON-RPC on stdin/stdout",
        "Logs strictly to stderr (never stdout!)",
        "Minimal env allowlist + OS sandbox",
        "  (Seatbelt / bubblewrap — local != safe!)",
        "Exposes Tools, Resources & Prompts",
        "Accesses local workspace, DBs & CLIs",
    ], C_CONTEXT, body_size=11.3, line_step=17))

    s.append(box(396, 374, 344, 180, "Remote MCP Server (Streamable HTTP)", [
        "HTTP POST + JSON or request-scoped SSE",
        "Headers: Mcp-Method, Mcp-Name, version",
        "Stateless scaling behind any load balancer",
        "Multi-round-trip input_required pattern",
        "OAuth 2.1 AuthZ Profile:",
        "  RFC 9728 Protected Resource Metadata",
        "  RFC 8707 Resource Indicators (no passthrough)",
    ], C_API, body_size=11.3, line_step=17))

    s.append(box(766, 374, 322, 180, "Downstream Systems & Trust Checks", [
        "Databases, GitHub, Ticketing, Payments",
        "MCP Server validates token audience",
        "  + principal ownership on EVERY request",
        "Never forwards arbitrary user tokens",
        "  downstream (anti-confused-deputy)",
        "Enforces row-level / tenant boundaries",
        "Returns structuredContent + isError",
    ], C_WARN, body_size=11.3, line_step=17))

    s.append(path_arrow("M 454 300 L 454 316 L 211 316 L 211 332", color=C_CONTEXT[1], marker="arrow-ctx"))
    s.append(f'<text x="332" y="311" text-anchor="middle" font-family="{FONT}" font-size="11" font-weight="600" fill="{C_CONTEXT[1]}">stdio (local subprocess)</text>')
    s.append(arrow(568, 300, 568, 332, color=C_API[1], marker="arrow-api"))
    s.append(f'<text x="578" y="320" font-family="{FONT}" font-size="11" font-weight="600" fill="{C_API[1]}">Streamable HTTP + OAuth 2.1</text>')
    s.append(arrow(740, 464, 766, 464, color=C_WARN[1], marker="arrow-warn"))
    s.append(path_arrow("M 927 374 L 927 300", color=C_OBS[1], dashed=True, marker="arrow-obs"))

    s.append(box(32, 590, 1076, 78, "How to Read This Diagram", [
        "• Solid arrows = request & execution path; muted left arrow = validated observations returned into model context; amber dashed ↑ = durable outcomes & traces.",
        "• Defense-in-depth: authorization is enforced at BOTH the Host Controller (Box 2) and the MCP Server / Downstream System (Red).",
    ], C_HW, title_size=12.8, body_size=11.4))

    s.append("</svg>")
    return "\n".join(s)


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    rsvg = shutil.which("rsvg-convert")
    if not rsvg:
        raise FileNotFoundError("rsvg-convert executable not found on PATH")
    assert contrast_ratio((22, 32, 42), (252, 251, 248)) >= 14.0
    assert contrast_ratio((71, 85, 105), (255, 255, 255)) >= 7.0
    specs = {
        "streaming-api-and-prefix-cache": render_streaming_api_and_prefix_cache,
        "hybrid-rag-architecture": render_hybrid_rag_architecture,
        "vector-indexing-hnsw-ivf-quantization": render_vector_indexing_and_quantization,
        "mcp-and-agent-control-topology": render_mcp_and_agent_topology,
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
