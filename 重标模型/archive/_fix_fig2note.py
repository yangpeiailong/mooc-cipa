# -*- coding: utf-8 -*-
import docx

path = r"D:\BaiduSyncdisk\成都理工大学重要文件夹\2025论文\2cost importance performanc analysis\重构_v01\正文骨架_ESWA_v0.2.docx"
d = docx.Document(path)

old_head = "Fig.2 是新增项"
new_text = ("Fig.2 不是旧稿里的图件，而是把 Table 4 的成本—精度对照转成散点的一次转译：横轴每千条成本（对数），"
            "纵轴宏平均 F1，用形状区分“需标注”与“零样本”，这样“花 25 元买 0.008 个 F1”和“花 1 小时写词表省下全部标注”"
            "两句话可以一眼看出。四张图现已全部完成，本节只交代每张图承担的论证任务，不再逐条标注绘制状态。")

hit = 0
for p in d.paragraphs:
    if p.text.startswith(old_head):
        runs = p.runs
        runs[0].text = new_text
        for r in runs[1:]:
            r._element.getparent().remove(r._element)
        hit += 1

d.save(path)
print("replaced:", hit)
print([p.text[:60] for p in d.paragraphs if p.text.startswith("Fig.2 不是")])
