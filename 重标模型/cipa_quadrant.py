# -*- coding: utf-8 -*-
"""CIPA 象限：层次（部分池化）估计 + 三态判定 + 分半信度。

输入：preds/pred_deepseek_deepseek-flash.jsonl（逐条标注）、corpus_v01.jsonl（课程归属）、
      成本_课程级_三情景.csv（成本）
做法：
  1) 每个方面用 Beta-二项的经验贝叶斯先验（矩估计）做部分池化，小样本格自动收缩到方面总体水平；
  2) attention = 提及率，performance = 池化后 Beta 后验均值，附 95% 区间；
  3) 三维象限：成本（高/低，按三分位顶档）× attention（高于中位）× performance（高于中位）；E1 不参与；
  4) 若 performance 区间跨过切分线，判为“象限未定”，单独报告；
  5) 分半信度：每门课随机对半重算 200 次，看象限是否稳定。
输出：CIPA_象限_课程级.csv、CIPA_象限汇总.txt
"""
import csv
import io
import json
import os
import random
import statistics
from collections import defaultdict
from math import erf as _erf

BASE = os.path.dirname(os.path.abspath(__file__))
PRED = os.path.join(BASE, "preds", "pred_deepseek_deepseek-flash.jsonl")
CORPUS = os.path.join(BASE, "corpus_v01.jsonl")
COST = os.path.join(BASE, "成本_课程级_三情景.csv")
OUT1 = os.path.join(BASE, "CIPA_象限_课程级.csv")
OUT2 = os.path.join(BASE, "CIPA_象限汇总.txt")
ASPECTS = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E2"]   # E1 不参与
Z = 1.959964


def beta_ci(a, b):
    m = a / (a + b)
    sd = (a * b / ((a + b) ** 2 * (a + b + 1))) ** 0.5
    return m, max(0.0, m - Z * sd), min(1.0, m + Z * sd)


