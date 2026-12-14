# -*- coding: utf-8 -*-
"""成本模型的两条辩护性检验。

1) 方差分解：cost(c,a)=w 的变异有多少来自“方面”，多少来自“课程规模”。
2) 去掉规模系数（s_c≡1）后，课程×方面 的成本排位与成本三分位是否变化。
"""
import csv
import os
import statistics

BASE = os.path.dirname(os.path.abspath(__file__))
INP = os.path.join(BASE, "成本_课程级_三情景.csv")

rows = list(csv.DictReader(open(INP, encoding="utf-8-sig")))
for r in rows:
    r["cost"] = float(r["cost_基准"])
    r["scale"] = float(r["scale"])
    r["unit"] = r["cost"] / r["scale"]          # 去掉规模后的“每单位课程量”成本

grand = statistics.mean(r["cost"] for r in rows)
by_a, by_c = {}, {}
for r in rows:
    by_a.setdefault(r["aspect"], []).append(r["cost"])
    by_c.setdefault(r["course"], []).append(r["cost"])
ma = {k: statistics.mean(v) for k, v in by_a.items()}
mc = {k: statistics.mean(v) for k, v in by_c.items()}
ss_a = sum((ma[r["aspect"]] - grand) ** 2 for r in rows)
ss_c = sum((mc[r["course"]] - grand) ** 2 for r in rows)
ss_t = sum((r["cost"] - grand) ** 2 for r in rows)
print("成本方差分解：方面 %.1f%%  课程规模 %.1f%%  残差 %.1f%%"
      % (100 * ss_a / ss_t, 100 * ss_c / ss_t, 100 * (ss_t - ss_a - ss_c) / ss_t))


def tercile(vals):
    v = sorted(vals)
    return v[len(v) // 3], v[2 * len(v) // 3]


lo, hi = tercile([r["cost"] for r in rows])
lo2, hi2 = tercile([r["unit"] for r in rows])


def bucket(x, l, h):
    return 0 if x <= l else (2 if x > h else 1)


moved = 0
for r in rows:
    r["b1"] = bucket(r["cost"], lo, hi)
    r["b2"] = bucket(r["unit"], lo2, hi2)
    moved += r["b1"] != r["b2"]
print("去掉规模系数后，成本三分位变动 %d/%d 格 = %.1f%%" % (moved, len(rows), 100 * moved / len(rows)))

# 跨课程排位：同一方面内，28 门课的成本顺序变不变
pairs = changed = 0
for a in by_a:
    sub = [r for r in rows if r["aspect"] == a]
    for i in range(len(sub)):
        for j in range(i + 1, len(sub)):
            pairs += 1
            if (sub[i]["cost"] - sub[j]["cost"]) * (sub[i]["unit"] - sub[j]["unit"]) < 0:
                changed += 1
print("方面内跨课程比较：%d/%d 对次序反转 = %.1f%%" % (changed, pairs, 100 * changed / pairs))

# 每门课的“最贵方面”是否变化
top_changed = sum(1 for c in by_c
                  if max((r for r in rows if r["course"] == c), key=lambda r: r["cost"])["aspect"]
                  != max((r for r in rows if r["course"] == c), key=lambda r: r["unit"])["aspect"])
print("各门课“最贵方面”是否变化：%d/%d 门变化" % (top_changed, len(by_c)))