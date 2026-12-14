# -*- coding: utf-8 -*-
"""图1：研究框架流程图（投稿用，英文标注）。两列三行 + 底部稳健性带。"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "Fig1_framework.png")

BLUE = "#5B7FA6"
SAND = "#D99A4E"
GREEN = "#6F9870"
INK = "#22303C"
BODY = "#3C4A55"
GREY = "#78848E"

plt.rcParams.update({"font.family": "DejaVu Sans"})

fig, ax = plt.subplots(figsize=(9.4, 6.6), dpi=300)
ax.set_xlim(0, 100)
ax.set_ylim(13, 100)
ax.axis("off")

LX, RX, BW = 2.5, 52.5, 45.0


def box(x, y, h, num, title, bullets, color):
    ax.add_patch(FancyBboxPatch((x, y - h / 2), BW, h,
                                boxstyle="round,pad=0,rounding_size=1.0",
                                linewidth=0.9, edgecolor=color,
                                facecolor=color + "12", zorder=2))
    ax.add_patch(FancyBboxPatch((x + 0.55, y - h / 2 + 1.0), 0.9, h - 2.0,
                                boxstyle="round,pad=0,rounding_size=0.4",
                                linewidth=0, facecolor=color, alpha=0.9, zorder=3))
    ax.text(x + 2.6, y + h / 2 - 2.0, "%s  %s" % (num, title), fontsize=8.2,
            fontweight="bold", color=INK, va="center", ha="left", zorder=4)
    for i, b in enumerate(bullets):
        ax.text(x + 2.6, y + h / 2 - 5.3 - i * 2.9, b, fontsize=6.9,
                color=BODY, va="center", ha="left", zorder=4)


def varrow(x, y_from, y_to):
    ax.add_patch(FancyArrowPatch((x, y_from), (x, y_to), arrowstyle="-|>",
                                 mutation_scale=9, linewidth=0.9,
                                 color="#5A6672", zorder=5))


# ---------------- 左列：证据生产 ----------------
L1, L2, L3 = 88.0, 68.5, 49.0
box(LX, L1, 14.5, "1", "Review corpora",
    ["Chinese MOOC platform: 31,501 reviews, 28 courses",
     "Coursera: 22,571 reviews, 20 courses",
     "Sampling distribution differs: 83.5% vs 44.8% five-star"], BLUE)
varrow(LX + BW / 2, L1 - 7.3, L2 + 7.3)
box(LX, L2, 14.5, "2", "Aspect system: 26 → 17 → 10",
    ["Co-mention φ prunes 26 candidates to 17",
     "Content validity: 6 experts, S-CVI/Ave = 0.941",
     "Arbitration drops 7; the 10 kept cover 96.7% of mentions"], SAND)
varrow(LX + BW / 2, L2 - 7.3, L3 + 7.3)
box(LX, L3, 14.5, "3", "Labeling and its validation",
    ["12 LLMs vs 1,170 human-labeled reviews (κ = 0.759)",
     "Champion: deepseek-flash, macro-F1 0.741, κ 0.821",
     "Baselines: lexicon 0.506, fine-tuned BERT 0.419"], GREEN)

# ---------------- 右列：三维证据与决策 ----------------
R1, R2, R3 = 88.0, 68.5, 49.0
box(RX, R1, 14.5, "4", "Attention and performance",
    ["Attention = aspect mention rate within a course",
     "Performance = Beta-binomial partial pooling, 95% CI",
     "Significance vs aspect norm: 43 low, 68 high, 141 ties"], BLUE)
varrow(RX + BW / 2, R1 - 7.3, R2 + 7.3)
box(RX, R2, 14.5, "5", "Cost as expert-rated workload",
    ["Workload 1–5 from 3 experts, ICC(2,k) = 0.750",
     "Person-days by geometric mapping; size scaled by N^0.2",
     "Scenario θ ∈ {0.7, 1.0, 1.3}: 2,409–4,091 person-days"], SAND)
varrow(RX + BW / 2, R2 - 7.3, R3 + 7.3)
box(RX, R3, 14.5, "6", "CIPA quadrants → decisions",
    ["252 course–aspect cells: cost × attention × performance",
     "Action list: 5 hard gaps (3–6 person-days), 3 relative lags",
     "Budget table: 16 costly, salient, low-performance cells"], GREEN)

# ---------------- 左右连接：3 → 4 ----------------
elbow_x = 50.0
ax.plot([LX + BW + 0.2, elbow_x, elbow_x], [L3, L3, R1], color="#5A6672",
        linewidth=0.9, linestyle=(0, (3, 2)), zorder=1, solid_capstyle="butt")
ax.add_patch(FancyArrowPatch((elbow_x, R1), (RX - 0.3, R1), arrowstyle="-|>",
                             mutation_scale=9, linewidth=0.9, color="#5A6672", zorder=5))

# ---------------- 底部：稳健性与效度检查 ----------------
by, bh = 30.0, 18.0
ax.add_patch(FancyBboxPatch((LX, by - bh / 2), 95.0, bh,
                            boxstyle="round,pad=0,rounding_size=1.0",
                            linewidth=1.0, edgecolor="#8C99A6",
                            facecolor="#F4F6F8", zorder=2))
ax.text(LX + 2.6, by + bh / 2 - 2.2, "Why the ranking can be trusted", fontsize=8.2,
        fontweight="bold", color=INK, va="center", ha="left", zorder=4)
checks = [("Annotator bias", "arbitration exposes a rater's\nsystematic under-labelling"),
          ("Cross-language", "rating-stratified agreement:\nρ = 0.79 / 0.83 / 0.73"),
          ("Temporal stability", "first vs last third of iterations:\nmean ρ = 0.70"),
          ("Decision stability", "split-half quadrant agreement\n80.7%; cost τ = 1.00 at ±1 level")]
for i, (h, t) in enumerate(checks):
    cx = LX + 3.0 + i * 23.0
    ax.text(cx, by + 1.9, h, fontsize=7.0, fontweight="bold", color="#2F6D8F",
            va="center", ha="left", zorder=4)
    ax.text(cx, by - 2.9, t, fontsize=6.1, color=BODY, va="center", ha="left",
            linespacing=1.45, zorder=4)

ax.text(50, 97.5, "Evidence-aware prioritization of course improvements under limited resources",
        fontsize=9.8, fontweight="bold", color=INK, ha="center", va="center")
ax.text(50, 15.8, "Mentions rather than review counts; validated labels rather than assumed ones; cost as workload rather than as a constant",
        fontsize=6.8, color=GREY, ha="center", va="center", style="italic")

fig.savefig(OUT, bbox_inches="tight", pad_inches=0.16)
print("saved", OUT)
