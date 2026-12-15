# -*- coding: utf-8 -*-
"""论文主图（英文标注、单色极简、与 Fig.1/Fig.2 同一套字体与线宽）。

Fig4_aspect_profile.png  = 论文 Fig.3 方面画像：工作量 / 关注度 / 绩效 三栏横条
Fig5_course_facets.png   = 论文 Fig.4 CIPA 课程级地图：
                           左 3x3 分面（各方面成本—绩效，绝对成本）
                           右 汇总决策面板（252 格统一到"课内相对成本 × 方面内相对绩效"，
                           标出 A/B 两级可行动格）
"""
import csv
import os
from collections import defaultdict
from statistics import mean, median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.lines import Line2D
from matplotlib.ticker import NullLocator

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "CIPA_象限_课程级.csv")
ACT = os.path.join(BASE, "可行动清单_专家权重.csv")
ASPECTS = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E2"]   # E1 不参与
LABEL = {"A2": "A2 Content logic", "A3": "A3 Coverage & depth", "A5": "A5 Practical value",
         "A6": "A6 Attractiveness", "B2": "B2 Resource usability", "C2": "C2 Assign. & feedback",
         "D1": "D1 Teaching effect.", "D2": "D2 Innovation & adaptation",
         "E2": "E2 Responsibility"}
EMPH = {"B2", "C2"}
FACE_TAG = list("abcdefghi")

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 8.5,
    "axes.linewidth": 0.8,
    "axes.edgecolor": "black",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.direction": "out",
    "ytick.direction": "out",
    "xtick.major.width": 0.8,
    "ytick.major.width": 0.8,
})

rows = list(csv.DictReader(open(SRC, encoding="utf-8-sig")))
rows = [r for r in rows if r["aspect"] in ASPECTS]
for r in rows:
    r["cost_days"] = float(r["cost_days"])
    r["performance"] = float(r["performance"])
    r["attention"] = float(r["attention"])
    r["low"] = r["perf_state"] == "显著偏低"

# ---------------- Fig.3  方面画像 ----------------
agg = defaultdict(lambda: {"cost": 0.0, "perf": 0.0, "att": 0.0, "n": 0})
for r in rows:
    a = agg[r["aspect"]]
    a["cost"] += r["cost_days"]
    a["perf"] += r["performance"]
    a["att"] += r["attention"]
    a["n"] += 1

order = sorted(ASPECTS, key=lambda a: agg[a]["cost"] / agg[a]["n"])
ypos = range(len(order))
vals_cost = [agg[a]["cost"] / agg[a]["n"] for a in order]
vals_att = [100 * agg[a]["att"] / agg[a]["n"] for a in order]
vals_perf = [agg[a]["perf"] / agg[a]["n"] for a in order]
face = ["0.25" if a in EMPH else "0.78" for a in order]

fig, axes = plt.subplots(1, 3, figsize=(7.4, 3.2), dpi=300, sharey=True)
for ax, vals in zip(axes, (vals_cost, vals_att, vals_perf)):
    ax.barh(list(ypos), vals, height=0.62, color=face, edgecolor="black", linewidth=0.6)
    ax.grid(axis="x", color="0.75", linewidth=0.5, linestyle=(0, (1.2, 1.8)))
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=7.6)
axes[0].set_yticks(list(ypos))
axes[0].set_yticklabels([LABEL[a] for a in order], fontsize=7.8)

pad = [0.6, 0.35, 0.012]
fmt = ["%.1f", "%.1f", "%.3f"]
for ax, vals, p, f in zip(axes, (vals_cost, vals_att, vals_perf), pad, fmt):
    for i, v in enumerate(vals):
        ax.text(v + p, i, f % v, va="center", fontsize=7.1, color="0.1")
    ax.set_xlim(0, max(vals) * (1.22 if ax is not axes[2] else 1.0))
axes[2].set_xlim(0, 1.0)
axes[2].axvline(0.5, color="black", linestyle=(0, (4, 2.5)), linewidth=0.7, zorder=1)

