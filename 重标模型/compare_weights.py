# -*- coding: utf-8 -*-
"""权重方案对照：现用权重 vs 三位专家均值权重，看成本与象限怎么变。

方案：
  W0 现用（单人拟定）：A2 4 A3 5 A5 3 A6 3 B2 2 C2 4 D1 5 D2 4 E2 2
  W1 专家均值四舍五入：A2 3 A3 4 A5 3 A6 4 B2 2 C2 2 D1 4 D2 4 E2 3
  W2 专家均值连续（几何插值，days = 2*(40/2)^((w-1)/4)，等价锚点 1→2、5→40）
输出：权重方案对照.csv、权重方案对照.txt
"""
import csv
import os
import statistics
from collections import defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
QUAD = os.path.join(BASE, "CIPA_象限_课程级.csv")

DAYS = {1: 2, 2: 5, 3: 10, 4: 20, 5: 40}
RECURRING = {"B2", "C2", "E2"}
ASPECTS = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E2"]

W0 = {"A2": 4, "A3": 5, "A5": 3, "A6": 3, "B2": 2, "C2": 4, "D1": 5, "D2": 4, "E2": 2}
MEXP = {"A2": 3.33, "A3": 4.33, "A5": 3.00, "A6": 3.67, "B2": 1.67, "C2": 2.33, "D1": 4.33, "D2": 3.67, "E2": 2.67}
W1 = {a: int(round(v)) for a, v in MEXP.items()}
# 四舍五入到 1..5
W1 = {a: min(5, max(1, v)) for a, v in W1.items()}
# 三人逐项中位数（对单一严厉评分者更稳健）
W3 = {"A2": 4, "A3": 4, "A5": 3, "A6": 4, "B2": 2, "C2": 3, "D1": 4, "D2": 4, "E2": 2}


def days_of(a, w):
    return 2.0 * ((40.0 / 2.0) ** ((w - 1.0) / 4.0))


def cost_table(rows, wfunc, continuous=False):
    """返回 {(course, aspect): days} 与课程总成本。θ=1（基准情景）。"""
    cost = {}
    for r in rows:
        a, c = r["aspect"], r["course"]
        if a not in ASPECTS:
            continue
        cost[(c, a)] = wfunc(a) if continuous else DAYS[wfunc(a)]
    return cost


def quad_of(rows, cost, perf_mu, att_med, cost_cut):
    q = {}
    for r in rows:
        c, a = r["course"], r["aspect"]
        if a not in ASPECTS:
            continue
        ch = cost[(c, a)] > cost_cut[c]
        ah = float(r["attention"]) > att_med[c]
        ph = float(r["performance"]) <= perf_mu[a]
        q[(c, a)] = ("高" if ch else "低") + "/" + ("高" if ah else "低") + "/" + ("高" if ph else "低")
    return q


def kendall(x, y):
    n = len(x)
    con = dis = 0
    for i in range(n):
        for j in range(i + 1, n):
            s = (x[i] - x[j]) * (y[i] - y[j])
            con += s > 0
            dis += s < 0
    return (con - dis) / (con + dis) if con + dis else float("nan")


