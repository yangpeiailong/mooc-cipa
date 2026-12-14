# -*- coding: utf-8 -*-
"""把模型预测与人工标注对照，算提及检测的 P/R/F1、三分类 κ、极性准确率。

人工真值口径：取两位标注者判定一致（A==B）的条目，剔除试标 P01–P30。
不一致条目已有三方裁定，但它们只覆盖 B3/D2/E3 三条，而这三条中的 B3、E3 已退出体系，
因此评测统一用“一致子集”，保证三个模型面对同一把尺子。

用法：
    python eval_vs_human.py                 # 评估 preds 下所有模型
    python eval_vs_human.py --model qwen_qwen-flash
"""
import argparse
import csv
import glob
import json
import os
import re

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
HUMAN = os.path.join(BASE, "human")
PRED_DIR = os.path.join(BASE, "preds")
ASPECTS = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E1", "E2"]
NAME = {"A2": "内容逻辑性", "A3": "覆盖面与深度", "A5": "内容实用性", "A6": "内容吸引力",
        "B2": "资源易用性", "C2": "作业设计与反馈", "D1": "教学有效性",
        "D2": "创新与适配", "E1": "教师专业性", "E2": "责任心与投入"}


def parse(v):
    s = str(v).strip() if v is not None else ""
    return {"1": 1, "1.0": 1, "-1": -1, "-1.0": -1, "0": 0, "0.0": 0}.get(s)


def read_sheet(path):
    ws = openpyxl.load_workbook(path, data_only=True)["标注单"]
    cmap = {}
    for j in range(6, 40):
        v = ws.cell(row=2, column=j).value
        if not v:
            continue
        m = re.match(r"([A-E]\d)", str(v).strip())
        if m:
            cmap[m.group(1)] = j
    rec = {}
    for r in range(3, ws.max_row + 1):
        rid = ws.cell(row=r, column=1).value
        if not rid:
            continue
        rid = str(rid).strip()
        if re.match(r"^P\d+$", rid):
            continue
        rec[rid] = {a: parse(ws.cell(row=r, column=cmap[a]).value) for a in ASPECTS if a in cmap}
    return rec


def load_id_map():
    """样本号 → 语料 id（由 export_ids.py 生成，靠原文逐字比对建立）。"""
    m = {}
    p = os.path.join(HUMAN, "id_map.csv")
    if not os.path.exists(p):
        print("缺少 human/id_map.csv，先运行 export_ids.py")
        return m
    with open(p, "r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            m[r["sample_id"]] = r["corpus_id"]
    return m


def human_gold():
    idmap = load_id_map()
    A = read_sheet(os.path.join(HUMAN, "标注单_A_已填.xlsx"))
    B = read_sheet(os.path.join(HUMAN, "标注单_B_已填.xlsx"))
    gold = {}
    for i in set(A) & set(B):
        cid = idmap.get(i)
        if not cid:
            continue
        agree = {a: A[i][a] for a in ASPECTS if A[i].get(a) is not None and A[i][a] == B[i].get(a)}
        if agree:
            gold[cid] = agree
    return gold


def kappa(pairs_ab):
    """三分类 Cohen's κ。pairs_ab = [(human, pred)]"""
    n = len(pairs_ab)
    if n == 0:
        return float("nan")
    cats = [-1, 0, 1]
    po = sum(1 for h, p in pairs_ab if h == p) / n
    pe = 0.0
    for c in cats:
        ph = sum(1 for h, _ in pairs_ab if h == c) / n
        pp = sum(1 for _, p in pairs_ab if p == c) / n
        pe += ph * pp
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")


def prf(gold_set, pred_set):
    tp = len(gold_set & pred_set)
    fp = len(pred_set - gold_set)
    fn = len(gold_set - pred_set)
    p = tp / (tp + fp) if tp + fp else float("nan")
    r = tp / (tp + fn) if tp + fn else float("nan")
    f = 2 * p * r / (p + r) if (tp + fp) and (tp + fn) and (p + r) else 0.0
    return tp, fp, fn, p, r, f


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


def eval_one(path, gold):
    preds = load_preds(path)
    ids = [i for i in preds if i in gold]
    print("\n模型 %s   与人工重合 %d 条（人工一致子集 %d 条）"
          % (os.path.basename(path)[5:-6], len(ids), len(gold)))
    if not ids:
        print("  还没有可与人工对照的预测，先把 1,170 条人工样本跑一遍。")
        return
    rows = []
    all_pairs = []
    for a in ASPECTS:
        g = {i for i in ids if gold[i].get(a, 0) != 0}
        p = {i for i in ids if preds[i].get(a, 0) != 0}
        tp, fp, fn, P, R, F = prf(g, p)
        pairs = [(gold[i][a], preds[i].get(a, 0)) for i in ids if a in gold[i]]
        k = kappa(pairs)
        all_pairs.extend(pairs)
        rows.append((a, NAME[a], len(g), len(p), tp, fp, fn, P, R, F, k))
    print("  方面  名称            人判正  模型正  TP  FP  FN     P     R     F1    κ")
    for r in rows:
        print("  %-4s  %-12s %5d %6d %4d %3d %3d  %.3f %.3f %.3f  %.3f"
              % (r[0], r[1], r[2], r[3], r[4], r[5], r[6],
                 r[7] if r[7] == r[7] else float("nan"),
                 r[8] if r[8] == r[8] else float("nan"),
                 r[9], r[10] if r[10] == r[10] else float("nan")))
    fs = [r[9] for r in rows if r[9] == r[9]]
    macro_f = sum(fs) / len(fs) if fs else float("nan")
    macro_k = kappa(all_pairs)
    nz = sum(1 for h, _ in all_pairs if h != 0) / max(1, len(all_pairs))
    nz_p = sum(1 for _, p in all_pairs if p != 0) / max(1, len(all_pairs))
    print("  宏平均 F1 = %.4f   池化 κ = %.4f   人工非零率 %.2f%%  模型非零率 %.2f%%"
          % (macro_f, macro_k, nz * 100, nz_p * 100))
    out_csv = os.path.join(BASE, "精度_%s.csv" % os.path.basename(path)[5:-6])
    with open(out_csv, "w", encoding="utf-8-sig", newline="") as f:
        f.write("方面,名称,人判正,模型正,TP,FP,FN,precision,recall,F1,kappa\n")
        for r in rows:
            f.write("%s,%s,%d,%d,%d,%d,%d,%.4f,%.4f,%.4f,%.4f\n"
                    % (r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10]))
    print("  明细已写入 %s" % os.path.basename(out_csv))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", help="只评某个结果文件里的模型（文件名去掉 pred_ 与 .jsonl）")
    ap.add_argument("--ids-file", help="只在这些 id 上评（公平对比集，如 pilot200.txt）")
    args = ap.parse_args()
    gold = human_gold()
    if args.ids_file:
        keep = {l.strip() for l in open(args.ids_file, encoding="utf-8") if l.strip()}
        gold = {k: v for k, v in gold.items() if k in keep}
        print("已按 %s 限定评测集" % os.path.basename(args.ids_file))
    print("人工一致子集：%d 条（已剔除试标）" % len(gold))
    files = sorted(glob.glob(os.path.join(PRED_DIR, "pred_*.jsonl")))
    if args.model:
        files = [p for p in files if os.path.basename(p)[5:-6] == args.model]
    if not files:
        print("preds 目录下没有结果文件。")
        return
    for p in files:
        eval_one(p, gold)


if __name__ == "__main__":
    main()