for ax, t, tag in zip(axes, ["Workload (person-days per aspect)",
                             "Attention (% of reviews)",
                             "Performance (posterior mean)"],
                      ["(a)", "(b)", "(c)"]):
    ax.set_title(t, fontsize=8.2, loc="left", pad=4)
    ax.text(0.0, 1.13, tag, transform=ax.transAxes, fontsize=9, fontweight="bold")

axes[0].annotate("cheapest, worst performance", xy=(vals_cost[0] + 0.2, 0.18),
                 xytext=(12.6, 1.45), fontsize=7.2, ha="left", va="center",
                 arrowprops=dict(arrowstyle="-", lw=0.6, color="0.35", shrinkA=1, shrinkB=2))

fig.tight_layout(pad=0.4, w_pad=1.2)
fig.savefig(os.path.join(BASE, "Fig4_aspect_profile.png"), facecolor="white")
fig.savefig(os.path.join(BASE, "Fig4_aspect_profile.eps"), format="eps", facecolor="white")
plt.close(fig)

# ---------------- Fig.4  CIPA 课程级地图 ----------------
course_med = {c: median([r["cost_days"] for r in rows if r["course"] == c])
              for c in {r["course"] for r in rows}}

# 方面一般水平：与 cipa_quadrant.py 一致的 Beta 后验（矩估计先验 + 池化正负计数）
from statistics import pvariance
def posterior_norm(rows, aspects):
    norm = {}
    for a in aspects:
        sub = [r for r in rows if r["aspect"] == a]
        P = sum(int(r["n_pos"]) for r in sub)
        N = sum(int(r["n_neg"]) for r in sub)
        mu = P / (P + N) if (P + N) else 0.8
        mu = min(0.98, max(0.5, mu))
        props = [int(r["n_pos"]) / (int(r["n_pos"]) + int(r["n_neg"]))
                 for r in sub if int(r["n_pos"]) + int(r["n_neg"]) >= 3]
        v = pvariance(props) if len(props) > 1 else 0.0
        kappa = 4.0 if (v <= 0 or v >= mu * (1 - mu)) else max(0.5, min(200.0, mu * (1 - mu) / v - 1))
        a0, b0 = mu * kappa, (1 - mu) * kappa
        norm[a] = (a0 + P) / (a0 + b0 + P + N)
    return norm

aspect_norm = posterior_norm(rows, ASPECTS)

act = list(csv.DictReader(open(ACT, encoding="utf-8-sig")))[:8]   # 前 8 行 = 可行动清单
tier = {}
for r in act:
    key = (r["course"], r["aspect"])
    tier[key] = "A" if float(r["performance"]) < 0.75 else "B"

fig = plt.figure(figsize=(6.4, 5.55), dpi=300)
outer = gridspec.GridSpec(1, 2, width_ratios=[2.28, 1.80], wspace=0.34,
                          left=0.090, right=0.986, top=0.938, bottom=0.112)
inner = gridspec.GridSpecFromSubplotSpec(3, 3, subplot_spec=outer[0], wspace=0.16, hspace=0.62)
innerR = gridspec.GridSpecFromSubplotSpec(2, 1, subplot_spec=outer[1], hspace=0.52)
axes = [[fig.add_subplot(inner[i, j]) for j in range(3)] for i in range(3)]

for ax, asp in zip([a for row in axes for a in row], ASPECTS):
    sub = [r for r in rows if r["aspect"] == asp]
    lo = [r for r in sub if r["low"]]
    hi = [r for r in sub if not r["low"]]
    ax.scatter([r["cost_days"] for r in hi], [r["performance"] for r in hi],
               s=[14 + 190 * r["attention"] for r in hi], facecolor="white",
               edgecolor="0.55", linewidth=0.7, zorder=3)
    ax.scatter([r["cost_days"] for r in lo], [r["performance"] for r in lo],
               s=[14 + 190 * r["attention"] for r in lo], facecolor="0.15",
               edgecolor="black", linewidth=0.6, zorder=4)
    ax.axhline(aspect_norm[asp], color="black", linestyle=(0, (4, 2.5)), linewidth=0.7, zorder=1)
    ax.set_title("(%s) %s\n%s" % (FACE_TAG[ASPECTS.index(asp)], LABEL[asp].split(" ", 1)[0],
                                 LABEL[asp].split(" ", 1)[1]), fontsize=6.2, loc="left", pad=2.2,
                 linespacing=1.15)
    ax.grid(color="0.82", linewidth=0.45, linestyle=(0, (1.2, 1.8)))
    ax.set_axisbelow(True)
    ax.set_xscale("log")
    ax.set_xticks([6, 15, 40])
    ax.set_xticklabels(["6", "15", "40"], fontsize=6.3)
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xlim(3.2, 80)
    ax.set_ylim(0.15, 1.06)
    ax.tick_params(labelsize=6.3, labelbottom=False)