def main():
    with open(QUAD, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    # 绩效切分线：方面层面池化后验均值（用各格 performance 加权近似，保持与主脚本一致的做法）
    perf_mu = {}
    for a in ASPECTS:
        sub = [r for r in rows if r["aspect"] == a]
        p = sum(int(r["n_pos"]) for r in sub)
        n = sum(int(r["n_neg"]) for r in sub)
        # 与 cipa_quadrant 的 norm 口径一致：以提及正负比近似
        perf_mu[a] = p / (p + n) if p + n else 0.8
    att_med = {}
    for c in {r["course"] for r in rows}:
        att_med[c] = statistics.median(float(r["attention"]) for r in rows if r["course"] == c and r["aspect"] in ASPECTS)

    # 课程规模系数 s_c（与 build_cost.py 一致：alpha=0.2，裁剪 [0.75,1.35]）
    nrev = {}
    for r in rows:
        nrev[r["course"]] = int(r["n_reviews"])
    med = statistics.median(nrev.values())
    scale = {c: min(1.35, max(0.75, (n / med) ** 0.2)) for c, n in nrev.items()}

    schemes = [("W0 现用", W0, False), ("W1 专家均值取整", W1, False), ("W2 专家均值连续", MEXP, True),
               ("W3 专家中位数", W3, False)]
    results, costmaps, quads = {}, {}, {}
    for name, W, cont in schemes:
        cost = cost_table(rows, (lambda a, W=W: W[a]), continuous=False) if not cont else \
               {(r["course"], r["aspect"]): days_of(r["aspect"], MEXP[r["aspect"]])
                for r in rows if r["aspect"] in ASPECTS}
        cost = {(c, a): v * scale[c] for (c, a), v in cost.items()}
        totals = defaultdict(float)
        for (c, a), v in cost.items():
            totals[c] += v
        cost_cut = {c: statistics.median(cost[(c, a)] for a in ASPECTS) for c in totals}
        q = quad_of(rows, cost, perf_mu, att_med, cost_cut)
        costmaps[name] = (cost, totals)
        quads[name] = q
        results[name] = (cost_cut, totals)

    # 逐方面成本对照
    lines = ["| 方面 | W0 人日 | W1 人日 | W2 人日 | W3 人日 |", "|---|---|---|---|---|"]
    for a in ASPECTS:
        lines.append("| %s | %d | %d | %.1f | %d |" % (a, DAYS[W0[a]], DAYS[W1[a]], days_of(a, MEXP[a]), DAYS[W3[a]]))

    NAMES = [n for n, _, _ in schemes]
    lines.append("")
    lines.append("课程总成本（人日，基准情景）：")
    for name in NAMES:
        t = results[name][1]
        lines.append("  %s：合计 %.0f，最小 %.0f（%s），最大 %.0f（%s）"
                     % (name, sum(t.values()), min(t.values()), min(t, key=lambda c: t[c]),
                        max(t.values()), max(t, key=lambda c: t[c])))

    # 课程成本排序一致性
    cs = sorted(results["W0 现用"][1])
    base_r = [results["W0 现用"][1][c] for c in cs]
    for name in NAMES[1:]:
        r = [results[name][1][c] for c in cs]
        lines.append("  课程成本排序 Kendall τ（%s vs W0）= %.3f" % (name, kendall(base_r, r)))

    # 象限一致性
    lines.append("")
    for name in NAMES[1:]:
        keys = sorted(quads["W0 现用"])
        same = sum(1 for k in keys if quads["W0 现用"][k] == quads[name][k])
        lines.append("象限一致率（%s vs W0）：%.1f%%（%d/%d 格）" % (name, 100 * same / len(keys), same, len(keys)))
        chg = [k for k in keys if quads["W0 现用"][k] != quads[name][k]]
        from collections import Counter
        cnt = Counter((quads["W0 现用"][k], quads[name][k]) for k in chg)
        for (o, n), v in cnt.most_common():
            lines.append("    %s → %s：%d 格" % (o, n, v))

    # 最贵方面是否变化
    lines.append("")
    for name in NAMES:
        cost, totals = costmaps[name]
        top = [max(ASPECTS, key=lambda a: cost[(c, a)]) for c in sorted(totals)]
        from collections import Counter
        lines.append("%s 各课“最贵方面”分布：%s" % (name, dict(Counter(top))))

    # 可行动清单：低成本 × 高关注 × 显著偏低
    lines.append("")
    lists = {}
    for name in NAMES:
        q = quads[name]
        lst = []
        for r in rows:
            c, a = r["course"], r["aspect"]
            if a not in ASPECTS:
                continue
            if q[(c, a)].split("/")[0] == "低" and q[(c, a)].split("/")[1] == "高" and r["perf_state"] == "显著偏低":
                lst.append("%s·%s" % (c, a))
        lists[name] = sorted(lst)
        lines.append("可行动清单（%s）：%d 格 —— %s" % (name, len(lst), "；".join(lst) if lst else "无"))

    core = set.intersection(*[set(v) for v in lists.values()])
    lines.append("四方案交集 %d 格：%s" % (len(core), "；".join(sorted(core))))
    lines.append("仅现用有、专家权重下消失：%s" % ("；".join(sorted(set(lists["W0 现用"]) - core)) or "无"))
    lines.append("专家权重下新增：%s" % ("；".join(sorted(set(lists["W3 专家中位数"]) - set(lists["W0 现用"]))) or "无"))

    txt = "\n".join(lines)
    print(txt)
    with open(os.path.join(BASE, "权重方案对照.txt"), "w", encoding="utf-8") as f:
        f.write(txt + "\n")

    with open(os.path.join(BASE, "权重方案对照.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["course", "aspect", "w0", "w1", "w2",
                    "cost_w0", "cost_w1", "cost_w2", "quad_w0", "quad_w1", "quad_w2"])
        for r in sorted(rows, key=lambda r: (r["course"], r["aspect"])):
            c, a = r["course"], r["aspect"]
            if a not in ASPECTS:
                continue
            w.writerow([c, a, W0[a], W1[a], "%.2f" % MEXP[a],
                        DAYS[W0[a]], DAYS[W1[a]], "%.1f" % days_of(a, MEXP[a]),
                        quads["W0 现用"][(c, a)], quads["W1 专家均值取整"][(c, a)], quads["W2 专家均值连续"][(c, a)]])
    print("\n已写入 权重方案对照.csv / 权重方案对照.txt")


if __name__ == "__main__":
    main()