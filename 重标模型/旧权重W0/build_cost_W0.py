# -*- coding: utf-8 -*-
"""成本维度：按“改进工作量人日”构造 cost(c,a)，并给出三情景与参数敏感性。

cost(c,a) = workdays(w_a) × s_c × θ
  w_a       属性固有改进强度 1–5（专家打分，锚点见 WEIGHT_ANCHOR）
  workdays  1→2, 2→5, 3→10, 4→20, 5→40（几何映射，单位：人日）
  s_c       (N_c / 中位数N)^alpha，alpha=0.2，裁剪到 [0.75, 1.35]
  θ         情景倍数：0.7 / 1.0 / 1.3（重制类属性适用；运营类不随 θ 变）
E1 教师专业性不在课程层面可改进，置空不参与排序。
输出：成本_课程级_三情景.csv、成本_参数敏感性.csv
"""
import csv
import os
import statistics

BASE = os.path.dirname(os.path.abspath(__file__))
INP = os.path.join(BASE, "CIPA_课程级输入_中文.csv")
OUT1 = os.path.join(BASE, "成本_课程级_三情景.csv")
OUT2 = os.path.join(BASE, "成本_参数敏感性.csv")

W = {"A2": 4, "A3": 5, "A5": 3, "A6": 3, "B2": 2, "C2": 4, "D1": 5, "D2": 4, "E1": None, "E2": 2}
DAYS = {1: 2, 2: 5, 3: 10, 4: 20, 5: 40}
RECURRING = {"B2", "C2", "E2"}          # 经常性投入，不随重制情景放大
THETA = {"低": 0.7, "基准": 1.0, "高": 1.3}
ALPHA = 0.2
NAME = {"A2": "内容逻辑性", "A3": "覆盖面与深度", "A5": "内容实用性", "A6": "内容吸引力",
        "B2": "资源易用性", "C2": "作业设计与反馈", "D1": "教学有效性",
        "D2": "创新与适配", "E1": "教师专业性", "E2": "责任心与投入"}


def load():
    with open(INP, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main():
    rows = load()
    nrev = {}
    for r in rows:
        nrev[r["course"]] = int(r["n_reviews"])
    med = statistics.median(nrev.values())
    scale = {c: min(1.35, max(0.75, (n / med) ** ALPHA)) for c, n in nrev.items()}

    out = []
    for r in rows:
        a, c = r["aspect"], r["course"]
        if W[a] is None:
            continue
        base = DAYS[W[a]] * scale[c]
        rec = {"course": c, "aspect": a, "aspect_name": NAME[a], "w": W[a],
               "days_per_unit": DAYS[W[a]], "scale": round(scale[c], 3),
               "n_reviews": nrev[c], "class": ("经常性" if a in RECURRING else "一次性")}
        for k, th in THETA.items():
            t = 1.0 if a in RECURRING else th
            rec["cost_%s" % k] = round(base * t, 2)
        out.append(rec)

    with open(OUT1, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    # 敏感性：alpha 与权重整体上下浮动 1 档时，课程成本排名的 Kendall τ 变化
    def rank(df, alpha=None, shift=0):
        sc = {c: min(1.35, max(0.75, (n / med) ** (ALPHA if alpha is None else alpha)))
              for c, n in nrev.items()}
        tot = {}
        for r in df:
            a = r["aspect"]
            wv = W[a] + shift
            wv = min(5, max(1, wv))
            tot[r["course"]] = tot.get(r["course"], 0) + DAYS[wv] * sc[r["course"]]
        return tot

    def kendall(x, y):
        xs, ys = list(x), list(y)
        n, con, dis = len(xs), 0, 0
        for i in range(n):
            for j in range(i + 1, n):
                s = (x[xs[i]] - x[xs[j]]) * (y[ys[i]] - y[ys[j]])
                con += s > 0
                dis += s < 0
        return (con - dis) / (con + dis) if con + dis else float("nan")

    base_rank = rank(out)
    lines = ["方案,说明,与基准的Kendall tau"]
    for alpha in (0.0, 0.1, 0.3):
        lines.append("alpha=%.1f,规模指数变化,%s" % (alpha, round(kendall(base_rank, rank(out, alpha=alpha)), 3)))
    for shift in (-1, 1):
        lines.append("权重%+d档,全部属性同时上下浮动一档,%s" % (shift, round(kendall(base_rank, rank(out, shift=shift)), 3)))
    with open(OUT2, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))

    # 课程层面成本分布
    tot = {c: sum(r["cost_基准"] for r in out if r["course"] == c) for c in nrev}
    v = sorted(tot.values())
    print("\n课程总成本（人日）：最小 %.1f 中位 %.1f 最大 %.1f，极差比 %.1f 倍"
          % (v[0], v[len(v) // 2], v[-1], v[-1] / v[0]))
    lo, hi = tot[sorted(tot, key=lambda c: tot[c])[0]], tot[sorted(tot, key=lambda c: -tot[c])[0]]
    print("最省：%s；最贵：%s" % (
        sorted(tot, key=lambda c: tot[c])[0], sorted(tot, key=lambda c: -tot[c])[0]))
    print("三情景总成本：低 %.0f / 基准 %.0f / 高 %.0f 人日"
          % (sum(r["cost_低"] for r in out), sum(r["cost_基准"] for r in out), sum(r["cost_高"] for r in out)))


if __name__ == "__main__":
    main()