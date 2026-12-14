# -*- coding: utf-8 -*-
"""英文课程级表 + 中英结构对照。

输入：
  ..\\英文验证\\corpus_en_bulk.jsonl            20 门课全部合格评论（id/course/rating/text）
  preds\\pred_deepseek_deepseek-flash_bulk.jsonl  冠军模型逐条标注
  重构_v01\\重标模型\\CIPA_课程级输入_中文.csv      中文 28 门课（用于对照）
输出：
  英文课程级_20门.csv          课程 × 10 方面：attention、绩效后验、样本量
  中英结构对照.csv / .md        10 个方面两语言的提及率、绩效与秩相关
"""
import csv
import io
import json
import os
import statistics
from collections import defaultdict
from math import erf

BASE = os.path.dirname(os.path.abspath(__file__))
EN = os.path.join(BASE, "..", "英文验证")
CORPUS_EN = os.path.join(EN, "corpus_en_bulk.jsonl")
PRED_EN = os.path.join(BASE, "preds", "pred_deepseek_deepseek-flash_bulk.jsonl")
ZH = os.path.join(BASE, "CIPA_课程级输入_中文.csv")
OUT1 = os.path.join(BASE, "英文课程级_20门.csv")
OUT2 = os.path.join(BASE, "中英结构对照.csv")
OUT3 = os.path.join(BASE, "中英结构对照.md")
ASPECTS = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E1", "E2"]
NAME = {"A2": "内容逻辑性", "A3": "覆盖面与深度", "A5": "内容实用性", "A6": "内容吸引力",
        "B2": "资源易用性", "C2": "作业设计与反馈", "D1": "教学有效性",
        "D2": "创新与适配", "E1": "教师专业性", "E2": "责任心与投入"}
Z = 1.959964


def beta_ci(a, b):
    m = a / (a + b)
    sd = (a * b / ((a + b) ** 2 * (a + b + 1))) ** 0.5
    return m, max(0.0, m - Z * sd), min(1.0, m + Z * sd)


def main():
    course_of, rating_of = {}, {}
    with io.open(CORPUS_EN, encoding="utf-8") as f:
        for line in f:
            o = json.loads(line)
            course_of[o["id"]] = o["course"]
            rating_of[o["id"]] = o.get("rating")
    per = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))   # course -> aspect -> [pos,neg,n]
    nrev = defaultdict(int)
    done = set()
    with io.open(PRED_EN, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("status") != "ok" or not o.get("labels") or o["id"] in done:
                continue
            done.add(o["id"])
            c = course_of.get(o["id"])
            if not c:
                continue
            nrev[c] += 1
            for a in ASPECTS:
                cell = per[c][a]
                cell[2] += 1
                v = o["labels"].get(a, 0)
                if v > 0:
                    cell[0] += 1
                elif v < 0:
                    cell[1] += 1

    # 每个方面的 Beta 先验（跨 20 门课的矩估计），与中文同法
    prior = {}
    for a in ASPECTS:
        tp = tn = 0
        props = []
        for c in per:
            p, n, _ = per[c][a]
            tp += p
            tn += n
            if p + n >= 3:
                props.append(p / (p + n))
        mu = min(0.98, max(0.5, tp / (tp + tn))) if tp + tn else 0.8
        v = statistics.pvariance(props) if len(props) > 1 else 0.0
        kappa = 4.0 if (v <= 0 or v >= mu * (1 - mu)) else max(0.5, min(200.0, mu * (1 - mu) / v - 1))
        prior[a] = (mu * kappa, (1 - mu) * kappa)

    rows = []
    for c in sorted(per):
        for a in ASPECTS:
            p, n, t = per[c][a]
            a0, b0 = prior[a]
            m, lo, hi = beta_ci(a0 + p, b0 + n)
            rows.append({"course": c, "n_reviews": nrev[c], "aspect": a, "aspect_name": NAME[a],
                         "attention": round((p + n) / t, 4) if t else 0.0,
                         "n_mention": p + n, "n_pos": p, "n_neg": n,
                         "performance": round(m, 4), "ci_low": round(lo, 4), "ci_high": round(hi, 4)})
    with open(OUT1, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # 中英对照（按方面汇总）
    zh = defaultdict(lambda: [0, 0, 0])
    with open(ZH, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            cell = zh[r["aspect"]]
            cell[0] += int(r["n_pos"])
            cell[1] += int(r["n_neg"])
            cell[2] += int(r["n_reviews"])
    en_pool = defaultdict(lambda: [0, 0, 0])
    for c in per:
        for a in ASPECTS:
            p, n, t = per[c][a]
            en_pool[a][0] += p
            en_pool[a][1] += n
            en_pool[a][2] += t

    def dev(cells):
        att = {a: (cells[a][0] + cells[a][1]) / max(1, cells[a][2]) for a in ASPECTS}
        perf = {a: cells[a][0] / max(1, cells[a][0] + cells[a][1]) for a in ASPECTS}
        return att, perf

    za, zp = dev(zh)
    ea, ep = dev(en_pool)
    n_total_en = sum(nrev.values())

    def spearman(x, y):
        ks = list(x)
        def rank(d):
            s = sorted(ks, key=lambda k: d[k])
            r = {}
            for i, k in enumerate(s):
                r[k] = i + 1
            return r
        rx, ry = rank(x), rank(y)
        n = len(ks)
        mx = sum(rx.values()) / n
        my = sum(ry.values()) / n
        num = sum((rx[k] - mx) * (ry[k] - my) for k in ks)
        den = (sum((rx[k] - mx) ** 2 for k in ks) * sum((ry[k] - my) ** 2 for k in ks)) ** 0.5
        return num / den if den else float("nan"), rx, ry

    rho_a, ra_x, ra_y = spearman(za, ea)
    rho_p, rp_x, rp_y = spearman(zp, ep)
    lines = ["| 方面 | 名称 | 中文提及率 | 英文提及率 | 中文绩效 | 英文绩效 | 中文排名 | 英文排名 |",
             "|---|---|---|---|---|---|---|---|"]
    for a in sorted(ASPECTS, key=lambda x: -za[x]):
        lines.append("| %s | %s | %.2f%% | %.2f%% | %.3f | %.3f | %d | %d |"
                     % (a, NAME[a], 100 * za[a], 100 * ea[a], zp[a], ep[a], ra_x[a], ra_y[a]))
    lines += ["", "- 提及率排序 Spearman ρ = %.3f" % rho_a,
              "- 绩效排序 Spearman ρ = %.3f" % rho_p,
              "", "中文：28 门课 / %d 条；英文：20 门课 / %d 条；同一模型、同一提示词、同一 10 方面定义。"
              % (sum(v[2] for v in zh.values()) // len(ASPECTS), n_total_en)]
    with open(OUT3, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open(OUT2, "w", encoding="utf-8-sig", newline="") as f:
        f.write("aspect,name,zh_attention,en_attention,zh_perf,en_perf\n")
        for a in ASPECTS:
            f.write("%s,%s,%.4f,%.4f,%.4f,%.4f\n" % (a, NAME[a], za[a], ea[a], zp[a], ep[a]))
    print("\n".join(lines))


if __name__ == "__main__":
    main()