def load():
    course_of = {}
    with io.open(CORPUS, encoding="utf-8") as f:
        for line in f:
            o = json.loads(line)
            course_of[o["id"]] = o.get("course")
    per = defaultdict(list)          # course -> list of 10-vector 按 ASPECTS 顺序
    seen = set()
    with io.open(PRED, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("status") != "ok" or not o.get("labels") or o["id"] in seen:
                continue
            seen.add(o["id"])
            c = course_of.get(o["id"])
            if not c:
                continue
            per[c].append([o["labels"].get(a, 0) for a in ASPECTS])
    return per


def mom_prior(per):
    """每个方面的 Beta 先验：均值取池化正负比，强度用跨课比例方差反解（矩估计）。"""
    prior = {}
    for k, a in enumerate(ASPECTS):
        tot_p = tot_n = 0
        props = []
        for c, rows in per.items():
            p = sum(1 for r in rows if r[k] > 0)
            n = sum(1 for r in rows if r[k] < 0)
            tot_p += p
            tot_n += n
            if p + n >= 3:
                props.append(p / (p + n))
        mu = tot_p / (tot_p + tot_n) if tot_p + tot_n else 0.8
        mu = min(0.98, max(0.5, mu))
        v = statistics.pvariance(props) if len(props) > 1 else 0.0
        if v <= 0 or v >= mu * (1 - mu):
            kappa = 4.0
        else:
            kappa = max(0.5, min(200.0, mu * (1 - mu) / v - 1))
        prior[a] = (mu * kappa, (1 - mu) * kappa, kappa)
    return prior


def stats(rows, k, prior):
    n_att = len(rows)
    pos = sum(1 for r in rows if r[k] > 0)
    neg = sum(1 for r in rows if r[k] < 0)
    a0, b0, _ = prior[ASPECTS[k]]
    m, lo, hi = beta_ci(a0 + pos, b0 + neg)
    return (pos + neg) / n_att if n_att else 0.0, m, lo, hi, pos, neg, n_att


def quadrant(cost_hi, att_hi, perf_hi):
    return "%s成本·%s关注·%s绩效" % ("高" if cost_hi else "低",
                                    "高" if att_hi else "低",
                                    "高" if perf_hi else "低")


def main():
    per = load()
    prior = mom_prior(per)
    cost = {}
    with open(COST, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            cost[(r["course"], r["aspect"])] = float(r["cost_基准"])
    totals = {}
    for (c, a), v in cost.items():
        totals[c] = totals.get(c, 0) + v
    base = {}
    for c, rows in per.items():
        for k, a in enumerate(ASPECTS):
            att, m, lo, hi, pos, neg, n = stats(rows, k, prior)
            base[(c, a)] = {"att": att, "perf": m, "lo": lo, "hi": hi,
                            "pos": pos, "neg": neg, "n": n,
                            "cost": cost.get((c, a), 0.0), "total": totals.get(c, 0)}

    # performance 的切分线用“该方面的一般水平”（28 门课池化后验均值），
# 并给每个格算 P(本课低于一般水平)，>0.9 记“显著偏低”、<0.1 记“显著偏高”，其余为“与一般水平无差异”
    norm = {}
    for k, a in enumerate(ASPECTS):
        p = sum(v["pos"] for kk, v in base.items() if kk[1] == a)
        n = sum(v["neg"] for kk, v in base.items() if kk[1] == a)
        a0, b0, _ = prior[a]
        norm[a] = (a0 + p) / (a0 + b0 + p + n)
    att_med = {c: statistics.median(v["att"] for k, v in base.items() if k[0] == c) for c in per}
    cost_cut = {c: statistics.median(v["cost"] for k, v in base.items() if k[0] == c) for c in per}

    def p_lower(m, lo, hi, mu):
        sd = max(1e-6, (hi - lo) / (2 * Z))
        z = (mu - m) / sd
        return 0.5 * (1 + _erf(z / 2 ** 0.5))

    out = []
    for (c, a), v in base.items():
        ch = v["cost"] > cost_cut[c]
        ah = v["att"] > att_med[c]
        mu = norm[a]
        ph = v["perf"] <= mu
        pl = p_lower(v["perf"], v["lo"], v["hi"], mu)
        state = "显著偏低" if pl > 0.9 else ("显著偏高" if pl < 0.1 else "与一般水平无差异")
        und = state == "与一般水平无差异"
        out.append({"course": c, "aspect": a, "n_reviews": v["n"],
                    "attention": round(v["att"], 4), "performance": round(v["perf"], 4),
                    "ci_low": round(v["lo"], 4), "ci_high": round(v["hi"], 4),
                    "n_pos": v["pos"], "n_neg": v["neg"],
                    "cost_days": round(v["cost"], 1),
                    "quadrant": quadrant(ch, ah, ph),
                    "perf_state": state,
                    "uncertain": ("是" if und else "否")})
    out.sort(key=lambda r: (r["course"], r["aspect"]))
    with open(OUT1, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    # 分半信度
    random.seed(20261210)
    reps = 200
    hits = []
    for _ in range(reps):
        for c, rows in per.items():
            h = len(rows) // 2
            idx = random.sample(range(len(rows)), h)
            half = [rows[i] for i in idx]
            st = {a: stats(half, k, prior) for k, a in enumerate(ASPECTS)}
            ma = statistics.median(v[0] for v in st.values())
            for k, a in enumerate(ASPECTS):
                att, m = st[a][0], st[a][1]
                q = quadrant(base[(c, a)]["cost"] > cost_cut[c], att > ma, m <= norm[a])
                hits.append(q == next(o["quadrant"] for o in out if o["course"] == c and o["aspect"] == a))
    stable = sum(hits) / len(hits)

    lines = []
    lines.append("格数 %d（%d 门课 × %d 方面，E1 不参与）" % (len(out), len(totals), len(ASPECTS)))
    lines.append("切分线：attention 取该课 9 方面中位；performance 以“该方面一般水平”为线；成本取该课成本中位")
    und = sum(1 for o in out if o["uncertain"] == "是")
    lines.append("绩效未决（与一般水平无差异，0.1<P<0.9）%d 格 = %.1f%%" % (und, 100 * und / len(out)))
    st_cnt = defaultdict(int)
    for o in out:
        st_cnt[o["perf_state"]] += 1
    lines.append("显著性状态：" + "；".join("%s %d" % (k, v) for k, v in st_cnt.items()))
    cnt = defaultdict(int)
    for o in out:
        cnt[o["quadrant"]] += 1
    lines.append("各象限格数：" + "；".join("%s %d" % (k, v) for k, v in sorted(cnt.items(), key=lambda x: -x[1])))
    lines.append("分半信度：象限判定的对半一致率 %.1f%%（%d 次重抽样）" % (100 * stable, reps))
    hw = sorted((o["ci_high"] - o["ci_low"]) / 2 for o in out)
    lines.append("绩效区间半宽：中位 %.3f，最大 %.3f" % (hw[len(hw) // 2], hw[-1]))
    txt = "\n".join(lines)
    with open(OUT2, "w", encoding="utf-8") as f:
        f.write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()