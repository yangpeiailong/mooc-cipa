# -*- coding: utf-8 -*-
"""英文侧评测：模型预测 × 英文金标准，输出逐方面 P/R/F1 与三分类 κ。

金标准两种口径：
  full  —— 1,170 条全格（A/B 一致格 + 第三人裁定格），外部效度用这个
  agree —— 只取 A/B 原本一致的格（=10,623 格），与中文选型口径完全一致，用于跨语言排名对比

用法：
    python eval_english.py                 # 两种口径都算，评 preds 下所有 *_en.jsonl
    python eval_english.py --subset agree
    python eval_english.py --model deepseek_deepseek-flash_en
"""
import argparse
import glob
import json
import os

from openpyxl import load_workbook

BASE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(BASE, "..", "重标模型")
PRED_DIR = os.path.join(CODE, "preds")
ASPECTS = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E1", "E2"]
NAME = {"A2": "内容逻辑性", "A3": "覆盖面与深度", "A5": "内容实用性", "A6": "内容吸引力",
        "B2": "资源易用性", "C2": "作业设计与反馈", "D1": "教学有效性",
        "D2": "创新与适配", "E1": "教师专业性", "E2": "责任心与投入"}


def norm(t):
    return " ".join(str(t or "").split()).lower()


def read_sheet(tag):
    ws = load_workbook(os.path.join(BASE, "标注单_%s_已填.xlsx" % tag), data_only=True)["标注单"]
    head = [str(c.value or "").strip() for c in ws[2]]
    cols = {h.split("\n")[0].strip(): i for i, h in enumerate(head, start=1)
            if h.split("\n")[0].strip() in ASPECTS}
    out = {}
    for r in ws.iter_rows(min_row=3, values_only=True):
        sid = str(r[0] or "").strip()
        if not sid or sid.startswith("P"):
            continue
        lab = {}
        for a, i in cols.items():
            try:
                v = int(r[i - 1])
            except Exception:
                v = 0
            lab[a] = 1 if v > 0 else (-1 if v < 0 else 0)
        out[norm(r[3])] = lab
    return out


def agree_map():
    """原文 → 该条 A/B 一致的方面集合。"""
    A, B = read_sheet("A"), read_sheet("B")
    return {k: {a for a in ASPECTS if A[k][a] == B[k].get(a)} for k in A if k in B}


def load_gold():
    with open(os.path.join(BASE, "english_gold.jsonl"), "r", encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def load_preds(path):
    out = {}
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("status") == "ok" and o.get("labels"):
                out[o["id"]] = o["labels"]
    return out


def kappa(pairs):
    n = len(pairs)
    if n == 0:
        return float("nan")
    po = sum(1 for h, p in pairs if h == p) / n
    pe = 0.0
    for c in (-1, 0, 1):
        pe += (sum(1 for h, _ in pairs if h == c) / n) * (sum(1 for _, p in pairs if p == c) / n)
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")


def prf(g, p):
    tp, fp, fn = len(g & p), len(p - g), len(g - p)
    P = tp / (tp + fp) if tp + fp else float("nan")
    R = tp / (tp + fn) if tp + fn else float("nan")
    F = 2 * P * R / (P + R) if (tp + fp) and (tp + fn) and (P + R) else 0.0
    return tp, fp, fn, P, R, F


def eval_one(path, gold, keep_cells, subset):
    preds = load_preds(path)
    rows, all_pairs = [], []
    for a in ASPECTS:
        g, p, pairs = set(), set(), []
        for it in gold:
            if a not in keep_cells[it["id"]]:
                continue
            pred = preds.get(it["id"])
            if pred is None:
                continue
            hv, pv = it["labels"][a], pred.get(a, 0)
            if hv != 0:
                g.add(it["id"])
            if pv != 0:
                p.add(it["id"])
            pairs.append((hv, pv))
        tp, fp, fn, P, R, F = prf(g, p)
        rows.append((a, len(g), len(p), tp, fp, fn, P, R, F, kappa(pairs)))
        all_pairs.extend(pairs)
    if not all_pairs:
        return None
    fs = [r[8] for r in rows if r[8] == r[8]]
    macro_f = sum(fs) / len(fs) if fs else float("nan")
    macro_k = kappa(all_pairs)
    nz = sum(1 for h, _ in all_pairs if h != 0) / len(all_pairs)
    nz_p = sum(1 for _, p in all_pairs if p != 0) / len(all_pairs)
    name = os.path.basename(path)[5:-6].replace("_en", "")
    return {"model": name, "subset": subset, "n_obj": len({i for i in preds} & {g["id"] for g in gold}),
            "n_cell": len(all_pairs), "macro_f1": macro_f, "kappa": macro_k,
            "human_nz": nz * 100, "pred_nz": nz_p * 100, "rows": rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subset", default="both", choices=["full", "agree", "both"])
    ap.add_argument("--model")
    args = ap.parse_args()
    gold = load_gold()
    am = agree_map()
    keep_full = {g["id"]: set(ASPECTS) for g in gold}
    keep_agree = {}
    for g in gold:
        k = norm(g["text"])
        keep_agree[g["id"]] = am.get(k, set(ASPECTS)) if am else set(ASPECTS)
    files = sorted(glob.glob(os.path.join(PRED_DIR, "pred_*_en.jsonl")))
    if args.model:
        files = [p for p in files if os.path.basename(p)[5:-6] == args.model]
    if not files:
        print("没有 *_en.jsonl 预测文件。")
        return
    subsets = ["full", "agree"] if args.subset == "both" else [args.subset]
    out_csv = os.path.join(BASE, "英文评测_逐方面.csv")
    lines = ["模型,口径,方面,名称,人判正,模型正,TP,FP,FN,precision,recall,F1,kappa"]
    for sub in subsets:
        keep = keep_full if sub == "full" else keep_agree
        print("\n================ 口径 %s ================" % sub)
        for p in files:
            r = eval_one(p, gold, keep, sub)
            if not r:
                continue
            print("\n模型 %s   对照格 %d" % (r["model"], r["n_cell"]))
            print("  方面  名称            人判正  模型正  TP  FP  FN     P     R     F1    κ")
            for x in r["rows"]:
                def f(v):
                    return "  nan" if v != v else "%.3f" % v
                print("  %-4s  %-12s %5d %6d %4d %3d %3d  %s %s %s  %s"
                      % (x[0], NAME[x[0]], x[1], x[2], x[3], x[4], x[5], f(x[6]), f(x[7]), f(x[8]), f(x[9])))
                lines.append("%s,%s,%s,%s,%d,%d,%d,%d,%d,%.4f,%.4f,%.4f,%.4f"
                             % (r["model"], sub, x[0], NAME[x[0]], x[1], x[2], x[3], x[4], x[5], x[6], x[7], x[8], x[9]))
            print("  宏平均 F1 = %.4f   池化 κ = %.4f   人工非零率 %.2f%%  模型非零率 %.2f%%"
                  % (r["macro_f1"], r["kappa"], r["human_nz"], r["pred_nz"]))
            lines.append("%s,%s,ALL,宏平均,0,0,0,0,0,%.4f,%.4f,%.4f,%.4f"
                         % (r["model"], sub, r["macro_f1"], r["macro_f1"], r["macro_f1"], r["kappa"]))
    with open(out_csv, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(lines) + "\n")
    print("\n逐方面明细 → %s" % os.path.basename(out_csv))


if __name__ == "__main__":
    main()