for ax in axes[-1]:
    ax.tick_params(labelbottom=True)
axes[-1][1].set_xlabel("Cost (person-days, log)", labelpad=1.5, fontsize=6.9)
for row in axes:
    row[0].set_ylabel("Performance", labelpad=1.5, fontsize=6.9)
    for ax in row[1:]:
        ax.tick_params(labelleft=False)

# --- 汇总决策面板 (d)：课内相对成本 × 方面内相对绩效 ---
axp = fig.add_subplot(innerR[0])
axp.axvline(1.0, color="black", linestyle=(0, (4, 2.5)), linewidth=0.7, zorder=1)
axp.axhline(0.0, color="black", linestyle=(0, (4, 2.5)), linewidth=0.7, zorder=1)
for r in rows:
    x = r["cost_days"] / course_med[r["course"]]
    y = r["performance"] - aspect_norm[r["aspect"]]
    s = 11 + 150 * r["attention"]
    t = tier.get((r["course"], r["aspect"]))
    if t == "A":
        axp.scatter(x, y, s=s * 0.85, marker="s", facecolor="black", edgecolor="black",
                    linewidth=0.5, zorder=5)
    elif t == "B":
        axp.scatter(x, y, s=s * 1.0, marker="^", facecolor="black", edgecolor="black",
                    linewidth=0.5, zorder=5)
    elif r["low"]:
        axp.scatter(x, y, s=s, marker="o", facecolor="0.45", edgecolor="black",
                    linewidth=0.5, zorder=4)
    else:
        axp.scatter(x, y, s=s, marker="o", facecolor="white", edgecolor="0.6",
                    linewidth=0.6, zorder=3)

axp.set_xscale("log")
axp.set_xlim(0.27, 2.35)
axp.set_ylim(-0.42, 0.42)
axp.set_xticks([0.4, 0.6, 1.0, 1.5, 2.0])
axp.set_xticklabels(["0.4", "0.6", "1", "1.5", "2"], fontsize=6.4)
axp.set_yticks([-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3])
axp.set_yticklabels(["\u22120.3", "\u22120.2", "\u22120.1", "0", "0.1", "0.2", "0.3"], fontsize=6.4)
axp.xaxis.set_minor_locator(NullLocator())
axp.tick_params(labelsize=7.2)
axp.set_xlabel("Cost relative to the course median (log)", labelpad=14, fontsize=6.9)
axp.set_ylabel("Performance relative to the aspect norm", labelpad=2, fontsize=6.9)
axp.set_title("(j)", loc="left", fontsize=8.2, fontweight="bold", pad=3)


# 四象限格数（与本图坐标同口径：课内中位成本 / 方面后验一般水平）
qcnt = {"cheap_weak": 0, "cheap_strong": 0, "costly_weak": 0, "costly_strong": 0}
for r in rows:
    cheap = r["cost_days"] / course_med[r["course"]] <= 1.0
    weak = r["performance"] - aspect_norm[r["aspect"]] <= 0.0
    qcnt[("cheap" if cheap else "costly") + ("_weak" if weak else "_strong")] += 1
_bb = dict(boxstyle="square,pad=0.18", facecolor="white", edgecolor="none")
axp.text(0.00, -0.115, "cheap $\\cdot$ weak  %d" % qcnt["cheap_weak"],
         transform=axp.transAxes, fontsize=6.5, ha="left", va="top",
         fontweight="bold", clip_on=False, zorder=20)
