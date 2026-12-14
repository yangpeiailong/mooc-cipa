# -*- coding: utf-8 -*-
"""把标注单里的样本号（P01/R0510…）映射回语料 id，导出两份文件：
  ids_human1170.txt   语料 id，一行一个，供 label_models.py --ids-file 使用
  human/id_map.csv    样本号,语料id 的对照，供 eval_vs_human.py 使用
映射依据：标注单“原文”列的文本与语料逐字比对（去空白后唯一）。
"""
import csv
import json
import os
import re

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(BASE, "corpus_v01.jsonl")
HUMAN = os.path.join(BASE, "human")


def norm(s):
    return re.sub(r"\s", "", str(s or "").strip())


def main():
    index = {}
    with open(CORPUS, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            o = json.loads(line)
            index[norm(o["text"])] = o["id"]
    print("语料索引 %d 条" % len(index))

    pairs = {}
    miss = []
    src_paths = [os.path.join(HUMAN, "标注单_A_已填.xlsx"), os.path.join(HUMAN, "标注单_B_已填.xlsx")]
    for p in src_paths:
        if not os.path.exists(p):
            continue
        ws = openpyxl.load_workbook(p, data_only=True)["标注单"]
        for r in range(3, ws.max_row + 1):
            sid = ws.cell(row=r, column=1).value
            txt = ws.cell(row=r, column=5).value
            if not sid:
                continue
            sid = str(sid).strip()
            if re.match(r"^P\d+$", sid):
                continue
            cid = index.get(norm(txt))
            if cid:
                pairs[sid] = cid
            else:
                miss.append(sid)

    print("匹配成功 %d 条，未匹配 %d 条" % (len(pairs), len(set(miss))))
    if miss:
        print("未匹配样本号示例：", sorted(set(miss))[:10])

    with open(os.path.join(HUMAN, "id_map.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sample_id", "corpus_id"])
        for sid in sorted(pairs):
            w.writerow([sid, pairs[sid]])

    cids = sorted(set(pairs.values()))
    with open(os.path.join(BASE, "ids_human1170.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(cids))
    print("导出 %d 个语料 id → ids_human1170.txt" % len(cids))


if __name__ == "__main__":
    main()