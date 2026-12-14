# -*- coding: utf-8 -*-
"""跨语言一致性：同一批模型在中文 1,170 条与英文 1,170 条上的排名对比。

中文：import eval_vs_human 的既有函数（A/B 一致子集，池化 κ 与宏 F1）
英文：读 英文评测_逐方面.csv 的 agree 口径
输出：跨语言对比.md / 跨语言对比.csv
用法：python compare_langs.py [--full-en]
"""
import argparse
import csv
import os

import eval_vs_human as Z

BASE = os.path.dirname(os.path.abspath(__file__))
EN_CSV = os.path.join(BASE, "..", "英文验证", "英文评测_逐方面.csv")
ASPECTS = Z.ASPECTS


def zh_stats(gold):
    out = {}
    for name in sorted(os.path.basename(p)[5:-6] for p in
                       __import__("glob").glob(os.path.join(Z.PRED_DIR, "pred_*.jsonl"))
                       if not p.endswith("_en.jsonl")):
        preds = Z.load_preds(os.path.join(Z.PRED_DIR, "pred_%s.jsonl" % name))
        ids = [i for i in preds if i in gold]
        if not ids:
            continue
        rows, pairs = [], []
        for a in ASPECTS:
            g = {i for i in ids if gold[i].get(a, 0) != 0}
            p = {i for i in ids if preds[i].get(a, 0) != 0}
            tp, fp, fn, P, R, F = Z.prf(g, p)
            rows.append(F)
            pairs.extend((gold[i][a], preds[i].get(a, 0)) for i in ids if a in gold[i])
        out[name] = (sum(rows) / len(rows), Z.kappa(pairs), len(ids))
    return out


def read_en(subset):
    d = {}
    if not os.path.exists(EN_CSV):
        return d
    with open(EN_CSV, "r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["口径"] == subset and r["方面"] == "ALL":
                d[r["模型"]] = float(r["F1"])
    return d


def spearman(xs, ys):
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        rk = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                rk[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return rk
    n = len(xs)
    if n < 3:
        return float("nan")
    rx, ry = rank(xs), rank(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den if den else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--full-en", action="store_true", help="英文用 full 口径而非 agree")
    args = ap.parse_args()
    subset = "full" if args.full_en else "agree"
    en = read_en(subset)
    gold = Z.human_gold()
    zh = zh_stats(gold)
    rows = [{"model": m, "zh_f1": zh[m][0], "en_f1": en[m], "zh_k": zh[m][1],
             "d_f1": en[m] - zh[m][0]} for m in zh if m in en]
    if not rows:
        print("没有中英共同模型。")
        return
    rows.sort(key=lambda r: -r["zh_f1"])
    ren = {r["model"]: i + 1 for i, r in enumerate(sorted(rows, key=lambda r: -r["en_f1"]))}
    rho = spearman([r["zh_f1"] for r in rows], [r["en_f1"] for r in rows])
    lines = ["# 跨语言选型一致性（中文 1,170 条 · 英文 1,170 条）", "",
             "英文口径：%s；中文口径：A/B 一致子集（与选型时完全相同）" % subset, "",
             "| 模型 | 中文宏F1 | 英文宏F1 | ΔF1 | 中文池化κ | 中文排名 | 英文排名 |",
             "|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, start=1):
        lines.append("| %s | %.4f | %.4f | %+.4f | %.4f | %d | %d |"
                     % (r["model"], r["zh_f1"], r["en_f1"], r["d_f1"], r["zh_k"], i, ren[r["model"]]))
    lines += ["", "- Spearman(宏F1) = %.3f（n=%d）" % (rho, len(rows))]
    with open(os.path.join(BASE, "跨语言对比.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.path.join(BASE, "跨语言对比.csv"), "w", encoding="utf-8-sig") as f:
        f.write("model,zh_f1,en_f1,d_f1,zh_kappa\n")
        for r in rows:
            f.write("%s,%.4f,%.4f,%+.4f,%.4f\n" % (r["model"], r["zh_f1"], r["en_f1"], r["d_f1"], r["zh_k"]))
    print("\n".join(lines))


if __name__ == "__main__":
    main()