axp.text(1.00, -0.115, "costly $\\cdot$ weak  %d" % qcnt["costly_weak"],
         transform=axp.transAxes, fontsize=6.5, ha="right", va="top",
         fontweight="bold", clip_on=False, zorder=20)
axp.text(0.03, 0.965, "cheap $\\cdot$ strong  %d" % qcnt["cheap_strong"],
         transform=axp.transAxes, fontsize=6.5, ha="left", va="top",
         fontweight="bold", color="0.35", bbox=_bb, zorder=20)
axp.text(0.97, 0.965, "costly $\\cdot$ strong  %d" % qcnt["costly_strong"],
         transform=axp.transAxes, fontsize=6.5, ha="right", va="top",
         fontweight="bold", color="0.35", bbox=_bb, zorder=20)

# --- 关注度面板 (e)：方面内相对关注度 × 相对绩效 ---
aspect_med_att = {a: median([r["attention"] for r in rows if r["aspect"] == a]) for a in ASPECTS}
axe = fig.add_subplot(innerR[1])
axe.axvline(1.0, color="black", linestyle=(0, (4, 2.5)), linewidth=0.7, zorder=1)
axe.axhline(0.0, color="black", linestyle=(0, (4, 2.5)), linewidth=0.7, zorder=1)
for r in rows:
    x = r["attention"] / aspect_med_att[r["aspect"]]
    y = r["performance"] - aspect_norm[r["aspect"]]
    if r["low"]:
        axe.scatter(x, y, s=20, marker="o", facecolor="0.30", edgecolor="black",
                    linewidth=0.5, zorder=4, alpha=0.9)
    else:
        axe.scatter(x, y, s=20, marker="o", facecolor="white", edgecolor="0.6",
                    linewidth=0.6, zorder=3)
axe.set_xscale("log")
axe.set_xlim(0.09, 6.0)
axe.set_ylim(-0.42, 0.42)
axe.set_xticks([0.1, 0.3, 1.0, 3.0])
axe.set_xticklabels(["0.1", "0.3", "1", "3"], fontsize=6.4)
axe.set_yticks([-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3])
axe.set_yticklabels(["\u22120.3", "\u22120.2", "\u22120.1", "0", "0.1", "0.2", "0.3"], fontsize=6.4)
axe.xaxis.set_minor_locator(NullLocator())
axe.tick_params(labelsize=7.2)
axe.set_xlabel("Attention relative to the aspect median (log)", labelpad=2, fontsize=6.9)
axe.set_ylabel("Performance relative to the aspect norm", labelpad=2, fontsize=6.9)
axe.set_title("(k)", loc="left", fontsize=8.2, fontweight="bold", pad=3)


leg = [Line2D([], [], marker="s", linestyle="", markerfacecolor="black", markeredgecolor="black",
              markersize=6, label="Tier A: clear deficit, cheapest first"),
       Line2D([], [], marker="^", linestyle="", markerfacecolor="black", markeredgecolor="black",
              markersize=6.5, label="Tier B: relative gap"),
       Line2D([], [], marker="o", linestyle="", markerfacecolor="0.45", markeredgecolor="black",
              markersize=5.5, label="Significantly below the norm ($P>0.9$)"),
       Line2D([], [], marker="o", linestyle="", markerfacecolor="white", markeredgecolor="0.6",
              markersize=5.5, label="No verdict (interval spans the norm)")]
fig.legend(handles=leg, loc="lower center", ncol=4, frameon=False, fontsize=6.5,
           bbox_to_anchor=(0.5, -0.002), handletextpad=0.35, columnspacing=1.3)

fig.savefig(os.path.join(BASE, "Fig5_course_facets_v3.png"), facecolor="white")
fig.savefig(os.path.join(BASE, "Fig5_course_facets_v3.eps"), format="eps", facecolor="white")
plt.close(fig)

print("saved Fig4_aspect_profile.png / Fig5_course_facets.png")
print("low cells: %d / %d; actionable A=%d B=%d" % (
    sum(1 for r in rows if r["low"]), len(rows),
    sum(1 for v in tier.values() if v == "A"), sum(1 for v in tier.values() if v == "B")))
