# -*- coding: utf-8 -*-
"""英文标注单 A/B 一致性：三分类 κ、提及二分 κ、并集 Jaccard、极性 κ、逐方面偏差。"""
import json, os
from collections import Counter, defaultdict
from openpyxl import load_workbook

BASE = os.path.dirname(os.path.abspath(__file__))
ASPECTS = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E1", "E2"]
SKIP_PILOT = True


def read(tag):
    p = os.path.join(BASE, "标注单_%s_已填.xlsx" % tag)
    ws = load_workbook(p, data_only=True)["标注单"]
    head = [str(c.value or "").strip() for c in ws[2]]
    cols = {}
    for i, h in enumerate(head, start=1):
        code = h.split("\n")[0].strip()
        if code in ASPECTS:
            cols[code] = i
    out = {}
    for r in ws.iter_rows(min_row=3, values_only=True):
        sid = str(r[0] or "").strip()
        if not sid:
            continue
        if SKIP_PILOT and sid.startswith("P"):
            continue
        # 两卷行序不同、ID 不跨卷对应，必须用原文做对齐键
        sid = " ".join(str(r[3] or "").split()).lower()
        rec = {}
        for a, i in cols.items():
            v = r[i - 1]
            try:
                v = int(v)
            except Exception:
                v = 0
            rec[a] = 1 if v > 0 else (-1 if v < 0 else 0)
        out[sid] = rec
    return out


def kappa(pairs):
    n = len(pairs)
    if not n:
        return float("nan")
    po = sum(1 for a, b in pairs if a == b) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")


def main():
    A, B = read("A"), read("B")
    ids = sorted(set(A) & set(B))
    print("重合条目 %d（已剔除试标 P01–P30）" % len(ids))
    print("\n%-5s %6s %6s %6s %6s %6s %6s  %s" % ("方面", "A正", "A负", "B正", "B负", "三分类κ", "极性κ", "并集Jaccard(n)"))
    print("-" * 92)
    tri_all, pol_all, ment_all = [], [], []
    jac_rows = []
    for a in ASPECTS:
        tri = [(A[i][a], B[i][a]) for i in ids]
        tri_all += tri
        pos = [(x, y) for x, y in tri if x > 0 or y > 0]
        neg = [(x, y) for x, y in tri if x < 0 or y < 0]
        both_pol = [(1 if x > 0 else -1, 1 if y > 0 else -1) for x, y in tri if x != 0 and y != 0]
        kp = kappa(both_pol) if both_pol else float("nan")
        A_pos = sum(1 for i in ids if A[i][a] > 0); A_neg = sum(1 for i in ids if A[i][a] < 0)
        B_pos = sum(1 for i in ids if B[i][a] > 0); B_neg = sum(1 for i in ids if B[i][a] < 0)
        inter = sum(1 for i in ids if A[i][a] != 0 and B[i][a] != 0)
        union = sum(1 for i in ids if A[i][a] != 0 or B[i][a] != 0)
        jac = inter / union if union else float("nan")
        jac_rows.append((a, inter, union, jac))
        print("%-5s %6d %6d %6d %6d %8.3f %8.3f   %.3f (%d)" % (a, A_pos, A_neg, B_pos, B_neg, kappa(tri), kp, jac, union))
        pol_all += both_pol
        ment_all += [(1 if x != 0 else 0, 1 if y != 0 else 0) for x, y in tri]

    print("-" * 92)
    print("池化三分类 κ = %.4f   池化提及二分 κ = %.4f   池化极性 κ = %.4f (n=%d)"
          % (kappa(tri_all), kappa(ment_all), kappa(pol_all), len(pol_all)))
    nz_a = sum(1 for i in ids for a in ASPECTS if A[i][a] != 0) / (len(ids) * len(ASPECTS))
    nz_b = sum(1 for i in ids for a in ASPECTS if B[i][a] != 0) / (len(ids) * len(ASPECTS))
    print("非零率：A %.2f%%   B %.2f%%" % (nz_a * 100, nz_b * 100))

    # 分歧清单，供复标
    dis = []
    for i in ids:
        for a in ASPECTS:
            if A[i][a] != B[i][a]:
                dis.append({"sid": i, "aspect": a, "A": A[i][a], "B": B[i][a]})
    json.dump(dis, open(os.path.join(BASE, "_disagreements.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    per = Counter(d["aspect"] for d in dis)
    print("分歧 %d 格（占 %.2f%%）：%s" % (len(dis), len(dis) / (len(ids) * len(ASPECTS)) * 100,
                                    dict(sorted(per.items(), key=lambda kv: -kv[1]))))
    weak = [r for r in jac_rows if r[2] >= 30 and r[3] < 0.6]
    print("并集 n>=30 但 Jaccard<0.60 的方面：", [(r[0], round(r[3], 3)) for r in weak] or "无")


if __name__ == "__main__":
    main()