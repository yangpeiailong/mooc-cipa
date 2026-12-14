# -*- coding: utf-8 -*-
"""生成论文用的两张主图（英文标注，投稿用）。

Fig4_aspect_map.png  方面级地图：x=单次改进工作量(人日), y=池化绩效, 气泡=提及量
Fig5_course_facets.png 课程级分面：9 个方面各一格, x=成本, y=绩效后验, 大小=关注度, 红色=显著低于一般水平
"""
import csv
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import NullLocator

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "CIPA_象限_课程级.csv")
ASPECTS = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E2"]   # E1 不参与
LABEL = {"A2": "A2 Content logic", "A3": "A3 Coverage & depth", "A5": "A5 Practical value",
         "A6": "A6 Attractiveness", "B2": "B2 Resource usability", "C2": "C2 Assignment & feedback",
         "D1": "D1 Teaching effectiveness", "D2": "D2 Innovation & adaptation",
         "E2": "E2 Responsibility & engagement"}
W = {"A3": 5, "D1": 5, "A2": 4, "C2": 4, "D2": 4, "A5": 3, "A6": 3, "B2": 2, "E2": 2}
DAYS = {1: 2, 2: 5, 3: 10, 4: 20, 5: 40}

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                     "axes.edgecolor": "#333333", "axes.linewidth": 0.8,
                     "axes.spines.top": False, "axes.spines.right": False})

rows = list(csv.DictReader(open(SRC, encoding="utf-8-sig")))
rows = [r for r in rows if r["aspect"] in ASPECTS]
for r in rows:
    r["cost_days"] = float(r["cost_days"])
    r["performance"] = float(r["performance"])
    r["attention"] = float(r["attention"])
    r["low"] = r["perf_state"] == "显著偏低"

# ---------- Fig 4：方面级地图 ----------
agg = defaultdict(lambda: {"cost": 0.0, "perf": 0.0, "att": 0.0, "n": 0})
for r in rows:
    a = agg[r["aspect"]]
    a["cost"] += r["cost_days"]
    a["perf"] += r["performance"]
    a["att"] += r["attention"]
    a["n"] += 1

OFF = {}

order = sorted(ASPECTS, key=lambda a: agg[a]["cost"] / agg[a]["n"])
fig, axes = plt.subplots(1, 3, figsize=(9.2, 3.9), dpi=300, sharey=True)
ypos = range(len(order))
vals_cost = [agg[a]["cost"] / agg[a]["n"] for a in order]
vals_att = [100 * agg[a]["att"] / agg[a]["n"] for a in order]
vals_perf = [agg[a]["perf"] / agg[a]["n"] for a in order]
axes[0].barh(list(ypos), vals_cost, color="#5B7FA6", height=0.6)
axes[1].barh(list(ypos), vals_att, color="#E0A458", height=0.6)
axes[2].barh(list(ypos), vals_perf, color="#7FA37F", height=0.6)
axes[0].set_yticks(list(ypos))
axes[0].set_yticklabels([LABEL[a] for a in order], fontsize=8)
for ax, t in zip(axes, ["Workload (person-days)", "Attention (% of reviews)", "Performance"]):
    ax.set_title(t, fontsize=8.5, loc="left")
    ax.grid(axis="x", alpha=0.25, linewidth=0.6)
    ax.tick_params(labelsize=7.5)
axes[2].set_xlim(0, 1.05)
axes[2].axvline(0.5, color="#333333", linestyle=(0, (4, 3)), linewidth=0.7)
for i, (c, a_, p) in enumerate(zip(vals_cost, vals_att, vals_perf)):
    axes[0].text(c + 0.8, i, "%.1f" % c, va="center", fontsize=7)
    axes[1].text(a_ + 0.4, i, "%.1f" % a_, va="center", fontsize=7)
    axes[2].text(p + 0.012, i, "%.3f" % p, va="center", fontsize=7)
axes[1].set_xlim(0, max(vals_att) * 1.25)
fig.suptitle("Aspect profile: workload, attention and performance", fontsize=10, x=0.01, ha="left")
plt.tight_layout(rect=[0, 0, 1, 0.955])
fig.savefig(os.path.join(BASE, "Fig4_aspect_profile.png"))
plt.close(fig)
if os.path.exists(os.path.join(BASE, "Fig4_aspect_map.png")):
    os.remove(os.path.join(BASE, "Fig4_aspect_map.png"))

# ---------- Fig 5：课程级分面 ----------
fig, axes = plt.subplots(3, 3, figsize=(9.6, 8.4), dpi=300, sharey=True)
for ax, asp in zip(axes.ravel(), ASPECTS):
    sub = [r for r in rows if r["aspect"] == asp]
    for r in sub:
        ax.scatter(r["cost_days"], r["performance"], s=22 + 320 * r["attention"],
                   color="#C0392B" if r["low"] else "#7F8C8D",
                   alpha=0.85 if r["low"] else 0.55,
                   edgecolor="white", linewidth=0.4, zorder=3)
    ax.axhline(0.5, color="#333333", linestyle=(0, (4, 3)), linewidth=0.7, zorder=1)
    ax.set_title(LABEL[asp], fontsize=9, loc="left")
    ax.grid(alpha=0.2, linewidth=0.5)
    ax.set_xscale("log")
    ax.set_xticks([4, 6, 10, 20, 40, 60])
    ax.set_xticklabels(["4", "6", "10", "20", "40", "60"], fontsize=7.5)
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xlim(3.2, 75)
for ax in axes[-1]:
    ax.set_xlabel("Cost (person-days, log scale)")
for ax in axes[:, 0]:
    ax.set_ylabel("Performance (0.5 = balanced)")
leg = [Line2D([], [], marker="o", linestyle="", color="#C0392B", markersize=7,
              label="Significantly below aspect norm (P>0.9)"),
       Line2D([], [], marker="o", linestyle="", color="#7F8C8D", markersize=7,
              label="Not distinguishable")]
fig.legend(handles=leg, loc="lower center", ncol=2, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, 0.005))
fig.suptitle("Course-level cost-performance map by aspect (bubble size = attention)", fontsize=11, x=0.02, ha="left")
plt.tight_layout(rect=[0, 0.03, 1, 0.97])
fig.savefig(os.path.join(BASE, "Fig5_course_facets.png"))
plt.close(fig)

print("saved Fig4_aspect_map.png / Fig5_course_facets.png")
for asp in ASPECTS:
    a = agg[asp]
    print("%s cost=%.1f perf=%.3f att=%.3f" % (asp, a["cost"] / a["n"], a["perf"] / a["n"], a["att"] / a["n"]))
print("显著偏低格数：%d / %d" % (sum(1 for r in rows if r["low"]), len(rows)))

