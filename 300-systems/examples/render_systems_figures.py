from __future__ import annotations

import math
import pathlib
import subprocess
from html import escape


ROOT = pathlib.Path(__file__).resolve().parents[2]
FIGURES_DIR = ROOT / "300-systems" / "figures"

BG = "#FAF9F6"
PANEL_BG = "#FFFFFF"
PANEL_BORDER = "#CBD5E1"
INK = "#0F172A"
MUTED = "#475569"
SLATE_LINE = "#64748B"

BLUE_BG = "#EFF6FF"
BLUE_BD = "#1D4ED8"
BLUE_TX = "#1E3A8A"

GREEN_BG = "#ECFDF5"
GREEN_BD = "#047857"
GREEN_TX = "#064E3B"

AMBER_BG = "#FFFBEB"
AMBER_BD = "#B45309"
AMBER_TX = "#78350F"

PURPLE_BG = "#F5F3FF"
PURPLE_BD = "#6D28D9"
PURPLE_TX = "#4C1D95"

RED_BG = "#FEF2F2"
RED_BD = "#B91C1C"
RED_TX = "#7F1D1D"

SLATE_BG = "#F8FAFC"
SLATE_BD = "#334155"


def svg_header(width: int, height: int, title: str, subtitle: str) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <defs>
    <marker id="arr-slate" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="{SLATE_BD}"/>
    </marker>
    <marker id="arr-blue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="{BLUE_BD}"/>
    </marker>
    <marker id="arr-green" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="{GREEN_BD}"/>
    </marker>
    <marker id="arr-amber" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="{AMBER_BD}"/>
    </marker>
    <marker id="arr-purple" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="{PURPLE_BD}"/>
    </marker>
    <marker id="arr-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="{RED_BD}"/>
    </marker>
  </defs>
  <rect width="{width}" height="{height}" fill="{BG}"/>
  <text x="36" y="42" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="23" font-weight="700" fill="{INK}">{escape(title)}</text>
  <text x="36" y="66" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="13.5" fill="{MUTED}">{escape(subtitle)}</text>
