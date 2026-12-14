# -*- coding: utf-8 -*-
"""生成英文最终金标准：A/B 一致格直接取，分歧格取第三人裁定。

输出：
  english_gold.jsonl  每条 {id, text, course, rating, labels{A2..E2}}
  corpus_en.jsonl     给 label_models.py --lang en 用的语料
  英文标注汇总.txt/json 各项统计
"""
import json, os
from collections import Counter
from openpyxl import load_workbook

BASE = os.path.dirname(os.path.abspath(__file__))
ASPECTS = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E1", "E2"]


def read_sheet(tag):
    ws = load_workbook(os.path.join(BASE, "标注单_%s_已填.xlsx" % tag), data_only=True)["标注单"]
    head = [str(c.value or "").strip() for c in ws[2]]
    cols = {h.split("\n")[0].strip(): i for i, h in enumerate(head, start=1) if h.split("\n")[0].strip() in ASPECTS}
    out = {}
    for r in ws.iter_rows(min_row=3, values_only=True):
        sid = str(r[0] or "").strip()
        if not sid or sid.startswith("P"):
            continue
        key = " ".join(str(r[3] or "").split()).lower()
        lab = {}
        for a, i in cols.items():
            try:
                v = int(r[i - 1])
            except Exception:
                v = 0
            lab[a] = 1 if v > 0 else (-1 if v < 0 else 0)
        out[key] = {"text": r[3], "course": r[1], "rating": r[2], "labels": lab}
    return out


def read_adj():
    ws = load_workbook(os.path.join(BASE, "三方复标单_英文_已仲裁.xlsx"), data_only=True)["复标单"]
    out = {}
    for r in ws.iter_rows(min_row=6, values_only=True):
        if not r[0]:
            continue
        key = (" ".join(str(r[4] or "").split()).lower(), str(r[0]).strip())
        try:
            v = int(r[11])
        except Exception:
            v = None
        out[key] = (1 if v and v > 0 else (-1 if v and v < 0 else (0 if v == 0 else None)), r[5], r[6])
    return out


def main():
    A, B = read_sheet("A"), read_sheet("B")
    adj = read_adj()
    keys = [k for k in A if k in B]
    gold, stats = [], {"n": len(keys), "agreed": 0, "adjudicated": 0, "missing": 0,
                       "adj_vs_A": [0, 0], "adj_vs_B": [0, 0], "per_aspect": {}}
    per = {a: Counter() for a in ASPECTS}
    for k in keys:
        lab = {}
        for a in ASPECTS:
            va, vb = A[k]["labels"][a], B[k]["labels"][a]
            if va == vb:
                lab[a] = va
                stats["agreed"] += 1
            else:
                got = adj.get((k, a))
                if not got or got[0] is None:
                    lab[a] = 0
                    stats["missing"] += 1
                else:
                    lab[a] = got[0]
                    stats["adjudicated"] += 1
                    if got[0] == got[1]:
                        stats["adj_vs_A"][0] += 1
                    if got[0] == got[2]:
                        stats["adj_vs_B"][0] += 1
            per[a][lab[a]] += 1
        gold.append({"id": A[k]["text"][:0] or str(abs(hash(k)) % 10**12), "text": A[k]["text"],
                     "course": A[k]["course"], "rating": A[k]["rating"], "labels": lab})
    # 稳定 id：按原文顺序编号
    for i, g in enumerate(sorted(gold, key=lambda x: x["text"]), start=1):
        g["id"] = "EN%04d" % i

    with open(os.path.join(BASE, "english_gold.jsonl"), "w", encoding="utf-8") as f:
        for g in gold:
            f.write(json.dumps(g, ensure_ascii=False) + "\n")
    with open(os.path.join(BASE, "corpus_en.jsonl"), "w", encoding="utf-8") as f:
        for g in gold:
            f.write(json.dumps({"id": g["id"], "text": g["text"]}, ensure_ascii=False) + "\n")

    total = len(gold) * len(ASPECTS)
    nz = sum(1 for g in gold for a in ASPECTS if g["labels"][a] != 0)
    print("金标准 %d 条 × %d 方面 = %d 格" % (len(gold), len(ASPECTS), total))
    print("一致 %d 格（%.1f%%），裁定 %d 格，缺裁定 %d 格"
          % (stats["agreed"], stats["agreed"] / total * 100, stats["adjudicated"], stats["missing"]))
    if stats["adjudicated"]:
        print("裁定与 A 相同 %d 格（%.1f%%），与 B 相同 %d 格（%.1f%%）"
              % (stats["adj_vs_A"][0], stats["adj_vs_A"][0] / stats["adjudicated"] * 100,
                 stats["adj_vs_B"][0], stats["adj_vs_B"][0] / stats["adjudicated"] * 100))
    print("非零率 %.2f%%" % (nz / total * 100))
    for a in ASPECTS:
        c = per[a]
        print("  %-3s 正 %3d  负 %3d  零 %4d  提及率 %.2f%%" % (a, c[1], c[-1], c[0],
              (c[1] + c[-1]) / len(gold) * 100))


if __name__ == "__main__":
    main()