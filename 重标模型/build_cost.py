# -*- coding: utf-8 -*-
"""成本维度：按“改进工作量人日”构造 cost(c,a)，并给出三情景与参数敏感性。

v2 变更（2026-12-14）：属性固有强度 w_a 由作者单方拟定改为三位专家打分均值，
                  人日映射由整数档改为几何连续映射，避免整数撞档导致课内中位切分退化。
  w_a       三位专家对“把该属性提到多数学习者满意”所需工作量的 1–5 评分均值
  workdays  days(w) = 2 × 20^((w-1)/4)，锚点 1→2、2→4.2、3→8.9、4→18.9、5→40 人日
  s_c       (N_c / 中位数N)^alpha，alpha=0.2，裁剪到 [0.75, 1.35]
  θ         情景倍数：0.7 / 1.0 / 1.3（重制类属性适用；经常性属性不随 θ 变）
E1 教师专业性不在课程层面可改进，置空不参与排序。
输出：成本_课程级_三情景.csv、成本_参数敏感性.csv、成本_权重来源.txt
"""
import csv
import os
import statistics

BASE = os.path.dirname(os.path.abspath(__file__))
INP = os.path.join(BASE, "CIPA_课程级输入_中文.csv")
OUT1 = os.path.join(BASE, "成本_课程级_三情景.csv")
OUT2 = os.path.join(BASE, "成本_参数敏感性.csv")
OUT3 = os.path.join(BASE, "成本_权重来源.txt")

# 三位专家（匿名 E1/E2/E3）打分的逐项均值
EXPERT = {
    "A2": (4, 2, 4), "A3": (5, 4, 4), "A5": (3, 3, 3), "A6": (4, 3, 4),
    "B2": (2, 1, 2), "C2": (3, 1, 3), "D1": (5, 4, 4), "D2": (4, 3, 4), "E2": (2, 4, 2),
}
W = {a: sum(v) / len(v) for a, v in EXPERT.items()}
W["E1"] = None
RECURRING = {"B2", "C2", "E2"}          # 经常性投入，不随重制情景放大
THETA = {"低": 0.7, "基准": 1.0, "高": 1.3}
ALPHA = 0.2
AFTER = 2.0                              # 1 档 = 2 人日
RATIO = 20.0                             # 5 档 / 1 档 = 40 / 2
NAME = {"A2": "内容逻辑性", "A3": "覆盖面与深度", "A5": "内容实用性", "A6": "内容吸引力",
        "B2": "资源易用性", "C2": "作业设计与反馈", "D1": "教学有效性",
        "D2": "创新与适配", "E1": "教师专业性", "E2": "责任心与投入"}


def days(w):
    return AFTER * (RATIO ** ((w - 1.0) / 4.0))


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
        if W.get(a) is None:
            continue
        base = days(W[a]) * scale[c]
        rec = {"course": c, "aspect": a, "aspect_name": NAME[a], "w": round(W[a], 2),
               "days_per_unit": round(days(W[a]), 2), "scale": round(scale[c], 3),
               "n_reviews": nrev[c], "class": ("经常性" if a in RECURRING else "一次性")}
        for k, th in THETA.items():
            t = 1.0 if a in RECURRING else th
            rec["cost_%s" % k] = round(base * t, 2)
        out.append(rec)

    with open(OUT1, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    # 敏感性：alpha 变化、权重整体上下浮动 1 档时课程成本排名的 Kendall τ
    def rank(df, alpha=None, shift=0.0):
        sc = {c: min(1.35, max(0.75, (n / med) ** (ALPHA if alpha is None else alpha)))
              for c, n in nrev.items()}
        tot = {}
        for r in df:
            a = r["aspect"]
            wv = min(5.0, max(1.0, W[a] + shift))
            tot[r["course"]] = tot.get(r["course"], 0) + days(wv) * sc[r["course"]]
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
        t = kendall(base_rank, rank(out, alpha=alpha))
        lines.append("alpha=%.1f,规模指数变化,%s" % (alpha, "全部并列（关掉规模系数后各课同价）" if t != t else round(t, 3)))
    for shift in (-1.0, 1.0):
        lines.append("权重%+d档,全部属性同时上下浮动一档,%s" % (shift, round(kendall(base_rank, rank(out, shift=shift)), 3)))
    with open(OUT2, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))

    tot = {c: sum(r["cost_基准"] for r in out if r["course"] == c) for c in nrev}
    v = sorted(tot.values())
    print("\n课程总成本（人日）：最小 %.1f 中位 %.1f 最大 %.1f，极差比 %.1f 倍"
          % (v[0], v[len(v) // 2], v[-1], v[-1] / v[0]))
    print("最省：%s；最贵：%s" % (
        min(tot, key=lambda c: tot[c]), max(tot, key=lambda c: tot[c])))
    print("三情景总成本：低 %.0f / 基准 %.0f / 高 %.0f 人日"
          % (sum(r["cost_低"] for r in out), sum(r["cost_基准"] for r in out), sum(r["cost_高"] for r in out)))

    # 权重来源留档
    src = ["aspect,expert1,expert2,expert3,mean,days_per_unit,class"]
    for a in ("A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E2"):
        src.append("%s,%s,%.2f,%.2f,%s" % (a, ",".join(str(x) for x in EXPERT[a]), W[a], days(W[a]),
                                           "经常性" if a in RECURRING else "一次性"))
    src.append("E1,,,,-,,置空")
    src += ["", "# days(w) = 2 * 20^((w-1)/4)；锚点 1→2、2→4.2、3→8.9、4→18.9、5→40 人日",
            "# 三位专家为匿名回表，ICC(2,k)=0.750（绝对一致性）"]
    open(OUT3, "w", encoding="utf-8-sig").write("\n".join(src) + "\n")


if __name__ == "__main__":
    main()