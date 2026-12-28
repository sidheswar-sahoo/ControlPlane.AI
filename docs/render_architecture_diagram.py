"""One-off script to render docs/architecture.png. Not part of the runtime
app — run manually if you want to regenerate the diagram."""

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

BG = "#0b0f14"
TEXT = "#e6edf3"
MUTED = "#8b98a9"
ACCENT = "#3ddc97"
ACCENT2 = "#5b8def"
WARN = "#f5a623"

fig, ax = plt.subplots(figsize=(10, 16), dpi=200)
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)
ax.set_xlim(0, 100)
ax.set_ylim(0, 150)
ax.axis("off")

CX = 50
W = 44
H = 6.0
GAP = 3.0


def box(top_y, text, edge, fill, fontsize=10):
    x = CX - W / 2
    y = top_y - H
    b = FancyBboxPatch((x, y), W, H, boxstyle="round,pad=0.4,rounding_size=2.2",
                        linewidth=1.6, edgecolor=edge, facecolor=fill, zorder=2)
    ax.add_patch(b)
    ax.text(CX, y + H / 2, text, ha="center", va="center", color=TEXT,
             fontsize=fontsize, fontweight="bold", zorder=3, linespacing=1.6)
    return y  # bottom of this box


def arrow(y_from, y_to, color):
    a = FancyArrowPatch((CX, y_from), (CX, y_to), arrowstyle="-|>", mutation_scale=15,
                         linewidth=1.6, color=color, zorder=1, shrinkA=0, shrinkB=0)
    ax.add_patch(a)


ax.text(CX, 146, "ControlPlane.ai — System Architecture", ha="center", color=TEXT,
        fontsize=16.5, fontweight="bold")
ax.text(CX, 143.3, "The Predictive Control Layer for Enterprise AI", ha="center", color=MUTED, fontsize=10.5)

y = 138

offline = [
    "Historical AI Interactions\n(synthetic, 10,000 records)",
    "Data Science Engine\npreprocessing · baseline · anomaly · risk · cost",
    "Risk Profile\n(AI Operating Envelope, persisted)",
]
prev_bottom = None
risk_profile_box_top = None
for i, label in enumerate(offline):
    if i == len(offline) - 1:
        risk_profile_box_top = y
    bottom = box(y, label, ACCENT2, "#141d2b", fontsize=9.6)
    if prev_bottom is not None:
        arrow(prev_bottom, y, ACCENT2)
    prev_bottom = bottom
    y -= (H + GAP)

ax.text(CX, prev_bottom + 1.2, "OFFLINE — precomputed once, not per request", ha="center",
        color=ACCENT2, fontsize=8.5, style="italic")
y -= 2.2

runtime = [
    "ControlPlane Runtime\n(AI request + response)",
    "Expected vs Actual\n(deviation calculation)",
    "Performance + Cost + Responsibility Risk",
    "Unified Risk Engine\n(configurable weights \u2192 0\u2013100 score)",
    "Policy Engine\n(deterministic rules can override ML)",
    "Decision Engine",
]
prev_top = None
for i, label in enumerate(runtime):
    bottom = box(y, label, WARN, "#241a12", fontsize=9.4)
    if i == 0:
        arrow(prev_bottom, y, WARN)
    else:
        arrow(prev_top, y, WARN)
    prev_top = y
    prev_bottom = bottom
    y -= (H + GAP)

ax.text(CX, prev_bottom + 1.2, "RUNTIME — lightweight, evaluated per request", ha="center",
        color=WARN, fontsize=8.5, style="italic")
y -= 2.6

decisions = ["ALLOW", "MONITOR", "MODIFY", "BLOCK", "HUMAN\nREVIEW"]
dcolors = [ACCENT, ACCENT2, WARN, "#f2545b", "#c084fc"]
dw, dh = 7.6, 5.2
gap = 1.4
total_w = dw * 5 + gap * 4
start_x = CX - total_w / 2
pill_top = y
for i, (d, c) in enumerate(zip(decisions, dcolors)):
    dx = start_x + i * (dw + gap)
    b = FancyBboxPatch((dx, pill_top - dh), dw, dh, boxstyle="round,pad=0.25,rounding_size=2.6",
                        linewidth=1.6, edgecolor=c, facecolor="#0e1420", zorder=2)
    ax.add_patch(b)
    ax.text(dx + dw / 2, pill_top - dh / 2, d, ha="center", va="center", color=c,
            fontsize=8.2, fontweight="bold", linespacing=1.3, zorder=3)
arrow(prev_bottom, pill_top, WARN)
y = pill_top - dh - GAP - 1.5

loop = [
    "Feedback\n(human review outcomes)",
    "Drift Detection\n(PSI: historical vs recent)",
    "Profile Update\n(offline recalibration)",
]
prev_top_loop = None
prev_bottom_loop = None
for i, label in enumerate(loop):
    bottom = box(y, label, ACCENT, "#0f1f16", fontsize=9.4)
    if i == 0:
        arrow(pill_top - dh, y, ACCENT)
    else:
        arrow(prev_top_loop, y, ACCENT)
    prev_top_loop = y
    prev_bottom_loop = bottom
    y -= (H + GAP)

ax.text(CX, prev_bottom_loop - 2.4, "LEARN  \u2192  PREDICT  \u2192  CONTROL  \u2192  OBSERVE  \u2192  ADAPT",
        ha="center", color=TEXT, fontsize=11, fontweight="bold")
ax.text(CX, prev_bottom_loop - 4.6,
        "Adapts by informing the next offline profile recalculation \u2014 not autonomous online learning.",
        ha="center", color=MUTED, fontsize=8)

loop_arrow = FancyArrowPatch(
    (CX - W / 2 - 2, prev_bottom_loop + 2),
    (CX - W / 2 - 2, risk_profile_box_top - H / 2),
    connectionstyle="arc3,rad=-0.2", arrowstyle="-|>", mutation_scale=13,
    linewidth=1.2, linestyle=(0, (4, 3)), color=ACCENT, zorder=1,
)
ax.add_patch(loop_arrow)
ax.text(CX - W / 2 - 5.8, (prev_bottom_loop + risk_profile_box_top) / 2, "recalibration loop",
        ha="center", va="center", color=ACCENT, fontsize=7.5, rotation=90)

ax.set_ylim(prev_bottom_loop - 7, 149)

plt.savefig("/home/claude/controlplane-ai/docs/architecture.png", facecolor=BG, bbox_inches="tight")
print("Saved docs/architecture.png")
