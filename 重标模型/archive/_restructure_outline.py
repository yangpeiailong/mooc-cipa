# -*- coding: utf-8 -*-
"""把骨架改成八节体例：3 方法（3.1–3.5）→ 4 实验设置（4.1–4.5）→ 5 结果（5.1–5.5）。"""
import copy
import docx
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

PATH = r"C:\Users\administered\AppData\Local\Doubao\User Data\Default\DoubaoStorage\Aida\doubao-office\ai-edit\cWUFOEYATFHCCxL3Sud0lCvOXKW-1797224289728-h7pdwka8bu8.docx"

d = docx.Document(PATH)
tbl = d.tables[0]

# 记录原表格正文单元格的字符格式，新增行沿用
_tmpl_rpr = None
for row in tbl.rows[1:]:
    for cell in row.cells:
        for p in cell.paragraphs:
            if p.runs:
                _tmpl_rpr = p.runs[0]._element.rPr
                break
        if _tmpl_rpr is not None:
            break
    if _tmpl_rpr is not None:
        break

for row in list(tbl.rows)[1:]:
    tbl._tbl.remove(row._tr)

ROWS = [
    ("1 引言", "1,200", "从“评论数量被当作重要性”切入，指出三重缺口：规模≠严重、未验证的标注、IPA 不回答成本", "旧稿问题清单、在投稿件的定位差异", False),
    ("2 相关工作", "1,200", "IPA/CIPA 及其教育应用；评论文本方面挖掘；LLM 标注效度；改进成本建模", "方面体系_定义与文献支撑 第 2 章", False),
    ("3 方法（只写定义、公式与阈值，不出现任何语料条数与结果）", "1,700", "把方法写成可复现的形式化描述，使第 4、5 节各归其位", "六个脚本的方法口径", False),
    ("　　3.1 问题形式化与记号", "300", "课程—方面单元、成本/绩效/关注度三个量的定义与符号表", "CIPA_课程级宽表.csv 字段", False),
    ("　　3.2 方面体系与内容效度筛选", "450", "26→17→10 的收敛准则、CVI 计算式、κ 与 F1 的接受门槛", "方面体系_定义与文献支撑_v0.2.docx 第 2 章", False),
    ("　　3.3 零样本标注函数与效度判据", "350", "提示结构、输出空间、以人工金标判定效度的判据", "label_models.py、select_best.py", False),
    ("　　3.4 成本模型", "400", "cost(c,a)=days(w_a)×s_c×θ 的构造、专家打分与 ICC、连续映射的理由", "build_cost.py、成本_权重来源.txt", False),
    ("　　3.5 后验估计与决策规则", "200", "Beta-二项矩估计先验、三态判定的 P>0.9/<0.1、四象限切点", "cipa_quadrant.py", False),
    ("4 实验设置（数据、基线、指标、参数；只描述材料，不下结论）", "1,100", "让审稿人知道用什么材料、和谁比、按什么口径算", "语料原始文件与评测脚本", False),
    ("　　4.1 数据与预处理", "400", "来源与抽取范围、清洗漏斗与规则、中英两侧的样本框", "corpus_v01.jsonl、prescreen_queue.csv", False),
    ("　　4.2 标注配置", "300", "12 个候选模型、1,170 条金标一致子集的构造、三分类与极性口径、仲裁规则", "preds\\、选模结果.md", False),
    ("　　4.3 基线", "150", "手写词典、bert-base-chinese 五折、加权变体", "baseline_lexicon.py、baseline_bert.py", False),
    ("　　4.4 评价指标", "150", "宏平均 F1、κ、区间半宽、象限一致率、敏感性口径", "一致性与精度汇总.xlsx", False),
    ("　　4.5 成本参数与三情景", "100", "三位专家打分、θ 的 0.7/1.0/1.3、复发性方面集合", "成本_权重_专家汇总.csv", False),
    ("5 结果（只写看到了什么，每个小节至少一个可进表的数字）", "2,200", "先证工具可信，再证结论可信，最后证结论可迁移", "Fig.1–Fig.4、Table 2–Table 8", False),
    ("　　5.1 测量效度与成本—精度", "500", "κ、模型比选、F1 与每千条成本、词典与 BERT 基线", "Table 3–Table 4、Fig.2", False),
    ("　　5.2 方面分布与提及结构", "400", "加权提及率、10 条承载 96.7% 提及量", "Table 2、Fig.3", False),
    ("　　5.3 成本结构与敏感性", "400", "92.8/5.5/1.8 的方差分解、换权重 τ=1.000、象限 77.8% 不变", "Table 5", False),
    ("　　5.4 象限与可行动清单", "600", "43/68/141 的三态判定、74/66/63/49 的象限格数、A 级 5 格与 B 级 3 格", "Table 6–Table 8、Fig.4", False),
    ("　　5.5 跨语言与轮次稳健性", "300", "ρ=0.661/0.758、首尾三分之一 ρ=0.70", "中英结构对照.md、纵向_轮次绩效.csv", False),
    ("6 讨论", "1,000", "三维归纳、与“抱怨频次”路线的差别、管理含义", "10→3 映射表", False),
    ("7 局限", "350", "单平台、无结构数据、E1 退出、负向稀疏", "纵向与结构抓取的失败记录", False),
    ("8 结论", "250", "三条可复用结论，不重复摘要", "—", False),
]

for rec in ROWS:
    c0, c1, c2, c3, _ = rec
    row = tbl.add_row()
    for ci, txt in enumerate((c0, c1, c2, c3)):
        cell = row.cells[ci]
        p = cell.paragraphs[0]
        run = p.add_run(txt)
        if _tmpl_rpr is not None:
            run._element.insert(0, copy.deepcopy(_tmpl_rpr))
        if ci == 0 and not c0.startswith("　"):
            run.bold = True

