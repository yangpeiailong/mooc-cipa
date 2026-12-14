# -*- coding: utf-8 -*-
"""按当前 CIPA_象限_课程级.csv 生成可行动清单与象限汇总（专家权重版）。"""
import csv
import os
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "CIPA_象限_课程级.csv")
ASPECTS = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E2"]
NAME = {"A2": "内容逻辑性", "A3": "覆盖面与深度", "A5": "内容实用性", "A6": "内容吸引力",
        "B2": "资源易用性", "C2": "作业设计与反馈", "D1": "教学有效性",
        "D2": "创新与适配", "E2": "责任心与投入"}

rows = [r for r in csv.DictReader(open(SRC, encoding="utf-8-sig")) if r["aspect"] in ASPECTS]
act = [r for r in rows if r["quadrant"].startswith("低成本·高关注") and r["perf_state"] == "显著偏低"]
act.sort(key=lambda r: float(r["cost_days"]))
print("可行动清单（低成本·高关注·显著偏低）：%d 格" % len(act))
for r in act:
    print("  %-12s %s %-8s 关注 %.3f 绩效 %.3f [%.3f,%.3f] 成本 %.1f 人日"
          % (r["course"], r["aspect"], NAME[r["aspect"]], float(r["attention"]),
             float(r["performance"]), float(r["ci_low"]), float(r["ci_high"]), float(r["cost_days"])))

print("\n低成本·高关注·高绩效（可作示范/最优实践）：")
best = [r for r in rows if r["quadrant"].startswith("低成本·高关注") and r["perf_state"] == "显著偏高"]
for r in best:
    print("  %-12s %s %-8s 成本 %.1f" % (r["course"], r["aspect"], NAME[r["aspect"]], float(r["cost_days"])))

print("\n高成本·高关注·显著偏低（需排预算）：")
exp = [r for r in rows if r["quadrant"].startswith("高成本·高关注") and r["perf_state"] == "显著偏低"]
for r in exp:
    print("  %-12s %s %-8s 成本 %.1f" % (r["course"], r["aspect"], NAME[r["aspect"]], float(r["cost_days"])))

with open(os.path.join(BASE, "可行动清单_专家权重.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["course", "aspect", "aspect_name", "attention", "performance", "ci_low", "ci_high",
                "cost_days", "quadrant", "perf_state"])
    for r in act + exp:
        w.writerow([r["course"], r["aspect"], NAME[r["aspect"]], r["attention"], r["performance"],
                    r["ci_low"], r["ci_high"], r["cost_days"], r["quadrant"], r["perf_state"]])
print("\n已写入 可行动清单_专家权重.csv（%d 行）" % (len(act) + len(exp)))