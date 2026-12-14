# -*- coding: utf-8 -*-
"""同步 正文骨架_ESWA_v0.2.docx：图件状态、四条图注、专家意见处理口径。"""
import copy
import docx
from docx.shared import Pt
from docx.text.paragraph import Paragraph

path = r"D:\BaiduSyncdisk\成都理工大学重要文件夹\2025论文\2cost importance performanc analysis\重构_v01\正文骨架_ESWA_v0.2.docx"
d = docx.Document(path)


def set_cell(cell, text):
    first = cell.paragraphs[0]
    for p in cell.paragraphs[1:]:
        p._element.getparent().remove(p._element)
    runs = first.runs
    if runs:
        runs[0].text = text
        for r in runs[1:]:
            r._element.getparent().remove(r._element)
    else:
        first.add_run(text)


# ---------- 1. 表2 图件清单 ----------
t = d.tables[1]
updates = {
    1: ("Fig.1", "研究框架流程：语料→方面体系→标注验证→成本→象限→清单",
        "让读者在 30 秒内看懂方法链", "已完成（v8，白底灰阶，无图内标题）"),
    2: ("Fig.2", "成本—精度前沿：六个零样本 LLM 散点 + 三条路线横条",
        "证明零样本 LLM 在标注稀缺下的性价比", "已完成（双面板 (a)(b)）"),
    3: ("Fig.3", "方面画像：工作量、关注度、绩效三栏横条",
        "暴露“低成本且低绩效”的 B2、C2", "已完成（单色，仅 B2/C2 深灰）"),
    4: ("Fig.4", "课程级 CIPA 地图：(a)–(i) 九个方面分面 + (j) 四象限决策 + (k) 关注度",
        "给出 252 格的象限归属、显著偏低点与可行动清单", "已完成（(j) 四角标 74/66/63/49）"),
}
for ri, vals in updates.items():
    for ci, v in enumerate(vals):
        set_cell(t.rows[ri].cells[ci], v)
for ci, v in enumerate(("编号", "内容", "承担的论证任务", "状态")):
    set_cell(t.rows[0].cells[ci], v)

# ---------- 2. 四条图注 ----------
anchor = next(p for p in d.paragraphs if p.text.startswith("Fig.2 是新增项"))

h = anchor.insert_paragraph_before("")
h.style = d.styles["Heading 2"]
h.add_run("3.1　四条图注（定稿，可直接搬入正文）")

note = anchor.insert_paragraph_before("")
note.style = d.styles["Normal"]
note.paragraph_format.space_before = Pt(6)
note.paragraph_format.space_after = Pt(6)
note.add_run("四条图注只写“这张图承担什么论证任务”，不复述正文数字。面板字母严格对应图上编号："
             "(a)–(i) 为九个方面的分面，(j) 为四象限决策面板，(k) 为关注度面板。"
             "图题与注释置于正文图下，图内不放标题，也不放总结横带。")

caps = [
 "Fig. 1. Research framework. Reviews are cleaned into an aspect-level design set; the aspect system is screened by content validity (CVI); labels come from a zero-shot model whose validity is established against a human gold standard; the cost layer converts expert-rated workload into person-days under three scenarios; the decision layer places each course–aspect cell in the cost–performance plane using a Beta-binomial posterior; the action layer returns a two-tier list and a budget schedule. No empirical result is shown at this level of the diagram.",
 "Fig. 2. Cost–accuracy frontier. (a) Macro-averaged F1 against monetary cost per thousand comments (log scale) for six zero-shot LLMs, with the offset annotated. (b) The three annotation routes on the same coordinates: fine-tuning needs a labelled set, a lexicon costs about one hour of writing, and zero-shot LLM labelling costs a few yuan per thousand comments.",
 "Fig. 3. Aspect profile. Three bars per aspect, sorted by cost: workload in person-days, attention as the weighted mention rate, and performance as the Beta posterior mean. B2 resource usability and C2 assignment and feedback are the only aspects that are simultaneously cheapest and worst performing.",
 "Fig. 4. Course-level CIPA map. (a)–(i) Cost against performance for each aspect; the horizontal dashed line is the aspect norm, the pooled posterior mean of that aspect over the 28 courses. (j) All 252 cells on relative axes (cost divided by the course median; performance minus the aspect norm); the two cuts define four quadrants whose cell counts are given at the corners, and the eight actionable cells are marked as Tier A (squares) and Tier B (triangles). (k) Attention against relative performance: cells to the right of the aspect median and below the norm are simultaneously salient and weak, i.e. the ones that enter the budget list. In (j) and (k) filled circles are significantly below the norm (P > 0.9), open circles carry no verdict; bubble area in (j) is attention.",
]
for c in caps:
    p = anchor.insert_paragraph_before("")
    p.style = d.styles["Normal"]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.add_run(c)

# ---------- 3. 专家意见处理口径（插在 6 待确认事项 段后） ----------
target = next(p for p in d.paragraphs if p.text.startswith("以下四项需要在动笔前定下来"))
new_el = copy.deepcopy(target._p)
target._p.addnext(new_el)
np = Paragraph(new_el, target._parent)
for r in list(np.runs):
    r._element.getparent().remove(r._element)
np.add_run("另记一条处理口径：CVI 阶段专家提出的修订意见，凡涉及方面内涵界定、边界重叠与措辞歧义的，"
           "已并入《方面体系_定义与文献支撑》定稿，不再在正文单列小节；其余属个人表述习惯或超出课程层面"
           "可改进范围的建议，只在方法节一句话交代“专家意见已并入定稿体系，未采纳项见附录”。")

d.save(path)
print("saved")
for p in d.paragraphs:
    if p.style.name.startswith("Heading") or p.text.startswith("Fig."):
        print(f"<{p.style.name}> {p.text[:110]}")
print("--- T1 ---")
for row in d.tables[1].rows:
    print(" || ".join(c.text for c in row.cells))