'''


def footer_box(width: int, y: int, lines: list[str], height: int = 76) -> str:
    body = [
        f'  <rect x="36" y="{y}" width="{width - 72}" height="{height}" rx="10" fill="{SLATE_BG}" stroke="{SLATE_BD}" stroke-width="1.4"/>',
        f'  <text x="52" y="{y + 24}" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="13.5" font-weight="700" fill="{INK}">How to Read This Diagram</text>',
    ]
    for idx, line in enumerate(lines):
        body.append(
            f'  <text x="52" y="{y + 45 + idx * 19}" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="12.5" fill="{MUTED}">• {escape(line)}</text>'
        )
    return "\n".join(body) + "\n</svg>\n"


def box(
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    lines: list[str],
    fill: str,
    stroke: str,
    title_color: str = INK,
    rx: int = 10,
) -> str:
    out = [
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>',
        f'  <text x="{x + 14}" y="{y + 24}" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="13.5" font-weight="700" fill="{title_color}">{escape(title)}</text>',
    ]
    for i, line in enumerate(lines):
        out.append(
            f'  <text x="{x + 14}" y="{y + 44 + i * 17}" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="12" fill="{MUTED}">{escape(line)}</text>'
        )
    return "\n".join(out) + "\n"


def arrow(x1: float, y1: float, x2: float, y2: float, color: str = SLATE_BD, marker: str = "arr-slate", dashed: bool = False) -> str:
    dash = ' stroke-dasharray="6,4"' if dashed else ""
    return f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="2"{dash} marker-end="url(#{marker})"/>\n'


def render_internet_request_lifecycle() -> str:
    w, h = 1280, 690
    s = svg_header(
        w,
        h,
        "End-to-End Internet Request Lifecycle: From One Tap to Disk",
        "Seven infrastructure layers traversed by a checkout request (Berlin device -> Frankfurt region, ~88 ms total budget).",
    )
    s += f'  <rect x="36" y="86" width="{w - 72}" height="492" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'

    s += box(58, 110, 210, 128, "1. Client Device", ["Mobile / Browser App", "Sends Idempotency-Key", "Reused TLS 1.3 / QUIC", "Budget: ~18 ms RTT"], SLATE_BG, SLATE_BD)
    s += box(314, 110, 250, 128, "2. Global Edge (Anycast)", ["DNS -> Nearest PoP (BGP)", "CDN caches static / GET", "WAF blocks bots & SQLi", "Private backbone to VPC"], BLUE_BG, BLUE_BD, BLUE_TX)
    s += box(610, 110, 276, 128, "3. L4/L7 LB & API Gateway", ["L4 NLB -> Envoy / ALB (L7)", "Verifies JWT & rate limit", "Injects W3C traceparent", "Budget: ~8 ms"], PURPLE_BG, PURPLE_BD, PURPLE_TX)
    s += box(932, 110, 290, 128, "4. Stateless API Service", ["Zero durable local state", "Checks object authz (BOLA)", "Coordinates cache + DB", "Scales horizontally on load"], GREEN_BG, GREEN_BD, GREEN_TX)

    s += arrow(268, 174, 312, 174, BLUE_BD, "arr-blue")
    s += arrow(564, 174, 608, 174, PURPLE_BD, "arr-purple")
    s += arrow(886, 174, 930, 174, GREEN_BD, "arr-green")

    s += box(58, 296, 260, 134, "5A. Distributed Cache (Redis)", ["Hot catalog & session state", "Atomic Lua rate-limit buckets", "Singleflight stops stampedes", "Budget: ~1-2 ms in-region"], AMBER_BG, AMBER_BD, AMBER_TX)
    s += box(360, 296, 360, 134, "5B. Authoritative SQL DB + WAL", ["Atomic order + ledger + outbox row", "Sequential WAL fsync + AZ standby", "Primary authority for correctness", "Budget: ~12 ms commit"], GREEN_BG, GREEN_BD, GREEN_TX)
    s += box(762, 296, 460, 134, "6. Outbox CDC -> Event Log -> Workers", ["CDC streams committed outbox rows to Kafka / SQS", "Async workers: email receipt, warehouse, analytics", "Retries with idempotency; poison pills go to DLQ", "Decoupled: zero added latency to user checkout"], BLUE_BG, BLUE_BD, BLUE_TX)

    s += f'  <path d="M 1010 238 L 1010 268 L 188 268 L 188 294" fill="none" stroke="{AMBER_BD}" stroke-width="2" marker-end="url(#arr-amber)"/>\n'
    s += f'  <path d="M 1076 238 L 1076 276 L 540 276 L 540 294" fill="none" stroke="{GREEN_BD}" stroke-width="2" marker-end="url(#arr-green)"/>\n'
    s += arrow(720, 363, 760, 363, BLUE_BD, "arr-blue")

    s += box(58, 468, 1164, 88, "7. Out-of-Band Observability Plane (OpenTelemetry Traces · Prometheus Metrics · Structured Logs)", ["Every hop emits W3C traceparent spans, latency histograms (p50/p95/p99), error counts, and saturation metrics asynchronously.", "Crucial rule: telemetry collection must never block or crash the live request data plane."], SLATE_BG, SLATE_BD)

    s += arrow(748, 238, 748, 466, SLATE_LINE, "arr-slate", dashed=True)
    s += arrow(1000, 430, 1000, 466, SLATE_LINE, "arr-slate", dashed=True)
    s += arrow(540, 430, 540, 466, SLATE_LINE, "arr-slate", dashed=True)

    s += footer_box(
        w,
        594,
        [
            "Solid arrows trace the synchronous user path (~88 ms) and durable async outbox handoff; dashed arrows show non-blocking observability.",
            "Rule of thumb: keep synchronous hops minimal, write state + outbox atomically in one DB transaction, and push emails/analytics async.",
        ],
    )
    return s


def render_tail_latency_and_littles_law() -> str:
    w, h = 1280, 680
    s = svg_header(
        w,
        h,
        "Quantitative System Laws: Tail Latency Amplification & Queueing Collapse",
        "Left: exact probability P(slow) = 1 - (1 - p)^N under parallel fan-out. Right: M/M/1 response time T / T_service = 1 / (1 - rho).",
    )

    s += f'  <rect x="36" y="88" width="592" height="484" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'
    s += f'  <text x="58" y="118" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="{INK}">A. Tail Latency Amplification Under Fan-Out</text>\n'
    s += f'  <text x="58" y="138" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="12" fill="{MUTED}">If each shard is slow with probability p, waiting for all N shards fails fast.</text>\n'

    px0, py0, pw, ph = 112, 168, 480, 326
    s += f'  <line x1="{px0}" y1="{py0 + ph}" x2="{px0 + pw}" y2="{py0 + ph}" stroke="{SLATE_BD}" stroke-width="1.8"/>\n'
    s += f'  <line x1="{px0}" y1="{py0}" x2="{px0}" y2="{py0 + ph}" stroke="{SLATE_BD}" stroke-width="1.8"/>\n'

    for pct in [0, 20, 40, 60, 80, 100]:
        gy = py0 + ph - (pct / 100.0) * ph
        if pct > 0:
            s += f'  <line x1="{px0}" y1="{gy:.1f}" x2="{px0 + pw}" y2="{gy:.1f}" stroke="#E2E8F0" stroke-width="1"/>\n'
        s += f'  <text x="{px0 - 10}" y="{gy + 4:.1f}" text-anchor="end" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="11.5" fill="{MUTED}">{pct}%</text>\n'

    for n_val in [1, 20, 40, 60, 80, 100]:
        gx = px0 + (n_val / 100.0) * pw
        if n_val > 1:
            s += f'  <line x1="{gx:.1f}" y1="{py0}" x2="{gx:.1f}" y2="{py0 + ph}" stroke="#E2E8F0" stroke-width="1"/>\n'
        s += f'  <text x="{gx:.1f}" y="{py0 + ph + 20}" text-anchor="middle" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="11.5" fill="{MUTED}">{n_val}</text>\n'

    s += f'  <text x="{px0 + pw / 2:.1f}" y="{py0 + ph + 46}" text-anchor="middle" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="12.5" font-weight="600" fill="{INK}">Parallel Backend Fan-Out (N Shards / Calls)</text>\n'
    s += f'  <text x="64" y="{py0 + ph / 2:.1f}" text-anchor="middle" transform="rotate(-90 64 {py0 + ph / 2:.1f})" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="12.5" font-weight="600" fill="{INK}">Probability User Sees Slow Request</text>\n'

    curves = [
        (0.05, RED_BD, "p = 5% (p95)"),
        (0.01, BLUE_BD, "p = 1% (p99)"),
        (0.001, GREEN_BD, "p = 0.1% (p99.9)"),
    ]
    for p_val, color, _ in curves:
        pts = []
        for n in range(1, 101):
            prob = 1.0 - (1.0 - p_val) ** n
            x = px0 + (n / 100.0) * pw
            y = py0 + ph - prob * ph
            pts.append(f"{x:.1f},{y:.1f}")
        s += f'  <polyline points="{" ".join(pts)}" fill="none" stroke="{color}" stroke-width="2.8"/>\n'

    p50_x = px0 + 0.50 * pw
    p50_y = py0 + ph - (1.0 - 0.99 ** 50) * ph
    p100_x = px0 + 1.00 * pw
    p100_y = py0 + ph - (1.0 - 0.99 ** 100) * ph
    s += f'  <circle cx="{p50_x:.1f}" cy="{p50_y:.1f}" r="5.5" fill="{BLUE_BD}" stroke="#FFFFFF" stroke-width="1.8"/>\n'
    s += f'  <text x="{p50_x + 10:.1f}" y="{p50_y + 18:.1f}" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="11.5" font-weight="700" fill="{BLUE_TX}">N=50: 39.5% slow</text>\n'
    s += f'  <circle cx="{p100_x:.1f}" cy="{p100_y:.1f}" r="5.5" fill="{BLUE_BD}" stroke="#FFFFFF" stroke-width="1.8"/>\n'
    s += f'  <text x="{p100_x - 10:.1f}" y="{p100_y - 12:.1f}" text-anchor="end" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="11.5" font-weight="700" fill="{BLUE_TX}">N=100: 63.4% slow</text>\n'

    s += f'  <text x="{px0 + 196}" y="{py0 + 78}" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="12" font-weight="700" fill="{RED_TX}">p = 5% (p95 per shard)</text>\n'
    s += f'  <text x="{px0 + 300}" y="{py0 + ph - 48}" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="12" font-weight="700" fill="{GREEN_TX}">p = 0.1% (p99.9)</text>\n'

    rx = 652
    s += f'  <rect x="{rx}" y="88" width="592" height="484" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'
    s += f'  <text x="{rx + 22}" y="118" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="{INK}">B. M/M/1 Queueing Hockey Stick &amp; Safe Headroom</text>\n'
    s += f'  <text x="{rx + 22}" y="138" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="12" fill="{MUTED}">Response time multiplier vs server utilization (rho = arrival / capacity).</text>\n'

    qx0, qy0, qw, qh = rx + 76, 168, 480, 326
    max_mult = 20.0
    s += f'  <rect x="{qx0}" y="{qy0}" width="{0.65 * qw:.1f}" height="{qh}" fill="{GREEN_BG}" opacity="0.6"/>\n'
    s += f'  <rect x="{qx0 + 0.65 * qw:.1f}" y="{qy0}" width="{0.20 * qw:.1f}" height="{qh}" fill="{AMBER_BG}" opacity="0.7"/>\n'
    s += f'  <rect x="{qx0 + 0.85 * qw:.1f}" y="{qy0}" width="{0.15 * qw:.1f}" height="{qh}" fill="{RED_BG}" opacity="0.8"/>\n'

    s += f'  <line x1="{qx0}" y1="{qy0 + qh}" x2="{qx0 + qw}" y2="{qy0 + qh}" stroke="{SLATE_BD}" stroke-width="1.8"/>\n'
    s += f'  <line x1="{qx0}" y1="{qy0}" x2="{qx0}" y2="{qy0 + qh}" stroke="{SLATE_BD}" stroke-width="1.8"/>\n'

    for mult in [0, 5, 10, 15, 20]:
        gy = qy0 + qh - (mult / max_mult) * qh
        if mult > 0:
            s += f'  <line x1="{qx0}" y1="{gy:.1f}" x2="{qx0 + qw}" y2="{gy:.1f}" stroke="#CBD5E1" stroke-width="0.9"/>\n'
        s += f'  <text x="{qx0 - 10}" y="{gy + 4:.1f}" text-anchor="end" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="11.5" fill="{MUTED}">{mult}x</text>\n'

    for util in [0, 20, 40, 60, 80, 100]:
        gx = qx0 + (util / 100.0) * qw
        s += f'  <text x="{gx:.1f}" y="{qy0 + qh + 20}" text-anchor="middle" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="11.5" fill="{MUTED}">{util}%</text>\n'

    s += f'  <text x="{qx0 + qw / 2:.1f}" y="{qy0 + qh + 46}" text-anchor="middle" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="12.5" font-weight="600" fill="{INK}">System Utilization rho (Arrival Rate / Capacity)</text>\n'
    s += f'  <text x="{rx + 28}" y="{qy0 + qh / 2:.1f}" text-anchor="middle" transform="rotate(-90 {rx + 28} {qy0 + qh / 2:.1f})" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="12.5" font-weight="600" fill="{INK}">Latency Multiplier (T / T_service)</text>\n'

    qpts = []
    for step in range(0, 96):
        rho = step / 100.0
        mult = 1.0 / (1.0 - rho)
        x = qx0 + rho * qw
        y = qy0 + qh - (mult / max_mult) * qh
        qpts.append(f"{x:.1f},{y:.1f}")
    s += f'  <polyline points="{" ".join(qpts)}" fill="none" stroke="{INK}" stroke-width="3"/>\n'

    for rho, label, dx, dy in [(0.50, "50%: 2x", -10, -14), (0.80, "80%: 5x", -56, -12), (0.95, "95%: 20x", -88, 6)]:
        mx = qx0 + rho * qw
        my = qy0 + qh - ((1.0 / (1.0 - rho)) / max_mult) * qh
        s += f'  <circle cx="{mx:.1f}" cy="{my:.1f}" r="5.5" fill="{RED_BD}" stroke="#FFFFFF" stroke-width="1.8"/>\n'
        s += f'  <text x="{mx + dx:.1f}" y="{my + dy:.1f}" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="11.5" font-weight="700" fill="{RED_TX}">{label}</text>\n'

    s += f'  <text x="{qx0 + 18}" y="{qy0 + 26}" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="12" font-weight="700" fill="{GREEN_TX}">Safe Operating Zone</text>\n'
    s += f'  <text x="{qx0 + 18}" y="{qy0 + 44}" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="11.5" fill="{GREEN_TX}">(Target 50-65%)</text>\n'
    s += f'  <text x="{qx0 + 0.66 * qw:.1f}" y="{qy0 + 26}" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="11.5" font-weight="700" fill="{AMBER_TX}">Caution</text>\n'
    s += f'  <text x="{qx0 + 0.87 * qw:.1f}" y="{qy0 + 275}" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="11.5" font-weight="700" fill="{RED_TX}">Collapse</text>\n'

    s += footer_box(
        w,
        588,
        [
            "Left: avoid wide synchronous fan-out; colocate data per shard key and use hedged reads for idempotent queries.",
            "Right: never size latency-sensitive pools to 90%+ utilization; cap queues and shed load early before queueing explodes.",
        ],
    )
    return s


def render_storage_engines_btree_vs_lsm() -> str:
    w, h = 1280, 710
    s = svg_header(
        w,
        h,
        "Database Storage Engines: Page-Oriented B+Tree vs Log-Structured LSM-Tree",
        "Why PostgreSQL / InnoDB (B+Tree) favor predictable reads while RocksDB / ScyllaDB (LSM-Tree) absorb massive write rates.",
    )

    s += f'  <rect x="36" y="88" width="592" height="508" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'
    s += f'  <text x="58" y="118" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="{BLUE_TX}">A. B+Tree Engine (PostgreSQL, InnoDB, SQLite)</text>\n'

    s += box(58, 136, 236, 74, "1. Write-Ahead Log (WAL)", ["Sequential append + fsync first", "Guarantees crash durability"], AMBER_BG, AMBER_BD, AMBER_TX)
    s += box(334, 136, 272, 74, "2. Buffer Pool (RAM Cache)", ["Caches hot 8 KiB / 16 KiB pages", "Dirty pages flush asynchronously"], BLUE_BG, BLUE_BD, BLUE_TX)
    s += arrow(294, 173, 332, 173, SLATE_BD)

    s += box(200, 240, 260, 56, "Root Page [ 50 | 120 ]", ["Separator keys route downward"], SLATE_BG, SLATE_BD)
    s += box(62, 330, 162, 72, "Leaf [10, 24, 42]", ["Sorted rows / tids", "In-place page update"], GREEN_BG, GREEN_BD, GREEN_TX)
    s += box(250, 330, 162, 72, "Leaf [50, 77, 98]", ["Page split if full", "Linked siblings <->"], GREEN_BG, GREEN_BD, GREEN_TX)
    s += box(438, 330, 166, 72, "Leaf [120, 155, 190]", ["O(log_B N) lookup", "Fast range scans"], GREEN_BG, GREEN_BD, GREEN_TX)

    s += arrow(270, 296, 160, 328, BLUE_BD, "arr-blue")
    s += arrow(330, 296, 330, 328, BLUE_BD, "arr-blue")
    s += arrow(390, 296, 510, 328, BLUE_BD, "arr-blue")
    s += arrow(224, 366, 248, 366, GREEN_BD, "arr-green")
    s += arrow(412, 366, 436, 366, GREEN_BD, "arr-green")
    s += arrow(468, 210, 410, 238, BLUE_BD, "arr-blue")

    s += box(58, 430, 548, 146, "B+Tree Engineering Profile", ["Read Amplification: LOW — 1 path from root to leaf (typically 3-4 pages, top cached).", "Write Amplification: HIGHER — random 8-16 KiB page writes + WAL + page splits.", "Space Overhead: Fragmented partially full pages (often 60-80% fill factor).", "Best For: Balanced OLTP, relational joins, strict secondary indexes, range queries."], SLATE_BG, SLATE_BD)

    rx = 652
    s += f'  <rect x="{rx}" y="88" width="592" height="508" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'
    s += f'  <text x="{rx + 22}" y="118" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="{PURPLE_TX}">B. LSM-Tree Engine (RocksDB, Cassandra, ScyllaDB)</text>\n'

    s += box(rx + 22, 136, 238, 74, "1. Commit Log (WAL)", ["Sequential append for recovery", "Zero random disk seeks on write"], AMBER_BG, AMBER_BD, AMBER_TX)
    s += box(rx + 296, 136, 274, 74, "2. MemTable (In-Memory)", ["Sorted tree/skiplist in RAM", "Freezes & flushes sequentially"], PURPLE_BG, PURPLE_BD, PURPLE_TX)
    s += arrow(rx + 260, 173, rx + 294, 173, PURPLE_BD, "arr-purple")

    s += box(rx + 22, 240, 260, 74, "Level 0 SSTables (Immutable)", ["Flushed MemTables (keys overlap)", "Bloom filter skips missing keys"], BLUE_BG, BLUE_BD, BLUE_TX)
    s += box(rx + 318, 240, 252, 74, "Level 1 SSTables (10x Size)", ["Non-overlapping key ranges", "Sorted immutable disk runs"], GREEN_BG, GREEN_BD, GREEN_TX)
    s += box(rx + 148, 338, 300, 68, "Level 2+ SSTables (100x+ Size)", ["Background Compaction merges runs", "Drops tombstones & overwritten keys"], GREEN_BG, GREEN_BD, GREEN_TX)

    s += arrow(rx + 420, 210, rx + 180, 238, PURPLE_BD, "arr-purple")
    s += arrow(rx + 282, 277, rx + 316, 277, BLUE_BD, "arr-blue")
    s += arrow(rx + 440, 314, rx + 350, 336, GREEN_BD, "arr-green")

    s += box(rx + 22, 430, 548, 146, "LSM-Tree Engineering Profile", ["Write Throughput: VERY HIGH — sequential append to WAL + RAM MemTable.", "Read Amplification: HIGHER — checks MemTable -> L0 -> L1 -> L2 (mitigated by Bloom filters).", "Compaction Tax: Background merge I/O can spike p99 tail latency if throttled poorly.", "Best For: Write-heavy chat logs, time-series telemetry, wide-column event stores."], SLATE_BG, SLATE_BD)

    s += footer_box(
        w,
        614,
        [
            "Every durable storage engine writes to a sequential Write-Ahead Log (WAL) first so committed data survives sudden power loss.",
            "Choose B+Trees for predictable OLTP reads and transactions; choose LSM-Trees when sustained ingest write rate dominates.",
        ],
    )
    return s


def render_consistent_hashing_and_sharding() -> str:
    w, h = 1280, 690
    s = svg_header(
        w,
        h,
        "Consistent Hashing with Virtual Nodes: Minimal Key Movement on Scale-Out",
        "Clockwise ring ownership ensures adding a 4th shard moves only ~25% of keys instead of reshuffling ~75% under hash(key) % N.",
    )

    s += f'  <rect x="36" y="88" width="590" height="492" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'
    s += f'  <text x="58" y="118" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="{INK}">A. Hash Ring (0 to 2^32 - 1) with Virtual Nodes</text>\n'

    cx, cy, r = 330, 340, 152
    s += f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{SLATE_BD}" stroke-width="3"/>\n'
    s += f'  <text x="{cx}" y="{cy - 8}" text-anchor="middle" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="13.5" font-weight="700" fill="{INK}">Clockwise Lookup</text>\n'
    s += f'  <text x="{cx}" y="{cy + 14}" text-anchor="middle" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="12" fill="{MUTED}">Key maps to first</text>\n'
    s += f'  <text x="{cx}" y="{cy + 32}" text-anchor="middle" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="12" fill="{MUTED}">vnode clockwise</text>\n'

    nodes = [
        (0, "A#1", BLUE_BD, BLUE_TX),
        (52, "B#1", GREEN_BD, GREEN_TX),
        (98, "D#1 (NEW)", RED_BD, RED_TX),
        (135, "C#1", PURPLE_BD, PURPLE_TX),
        (185, "A#2", BLUE_BD, BLUE_TX),
        (240, "B#2", GREEN_BD, GREEN_TX),
        (295, "C#2", PURPLE_BD, PURPLE_TX),
    ]
    for deg, label, color, tcol in nodes:
        rad = math.radians(deg - 90)
        nx = cx + r * math.cos(rad)
        ny = cy + r * math.sin(rad)
        lx = cx + (r + 36) * math.cos(rad)
        ly = cy + (r + 36) * math.sin(rad)
        s += f'  <circle cx="{nx:.1f}" cy="{ny:.1f}" r="9" fill="{color}" stroke="#FFFFFF" stroke-width="2"/>\n'
        anchor = "middle"
        if math.cos(rad) > 0.35:
            anchor = "start"
        elif math.cos(rad) < -0.35:
            anchor = "end"
        s += f'  <text x="{lx:.1f}" y="{ly + 4:.1f}" text-anchor="{anchor}" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="12" font-weight="700" fill="{tcol}">{escape(label)}</text>\n'

    key_deg = 76
    krad = math.radians(key_deg - 90)
    kx = cx + (r - 22) * math.cos(krad)
    ky = cy + (r - 22) * math.sin(krad)
    s += f'  <rect x="{kx - 6:.1f}" y="{ky - 6:.1f}" width="12" height="12" fill="{AMBER_BD}" stroke="#FFFFFF" stroke-width="1.5"/>\n'
    s += f'  <text x="{kx - 14:.1f}" y="{ky + 4:.1f}" text-anchor="end" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="11.5" font-weight="700" fill="{AMBER_TX}">key_42</text>\n'

    rx = 652
    s += f'  <rect x="{rx}" y="88" width="592" height="492" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'
    s += f'  <text x="{rx + 22}" y="118" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="{INK}">B. Why Modulo Hashing Fails &amp; How Virtual Nodes Fix Skew</text>\n'

    s += box(rx + 22, 140, 548, 126, "1. Naive Modulo: shard = hash(key) % N", ["Going from N = 3 to N = 4 nodes remaps ~75% of ALL keys across the cluster!", "Cache hit rate collapses overnight; database backends absorb a full stampede.", "Adding 1 shard to 100 nodes still moves ~99% of keys."], RED_BG, RED_BD, RED_TX)
    s += box(rx + 22, 286, 548, 134, "2. Consistent Hashing + Virtual Nodes (100-200 vnodes / server)", ["Going from N = 3 to N = 4 moves ONLY ~25% (1 / (N + 1)) of keys.", "In panel A, key_42 moves cleanly from C#1 to new D#1; keys on A and B stay put.", "Virtual nodes smooth ring gaps (skew drops from >100% to ~5-11%) and spread", "failure recovery load evenly across every surviving machine."], GREEN_BG, GREEN_BD, GREEN_TX)
    s += box(rx + 22, 438, 548, 124, "3. Remaining Hazard: Hot Keys (Celebrity / Flash Sale)", ["Consistent hashing balances key COUNT, not skewed traffic per single hot key.", "Fix hot keys with: (a) local L1 process caching, (b) key salting (key#0..key#9)", "for write sharding, or (c) read replicas dedicated to the hot partition."], AMBER_BG, AMBER_BD, AMBER_TX)

    s += footer_box(
        w,
        598,
        [
            "Reproduce these exact movement percentages and vnode variance locally with: python3 300-systems/examples/consistent_hash_ring_lab.py",
            "Used in DynamoDB, Cassandra, ScyllaDB, Envoy Maglev, Memcached clients, and sharded cache clusters.",
        ],
    )
    return s


def render_replication_raft_and_quorums() -> str:
    w, h = 1280, 690
    s = svg_header(
        w,
        h,
        "Distributed Consensus (Raft) vs Leaderless Quorums (W + R > N)",
        "Two foundational replication models: strongly consistent leader logs (etcd, Spanner) vs tunable availability quorums (Cassandra, Dynamo).",
    )

    s += f'  <rect x="36" y="88" width="592" height="492" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'
    s += f'  <text x="58" y="118" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="{BLUE_TX}">A. Raft Consensus (Single Leader per Term)</text>\n'

    s += box(58, 140, 198, 76, "Client Write", ["SET x = 42", "Sent to Leader only"], SLATE_BG, SLATE_BD)
    s += box(296, 140, 308, 76, "Node 1: Leader (Term 7 · N = 3)", ["Appends entry #105 to local WAL (1/3)", "Sends AppendEntries to followers"], BLUE_BG, BLUE_BD, BLUE_TX)
    s += arrow(256, 178, 294, 178, BLUE_BD, "arr-blue")

    s += box(58, 266, 256, 96, "Node 2: Follower (Healthy)", ["Term 7 · Persists Log #105", "fsync ACK -> Leader (2/3 Quorum!)", "Entry #105 commits cleanly"], GREEN_BG, GREEN_BD, GREEN_TX)
    s += box(348, 266, 256, 96, "Node 3: Follower (Partitioned)", ["Unreachable / crashed", "Cannot win election alone (1/3)", "Catches up once partition heals"], RED_BG, RED_BD, RED_TX)

    s += arrow(395, 216, 220, 264, GREEN_BD, "arr-green")
    s += arrow(490, 216, 476, 264, RED_BD, "arr-red", dashed=True)

    s += box(58, 392, 546, 166, "Why Raft Prevents Split-Brain & Stale Leaders", ["1. Majority Quorum (> N/2): at most one leader can be elected in any Term.", "2. Commit Rule: entry #105 commits ONLY after >= 2 of 3 nodes durably persist it.", "3. Fencing Token: storage layer compares Term 7 vs Term 6 and rejects zombie leaders.", "4. Trade-off: requires 1 RTT to majority before ACK; minority partition rejects writes (CP)."], SLATE_BG, SLATE_BD)

    rx = 652
    s += f'  <rect x="{rx}" y="88" width="592" height="492" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'
    s += f'  <text x="{rx + 22}" y="118" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="{PURPLE_TX}">B. Leaderless Quorum Overlap (N = 3, W = 2, R = 2)</text>\n'

    s += box(rx + 22, 140, 240, 74, "Write Request (W = 2)", ["Key k = v2 (ts=10:01)", "ACK once 2/3 persist"], AMBER_BG, AMBER_BD, AMBER_TX)
    s += box(rx + 328, 140, 242, 74, "Read Request (R = 2)", ["Reads 2/3 in parallel", "Picks highest version v2"], PURPLE_BG, PURPLE_BD, PURPLE_TX)

    s += box(rx + 22, 266, 170, 96, "Replica 1", ["Has v2 (fresh)", "In Write Set (W)", ""], GREEN_BG, GREEN_BD, GREEN_TX)
    s += box(rx + 212, 266, 170, 96, "Replica 2 (OVERLAP)", ["Has v2 (fresh)", "In BOTH W & R!", "Guarantees visibility"], BLUE_BG, BLUE_BD, BLUE_TX)
    s += box(rx + 402, 266, 168, 96, "Replica 3 (Stale)", ["Still has v1 (missed)", "Repaired via Read", "Repair / Anti-Entropy"], AMBER_BG, AMBER_BD, AMBER_TX)

    s += arrow(rx + 100, 214, rx + 100, 264, AMBER_BD, "arr-amber")
    s += arrow(rx + 180, 214, rx + 275, 264, AMBER_BD, "arr-amber")
    s += arrow(rx + 410, 214, rx + 320, 264, PURPLE_BD, "arr-purple")
    s += arrow(rx + 485, 214, rx + 485, 264, PURPLE_BD, "arr-purple")

    s += box(rx + 22, 392, 548, 166, "Subtle Caveats Even When W + R > N", ["1. Not automatically linearizable: concurrent or partial writes can race.", "2. Sloppy quorums (hinted handoff) trade overlap for high write availability.", "3. Last-Write-Wins (LWW) drops concurrent edits under clock skew;", "   use Version Vectors or CRDTs when conflicts must be preserved.", "4. Read Repair & Merkle-tree Anti-Entropy heal Replica 3 asynchronously."], SLATE_BG, SLATE_BD)

    s += footer_box(
        w,
        598,
        [
            "Use consensus (Raft / Paxos — etcd, Spanner, PostgreSQL + Patroni/etcd) for money, metadata, leases, and unique constraints.",
            "Use leaderless quorums when multi-region write availability matters more than strict global linearizability.",
        ],
    )
    return s


def render_caching_and_stampede_defense() -> str:
    w, h = 1280, 690
    s = svg_header(
        w,
        h,
        "Caching Patterns & Stampede (Thundering Herd) Defense",
        "Preventing a single expired hot key from multiplying into 10,000 simultaneous origin database queries.",
    )

    s += f'  <rect x="36" y="88" width="592" height="492" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'
    s += f'  <text x="58" y="118" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="{INK}">A. Three Core Read/Write Caching Topologies</text>\n'

    s += box(58, 142, 548, 124, "1. Cache-Aside (Lazy Loading — Most Common)", ["Read: App checks Redis -> Hit returns in 1 ms; Miss reads DB -> writes Redis + TTL.", "Write: App updates DB first, then DELETES cache key (safer than blind overwrite race).", "Trade-off: Resilient to Redis failure, but cold keys and expiry spikes hit origin DB."], BLUE_BG, BLUE_BD, BLUE_TX)
    s += box(58, 286, 548, 124, "2. Write-Through (Synchronous Freshness)", ["Write updates Cache AND DB before acknowledging caller (or via cache proxy).", "Reads almost always hit fresh data; zero stale read window on single cache cluster.", "Trade-off: Higher write latency; caches rarely-read items unless paired with LRU eviction."], GREEN_BG, GREEN_BD, GREEN_TX)
    s += box(58, 430, 548, 128, "3. Write-Behind / Write-Back (Batched Coalescing)", ["App writes to fast cache / buffer and returns immediately; worker flushes to DB in batches.", "Absorbs extreme write spikes (view counters, gaming leaderboards, metrics).", "Trade-off: Cache crash before flush LOSES recent writes — never use for payment ledgers."], AMBER_BG, AMBER_BD, AMBER_TX)

    rx = 652
    s += f'  <rect x="{rx}" y="88" width="592" height="492" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'
    s += f'  <text x="{rx + 22}" y="118" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="{RED_TX}">B. Defeating Cache Stampede with Singleflight + Jitter</text>\n'

    s += box(rx + 22, 142, 548, 108, "WITHOUT Defense: Hot Key Expires at t = 00:00", ["5,000 concurrent requests miss Redis simultaneously -> 5,000 identical SQL queries", "DB CPU pegs at 100% -> connection pool exhausts -> full site outage."], RED_BG, RED_BD, RED_TX)

    s += box(rx + 22, 272, 152, 114, "5,000 Callers", ["All ask for", "product:991", "at once"], SLATE_BG, SLATE_BD)
    s += box(rx + 214, 272, 174, 114, "Singleflight Gate", ["Coalesces in-flight", "lookups per key;", "1 leader, 4,999 wait"], PURPLE_BG, PURPLE_BD, PURPLE_TX)
    s += box(rx + 428, 272, 142, 114, "Origin DB", ["Receives ONLY", "1 SQL query!", "Repopulates cache"], GREEN_BG, GREEN_BD, GREEN_TX)

    s += arrow(rx + 174, 329, rx + 212, 329, PURPLE_BD, "arr-purple")
    s += arrow(rx + 388, 329, rx + 426, 329, GREEN_BD, "arr-green")

    s += box(rx + 22, 412, 548, 146, "Layered Production Cache Defenses", ["1. TTL Jitter: set TTL = base + random(0, 20%) so batch-loaded keys do not expire together.", "2. Probabilistic Early Refresh (XFetch): refresh hot keys in background slightly before expiry.", "3. Serve-Stale-While-Revalidate: return slightly stale entry while 1 worker refreshes async.", "4. Negative Caching / Bloom Filter: cache missing-key 404s briefly to stop penetration attacks."], BLUE_BG, BLUE_BD, BLUE_TX)

    s += footer_box(
        w,
        598,
        [
            "Never treat a cache as authoritative storage; design every read path so the origin survives cold restarts and cache evictions.",
            "Always bind cache keys to tenant_id and authorization scope so one user never receives another tenant's cached payload.",
        ],
    )
    return s


def render_rate_limiter_algorithms_comparison() -> str:
    w, h = 1280, 690
    s = svg_header(
        w,
        h,
        "Rate Limiting Algorithms: Boundary Spike vs Burst vs Smooth Pacing",
        "Same nominal policy (limit = 10 req / 10s), dramatically different burst behavior and distributed Redis execution.",
    )

    s += f'  <rect x="36" y="88" width="760" height="492" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'
    s += f'  <text x="58" y="118" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="{INK}">A. Traffic Burst Behavior Across Window Boundary (t = 10s)</text>\n'

    rows = [
        ("1. Fixed Window Counter (10 req / 10s) — FAILS AT BOUNDARY", 148, RED_BG, RED_BD, RED_TX, "Admits 10 at t=9.5-9.95s + 10 at t=10.02-10.20s = 20 req in 0.7s (2x spike!)", [9.50, 9.55, 9.60, 9.65, 9.70, 9.75, 9.80, 9.85, 9.90, 9.95, 10.02, 10.04, 10.06, 10.08, 10.10, 10.12, 10.14, 10.16, 10.18, 10.20], []),
        ("2. Token Bucket (rate = 1/s, burst capacity = 5) — CONTROLLED BURST", 292, BLUE_BG, BLUE_BD, BLUE_TX, "Admits initial burst of 5 + refilled t=3.0, rejects excess, then admits smoothly at 1/s", [2.0, 2.2, 2.4, 2.6, 2.8, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0], [3.2, 3.4, 10.2, 10.4]),
        ("3. GCRA / Leaky Bucket (1 req/s, burst = 1) — SMOOTH PACING", 436, GREEN_BG, GREEN_BD, GREEN_TX, "Stores ONLY 1 timestamp (TAT) per key; zero boundary spike, minimal RAM", [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0], [9.4, 9.7, 10.3, 10.6]),
    ]

    tx0, tw = 74, 684
    for title, ry, bg, bd, tx, note, ok_times, rej_times in rows:
        s += f'  <rect x="58" y="{ry}" width="716" height="122" rx="9" fill="{bg}" stroke="{bd}" stroke-width="1.4"/>\n'
        s += f'  <text x="74" y="{ry + 24}" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="13" font-weight="700" fill="{tx}">{escape(title)}</text>\n'
        s += f'  <text x="74" y="{ry + 43}" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="11.5" fill="{MUTED}">{escape(note)}</text>\n'
        axis_y = ry + 92
        s += f'  <line x1="{tx0}" y1="{axis_y}" x2="{tx0 + tw}" y2="{axis_y}" stroke="{SLATE_BD}" stroke-width="1.5"/>\n'
        bx = tx0 + (10.0 / 20.0) * tw
        s += f'  <line x1="{bx:.1f}" y1="{ry + 54}" x2="{bx:.1f}" y2="{axis_y + 10}" stroke="{SLATE_LINE}" stroke-width="1.4" stroke-dasharray="4,3"/>\n'
        s += f'  <text x="{bx:.1f}" y="{axis_y + 22}" text-anchor="middle" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="10.5" fill="{MUTED}">t = 10s boundary</text>\n'
        for t in ok_times:
            x = tx0 + (t / 20.0) * tw
            s += f'  <line x1="{x:.1f}" y1="{axis_y}" x2="{x:.1f}" y2="{axis_y - 26}" stroke="{bd}" stroke-width="3.2"/>\n'
        for t in rej_times:
            x = tx0 + (t / 20.0) * tw
            s += f'  <line x1="{x:.1f}" y1="{axis_y}" x2="{x:.1f}" y2="{axis_y - 18}" stroke="{RED_BD}" stroke-width="2" stroke-dasharray="2,2"/>\n'
            s += f'  <text x="{x:.1f}" y="{axis_y - 21}" text-anchor="middle" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="10" font-weight="700" fill="{RED_TX}">x</text>\n'

    rx = 816
    s += f'  <rect x="{rx}" y="88" width="428" height="492" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'
    s += f'  <text x="{rx + 20}" y="118" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="{INK}">B. Atomic Distributed Enforcement</text>\n'

    s += box(rx + 20, 142, 388, 86, "1. API Gateway Fleet (50 Stateless Nodes)", ["Extracts verified subject (tenant_id / user_id)", "Computes endpoint cost (read=1, report=5)"], BLUE_BG, BLUE_BD, BLUE_TX)
    s += box(rx + 20, 260, 388, 128, "2. Redis / Valkey Single-RTT Lua Script", ["Atomic read + refill + decrement inside 1 script", "Eliminates GET -> calc -> SET race conditions", "Returns {allowed, remaining, retry_after_ms}", "GCRA stores just 1 timestamp (32-64 B/key)"], PURPLE_BG, PURPLE_BD, PURPLE_TX)
    s += box(rx + 20, 420, 388, 140, "3. Failure Policy When Redis Is Down", ["Public Read APIs -> Fail-Open + conservative", "   in-process local fallback bucket.", "Auth / OTP / Billing / AI -> Fail-Closed", "   (protect money & credentials first).", "Always emit RateLimit-* & Retry-After headers."], AMBER_BG, AMBER_BD, AMBER_TX)

    s += arrow(rx + 214, 228, rx + 214, 258, PURPLE_BD, "arr-purple")
    s += arrow(rx + 214, 388, rx + 214, 418, AMBER_BD, "arr-amber", dashed=True)

    s += footer_box(
        w,
        598,
        [
            "Vertical solid bars = admitted requests; dotted red bars with x = rejected HTTP 429 responses.",
            "Run the deterministic simulation & boundary-spike proof: python3 300-systems/examples/rate_limiter_lab.py",
        ],
    )
    return s


def render_outbox_saga_idempotency_flow() -> str:
    w, h = 1280, 690
    s = svg_header(
        w,
        h,
        "Zero-Double-Charge Financial Flow: Idempotency, Outbox, CDC & Fencing",
        "Eliminating dual-write corruption, retry double-charges, and zombie worker overwrites in payment and order pipelines.",
    )

    s += f'  <rect x="36" y="88" width="{w - 72}" height="492" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'

    s += box(58, 114, 234, 122, "1. Client + Retry Safety", ["Generates UUID Idempotency-Key", "Sends exact same key on retry", "Timeout? Safe to retry!", "Payload mismatch -> 422"], SLATE_BG, SLATE_BD)
    s += box(334, 114, 286, 122, "2. Payment Service", ["Locks Idempotency-Key in DB", "Calls external PSP with same key", "Never overwrites balance in place", "Writes balanced debit + credit"], BLUE_BG, BLUE_BD, BLUE_TX)
    s += box(662, 114, 560, 122, "3. Single Atomic PostgreSQL ACID Transaction", ["(a) idempotency_keys -> COMPLETED + cached response JSON", "(b) ledger_entries -> DEBIT buyer 4900 | CREDIT merchant 4750 | CREDIT fee 150", "(c) outbox_events -> INSERT PaymentCaptured event row", "ALL THREE commit together or roll back together — zero dual-write gap!"], GREEN_BG, GREEN_BD, GREEN_TX)

    s += arrow(292, 175, 332, 175, BLUE_BD, "arr-blue")
    s += arrow(620, 175, 660, 175, GREEN_BD, "arr-green")

    s += box(58, 292, 300, 124, "4. CDC / Outbox Relay", ["Reads committed PostgreSQL WAL", "(Debezium / polling SKIP LOCKED)", "Publishes PaymentCaptured to Kafka", "At-least-once delivery guaranteed"], PURPLE_BG, PURPLE_BD, PURPLE_TX)
    s += box(400, 292, 344, 124, "5. Idempotent Downstream Consumers", ["Checks processed_events(event_id PK)", "Duplicate Kafka delivery? Safe no-op!", "Fulfillment, email, ledger sync", "Unrecoverable poison pills -> DLQ"], BLUE_BG, BLUE_BD, BLUE_TX)
    s += box(786, 292, 436, 124, "6. Fencing Token Guard (Reconciliation)", ["Reconciler acquires lease with monotonic epoch = 42", "Old zombie worker waking from GC sends epoch = 41", "Storage enforces WHERE fencing_token <= new_token", "Zombie write rejected cleanly -> zero split-brain"], AMBER_BG, AMBER_BD, AMBER_TX)

    s += f'  <path d="M 942 236 L 942 264 L 208 264 L 208 290" fill="none" stroke="{PURPLE_BD}" stroke-width="2" marker-end="url(#arr-purple)"/>\n'
    s += arrow(358, 354, 398, 354, BLUE_BD, "arr-blue")
    s += arrow(744, 354, 784, 354, AMBER_BD, "arr-amber")

    s += box(58, 452, 1164, 108, "Hard Correctness Invariants Enforced by This Design", ["1. Accounting Conservation: SUM(DEBIT) == SUM(CREDIT) for every transaction ID — immutable audit trail, never mutate balance directly.", "2. Network Ambiguity Safety: if PSP response is lost mid-flight, reconciler queries PSP by Idempotency-Key before finalizing.", "3. Run the executable lab verifying all 4 invariants locally: python3 300-systems/examples/outbox_idempotency_lab.py"], SLATE_BG, SLATE_BD)

    s += footer_box(
        w,
        598,
        [
            "Never publish directly to Kafka inside a request handler right after DB commit — use the Transactional Outbox pattern.",
            "Distributed locks without monotonic fencing tokens fail under GC pauses and clock skew; enforce tokens at the storage layer.",
        ],
    )
    return s


def render_chat_and_feed_fanout_architecture() -> str:
    w, h = 1280, 690
    s = svg_header(
        w,
        h,
        "Real-Time & Fan-Out Systems: WebSocket Chat vs Hybrid Social News Feed",
        "Left: stateful connection routing & LSM message storage (WhatsApp/Slack). Right: push/pull celebrity hybrid (X/Instagram).",
    )

    s += f'  <rect x="36" y="88" width="592" height="492" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'
    s += f'  <text x="58" y="118" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="{BLUE_TX}">A. Global Real-Time Chat (Stateful Edge)</text>\n'

    s += box(58, 140, 168, 76, "Alice App", ["WebSocket +", "client_msg_id"], SLATE_BG, SLATE_BD)
    s += box(264, 140, 174, 76, "WS Gateway A", ["~100K sockets", "Stateful host"], BLUE_BG, BLUE_BD, BLUE_TX)
    s += box(468, 140, 140, 76, "Chat Service", ["Snowflake ID", "+ Authz"], GREEN_BG, GREEN_BD, GREEN_TX)
    s += arrow(226, 178, 262, 178, BLUE_BD, "arr-blue")
    s += arrow(438, 178, 466, 178, GREEN_BD, "arr-green")

    s += box(58, 266, 260, 114, "Partitioned LSM Message Store", ["ScyllaDB / Cassandra", "PK: (channel_id, bucket_day)", "CK: message_id DESC", "Handles 2M+ append writes/sec"], GREEN_BG, GREEN_BD, GREEN_TX)
    s += box(350, 266, 258, 114, "Session Registry & Pub/Sub", ["Redis: user:bob -> WS-GW-B", "Routes live push via NATS/gRPC", "Offline? Enqueue APNs / FCM", "Reconnect -> GET /sync?after="], PURPLE_BG, PURPLE_BD, PURPLE_TX)

    s += arrow(510, 216, 240, 264, GREEN_BD, "arr-green")
    s += arrow(550, 216, 480, 264, PURPLE_BD, "arr-purple")

    s += box(58, 424, 246, 134, "WS Gateway B -> Bob", ["Delivers live frame", "Bob sends DELIVERED ACK", "Multi-device sync via", "server sequence cursor"], BLUE_BG, BLUE_BD, BLUE_TX)
    s += box(334, 424, 274, 134, "Presence Optimization", ["Lazy viewport subscription only", "30-60s debounced heartbeats", "Never broadcast to 500 friends", "every 10 seconds!"], AMBER_BG, AMBER_BD, AMBER_TX)
    s += arrow(430, 380, 220, 422, BLUE_BD, "arr-blue")

    rx = 652
    s += f'  <rect x="{rx}" y="88" width="592" height="492" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'
    s += f'  <text x="{rx + 22}" y="118" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="{PURPLE_TX}">B. Social Feed: Hybrid Push / Pull Celebrity Fan-Out</text>\n'

    s += box(rx + 22, 140, 254, 108, "Normal Author (< 50K Followers)", ["1. Persist post to Posts DB", "2. Push via Kafka Fan-Out Worker", "3. ZADD into active followers'", "   Redis feed caches (< 5 ms read)"], GREEN_BG, GREEN_BD, GREEN_TX)
    s += box(rx + 314, 140, 256, 108, "Celebrity (>= 50K Followers)", ["1. Persist post to Posts DB", "2. SKIP follower fan-out!", "3. Write ONLY to author's own", "   celebrity_posts cache (O(1))"], AMBER_BG, AMBER_BD, AMBER_TX)

    s += box(rx + 22, 294, 548, 114, "Feed Read Path (Merge + Rank + Hydrate in < 150 ms p99)", ["Step 1: Read pre-materialized Redis ZSET for user's normal followed authors (~200 IDs).", "Step 2: Pull recent posts from the ~3-15 celebrities this user follows (batched MGET).", "Step 3: Merge, deduplicate, rank, hydrate post text + CDN media URLs, return cursor token."], BLUE_BG, BLUE_BD, BLUE_TX)

    s += arrow(rx + 150, 248, rx + 210, 292, GREEN_BD, "arr-green")
    s += arrow(rx + 442, 248, rx + 390, 292, AMBER_BD, "arr-amber")

    s += box(rx + 22, 434, 548, 124, "Why Hybrid Beats Pure Push & Pure Pull", ["Pure Push fails when a 50M-follower celebrity posts (50M Redis writes stall queues).", "Pure Pull fails when 50K readers/sec query 500 followed authors each on every load.", "Hybrid keeps write lag bounded AND feed reads under 150 ms using cursor pagination."], SLATE_BG, SLATE_BD)

    s += footer_box(
        w,
        598,
        [
            "In chat, bucketed partition keys (channel_id, bucket_day) prevent mega-channels from creating unbounded single partitions.",
            "In feeds, never use SQL OFFSET for infinite scroll; use opaque keyset cursors (created_at, post_id) so live posts do not cause duplicates.",
        ],
    )
    return s


def render_multi_region_cell_failover() -> str:
    w, h = 1280, 690
    s = svg_header(
        w,
        h,
        "Multi-Region Active-Active & Cell-Based Blast-Radius Isolation",
        "Containing bad deploys to 1% of tenants via independent cells while isolating data plane traffic from control plane failures.",
    )

    s += f'  <rect x="36" y="88" width="{w - 72}" height="492" rx="12" fill="{PANEL_BG}" stroke="{PANEL_BORDER}" stroke-width="1.5"/>\n'

    s += box(280, 108, 720, 74, "Global Edge Routing (Anycast / GeoDNS + Stateless Thin Cell Router)", ["Steers each user to nearest healthy region & home cell; caches signed tenant->cell map locally (zero control-plane dependency)."], BLUE_BG, BLUE_BD, BLUE_TX)

    s += f'  <rect x="58" y="216" width="564" height="236" rx="10" fill="{SLATE_BG}" stroke="{GREEN_BD}" stroke-width="1.8"/>\n'
    s += f'  <text x="76" y="242" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="14.5" font-weight="700" fill="{GREEN_TX}">Region A — us-east-1 (Active)</text>\n'
    s += box(76, 258, 256, 174, "Cell A1 (Tenants 0001-10K)", ["Independent compute pool", "Dedicated Redis + DB shard", "Canary deploy wave 1", "Max blast radius = 1 cell"], GREEN_BG, GREEN_BD, GREEN_TX)
    s += box(350, 258, 254, 174, "Cell A2 (Tenants 10K-20K)", ["Independent compute pool", "Dedicated Redis + DB shard", "Zero shared DB locks w/ A1", "Isolated failure domain"], GREEN_BG, GREEN_BD, GREEN_TX)

    s += f'  <rect x="658" y="216" width="564" height="236" rx="10" fill="{SLATE_BG}" stroke="{PURPLE_BD}" stroke-width="1.8"/>\n'
    s += f'  <text x="676" y="242" font-family="Inter, -apple-system, Helvetica, Arial, sans-serif" font-size="14.5" font-weight="700" fill="{PURPLE_TX}">Region B — eu-central-1 (Active + Standby)</text>\n'
    s += box(676, 258, 256, 174, "Cell B1 (EU Home Tenants)", ["GDPR data residency pinned", "Local low-latency writes", "Async replica in EU-West", "RPO ~1-10s on evacuation"], PURPLE_BG, PURPLE_BD, PURPLE_TX)
    s += box(950, 258, 254, 174, "Warm Standby for Region A", ["Receives continuous WAL/CDC", "Pre-provisioned capacity", "Fence Region A BEFORE", "promoting to prevent split-brain"], AMBER_BG, AMBER_BD, AMBER_TX)

    s += arrow(490, 182, 340, 214, GREEN_BD, "arr-green")
    s += arrow(790, 182, 940, 214, PURPLE_BD, "arr-purple")
    s += arrow(622, 336, 656, 336, AMBER_BD, "arr-amber", dashed=True)

    s += box(58, 470, 1164, 92, "Global Consensus Tier (RPO = 0) & Continuous Verification", ["Global invariants (auth, billing ledger, tenant->cell directory) use multi-region consensus SQL (Spanner / Aurora DSQL / CockroachDB).", "Control Plane (deploys, schema migrations, IAM changes) rolls out wave-by-wave across cells — NEVER globally at once. Test failover quarterly!"], SLATE_BG, SLATE_BD)

    s += footer_box(
        w,
        598,
        [
            "RPO (Recovery Point Objective) = max tolerable data loss; RTO (Recovery Time Objective) = max tolerable recovery duration.",
            "Always drain ingress and fence the failing region BEFORE promoting a standby primary to avoid split-brain write divergence.",
        ],
    )
    return s


def main() -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    diagrams = [
        ("internet-request-lifecycle", render_internet_request_lifecycle),
        ("tail-latency-and-littles-law", render_tail_latency_and_littles_law),
        ("storage-engines-btree-vs-lsm", render_storage_engines_btree_vs_lsm),
        ("consistent-hashing-and-sharding", render_consistent_hashing_and_sharding),
        ("replication-raft-and-quorums", render_replication_raft_and_quorums),
        ("caching-and-stampede-defense", render_caching_and_stampede_defense),
        ("rate-limiter-algorithms-comparison", render_rate_limiter_algorithms_comparison),
        ("outbox-saga-idempotency-flow", render_outbox_saga_idempotency_flow),
        ("chat-and-feed-fanout-architecture", render_chat_and_feed_fanout_architecture),
        ("multi-region-cell-failover", render_multi_region_cell_failover),
    ]
    for stem, builder in diagrams:
        svg_path = FIGURES_DIR / f"{stem}.svg"
        png_path = FIGURES_DIR / f"{stem}.png"
        svg_path.write_text(builder(), encoding="utf-8")
        subprocess.run(
            ["rsvg-convert", "-o", str(png_path), str(svg_path)],
            check=True,
        )
        print(f"Rendered {svg_path.name} + {png_path.name}")


if __name__ == "__main__":
    main()
