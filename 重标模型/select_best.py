# -*- coding: utf-8 -*-
"""在人工金标准（1,170 条一致子集）上比较所有已跑模型，选出最优，写 best_model.json。

排序口径：先比宏平均 F1（10 个方面提及检测的 F1 平均），再比池化 κ。
理由：本研究下游是“每个方面算提及率与绩效”，漏检与误检同样致命，F1 比单纯 κ 更贴近用途。

用法：
    python select_best.py
之后：
    python label_models.py --run-best        # 只用冠军模型跑全量
"""
import glob
import json
import os
import time

from eval_vs_human import ASPECTS, kappa, load_preds, prf, human_gold

BASE = os.path.dirname(os.path.abspath(__file__))
PRED_DIR = os.path.join(BASE, "preds")
OUT_JSON = os.path.join(BASE, "best_model.json")
OUT_MD = os.path.join(BASE, "选模结果.md")


def score(path, gold):
    preds = load_preds(path)
    ids = [i for i in preds if i in gold]
    if not ids:
        return None
    rows = []
    all_pairs = []
    for a in ASPECTS:
        g = {i for i in ids if gold[i].get(a, 0) != 0}
        p = {i for i in ids if preds[i].get(a, 0) != 0}
        tp, fp, fn, P, R, F = prf(g, p)
        rows.append((a, g, p, tp, fp, fn, P, R, F))
        all_pairs.extend([(gold[i][a], preds[i].get(a, 0)) for i in ids if a in gold[i]])
    fs = [r[8] for r in rows if r[8] == r[8]]
    macro_f = sum(fs) / len(fs) if fs else 0.0
    macro_k = kappa(all_pairs)
    nz_h = sum(1 for h, _ in all_pairs if h != 0) / max(1, len(all_pairs))
    nz_p = sum(1 for _, p in all_pairs if p != 0) / max(1, len(all_pairs))
    return {"name": os.path.basename(path)[5:-6], "n": len(ids), "macro_f1": macro_f,
            "kappa": macro_k, "nz_human": nz_h, "nz_model": nz_p, "rows": rows}


def main():
    gold = human_gold()
    files = sorted(glob.glob(os.path.join(PRED_DIR, "pred_*.jsonl")))
    res = [s for s in (score(p, gold) for p in files) if s]
    if not res:
        print("没有可用结果。先跑人工样本：")
        print("  python label_models.py --run <provider:model,...> --ids-file ids_human1170.txt")
        return
    res.sort(key=lambda x: (-x["macro_f1"], -x["kappa"]))
    print("人工金标准 %d 条（两人一致子集，已剔除试标）\n" % len(gold))
    print("%-24s %6s %9s %9s %9s %9s" % ("模型", "覆盖", "宏F1", "池化κ", "人工非零", "模型非零"))
    print("-" * 74)
    for r in res:
        print("%-24s %6d %9.4f %9.4f %8.2f%% %8.2f%%"
              % (r["name"], r["n"], r["macro_f1"],
                 r["kappa"] if r["kappa"] == r["kappa"] else float("nan"),
                 r["nz_human"] * 100, r["nz_model"] * 100))

    best = res[0]
    if best["n"] < len(gold) * 0.95:
        print("\n注意：冠军 %s 只覆盖了 %d/%d 条，比较不完全公平。"
              % (best["name"], best["n"], len(gold)))
        print("建议先把候选模型的 1,170 条都跑完再选：")
        print("  python label_models.py --run <候选模型列表> --ids-file ids_human1170.txt")

    payload = {"run": best["name"].replace("_", ":", 1) if best["name"].count("_") else best["name"],
               "model": best["name"], "macro_f1": round(best["macro_f1"], 4),
               "kappa": round(best["kappa"], 4) if best["kappa"] == best["kappa"] else None,
               "n_eval": best["n"], "selected_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    # provider 名里可能含下划线（如 glm_glm-4-air），按已知前缀还原
    for p in ("qwen", "deepseek", "glm"):
        if best["name"].startswith(p + "_"):
            payload["run"] = p + ":" + best["name"][len(p) + 1:]
            break
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print("\n冠军：%s（宏F1 %.4f，κ %.4f）→ %s"
          % (payload["run"], best["macro_f1"],
             best["kappa"] if payload["kappa"] is not None else float("nan"),
             os.path.basename(OUT_JSON)))
    print("接着跑全量：python label_models.py --run-best")

    lines = ["# 模型选型结果", "",
             "候选模型在人工金标准（%d 条一致子集）上的表现，排序口径为宏平均 F1。" % len(gold), "",
             "| 模型 | 覆盖条数 | 宏平均 F1 | 池化 κ | 人工非零率 | 模型非零率 |",
             "| --- | --- | --- | --- | --- | --- |"]
    for r in res:
        lines.append("| %s | %d | %.4f | %.4f | %.2f%% | %.2f%% |"
                     % (r["name"], r["n"], r["macro_f1"],
                        r["kappa"] if r["kappa"] == r["kappa"] else float("nan"),
                        r["nz_human"] * 100, r["nz_model"] * 100))
    lines += ["", "选定：**%s**（%s）" % (payload["run"], payload["selected_at"]), "",
              "## 逐方面明细", ""]
    for r in res:
        lines.append("### %s" % r["name"])
        lines.append("")
        lines.append("| 方面 | 人判正 | 模型正 | TP | FP | FN | P | R | F1 |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for (a, g, p, tp, fp, fn, P, R, F) in r["rows"]:
            lines.append("| %s | %d | %d | %d | %d | %d | %.3f | %.3f | %.3f |"
                         % (a, len(g), len(p), tp, fp, fn, P, R, F))
        lines.append("")
    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print("明细表已写入 %s" % os.path.basename(OUT_MD))


if __name__ == "__main__":
    main()