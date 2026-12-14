# -*- coding: utf-8 -*-
"""Fig.2  cost-accuracy frontier: (a) zero-shot LLMs, (b) three routes at a glance"""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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

rows = list(csv.DictReader(open(os.path.join(HERE, "成本精度对照.csv"), encoding="utf-8-sig")))

NICE = {
    "deepseek:deepseek-flash": "DeepSeek-flash",
    "qwen:qwen3.8-max": "Qwen3.8-max",
    "qwen:qwen4-max": "Qwen4-max",
    "deepseek:deepseek-v4-pro": "DeepSeek-v4-pro",
    "glm:glm-5.4": "GLM-5.4",
    "glm:glm-5.3": "GLM-5.3",
}
llm = [(float(r["unit_cost_cny_per_1k"]), float(r["macro_f1"]), float(r["mean_kappa"]), NICE[r["model"]])
       for r in rows if r["route"] == "LLM zero-shot"]
base = {r["route"]: (float(r["macro_f1"]), float(r["mean_kappa"]))
        for r in rows if r["route"] != "LLM zero-shot"}
lex, plm = base["Lexicon rule"], base["Fine-tuned PLM"]
flash = [p for p in llm if p[3] == "DeepSeek-flash"][0]
qmax = [p for p in llm if p[3] == "Qwen3.8-max"][0]

fig = plt.figure(figsize=(7.0, 3.05))
gs = GridSpec(1, 2, width_ratios=[1.55, 1.0], wspace=0.34,
              left=0.075, right=0.985, top=0.94, bottom=0.145)

# ---------------- (a) the frontier among zero-shot LLMs ----------------
ax = fig.add_subplot(gs[0, 0])
ax.set_xscale("log")
ax.set_xlim(3.3, 31)
ax.set_ylim(0.686, 0.756)
ax.scatter([p[0] for p in llm], [p[1] for p in llm], s=42, marker="o",
           facecolor="0.15", edgecolor="0.15", linewidth=0.8, zorder=3)

OFF = {  # label offset in points
    "DeepSeek-flash": (9, -11, "left"),
    "GLM-5.3": (-7, -12, "right"),
    "GLM-5.4": (7, 10, "left"),
    "Qwen4-max": (0, 11, "center"),
    "DeepSeek-v4-pro": (0, -13, "center"),
    "Qwen3.8-max": (-9, 9, "right"),
}
for x, y, k, name in llm:
    dx, dy, ha = OFF[name]
    ax.annotate(name, (x, y), textcoords="offset points", xytext=(dx, dy),
                fontsize=7.6, ha=ha, va="center", color="0.1",
                arrowprops=dict(arrowstyle="-", lw=0.5, color="0.55",
                                shrinkA=0, shrinkB=3) if (abs(dx) + abs(dy)) > 13 else None)

ax.text(3.45, 0.7525,
        "%.1f$\\times$ the cost, %.3f $F_1$ lower" % (qmax[0] / flash[0], flash[1] - qmax[1]),
        fontsize=7.6, color="0.15", va="top")
ax.set_xlabel("Annotation cost (CNY per 1,000 reviews, log scale)", labelpad=3)
ax.set_ylabel("Macro-averaged $F_1$ vs. human gold", labelpad=3)
ax.set_xticks([4, 6, 8, 10, 15, 20, 25])
ax.set_xticklabels(["4", "6", "8", "10", "15", "20", "25"])
ax.minorticks_off()
ax.set_yticks([0.69, 0.70, 0.71, 0.72, 0.73, 0.74, 0.75])
ax.tick_params(length=2.4, width=0.8)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.text(0.015, 0.035, "(a)", transform=ax.transAxes, fontsize=9, fontweight="bold")

# ---------------- (b) the three routes ----------------
ax2 = fig.add_subplot(gs[0, 1])
names = ["Fine-tuned\nBERT", "Keyword\ndictionary", "Zero-shot\nLLM (best)"]
vals = [plm[0], lex[0], flash[1]]
notes = ["1,170 labelled\nreviews", "~1 h expert\nwriting", "3.92 CNY per\n1,000 reviews"]
ypos = [2, 1, 0]
bars = ax2.barh(ypos, vals, height=0.5, color="0.85", edgecolor="0.25", linewidth=0.8)
bars[2].set_facecolor("0.42")
for y, v, n in zip(ypos, vals, notes):
    if v > 0.6:  # long bar: write inside
        ax2.text(0.34, y + 0.115, "%.3f" % v, va="center", ha="left",
                 fontsize=8.2, fontweight="bold", color="white", zorder=5)
        ax2.text(0.34, y - 0.115, n, va="center", ha="left", fontsize=6.9, color="white", zorder=5)
    else:
        ax2.text(v + 0.015, y + 0.13, "%.3f" % v, va="center", ha="left",
                 fontsize=8.2, fontweight="bold", color="0.1")
        ax2.text(v + 0.015, y - 0.17, n, va="center", ha="left", fontsize=6.9, color="0.3")
ax2.set_yticks(ypos)
ax2.set_yticklabels(names, fontsize=8)
ax2.set_xlim(0, 0.86)
ax2.set_ylim(-0.62, 2.62)
ax2.set_xlabel("Macro-averaged $F_1$", labelpad=3)
ax2.set_xticks([0, 0.2, 0.4, 0.6, 0.8])
ax2.tick_params(length=2.4, width=0.8)
for s in ("top", "right"):
    ax2.spines[s].set_visible(False)
ax2.text(0.015, 0.945, "(b)", transform=ax2.transAxes, fontsize=9, fontweight="bold")

out = os.path.join(HERE, "Fig2_cost_accuracy.png")
fig.savefig(out, dpi=300, facecolor="white")
fig.savefig(out.replace(".png", ".eps"), format="eps", facecolor="white")
print("saved", out)
