# -*- coding: utf-8 -*-
"""词典规则基线：用方面关键词表直接匹配，和 LLM 走完全相同的评测口径。

产出
  preds/pred_lexicon_rule.jsonl
  精度_lexicon_rule.csv
"""
import json
import os
import re

import eval_vs_human as E

BASE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(BASE, "corpus_v01.jsonl")

# 每方面的判定词表（粗粒度，刻意保持“规则可写”的水平，不针对测试集调参）
LEX = {
    "A2": ["逻辑", "条理", "思路", "层次", "结构清晰", "前后", "连贯", "顺畅", "讲得清楚", "清晰明了", "脉络"],
    "A3": ["全面", "覆盖", "深度", "深入", "系统", "详细", "丰富", "广度", "知识点", "细致", "详实", "干货", "内容多"],
    "A5": ["实用", "有用", "应用", "实践", "工作中", "实际", "落地", "用处", "操作", "案例", "用得上"],
    "A6": ["有趣", "生动", "吸引", "枯燥", "无聊", "幽默", "精彩", "有意思", "引人入胜", "喜欢", "爱听", "不困"],
    "B2": ["课件", "PPT", "ppt", "视频", "资料", "清晰度", "画质", "声音", "音频", "字幕", "卡顿", "播放", "下载", "讲义", "配套"],
    "C2": ["作业", "习题", "测验", "考试", "批改", "反馈", "练习", "题量", "评分", "互评", "讨论区", "作业量"],
    "D1": ["讲解", "讲得", "授课", "教学", "讲课", "教得", "讲透", "通俗易懂", "循循善诱", "板书", "上课", "讲授"],
    "D2": ["创新", "新颖", "前沿", "与时俱进", "更新", "适配", "结合", "时代", "新知识", "陈旧"],
    "E1": ["专业", "水平高", "学识", "功底", "权威", "造诣", "严谨", "学术"],
    "E2": ["负责", "认真", "耐心", "敬业", "用心", "答疑", "回复", "及时", "投入", "热情", "老师好"],
}
NEG = ["不", "没", "无", "差", "缺", "烂", "糟"]


def polarity(text, pos):
    """匹配位置前 3 字内出现否定词判为负面，否则正面。"""
    lo = max(0, pos - 3)
    return -1 if any(n in text[lo:pos] for n in NEG) else 1


def label(text):
    out = {}
    for a, words in LEX.items():
        hits = []
        for w in words:
            for m in re.finditer(re.escape(w), text):
                hits.append(m.start())
        if hits:
            scores = [polarity(text, p) for p in hits]
            out[a] = 1 if sum(scores) >= 0 else -1
    return out


def main():
    gold = E.human_gold()
    texts = {}
    with open(CORPUS, encoding="utf-8") as f:
        for line in f:
            o = json.loads(line)
            if o["id"] in gold:
                texts[o["id"]] = o["text"]
    out_path = os.path.join(BASE, "preds", "pred_lexicon_rule.jsonl")
    zero = {a: 0 for a in E.ASPECTS}
    with open(out_path, "w", encoding="utf-8") as f:
        for i, t in texts.items():
            lab = dict(zero)
            lab.update(label(t))
            f.write(json.dumps({"id": i, "status": "ok", "labels": lab}, ensure_ascii=False) + "\n")
    print("词典基线覆盖 %d 条，写入 %s" % (len(texts), os.path.basename(out_path)))
    E.eval_one(out_path, gold)


if __name__ == "__main__":
    main()