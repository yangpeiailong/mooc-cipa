# -*- coding: utf-8 -*-
"""Fig. 2 CIPA 示意图：(a) 象限模板与处方；(b) 证据量（提及数）与 95% 区间半宽。"""
import csv, os, statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 8.5,
    "axes.linewidth": 0.8,
    "xtick.direction": "out",
    "ytick.direction": "out",
})

rows = list(csv.DictReader(open(os.path.join(HERE, "CIPA_象限_课程级.csv"), encoding="utf-8-sig")))
pts = []
for r in rows:
    m = int(r["n_pos"]) + int(r["n_neg"])
    if m <= 0:
        continue
    hw = (float(r["ci_high"]) - float(r["ci_low"])) / 2
    pts.append((m, hw))
print("cells", len(pts), "hw median", round(statistics.median([p[1] for p in pts]), 3),
      "max", round(max(p[1] for p in pts), 3))

fig = plt.figure(figsize=(7.0, 3.0))
gs = fig.add_gridspec(1, 2, width_ratios=[1.02, 1.0], wspace=0.30,
                      left=0.105, right=0.98, top=0.94, bottom=0.155)

# ---------------- (a) quadrant template ----------------
ax = fig.add_subplot(gs[0, 0])
ax.set_xlim(0, 2)
ax.set_ylim(-1, 1)
ax.axhspan(-0.10, 0.10, color="0.90", zorder=1, lw=0)
ax.axhline(0, color="0.20", lw=0.9, zorder=3)
ax.axvline(1, color="0.20", lw=0.9, zorder=3)
ax.text(1.05, 0.135, "norm", fontsize=6.4, color="0.40", va="bottom")
ax.text(0.96, -0.135, "median", fontsize=6.4, color="0.40", ha="right", va="top")
ax.text(1.97, 0.018, "no detectable difference", fontsize=6.2, color="0.40", ha="right",
        va="bottom", zorder=4)

for x, y, t in [(0.50, 0.62, "cheap · strong\nkeep, no new money"),
                (1.52, 0.62, "costly · strong\nprotect, sustain"),
                (0.50, -0.64, "cheap · weak\nact now (Tier A)"),
                (1.52, -0.64, "costly · weak\nredesign and schedule\n(Tier B)")]:
    ax.text(x, y, t, ha="center", va="center", fontsize=7.0, color="0.08", zorder=4)

ax.set_xlabel("cost $\\div$ course median", fontsize=7.6)
ax.set_ylabel("posterior performance $-$ aspect norm", fontsize=7.6)
ax.set_xticks([])
ax.set_yticks([])
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.text(0.015, 0.985, "(a)", transform=ax.transAxes, fontsize=9, fontweight="bold", va="top")

# ---------------- (b) evidence and interval width ----------------
axb = fig.add_subplot(gs[0, 1])
axb.set_xscale("log")
axb.scatter([p[0] for p in pts], [p[1] for p in pts], s=9, facecolor="0.55", edgecolor="none",
            alpha=0.85, zorder=3)
axb.axvline(30, color="0.15", lw=0.9, ls=(0, (4, 2)), zorder=4)
axb.axhline(0.08, color="0.15", lw=0.9, ls=(0, (1.5, 2)), zorder=4)
axb.set_xlim(3, 3000)
axb.set_ylim(0, 0.40)
axb.set_xlabel("mentions of the aspect in the course", fontsize=7.6)
axb.set_ylabel("95% interval half-width", fontsize=7.6)
axb.text(33, 0.375, "floor for a verdict\n($m \\geq 30$)", fontsize=6.4, color="0.20", va="top")
axb.text(2600, 0.093, "criterion 0.08", fontsize=6.4, color="0.20", ha="right", va="bottom")
axb.text(0.02, 0.985, "(b)", transform=axb.transAxes, fontsize=9, fontweight="bold", va="top")
axb.grid(axis="y", color="0.93", lw=0.6, zorder=0)

out = os.path.join(HERE, "Fig2_cipa_schematic.png")
fig.savefig(out, dpi=300)
fig.savefig(os.path.join(HERE, "Fig2_cipa_schematic.tif"), dpi=300)
print("saved", out)
