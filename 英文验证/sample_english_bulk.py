# -*- coding: utf-8 -*-
"""英文课程级复现语料：取合格评论最多的前 K 门课，全部跑（不做抽样）。

清洗口径与 build_english_annotation.py 完全一致：
去重（小写去标点后比对）→ 英文占比 >0.55 且 ≥40 字符 → 星级 1–5。
输出：corpus_en_bulk.jsonl（id/text/course/rating）、英文课程池统计.csv
"""
import csv
import json
import os
import re
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = r"D:\BaiduSyncdisk\成都理工大学重要文件夹\2026年论文\MOOC_Coursera_English\results\prescreen_v02_all_ratings\prescreen_queue.csv"
K = 20


def norm(t):
    return re.sub(r"\s+", " ", (t or "")).strip()


def is_english(t):
    letters = sum(1 for ch in t if ch.isascii() and ch.isalpha())
    return letters / max(len(t), 1) > 0.55 and len(t) >= 40


def main():
    rows, seen = [], set()
    with open(SRC, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            t = norm(r["review_text"])
            if not is_english(t):
                continue
            key = re.sub(r"[^a-z0-9 ]", "", t.lower())
            if key in seen:
                continue
            seen.add(key)
            try:
                star = int(r["rating"])
            except Exception:
                continue
            if not 1 <= star <= 5:
                continue
            rows.append({"review_id": r["review_id"], "course": r["course_id"],
                         "rating": star, "text": t})
    cnt = Counter(x["course"] for x in rows)
    top = [c for c, _ in cnt.most_common(K)]
    keep = [x for x in rows if x["course"] in top]
    keep.sort(key=lambda x: (x["course"], x["review_id"]))
    out = os.path.join(BASE, "corpus_en_bulk.jsonl")
    with open(out, "w", encoding="utf-8") as f:
        for i, x in enumerate(keep, start=1):
            f.write(json.dumps({"id": "ENB%05d" % i, "text": x["text"],
                                "course": x["course"], "rating": x["rating"]},
                               ensure_ascii=False) + "\n")
    with open(os.path.join(BASE, "英文课程池统计.csv"), "w", encoding="utf-8-sig", newline="") as f:
        f.write("course,n_reviews,star1_2,star3,star4_5,median_len\n")
        for c in top:
            sub = [x for x in keep if x["course"] == c]
            ls = sorted(len(x["text"]) for x in sub)
            f.write("%s,%d,%d,%d,%d,%d\n" % (
                c, len(sub),
                sum(1 for x in sub if x["rating"] <= 2),
                sum(1 for x in sub if x["rating"] == 3),
                sum(1 for x in sub if x["rating"] >= 4),
                ls[len(ls) // 2]))
    print("合格池 %d 条 / %d 门课；取前 %d 门 → %d 条" % (len(rows), len(cnt), K, len(keep)))
    print("最大 %s %d 条，最小 %s %d 条" % (top[0], cnt[top[0]], top[-1], cnt[top[-1]]))


if __name__ == "__main__":
    main()