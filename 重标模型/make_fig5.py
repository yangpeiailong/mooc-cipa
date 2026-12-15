# -*- coding: utf-8 -*-
"""Fig.5 English replication: (a) cost-accuracy of four English candidates, (b) round-level profile stability."""
import csv, json, os, statistics
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
from matplotlib.gridspec import GridSpec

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

# ---------- (a) 英文四模型的 F1 与成本 ----------
FILES = {
    "DeepSeek-flash-fast": ("pred_deepseek_deepseek-flash-fast_en.jsonl", (2, 8)),
    "DeepSeek-flash": ("pred_deepseek_deepseek-flash_en.jsonl", (2, 8)),
    "GLM-5.4": ("pred_glm_glm-5.4_en.jsonl", (8, 28)),
    "Qwen3.8-max": ("pred_qwen_qwen3.8-max_en.jsonl", (12, 36)),
}
F1 = {"DeepSeek-flash-fast": 0.7475, "DeepSeek-flash": 0.7663, "GLM-5.4": 0.7565, "Qwen3.8-max": 0.7626}
pts = []
for name, (f, (pi, po)) in FILES.items():
    n = ti = to = 0
    with open(os.path.join(HERE, "preds", f), encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            o = json.loads(line)
            if o.get("status") != "ok":
                continue
            n += 1
            ti += o.get("tok_in") or 0
            to += o.get("tok_out") or 0
    pts.append((((ti * pi + to * po) / 1e6) / n * 1000, F1[name], name))

# ---------- (b) 轮次级方面画像的 Spearman ----------
ASP = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E2"]
corpus = {}
with open(os.path.join(HERE, "corpus_v01.jsonl"), encoding="utf-8") as fh:
    for line in fh:
        o = json.loads(line)
        corpus[o["id"]] = o
zh = {}
with open(os.path.join(HERE, "preds", "pred_deepseek_deepseek-flash.jsonl"), encoding="utf-8") as fh:
    for line in fh:
        line = line.strip()
        if not line:
            continue
        try:
            o = json.loads(line)
        except Exception:
            continue
        if o.get("status") == "ok" and o.get("labels") and o["id"] not in zh:
            zh[o["id"]] = o["labels"]

cell = defaultdict(lambda: [0, [0] * 9])
for i, labs in zh.items():
    c = corpus.get(i)
    if not c:
        continue
    key = (c["course"], c["term"])
    cell[key][0] += 1
    for k, a in enumerate(ASP):
        if labs.get(a, 0):
            cell[key][1][k] += 1
rate = {k: [m / v[0] for m in v[1]] for k, v in cell.items() if v[0] >= 50}


def ranks(v):
    o = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x, y):
    rx, ry = ranks(x), ranks(y)
    n = len(rx)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    dx = sum((a - mx) ** 2 for a in rx) ** 0.5
    dy = sum((b - my) ** 2 for b in ry) ** 0.5
    return num / (dx * dy) if dx and dy else None


per = defaultdict(list)
for (c, t), v in rate.items():
    per[c].append(v)
rhos = []
for c, lst in per.items():
    for i in range(len(lst)):
        for j in range(i + 1, len(lst)):
            r = spearman(lst[i], lst[j])
            if r is not None:
                rhos.append(r)

fig = plt.figure(figsize=(7.0, 2.95))
gs = GridSpec(1, 2, width_ratios=[1.12, 1.0], wspace=0.30,
              left=0.085, right=0.975, top=0.93, bottom=0.19)

# (a)
ax = fig.add_subplot(gs[0, 0])
ax.set_xscale("log")
ax.set_xlim(1.2, 75)
ax.set_ylim(0.735, 0.775)
ax.set_xticks([1.5, 2, 3, 5, 8, 12, 20, 30, 50])
ax.set_xticklabels(["1.5", "2", "3", "5", "8", "12", "20", "30", "50"])
ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
ax.axhline(0.7405, color="0.45", lw=0.8, ls=(0, (5, 2)), zorder=1)
ax.text(1.28, 0.7418, "Chinese corpus, same model (0.741)", fontsize=7, color="0.35", va="bottom")
ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=42, marker="o",
           facecolor="0.15", edgecolor="0.15", linewidth=0.8, zorder=3)
OFF = {"DeepSeek-flash-fast": (8, -3, "left"), "DeepSeek-flash": (-2, 11, "center"),
       "GLM-5.4": (8, 4, "left"), "Qwen3.8-max": (-8, 6, "right")}
for x, y, name in pts:
    dx, dy, ha = OFF[name]
    ax.annotate(name, (x, y), textcoords="offset points", xytext=(dx, dy),
                fontsize=7.2, ha=ha, color="0.1")
ax.set_xlabel("Cost per 1,000 reviews (CNY, log scale)")
ax.set_ylabel("Macro-averaged F1")
ax.text(0.02, 0.94, "(a)", transform=ax.transAxes, fontsize=9, fontweight="bold")
ax.grid(axis="y", color="0.92", lw=0.6, zorder=0)

# (b)
ax2 = fig.add_subplot(gs[0, 1])
med = statistics.median(rhos)
ax2.hist(rhos, bins=22, range=(-0.6, 1.0), color="0.72", edgecolor="0.35", linewidth=0.5, zorder=2)
ax2.axvline(med, color="0.1", lw=0.9, ls=(0, (4, 2)), zorder=3)
ax2.annotate("median 0.76", xy=(med, ax2.get_ylim()[1] * 0.92), xytext=(med - 0.06, ax2.get_ylim()[1] * 0.92),
             fontsize=7.2, ha="right", va="center", color="0.1")
ax2.set_xlim(-0.62, 1.0)
ax2.set_xlabel("Spearman ρ between two offering rounds")
ax2.set_ylabel("Course–round pairs")
ax2.text(0.03, 0.94, "(b)", transform=ax2.transAxes, fontsize=9, fontweight="bold")
ax2.grid(axis="y", color="0.92", lw=0.6, zorder=0)

out_png = os.path.join(HERE, "Fig5_english_robustness.png")
fig.savefig(out_png, dpi=300)
fig.savefig(os.path.join(HERE, "Fig5_english_robustness.tif"), dpi=300)
print("saved", out_png)
print("pairs", len(rhos), "median", round(med, 3))
print("points", [(round(p[0], 2), p[1], p[2]) for p in pts])
