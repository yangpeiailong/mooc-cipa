# -*- coding: utf-8 -*-
"""从人工样本里固定抽 200 条作为公平对比集（固定种子，五个模型都跑这 200 条）。"""
import os, random
BASE = os.path.dirname(os.path.abspath(__file__))
ids = [l.strip() for l in open(os.path.join(BASE, "ids_human1170.txt"), encoding="utf-8") if l.strip()]
pick = sorted(random.Random(20261210).sample(ids, 200))
with open(os.path.join(BASE, "pilot200.txt"), "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(pick))
print("pilot200.txt：%d 条" % len(pick))