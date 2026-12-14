# -*- coding: utf-8 -*-
"""课程级 CIPA 输入：把冠军模型的全量标注聚合到“每门课 × 10 方面”。

指标（替代旧稿的 正/(正+负)、0/0 赋 0）：
  attention  = 提及率 = 提及该方面的评论数 / 课程评论数        （重要性/显著度）
  performance= 情感为正的后验均值 Beta(1+pos, 1+neg)，附 95% 可信区间
  n_mention / n_pos / n_neg 一并输出，便于下游过滤与复算

输出：CIPA_课程级输入_中文.csv（长表）、CIPA_课程级宽表.csv（策略行×方面列）
"""
import csv
import io
import json
import os
from collections import defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
PRED = os.path.join(BASE, "preds", "pred_deepseek_deepseek-flash.jsonl")
CORPUS = os.path.join(BASE, "corpus_v01.jsonl")
ASPECTS = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E1", "E2"]
NAME = {"A2": "内容逻辑性", "A3": "覆盖面与深度", "A5": "内容实用性", "A6": "内容吸引力",
        "B2": "资源易用性", "C2": "作业设计与反馈", "D1": "教学有效性",
        "D2": "创新与适配", "E1": "教师专业性", "E2": "责任心与投入"}
Z = 1.959964


def beta_ci(pos, neg):
    a, b = 1 + pos, 1 + neg
    m = a / (a + b)
    var = a * b / ((a + b) ** 2 * (a + b + 1))
    sd = var ** 0.5
    return m, max(0.0, m - Z * sd), min(1.0, m + Z * sd)


def main():
    course_of = {}
    with io.open(CORPUS, encoding="utf-8") as f:
        for line in f:
            o = json.loads(line)
            course_of[o["id"]] = o.get("course") or "unknown"
    cnt = defaultdict(int)
    pos = defaultdict(int)
    neg = defaultdict(int)
    nrev = defaultdict(int)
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
            nrev[c] += 1
            for a in ASPECTS:
                v = o["labels"].get(a, 0)
                if v != 0:
                    cnt[(c, a)] += 1
                    if v > 0:
                        pos[(c, a)] += 1
                    else:
                        neg[(c, a)] += 1

    rows = []
    for c in sorted(nrev, key=lambda x: -nrev[x]):
        for a in ASPECTS:
            n = nrev[c]
            nm, p, ng = cnt[(c, a)], pos[(c, a)], neg[(c, a)]
            m, lo, hi = beta_ci(p, ng)
            rows.append({"course": c, "n_reviews": n, "aspect": a, "aspect_name": NAME[a],
                         "attention": round(nm / n, 4) if n else 0.0,
                         "n_mention": nm, "n_pos": p, "n_neg": ng,
                         "performance": round(m, 4), "ci_low": round(lo, 4), "ci_high": round(hi, 4),
                         "ci_halfwidth": round((hi - lo) / 2, 4)})
    out1 = os.path.join(BASE, "CIPA_课程级输入_中文.csv")
    with open(out1, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    out2 = os.path.join(BASE, "CIPA_课程级宽表.csv")
    with open(out2, "w", encoding="utf-8-sig", newline="") as f:
        f.write("course,n_reviews," + ",".join("%s_关注度" % a for a in ASPECTS) + ","
                + ",".join("%s_绩效" % a for a in ASPECTS) + "\n")
        for c in sorted(nrev, key=lambda x: -nrev[x]):
            att = ["%.4f" % (cnt[(c, a)] / nrev[c]) for a in ASPECTS]
            perf = ["%.4f" % beta_ci(pos[(c, a)], neg[(c, a)])[0] for a in ASPECTS]
            f.write("%s,%d,%s,%s\n" % (c, nrev[c], ",".join(att), ",".join(perf)))

    print("课程数 %d，评论 %d 条，已排除未对齐 %d 条"
          % (len(nrev), sum(nrev.values()), len(seen) - sum(nrev.values())))
    print("课程规模：最大 %d 条（%s），中位 %d 条，<30 条的课程 %d 门"
          % (max(nrev.values()), max(nrev, key=lambda x: nrev[x]),
             sorted(nrev.values())[len(nrev) // 2], sum(1 for v in nrev.values() if v < 30)))
    hw = [r["ci_halfwidth"] for r in rows if r["n_mention"] >= 5]
    if hw:
        hw.sort()
        print("提及≥5 的课程×方面组合：%d 个，绩效区间半宽中位 %.3f，>0.08 的占 %.1f%%"
              % (len(hw), hw[len(hw) // 2], 100 * sum(1 for x in hw if x > 0.08) / len(hw)))
    print("已写出 %s 与 %s" % (os.path.basename(out1), os.path.basename(out2)))


if __name__ == "__main__":
    main()