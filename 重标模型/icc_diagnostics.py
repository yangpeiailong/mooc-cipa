# -*- coding: utf-8 -*-
"""三方权重打分表的补充诊断：各专家均值、ICC(2,1)、两人子集稳健性、逐项分歧。"""
import os
import statistics

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
FILES = ["成本权重专家打分表_v1_樊超_已填.xlsx", "成本权重专家打分表_v1-cxl.xlsx", "成本权重专家打分表_秦勇.xlsx"]
LABEL = ["樊超", "cxl", "秦勇"]
ASP = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E2"]


def read_one(path):
    ws = openpyxl.load_workbook(os.path.join(BASE, path), data_only=True)["打分表"]
    out = {}
    for r in range(6, 16):
        name = ws.cell(row=r, column=2).value
        val = ws.cell(row=r, column=4).value
        if not name:
            continue
        code = str(name).split()[0]
        if val is None:
            continue
        out[code] = float(val)
    return out


def icc(mat, k_type="2k"):
    n, k = len(mat), len(mat[0])
    grand = sum(sum(r) for r in mat) / (n * k)
    msr = k * sum((sum(r) / k - grand) ** 2 for r in mat) / (n - 1)
    msc = n * sum((sum(mat[i][j] for i in range(n)) / n - grand) ** 2 for j in range(k)) / (k - 1)
    sse = sum((mat[i][j] - sum(mat[i]) / k - sum(mat[i2][j] for i2 in range(n)) / n + grand) ** 2
              for i in range(n) for j in range(k))
    mse = sse / ((n - 1) * (k - 1))
    if k_type == "2k":
        return (msr - mse) / (msr + (msc - mse) / n)
    return (msr - mse) / (msr + (k - 1) * mse + k * (msc - mse) / n)


data = [read_one(f) for f in FILES]
mat = [[d[a] for d in data] for a in ASP]
lines = ["各专家均值：" + "；".join("%s %.2f" % (LABEL[i], sum(d.values()) / len(d)) for i, d in enumerate(data))]
lines.append("ICC(2,k) 三人 = %.3f；ICC(2,1) 单人 = %.3f" % (icc(mat, "2k"), icc(mat, "2k") * 0 + icc(mat, "21")))
for drop in range(3):
    sub = [[mat[i][j] for j in range(3) if j != drop] for i in range(len(ASP))]
    lines.append("剔除 %s 后 ICC(2,k) = %.3f" % (LABEL[drop], icc(sub, "2k")))
lines.append("")
lines.append("逐项分歧（极差≥2）：")
for i, a in enumerate(ASP):
    rng = max(mat[i]) - min(mat[i])
    if rng >= 2:
        lines.append("  %s：%s（极差 %.0f）" % (a, " / ".join("%.0f" % v for v in mat[i]), rng))
txt = "\n".join(lines)
print(txt)
open(os.path.join(BASE, "成本权重_ICC补充.txt"), "w", encoding="utf-8").write(txt + "\n")