# ---------- 2.2 之后补一段：为什么单列第 4 节 ----------
anchor_23 = None
for p in d.paragraphs:
    if p.text.startswith("2.3"):
        anchor_23 = p
        break

new_p = anchor_23.insert_paragraph_before("")
new_p.style = d.styles["Normal"]
new_p.paragraph_format.space_before = Pt(6)
new_p.paragraph_format.space_after = Pt(6)
new_p.add_run("因此方法节只放定义、公式与阈值，不出现任何语料条数与结果。数据、基线、指标与参数单列第 4 节“实验设置”："
              "它是材料描述，既不属于方法也不属于发现，本领域期刊（如 IP&M 近年的实证论文）普遍如此切分——第 3 节写模型与公式，"
              "第 4 节交代数据与实验配置，第 5 节才报结果。这样处理还有一个附带好处：39,726→31,501 这类数字只出现一次，"
              "审稿人不会在方法节里读到“结果”而感到体例混乱。")

# ---------- 改 2.3 ----------
anchor_23.runs[0].text = "2.3　第 4 节与第 5 节的分工"
for r in anchor_23.runs[1:]:
    r._element.getparent().remove(r._element)

body_23 = None
for p in d.paragraphs:
    if p.text.startswith("结果按“先证工具可信"):
        body_23 = p
        break
if body_23 is not None:
    body_23.runs[0].text = ("第 4 节只描述材料与配置，不下判断：4.1 数据与预处理（来源、清洗漏斗与规则、中英样本框）、4.2 标注配置、"
                            "4.3 基线、4.4 指标、4.5 成本参数。第 5 节按“先证工具可信、再证结论可信、最后证结论可迁移”推进："
                            "5.1 测量效度与成本—精度，5.2 方面分布，5.3 成本结构与敏感性，5.4 象限与可行动清单，5.5 跨语言与轮次稳健性。"
                            "两条自检标准：每一小节至少有一个能进表的数字；凡是“我们选择这么做”的内容放第 4 节，"
                            "“这么做之后看到什么”放第 5 节。")
    for r in body_23.runs[1:]:
        r._element.getparent().remove(r._element)

# ---------- 新增第 8 节：5.1 正文草稿 ----------
h = d.add_paragraph("8　正文草稿（逐节累积）", style=d.styles["Heading 1"])
s = d.add_paragraph("5.1　Measurement validity and cost–accuracy", style=d.styles["Heading 2"])

PARAS = [
 "Any downstream prioritisation rests on the assumption that aspect mentions and polarities are measured rather than guessed. "
 "We therefore separate two questions that the earlier literature tends to conflate: whether human coders can apply the aspect "
 "scheme consistently, and whether a model can reproduce their judgements at a cost that makes corpus-scale labelling defensible.",

 "For the first question, two annotators independently coded the reviews under a codebook that fixes the boundary of each aspect "
 "and the polarity anchor. Agreement on the three-way decision (not mentioned / mentioned-neutral / mentioned with polarity) "
 "reached kappa = 0.759, and agreement on polarity conditional on a mention reached kappa = 0.9915, so the residual uncertainty "
 "lies almost entirely in whether an aspect is discussed at all rather than in how it is evaluated. Disagreements were adjudicated "
 "cell by cell, and the reviews surviving this procedure form the gold standard used throughout; per-aspect agreement is reported "
 "in Table 3. One diagnostic deserves emphasis because it is invisible in a pooled statistic: one annotator systematically "
 "over-assigned aspect B3 and under-assigned D2 relative to the other, and the two deviations partly cancel at the aggregate level. "
 "A pooled kappa above threshold is therefore necessary but not sufficient evidence of construct validity at the aspect level, and "
 "per-aspect agreement rather than the pooled value should be the screening criterion.",

 "For the second question, twelve Chinese-capable models, spanning three vendors, two model generations and both standard and "
 "reasoning variants, were compared on the gold standard. Macro-averaged F1 ranged from 0.42 to 0.74, and the ranking is not "
 "monotone in price. The selected model reached F1 = 0.7405 with a mean kappa of 0.82 at CNY 3.92 per thousand comments; the most "
 "expensive candidate in the set reached F1 = 0.7297 at CNY 24.58, that is 6.3 times the cost for 0.011 lower F1 (Fig. 2a). "
 "Enabling the reasoning mode of the same backbone lowered F1 from 0.7405 to 0.7204 at a higher unit price, so deliberation is not "
 "a substitute for an aspect-aligned prompt. The selected model then labelled the full corpus of 31,501 reviews with zero failed "
 "calls, which matters practically: a labelling route that needs manual repair at scale is not cheaper than the alternatives it is "
 "meant to replace.",

 "Two baselines bound the comparison from below and clarify what the labelling budget buys (Table 4, Fig. 2b). A hand-written "
 "keyword lexicon for the ten aspects, requiring about one hour of expert writing, reached F1 = 0.5062 (kappa = 0.476); a "
 "fine-tuned Chinese BERT trained on the same gold standard with five-fold cross-validation reached F1 = 0.4188 (kappa = 0.417), "
 "and a class-weighted variant intended to counter label sparsity performed worse still (0.3252) and was abandoned. The low "
 "absolute performance of the fine-tuned model is a property of the task rather than of the architecture: only about 5.5% of "
 "aspect cells are positive, so the model sees on the order of one hundred positive examples per aspect and collapses toward the "
 "majority class. This is the empirical justification for the zero-shot route adopted here, and a caution for studies that report "
 "high aspect-level accuracy on balanced benchmarks and then apply the model to skewed review streams.",
]
for t in PARAS:
    p = d.add_paragraph(t, style=d.styles["Normal"])
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)

d.save(PATH)
print("saved; rows =", len(tbl.rows))
