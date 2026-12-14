import collections
import io
import json
import re
from statistics import mean

ASP = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E2"]
term, course = {}, {}
for line in io.open("corpus_v01.jsonl", encoding="utf-8"):
    o = json.loads(line)
    m = re.match(r"第(\d+)次开课", str(o.get("term") or ""))
    if m:
        term[o["id"]] = int(m.group(1))
        course[o["id"]] = o["course"]
labels = {}
for line in io.open("preds/pred_deepseek_deepseek-flash.jsonl", encoding="utf-8", errors="replace"):
    line = line.strip()
    if not line:
        continue
    try:
        o = json.loads(line)
    except Exception:
        continue
    if o.get("status") == "ok" and o.get("labels"):
        labels[o["id"]] = o["labels"]


def spearman(x, y):
    n = len(x)
    rx = {i: r for r, i in enumerate(sorted(range(n), key=lambda i: x[i]))}
    ry = {i: r for r, i in enumerate(sorted(range(n), key=lambda i: y[i]))}
    mx = my = (n - 1) / 2
    num = sum((rx[i] - mx) * (ry[i] - my) for i in range(n))
    den = (sum((rx[i] - mx) ** 2 for i in range(n)) * sum((ry[i] - my) ** 2 for i in range(n))) ** 0.5
    return num / den if den else float("nan")


res = []
for c in sorted({course[i] for i in term if i in labels}):
    cids = [i for i in term if course[i] == c and i in labels]
    terms = sorted({term[i] for i in cids})
    if len(terms) < 6:
        continue
    cut = max(2, len(terms) // 3)
    early, late = set(terms[:cut]), set(terms[-cut:])
    vec = {}
    for sel, tag in [(early, "e"), (late, "l")]:
        sub = [i for i in cids if term[i] in sel]
        vec[tag] = [sum(1 for i in sub if labels[i].get(a, 0) != 0) / max(1, len(sub)) for a in ASP]
    rho = spearman(vec["e"], vec["l"])
    res.append((c, len(terms), len(cids), rho))
    print("%-16s 轮次%2d 评论%5d 提及结构秩相关 ρ=%.3f" % (c, len(terms), len(cids), rho))
print("\n平均 ρ=%.3f（%d 门课）" % (mean(r[3] for r in res), len(res)))