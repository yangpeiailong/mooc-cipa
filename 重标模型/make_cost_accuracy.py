# -*- coding: utf-8 -*-
"""成本—精度对照表：三种技术路线在同一个 1,170 条人工金标上的表现与代价。

口径与 eval_vs_human.py 完全一致（宏平均 F1 为提及检测、池化 κ 为三分类）。
"""
import csv
import glob
import io
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
PRICE = {  # 元 / 百万 token（2026-12 官方价，输入/输出）
    "deepseek_deepseek-flash": (2, 8),
    "deepseek_deepseek-v4-pro": (9, 27),
    "qwen_qwen3.8-max": (12, 36),
    "qwen_qwen4-max": (10, 30),
    "glm_glm-5.4": (8, 28),
    "glm_glm-5.3": (8, 28),
}
N_SAMPLE = 1170


def acc(path):
    rows = list(csv.DictReader(open(path.replace(".jsonl", "").replace("preds", "精度"), encoding="utf-8-sig")))
    fs = [float(r["F1"]) for r in rows if r["F1"] not in ("", "nan")]
    return sum(fs) / len(fs)


def tokens(path):
    tin = tout = 0
    n = 0
    with io.open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("status") != "ok":
                continue
            tin += o.get("tok_in", 0)
            tout += o.get("tok_out", 0)
            n += 1
    return tin, tout, n


def metric(tag):
    """直接用 pred_<tag>*.jsonl 与人工金标算宏平均 F1 与逐方面 κ 均值。"""
    import eval_vs_human as E
    path = os.path.join(BASE, "preds", "pred_%s.jsonl" % tag)
    if not os.path.exists(path):
        return None
    gold = E.human_gold()
    preds = E.load_preds(path)
    ids = [i for i in preds if i in gold]
    if not ids:
        return None
    fs, ks = [], []
    for a in E.ASPECTS:
        g = {i for i in ids if gold[i].get(a, 0) != 0}
        p = {i for i in ids if preds[i].get(a, 0) != 0}
        _, _, _, _, _, f = E.prf(g, p)
        fs.append(f)
        pairs = [(gold[i][a], preds[i].get(a, 0)) for i in ids if a in gold[i]]
        k = E.kappa(pairs)
        if k == k:
            ks.append(k)
    return sum(fs) / len(fs), (sum(ks) / len(ks) if ks else float("nan"))


def main():
    out = []
    # 词典
    m = metric("lexicon_rule")
    out.append({"route": "Lexicon rule", "model": "hand-written keyword dictionary",
                "labels_needed": 0, "annotation": "≈1 h expert to write 10 aspect lexicons",
                "unit_cost_cny_per_1k": 0.0, "macro_f1": round(m[0], 4), "mean_kappa": round(m[1], 4)})
    # 监督基线
    m = metric("bert_fair_cv")
    out.append({"route": "Fine-tuned PLM", "model": "bert-base-chinese (5-fold CV)",
                "labels_needed": N_SAMPLE, "annotation": "2 annotators × 1,200 reviews (11,700 cells)",
                "unit_cost_cny_per_1k": 0.0, "macro_f1": round(m[0], 4), "mean_kappa": round(m[1], 4)})
    # LLM，多模型
    for tag, (pin, pout) in PRICE.items():
        p = os.path.join(BASE, "preds", "pred_%s.jsonl" % tag)
        if not os.path.exists(p):
            continue
        m = metric(tag)
        if m is None:
            continue
        tin, tout, n = tokens(p)
        if not n:
            continue
        cost = (tin / 1e6 * pin + tout / 1e6 * pout) * (1000 / n)
        out.append({"route": "LLM zero-shot", "model": tag.replace("_", ":"),
                    "labels_needed": 0, "annotation": "prompt only (10 aspect definitions)",
                    "unit_cost_cny_per_1k": round(cost, 2),
                    "macro_f1": round(m[0], 4), "mean_kappa": round(m[1], 4)})
    out.sort(key=lambda r: -r["macro_f1"])
    p = os.path.join(BASE, "成本精度对照.csv")
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    md = ["| 路线 | 模型 | 需标注条数 | 每千条成本(元) | 宏平均 F1 | 平均 κ |", "|---|---|---|---|---|---|"]
    for r in out:
        md.append("| %s | %s | %d | %.2f | %.4f | %.4f |" % (r["route"], r["model"], r["labels_needed"],
                                                            r["unit_cost_cny_per_1k"], r["macro_f1"], r["mean_kappa"]))
    txt = "\n".join(md)
    open(os.path.join(BASE, "成本精度对照.md"), "w", encoding="utf-8").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()