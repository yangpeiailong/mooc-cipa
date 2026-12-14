# -*- coding: utf-8 -*-
"""数字锁定：从已提交的输出文件独立复算论文正文引用的关键数字，写 numbers.json。

只依赖 CIPA_象限_课程级.csv / 成本_课程级_三情景.csv / 成本精度对照.csv，
不需要原始语料与模型 API，因此公开仓库里任何人都能核。

复算口径与 cipa_quadrant.py 一致：
  norm[a] = (a0+P)/(a0+b0+P+N)，P/N 为该方面 28 门课 n_pos/n_neg 之和；
  先验由矩估计（跨课比例方差的矩反解）得到。
象限判定：成本 > 课内中位 → 高成本；绩效 ≤ norm[a] → 弱。
"""
import csv
import json
import os
import statistics

import config as C

BASE = os.path.dirname(os.path.abspath(__file__))
Q = os.path.join(BASE, "CIPA_象限_课程级.csv")
COST = os.path.join(BASE, "成本_课程级_三情景.csv")
ACC = os.path.join(BASE, "成本精度对照.csv")
OUT = os.path.join(BASE, "numbers.json")


def load_rows():
    with open(Q, encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if r["aspect"] in C.ASPECTS]
    for r in rows:
        r["performance"] = float(r["performance"])
        r["attention"] = float(r["attention"])
        r["cost_days"] = float(r["cost_days"])
        r["n_pos"] = int(r["n_pos"])
        r["n_neg"] = int(r["n_neg"])
    return rows


def aspect_norm(rows):
    """矩估计先验 + 池化后验均值，作为每个方面的一般水平。"""
    norm = {}
    for a in C.ASPECTS:
        sub = [r for r in rows if r["aspect"] == a]
        tot_p = sum(r["n_pos"] for r in sub)
        tot_n = sum(r["n_neg"] for r in sub)
        mu = tot_p / (tot_p + tot_n) if tot_p + tot_n else 0.8
        mu = min(C.PRIOR_MU_CLIP[1], max(C.PRIOR_MU_CLIP[0], mu))
        props = [r["n_pos"] / (r["n_pos"] + r["n_neg"])
                 for r in sub if r["n_pos"] + r["n_neg"] >= 3]
        v = statistics.pvariance(props) if len(props) > 1 else 0.0
        if v <= 0 or v >= mu * (1 - mu):
            kappa = C.PRIOR_KAPPA_FALLBACK
        else:
            kappa = max(C.PRIOR_KAPPA_CLIP[0],
                        min(C.PRIOR_KAPPA_CLIP[1], mu * (1 - mu) / v - 1))
        a0, b0 = mu * kappa, (1 - mu) * kappa
        norm[a] = (a0 + tot_p) / (a0 + b0 + tot_p + tot_n)
    return norm


def main():
    rows = load_rows()
    norm = aspect_norm(rows)

    cost_cut = {}
    for c in {r["course"] for r in rows}:
        cost_cut[c] = statistics.median(
            r["cost_days"] for r in rows if r["course"] == c)

    q = {"cheap_strong": 0, "cheap_weak": 0, "costly_strong": 0, "costly_weak": 0}
    for r in rows:
        cheap = r["cost_days"] <= cost_cut[r["course"]]
        strong = r["performance"] > norm[r["aspect"]]
        q[("cheap" if cheap else "costly") + ("_strong" if strong else "_weak")] += 1

    state = {"显著偏低": 0, "显著偏高": 0, "与一般水平无差异": 0}
    for r in rows:
        state[r["perf_state"]] += 1

    # 可行动清单：低成本·高关注·显著偏低，按成本升序；绩效 < 0.75 为 A 级，其余为 B 级
    act = sorted((r for r in rows
                  if r["quadrant"].startswith("低成本·高关注")
                  and r["perf_state"] == "显著偏低"),
                 key=lambda r: r["cost_days"])
    tier_a = [r for r in act if r["performance"] < 0.75]
    tier_b = [r for r in act if r["performance"] >= 0.75]

    with open(COST, encoding="utf-8-sig") as f:
        crows = list(csv.DictReader(f))
    scen = {}
    for key, col in (("low", "cost_低"), ("base", "cost_基准"), ("high", "cost_高")):
        if col in crows[0]:
            scen[key] = round(sum(float(r[col]) for r in crows))

    acc = {}
    with open(ACC, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            acc[r["model"]] = {"macro_f1": float(r["macro_f1"]),
                               "unit_cost": float(r["unit_cost_cny_per_1k"]),
                               "kappa": float(r["mean_kappa"])}

    out = {
        "n_cells": len(rows),
        "n_courses": len({r["course"] for r in rows}),
        "n_aspects": len(C.ASPECTS),
        "perf_low": state["显著偏低"],
        "perf_high": state["显著偏高"],
        "perf_none": state["与一般水平无差异"],
        "quad_cheap_strong": q["cheap_strong"],
        "quad_cheap_weak": q["cheap_weak"],
        "quad_costly_strong": q["costly_strong"],
        "quad_costly_weak": q["costly_weak"],
        "aspect_norm": {a: round(v, 4) for a, v in norm.items()},
        "cost_scenarios_person_days": scen,
        "tier_A": len(tier_a),
        "tier_B": len(tier_b),
        "actionable": [{"course": r["course"], "aspect": r["aspect"],
                        "performance": r["performance"], "ci_low": float(r["ci_low"]),
                        "ci_high": float(r["ci_high"]), "cost_days": r["cost_days"],
                        "attention": r["attention"],
                        "tier": "A" if r["performance"] < 0.75 else "B"} for r in act],
        "accuracy": acc,
    }

    bad = {k: (v, out.get(k)) for k, v in C.EXPECTED.items() if out.get(k) != v}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("wrote", OUT)
    for k in ("n_cells", "n_courses", "perf_low", "perf_high", "perf_none",
              "quad_cheap_strong", "quad_cheap_weak",
              "quad_costly_strong", "quad_costly_weak"):
        print("  %-22s %s" % (k, out[k]))
    print("  cost scenarios:", scen)
    print("  norm:", out["aspect_norm"])
    if bad:
        print("MISMATCH vs config.EXPECTED:")
        for k, (want, got) in bad.items():
            print("   %-22s expected %s, got %s" % (k, want, got))
        raise SystemExit(1)
    print("all expected numbers reproduced")


if __name__ == "__main__":
    main()
