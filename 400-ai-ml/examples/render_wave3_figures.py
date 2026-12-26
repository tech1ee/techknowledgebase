from __future__ import annotations

from html import escape
import math
from pathlib import Path
import shutil
import subprocess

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
    body_size: float = 11.6,
    line_step: float = 17.0,
) -> str:
    fill, stroke = palette
    out = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>',
        f'<text x="{x + 14}" y="{y + 23}" font-family="{FONT}" font-size="{title_size}" font-weight="700" fill="{INK}">{escape(title)}</text>',
    ]
    cy = y + 43
    for line in lines:
        if line == "":
            cy += line_step * 0.45
            continue
        indent = (len(line) - len(line.lstrip(" "))) * 6.5
        out.append(
            f'<text x="{x + 14 + indent:.1f}" y="{cy:.1f}" font-family="{FONT}" font-size="{body_size}" fill="{MUTED}">{escape(line.lstrip(" "))}</text>'
        )
        cy += line_step
    return "\n".join(out)


def arrow(x1: float, y1: float, x2: float, y2: float, color: str = INK, dashed: bool = False, marker: str = "arrow") -> str:
    dash = ' stroke-dasharray="5,4"' if dashed else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.9"{dash} marker-end="url(#{marker})"/>'


def path_arrow(d: str, color: str = INK, dashed: bool = False, marker: str = "arrow") -> str:
    dash = ' stroke-dasharray="5,4"' if dashed else ""
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.9"{dash} marker-end="url(#{marker})"/>'


def render_inference_roofline_and_serving() -> str:
    w, h = 1140, 622
    s = svg_header(
        w,
        h,
        "LLM Inference Roofline & Modern Disaggregated Serving Architecture",
        "Left: exact log-log roofline (illustrative 1,000 TFLOP/s FP16, 3.35 TB/s HBM, ridge ≈ 299 FLOP/byte). Right: disaggregated prefill & decode.",
    )

    s.append(f'<rect x="32" y="84" width="530" height="432" rx="10" fill="#FFFFFF" stroke="{BORDER}" stroke-width="1.3"/>')
    s.append(f'<text x="48" y="109" font-family="{FONT}" font-size="14.5" font-weight="700" fill="{INK}">A. GPU Roofline: Decode vs Prefill Bottlenecks</text>')
    s.append(f'<text x="48" y="128" font-family="{FONT}" font-size="11.3" fill="{MUTED}">Peak = 1,000 TFLOP/s · HBM BW = 3.35 TB/s · Ridge point ≈ 298.5 FLOP/byte</text>')

    px0, py0, pw, ph = 98, 434, 440, 268
    s.append(f'<line x1="{px0}" y1="{py0}" x2="{px0 + pw}" y2="{py0}" stroke="{MUTED}" stroke-width="1.4"/>')
    s.append(f'<line x1="{px0}" y1="{py0}" x2="{px0}" y2="{py0 - ph}" stroke="{MUTED}" stroke-width="1.4"/>')

    peak_tflops = 1000.0
    bw_tb_s = 3.35
    ridge = peak_tflops / bw_tb_s
    assert abs(ridge - 298.507) < 0.01

    log_xmin, log_xmax = 0.0, 3.5
    log_ymin, log_ymax = 0.0, 3.2

    def map_x(ai: float) -> float:
        return px0 + ((math.log10(ai) - log_xmin) / (log_xmax - log_xmin)) * pw

    def map_y(tf: float) -> float:
        return py0 - ((math.log10(tf) - log_ymin) / (log_ymax - log_ymin)) * ph

    for xt in (1, 10, 100, 1000):
        xx = map_x(xt)
        s.append(f'<line x1="{xx:.1f}" y1="{py0}" x2="{xx:.1f}" y2="{py0 - ph}" stroke="{GRID}" stroke-width="1"/>')
        s.append(f'<text x="{xx:.1f}" y="{py0 + 18}" text-anchor="middle" font-family="{MONO}" font-size="10.5" fill="{MUTED}">{xt}</text>')
    for yt in (1, 10, 100, 1000):
        yy = map_y(yt)
        s.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px0 + pw}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="1"/>')
        s.append(f'<text x="{px0 - 8}" y="{yy + 4:.1f}" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{MUTED}">{yt}</text>')

    s.append(f'<text x="{px0 + pw/2:.1f}" y="{py0 + 38}" text-anchor="middle" font-family="{FONT}" font-size="11.5" font-weight="600" fill="{INK}">Arithmetic Intensity (FLOPs / byte moved from HBM, log10)</text>')
    s.append(f'<text x="52" y="{py0 - ph/2:.1f}" text-anchor="middle" font-family="{FONT}" font-size="11.5" font-weight="600" fill="{INK}" transform="rotate(-90 52 {py0 - ph/2:.1f})">Attainable TFLOP/s (log10)</text>')

    x_start, y_start = map_x(1.0), map_y(bw_tb_s * 1.0)
    x_ridge, y_ridge = map_x(ridge), map_y(peak_tflops)
    x_end, y_end = map_x(3000.0), map_y(peak_tflops)

    s.append(f'<polyline points="{x_start:.1f},{y_start:.1f} {x_ridge:.1f},{y_ridge:.1f} {x_end:.1f},{y_end:.1f}" fill="none" stroke="{INK}" stroke-width="2.8"/>')
    s.append(f'<line x1="{x_ridge:.1f}" y1="{y_ridge:.1f}" x2="{x_ridge:.1f}" y2="{py0}" stroke="{C_OBS[1]}" stroke-width="1.4" stroke-dasharray="4,4"/>')
    s.append(f'<text x="{x_ridge:.1f}" y="{y_ridge - 8:.1f}" text-anchor="middle" font-family="{FONT}" font-size="10.5" font-weight="700" fill="{C_OBS[1]}">Ridge (~299)</text>')

    pts = [
        (1.0, bw_tb_s * 1.0, C_WARN[1], "Decode B=1 (FP16)", 12, 6),
        (32.0, bw_tb_s * 32.0, C_USER[1], "Batched / FP4 Decode", -140, -10),
        (900.0, peak_tflops * 0.88, C_HARNESS[1], "Long-Prompt Prefill", -42, 22),
    ]
    for ai, perf, col, lab, dx, dy in pts:
        cx, cy = map_x(ai), map_y(perf)
        s.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="6" fill="{col}" stroke="#FFFFFF" stroke-width="1.8"/>')
        s.append(f'<text x="{cx + dx:.1f}" y="{cy + dy:.1f}" font-family="{FONT}" font-size="11" font-weight="700" fill="{col}">{escape(lab)}</text>')

    s.append(f'<text x="148" y="218" font-family="{FONT}" font-size="11" font-weight="700" fill="{C_WARN[1]}">Memory-Bandwidth</text>')
    s.append(f'<text x="148" y="233" font-family="{FONT}" font-size="11" font-weight="700" fill="{C_WARN[1]}">Bound Region</text>')
    s.append(f'<text x="418" y="294" font-family="{FONT}" font-size="11" font-weight="700" fill="{C_HARNESS[1]}">Compute-Bound</text>')
    s.append(f'<text x="418" y="309" font-family="{FONT}" font-size="11" font-weight="700" fill="{C_HARNESS[1]}">Region</text>')

    s.append(f'<rect x="586" y="84" width="522" height="432" rx="10" fill="#FFFFFF" stroke="{BORDER}" stroke-width="1.3"/>')
    s.append(f'<text x="602" y="109" font-family="{FONT}" font-size="14.5" font-weight="700" fill="{INK}">B. Disaggregated Serving &amp; KV-Aware Routing</text>')

    s.append(box(604, 126, 486, 82, "1. KV-Aware Smart Router (e.g., Dynamo / SGLang Router)", [
        "Routes prompts to workers holding matching prefix KV blocks",
        "Enforces SLO budgets, admission control & priority queues",
    ], C_CONTEXT, body_size=11.3, line_step=16.5))

    s.append(box(604, 232, 232, 146, "2. Prefill Pool (Compute)", [
        "Processes long prompts in parallel",
        "Chunked prefill + FlashAttention",
        "RadixAttention / PagedAttention",
        "  prefix-cache reuse",
        "Optimizes TTFT without stalling",
        "  active decode streams",
    ], C_HARNESS, body_size=11.2, line_step=16.5))

    s.append(box(862, 232, 228, 146, "3. Decode Pool (Bandwidth)", [
        "High-batch continuous batching",
        "FP8 / NVFP4 / MXFP4 weights",
        "  cut HBM bytes moved per step",
        "EAGLE-3 / MTP speculative draft",
        "  verifies k tokens in 1 pass",
        "Optimizes ITL / TPOT & goodput",
    ], C_API, body_size=11.2, line_step=16.5))

    s.append(box(604, 404, 486, 94, "4. Fast KV Transfer Fabric & Prefix Store (NIXL / RDMA / NVLink)", [
        "Streams computed KV pages directly Prefill GPU → Decode GPU",
        "Offloads cold prefix blocks to host DRAM / NVMe tier when needed",
        "Avoids redundant prefill compute while isolating decode latency SLOs",
    ], C_OBS, body_size=11.2, line_step=16.5))

    s.append(arrow(720, 208, 720, 232, color=C_CONTEXT[1], marker="arrow-ctx"))
    s.append(arrow(976, 208, 976, 232, color=C_API[1], marker="arrow-api"))
    s.append(arrow(836, 305, 862, 305, color=C_OBS[1], marker="arrow-obs"))
    s.append(arrow(720, 378, 720, 404, color=C_OBS[1], dashed=True, marker="arrow-obs"))
    s.append(arrow(976, 404, 976, 378, color=C_OBS[1], dashed=True, marker="arrow-obs"))

    s.append(box(32, 532, 1076, 74, "How to Read This Diagram", [
        "• Left: moving a workload right (higher batching or speculative verification) or shrinking bytes moved (FP8/NVFP4/GQA/MLA) lifts memory-bound decode toward peak GPU compute.",
        "• Right: separating Prefill and Decode pools prevents giant 100K-token prompts from freezing token streaming for concurrent decode users.",
    ], C_HW, title_size=12.8, body_size=11.4))

    s.append("</svg>")
    return "\n".join(s)


def render_post_training_lifecycle() -> str:
    w, h = 1140, 622
    s = svg_header(
        w,
        h,
        "Modern LLM Post-Training Lifecycle: SFT, LoRA/QLoRA, DPO, and GRPO + RLVR",
        "From pretrained base weights to instruction following, preference alignment, and verifiable reasoning post-training.",
    )

    s.append(box(32, 88, 240, 188, "1. Pretrained Base Model", [
        "Next-token cross-entropy on",
        "  trillions of tokens",
        "Learns language, world facts,",
        "  code patterns & math syntax",
        "Raw base model completes text;",
        "  not yet a reliable assistant",
        "Weights: W (frozen in LoRA)",
    ], C_HW, body_size=11.3, line_step=17))

    s.append(box(304, 88, 250, 188, "2. SFT (+ LoRA / QLoRA)", [
        "Curated (prompt, answer) demos",
        "Loss masked strictly to",
        "  assistant target tokens",
        "LoRA adapts W + (α/r)·B·A",
        "  (QLoRA uses 4-bit NF4 base)",
        "Teaches format, chat template,",
        "  tool schemas & refusals",
    ], C_CONTEXT, body_size=11.3, line_step=17))

    s.append(box(586, 88, 246, 188, "3. Preference Alignment", [
        "Paired (chosen, rejected) data",
        "DPO optimizes log-ratio margin",
        "  vs frozen reference policy",
        "  (no separate reward model)",
        "OR classic RLHF (Reward + PPO)",
        "Shapes helpfulness, concision,",
        "  & refusal calibration",
    ], C_API, body_size=11.3, line_step=17))

    s.append(box(864, 88, 244, 188, "4. Reasoning RL (GRPO/RLVR)", [
        "Samples group of G rollouts",
        "  per prompt (e.g. G = 8..64)",
        "Scores via programmatic verifier",
        "  (unit tests, math, SQL)",
        "Group-relative advantage A_i",
        "  removes PPO critic network!",
        "Watch for weak-verifier gaming",
    ], C_HARNESS, body_size=11.3, line_step=17))

    s.append(arrow(272, 182, 304, 182))
    s.append(arrow(554, 182, 586, 182))
    s.append(arrow(832, 182, 864, 182))

    s.append(f'<rect x="32" y="302" width="1076" height="214" rx="12" fill="#FFFFFF" stroke="{BORDER}" stroke-width="1.3"/>')
    s.append(f'<text x="48" y="328" font-family="{FONT}" font-size="14.5" font-weight="700" fill="{INK}">Zoom-In: How One GRPO + RLVR Training Step Works (No Critic Model Needed)</text>')

    s.append(box(48, 346, 200, 148, "Prompt + Ground Truth", [
        "Coding or math task x",
        "Hidden unit tests or",
        "  exact verifier check",
        "Never leak held-out",
        "  eval tasks into train!",
    ], C_USER, body_size=11.2, line_step=16.5))

    s.append(box(282, 346, 242, 148, "Group Rollout (vLLM / TRL)", [
        "Sample G candidate outputs:",
        "  y_1: passes tests (r_1 = 1.0)",
        "  y_2: wrong edge case (r_2 = 0.0)",
        "  y_3: passes tests (r_3 = 1.0)",
        "  y_4: syntax error (r_4 = 0.0)",
    ], C_MODEL, body_size=11.2, line_step=16.5))

    s.append(box(558, 346, 252, 148, "Deterministic Verifiers", [
        "Run sandboxed pytest / math",
        "  equivalence / format check",
        "Compute group mean r̄ = 0.50",
        "Advantage A_i = (r_i - r̄) / s_r",
        "  y_1, y_3 get +A; y_2, y_4 get -A",
    ], C_HARNESS, body_size=11.2, line_step=16.5))

    s.append(box(844, 346, 248, 148, "Clipped Policy Update", [
        "Increase probability of +A",
        "  traces; decrease -A traces",
        "KL penalty keeps policy near",
        "  reference checkpoint",
        "Zero-variance groups (all 0 or",
        "  all 1) give zero gradient!",
    ], C_OBS, body_size=11.2, line_step=16.5))

    s.append(arrow(248, 420, 282, 420))
    s.append(arrow(524, 420, 558, 420))
    s.append(arrow(810, 420, 844, 420))

    s.append(box(32, 532, 1076, 74, "How to Read This Diagram", [
        "• Top row shows the full post-training progression (modern labs iterate SFT, preference alignment, and RLVR across multiple rounds rather than one rigid pass).",
        "• Bottom zoom-in shows why GRPO cuts RL memory vs PPO: group-relative reward normalization supplies the baseline without training a separate critic network.",
    ], C_HW, title_size=12.8, body_size=11.4))

    s.append("</svg>")
    return "\n".join(s)


def render_production_defense_and_otel() -> str:
    w, h = 1140, 676
    s = svg_header(
        w,
        h,
        "Defense-in-Depth Production AI Architecture: Security, Kubernetes DRA & OTel GenAI",
        "Isolating untrusted data from privileged actions, enforcing OWASP 2026 gates, and shipping eval-verified releases.",
    )

    s.append(box(32, 88, 250, 224, "1. Untrusted Data Plane", [
        "User prompts & file uploads",
        "Retrieved RAG docs & web",
        "MCP tool descriptions &",
        "  raw tool responses",
        "",
        "Threats (OWASP 2026):",
        "• LLM01 Prompt Injection",
        "• ASI01 Agent Goal Hijack",
        "• ASI06 Memory Poisoning",
    ], C_WARN, body_size=11.3, line_step=16.8))

    s.append(box(316, 88, 344, 224, "2. Trusted Control & Policy Plane", [
        "Server AuthN / AuthZ & tenant derivation",
        "Pre-retrieval ACL & version filtering",
        "Exact approval binding (actor, resource,",
        "  amount, revision, expiry)",
        "Deterministic budgets & idempotency keys",
        "Output sink encoding (SQL params, HTML",
        "  escape, SSRF destination allowlist)",
        "Guards against LLM03 Excessive Agency &",
        "  ASI02/ASI03 Tool & Privilege Abuse",
    ], C_HARNESS, body_size=11.3, line_step=16.8))

    s.append(box(694, 88, 414, 224, "3. Compute & Isolated Execution Plane", [
        "Hosted Model APIs OR Self-Hosted GPU Pool:",
        "• Kubernetes DRA (GA): ResourceClaim + topology-",
        "  aware GPU slicing (goes beyond integer plugins)",
        "• Serving: vLLM / SGLang + pinned model digest",
        "",
        "Sandboxed Code / Tool Execution (ASI05 RCE):",
        "• Local: Seatbelt (macOS) / bubblewrap + seccomp",
        "• Cloud: gVisor (userspace kernel) or Firecracker",
        "  microVMs — secrets kept outside execution VM",
    ], C_MODEL, body_size=11.3, line_step=16.8))

    s.append(arrow(282, 200, 316, 200, color=C_WARN[1], marker="arrow-warn"))
    s.append(arrow(660, 174, 694, 174))
    s.append(arrow(694, 232, 660, 232, color=MUTED, marker="arrow-muted"))

    s.append(box(32, 346, 520, 222, "4. OpenTelemetry GenAI Observability (gen_ai.*)", [
        "Standardized spans across queue → retrieval → model → tool:",
        "• gen_ai.operation.name (chat, embeddings, execute_tool)",
        "• gen_ai.request.model / gen_ai.response.model",
        "• gen_ai.usage.input_tokens / output_tokens / cache hits",
        "• gen_ai.response.finish_reasons + release manifest digest",
        "Separate transport status (HTTP 200) from task quality eval!",
        "Redaction at collection boundary — never log API keys or raw PII.",
        "Use population counters for SLO rates; tail sampling for debugging.",
    ], C_OBS, body_size=11.3, line_step=17.2))

    s.append(box(584, 346, 524, 222, "5. Eval-Gated CI/CD, SLSA & Canary Rollback", [
        "Release bundle pins immutable hashes of ALL behavior artifacts:",
        "  code image digest + prompt rev + tool schemas + model + corpus",
        "Four-stage promotion gate:",
        "  1) Deterministic unit & contract tests (auth, budgets, parsers)",
        "  2) Regression & OWASP red-team eval suite bound to bundle hash",
        "  3) Canary traffic split monitoring SLOs, cost & delayed quality",
        "  4) Fast config rollback + external side-effect reconciliation",
        "Verify build provenance (SLSA) & least-privilege CI tokens.",
    ], C_CONTEXT, body_size=11.3, line_step=17.2))

    s.append(arrow(440, 312, 440, 346, color=C_OBS[1], dashed=True, marker="arrow-obs"))
    s.append(arrow(860, 312, 860, 346, color=C_CONTEXT[1], dashed=True, marker="arrow-ctx"))
    s.append(arrow(552, 456, 584, 456, color=C_OBS[1], marker="arrow-obs"))

    s.append(box(32, 586, 1076, 74, "How to Read This Diagram", [
        "• Top row separates Untrusted Data (Red) from Trusted Policy Enforcement (Green) and Isolated Compute/Sandboxes (Indigo): the model never bypasses Box 2.",
        "• Bottom dashed arrows capture standardized gen_ai.* telemetry (Amber) feeding eval-gated CI/CD and canary rollbacks (Blue).",
    ], C_HW, title_size=12.8, body_size=11.4))

    s.append("</svg>")
    return "\n".join(s)


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    rsvg = shutil.which("rsvg-convert")
    if not rsvg:
        raise FileNotFoundError("rsvg-convert executable not found on PATH")
    specs = {
        "inference-roofline-and-serving": render_inference_roofline_and_serving,
        "post-training-sft-dpo-grpo-rlvr": render_post_training_lifecycle,
        "production-ai-defense-and-otel": render_production_defense_and_otel,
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
