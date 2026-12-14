# -*- coding: utf-8 -*-
"""从 01_combined_real_reviews_ALL.csv 重建 31,501 条唯一评论语料（JSONL）。
规则与抽样阶段一致：duplicate_status=first → 去空/去空白后 <4 字 → 跨课程重复文本只留首条。
输出：corpus_v01.jsonl（每行一条，id/text/rating/course/term），并打印计数供核对。
"""
import csv, json, os, re, sys

SRC = r"D:\BaiduSyncdisk\成都理工大学重要文件夹\2026年论文\MOOC_Research\data\combined\v01\01_combined_real_reviews_ALL.csv"
OUT = r"D:\BaiduSyncdisk\成都理工大学重要文件夹\2025论文\2cost importance performanc analysis\重构_v01\重标模型\corpus_v01.jsonl"

os.makedirs(os.path.dirname(OUT), exist_ok=True)

n_raw = n_first = n_short = n_dup = 0
seen = set()
rows = []
with open(SRC, "r", encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        n_raw += 1
        if (r.get("duplicate_status") or "").strip() != "first":
            continue
        n_first += 1
        txt = (r.get("review_content") or "").strip()
        key = re.sub(r"\s", "", txt)          # 长度与去重都按“去空白后”的字符数判定
        if len(key) < 4:
            n_short += 1
            continue
        if key in seen:
            n_dup += 1
            continue
        seen.add(key)
        rows.append({
            "id": r["unified_id"],
            "text": txt,
            "rating": r.get("rating", ""),
            "course": r.get("course_name", ""),
            "term": r.get("course_term", ""),
        })

with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    for x in rows:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")

print("原始 %d → first %d → 去短 %d → 去重文本 %d → 保留 %d" % (n_raw, n_first, n_short, n_dup, len(rows)))
print("输出", OUT)
if len(rows) != 31501:
    print("警告：与抽样阶段的 31,501 不一致，请在正式跑之前确认口径", file=sys.stderr)