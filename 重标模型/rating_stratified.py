# -*- coding: utf-8 -*-
"""中英对照的评分分层检验：控制评分结构后，10 个方面的 attention 结构是否一致。

中文 5 星占 83.5%、1-2 星仅 2.7%；英文 5 星 44.8%、1-2 星 11.4%。
整体绩效差异可能主要来自评分结构，因此在同一评分层内比较。
输出 中英分层对照.csv / 中英分层对照.md
"""
import csv
import io
import json
import os
from collections import defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
CORPUS_ZH = os.path.join(BASE, "corpus_v01.jsonl")
PRED_ZH = os.path.join(BASE, "preds", "pred_deepseek_deepseek-flash.jsonl")
CORPUS_EN = os.path.join(BASE, "..", "英文验证", "corpus_en_bulk.jsonl")
PRED_EN = os.path.join(BASE, "preds", "pred_deepseek_deepseek-flash_bulk.jsonl")
ASPECTS = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E1", "E2"]
NAME = {"A2": "内容逻辑性", "A3": "覆盖面与深度", "A5": "内容实用性", "A6": "内容吸引力",
        "B2": "资源易用性", "C2": "作业设计与反馈", "D1": "教学有效性",
        "D2": "创新与适配", "E1": "教师专业性", "E2": "责任心与投入"}


def load(corpus, pred):
    meta = {}
    with io.open(corpus, encoding="utf-8") as f:
        for line in f:
            o = json.loads(line)
            try:
                r = int(float(o.get("rating")))
            except Exception:
                r = None
            meta[o["id"]] = r
    out = []
    with io.open(pred, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("status") != "ok" or not o.get("labels"):
                continue
            r = meta.get(o["id"])
            if r is None:
                continue
            out.append((r, o["labels"]))
    return out


def agg(recs, lo, hi, a):
    pos = neg = tot = 0
    for r, lab in recs:
        if not (lo <= r <= hi):
            continue
        tot += 1
        v = lab.get(a, 0)
        if v > 0:
            pos += 1
        elif v < 0:
            neg += 1
    att = (pos + neg) / tot if tot else 0.0
    perf = pos / (pos + neg) if pos + neg else float("nan")
    return att, perf, tot


def spearman(x, y):
    ks = list(x)
    sx = sorted(ks, key=lambda k: x[k])
    sy = sorted(ks, key=lambda k: y[k])
    rx = {k: i + 1 for i, k in enumerate(sx)}
    ry = {k: i + 1 for i, k in enumerate(sy)}
    n = len(ks)
    mx, my = (n + 1) / 2, (n + 1) / 2
    num = sum((rx[k] - mx) * (ry[k] - my) for k in ks)
    den = (sum((rx[k] - mx) ** 2 for k in ks) * sum((ry[k] - my) ** 2 for k in ks)) ** 0.5
    return num / den if den else float("nan")


def main():
    zh = load(CORPUS_ZH, PRED_ZH)
    en = load(CORPUS_EN, PRED_EN)
    strata = [("全部", 1, 5), ("低分 1-2", 1, 2), ("中评 3", 3, 3), ("好评 4-5", 4, 5)]
    rows = []
    md = ["| 分层 | 语言 | 样本 | " + " | ".join(ASPECTS) + " | 结构ρ(两语言) |",
          "|---|---|---|" + "---|" * len(ASPECTS) + "---|"]
    for label, lo, hi in strata:
        za, ea = {}, {}
        for a in ASPECTS:
            att_z, perf_z, n_z = agg(zh, lo, hi, a)
            att_e, perf_e, n_e = agg(en, lo, hi, a)
            za[a], ea[a] = att_z, att_e
            rows.append({"stratum": label, "aspect": a, "aspect_name": NAME[a],
                         "zh_attention": round(att_z, 4), "en_attention": round(att_e, 4),
                         "zh_perf": round(perf_z, 4) if perf_z == perf_z else "",
                         "en_perf": round(perf_e, 4) if perf_e == perf_e else "",
                         "zh_n": n_z, "en_n": n_e})
        rho = spearman(za, ea)
        md.append("| %s | 中文 | %d | %s | %.3f |" % (label, n_z, " | ".join("%.1f%%" % (100 * za[a]) for a in ASPECTS), rho))
        md.append("| %s | 英文 | %d | %s |  |" % (label, n_e, " | ".join("%.1f%%" % (100 * ea[a]) for a in ASPECTS)))
        print("%s: 提及率秩相关 ρ=%.3f" % (label, rho))
    with open(os.path.join(BASE, "中英分层对照.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    md.insert(0, "列顺序：%s（括号内为方面名）\n" % "、".join("%s %s" % (a, NAME[a]) for a in ASPECTS))
    with open(os.path.join(BASE, "中英分层对照.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")


if __name__ == "__main__":
    main()