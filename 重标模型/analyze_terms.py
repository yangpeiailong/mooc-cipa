# -*- coding: utf-8 -*-
"""纵向“改进响应性”：用开课轮次看被诊断为偏低的方面有没有在后几轮改善。

数据：corpus_v01.jsonl 的 term 字段（第N次开课）+ pred_deepseek_deepseek-flash.jsonl 逐条标注
输出：纵向_轮次绩效.csv、纵向_响应性汇总.md
"""
import collections
import csv
import io
import json
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
ASP = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E1", "E2"]
NAME = {"A2": "内容逻辑性", "A3": "覆盖深", "A5": "实用性", "A6": "吸引力", "B2": "资源易用",
        "C2": "作业反馈", "D1": "教学有效", "D2": "创新适配", "E1": "教师专业", "E2": "责任投入"}


def main():
    term = {}
    course = {}
    with io.open(os.path.join(BASE, "corpus_v01.jsonl"), encoding="utf-8") as f:
        for line in f:
            o = json.loads(line)
            m = re.match(r"第(\d+)次开课", str(o.get("term") or ""))
            if m:
                term[o["id"]] = int(m.group(1))
                course[o["id"]] = o["course"]
    labels = {}
    with io.open(os.path.join(BASE, "preds", "pred_deepseek_deepseek-flash.jsonl"), encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("status") == "ok" and o.get("labels"):
                labels[o["id"]] = o["labels"]
    ids = [i for i in term if i in labels]
    print("可用评论 %d 条，课程 %d 门" % (len(ids), len({course[i] for i in ids})))

    rows = []
    for c in sorted({course[i] for i in ids}):
        cids = [i for i in ids if course[i] == c]
        terms = sorted({term[i] for i in cids})
        if len(terms) < 6:
            continue
        cut = len(terms) // 3
        early = set(terms[:cut])
        late = set(terms[-cut:])
        for a in ASP:
            def agg(sel):
                p = n = t = 0
                for i in cids:
                    if term[i] not in sel:
                        continue
                    t += 1
                    v = labels[i].get(a, 0)
                    if v > 0:
                        p += 1
                    elif v < 0:
                        n += 1
                return p, n, t
            pe, ne, te = agg(early)
            pl, nl, tl = agg(late)
            if te < 30 or tl < 30:
                continue
            rows.append({"course": c, "aspect": a, "aspect_name": NAME[a],
                         "n_terms": len(terms), "n_early": te, "n_late": tl,
                         "perf_early": round(pe / (pe + ne), 3) if pe + ne >= 10 else "",
                         "perf_late": round(pl / (pl + nl), 3) if pl + nl >= 10 else "",
                         "mention_early": round((pe + ne) / te, 4), "mention_late": round((pl + nl) / tl, 4),
                         "n_pos_early": pe, "n_neg_early": ne, "n_pos_late": pl, "n_neg_late": nl,
                         "eligible": int(pe + ne >= 10 and pl + nl >= 10)})
    out = os.path.join(BASE, "纵向_轮次绩效.csv")
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    el = [r for r in rows if r["eligible"]]
    up = sum(1 for r in el if r["perf_late"] > r["perf_early"])
    flat = sum(1 for r in el if abs(r["perf_late"] - r["perf_early"]) < 0.02)
    print("可比 课程×方面 组合 %d 个（前后各 ≥30 条评论、且前后提及 ≥10）" % len(el))
    print("后期绩效高于前期：%d 个（%.1f%%）；变化 <0.02 视为持平：%d 个" % (up, 100 * up / max(1, len(el)), flat))
    low = [r for r in el if r["perf_late"] <= 0.5]
    print("后期仍低于 0.5 的组合：%d 个" % len(low))
    for r in sorted(el, key=lambda x: x["perf_late"] - x["perf_early"])[:5]:
        print("  下滑最多 %s %s %.3f→%.3f (n %d→%d)" % (r["course"], r["aspect"], r["perf_early"], r["perf_late"], r["n_early"], r["n_late"]))
    for r in sorted(el, key=lambda x: -(x["perf_late"] - x["perf_early"]))[:5]:
        print("  改善最多 %s %s %.3f→%.3f (n %d→%d)" % (r["course"], r["aspect"], r["perf_early"], r["perf_late"], r["n_early"], r["n_late"]))


if __name__ == "__main__":
    main()