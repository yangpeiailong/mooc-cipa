# -*- coding: utf-8 -*-
"""生成《重构稿正文骨架（ESWA 版 v0.1）》Word 文档。"""
import os

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "正文骨架_ESWA_v0.2.docx")

doc = Document()

# ---------- 页面 ----------
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
for s in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
    setattr(sec, s, Cm(2.5))


def set_font(run, cn="宋体", size=12, bold=False):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
    run._element.rPr.rFonts.set(qn("w:eastAsia"), cn)
    run.font.color.rgb = None


def title(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    r = p.add_run(text)
    set_font(r, "黑体", 18, True)
    p.style = doc.styles["Title"]
    for r in p.runs:
        set_font(r, "黑体", 18, True)


def h1(text):
    p = doc.add_heading(level=1)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_font(r, "黑体", 16, True)


def h2(text):
    p = doc.add_heading(level=2)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_font(r, "黑体", 14, True)


def body(text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = Pt(24)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    set_font(p.add_run(text), "宋体", 12)


def caption(text, before=4, after=4):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.0
    set_font(p.add_run(text), "宋体", 10.5)


def _border(el, edge, sz, color="000000"):
    tcPr = el
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.append(borders)
    b = OxmlElement("w:%s" % edge)
    b.set(qn("w:val"), "single")
    b.set(qn("w:sz"), str(sz))
    b.set(qn("w:color"), color)
    borders.append(b)


def three_line_table(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = True
    hdr = t.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    trPr.append(el)
    cs = OxmlElement("w:cantSplit")
    trPr.append(cs)
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        set_font(p.add_run(h), "宋体", 10.5, True)
        tcPr = cell._tc.get_or_add_tcPr()
        _border(tcPr, "top", 8)
        _border(tcPr, "bottom", 4)
    for row in rows:
        r = t.add_row()
        trPr = r._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        for i, v in enumerate(row):
            cell = r.cells[i]
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i == 0 or len(str(v)) <= 12 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            set_font(p.add_run(str(v)), "宋体", 10.5)
            _border(cell._tc.get_or_add_tcPr(), "bottom", 4 if row is rows[-1] else 0)
    # 末行下框线
    for cell in t.rows[-1].cells:
        tcPr = cell._tc.get_or_add_tcPr()
        for b in tcPr.findall(qn("w:tcBorders")):
            for e in b.findall(qn("w:bottom")):
                e.set(qn("w:val"), "single")
                e.set(qn("w:sz"), "8")
    return t


# ---------- 内容 ----------
title("重构稿正文骨架")
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(0)
p.paragraph_format.space_after = Pt(12)
set_font(p.add_run("目标期刊：Expert Systems with Applications（ESWA）　版本 v0.2（成本权重改为三位专家均值）"), "楷体", 12)

h1("1　写作定位")
body("本稿与旧稿不是同一篇论文的修补关系，而是换了论证对象：旧稿回答“哪些方面该改”，新稿回答“在证据不足、成本有限、评审会质疑标注的情况下，凭什么这样排序”。四道硬伤（标注无验证、成本为主观常数、绩效无不确定性与天花板效应、无增量证明）已在实证层面逐条补上，正文的任务是把这些补丁组织成一条可检验的方法链，而不是并列罗列。")

body("选择 ESWA 而非教育技术类期刊，理由有三：其一，本文的方法贡献集中在“带不确定性的服务质量诊断与优先级排序”，属于决策支持而非教学法研究；其二，成本—精度、跨语言稳健性、部分池化这三块证据，在方法类期刊被当作加分项，在教育类期刊容易被读成“与教学无关的技术细节”；其三，ESWA 对篇幅的容忍度更接近现有材料量，教育类期刊通常要求更长的实践情境叙述，而本文没有课程结构数据可用。")

body("若 ESWA 被拒，改投 Knowledge-Based Systems 只需按同一骨架压缩 15% 并强化决策规则的可推广性表述；若转向 Education and Information Technologies 或 Computers and Education: Artificial Intelligence，则 Introduction 与 Discussion 需整体重写为教育决策叙事，Results 基本可复用。因此本骨架先按 ESWA 写，是最省返工的顺序。")

h1("2　结构与篇幅分配")
body("按 ESWA 常规体例，正文（不含参考文献与附录）控制在 8,000～9,000 词。各节篇幅不在写作时平均分配，而按“证据密度”分配：Results 占三成以上，Method 逐项可复现，Introduction 只写到足以引出缺口。")

caption("表1　章节结构与篇幅分配")
three_line_table(
    ["章节", "建议词数", "承担的任务", "对应已有产物"],
    [["1 引言", "1,200", "从“评论数量被当作重要性”的常见做法切入，指出三重缺口", "旧稿问题清单、另一篇在投稿件的定位差异"],
     ["2 相关工作", "1,400", "IPA/CIPA 及其教育应用；评论文本方面挖掘；LLM 标注效度；改进成本建模", "方面体系_定义与文档 第 2 章"],
     ["3 研究设计", "2,000", "语料、方面体系、标注与验证、不确定性、成本模型、决策规则", "六个脚本与全部中间表"],
     ["4 结果", "2,600", "标注质量与成本—精度、方面分布、成本结构与敏感性、象限与可行动清单、跨语言稳健性", "Fig.1–Fig.4、Table 2–Table 7"],
     ["5 讨论", "1,000", "三维归纳、与“抱怨频次”路线的差别、管理含义", "10→3 映射表"],
     ["6 局限", "350", "单平台、无结构数据、E1 退出、负向稀疏", "纵向与结构抓取的失败记录"],
     ["7 结论", "250", "三条可复用结论，不重复摘要", "—"]],
)

h2("2.1　引言要立的靶子")
body("引言不写“慕课质量很重要”这类空转，直接立三个可被检验的靶子：第一，把评论条数当重要性，会把“课程规模大”误读成“问题严重”；第二，LLM 打标如果只报准确率不报与人工的一致性，任何下游排序都不可信；第三，IPA 类方法给出“该改什么”，却不回答“改得起吗、改了会不会更好”，因此不构成优先级。三个靶子分别对应本文的 attention 口径、金标验证与成本维度。")

h2("2.2　方法节的可复现要求")
body("方法节必须让审稿人能照着重跑：语料清洗口径（39,726 行原始数据如何得到 31,501 条）、方面体系的专家评定流程与 CVI 计算、标注模型的选择依据与人工金标的构造规则（含分歧处理）、Beta-二项部分池化的先验设定、成本函数的三项参数（方面固有强度、课程规模、情景倍数）及其取值理由。任何一处只给结论不给口径，都会在方法类期刊被要求补材料。")

body("其中成本函数的第一项最容易被打回，因为它若来自作者自拟就仍是主观常数。本文的处理是：方面固有强度由三位互不见面的专家独立打分（教学管理者、课程建设负责人、同学科一线教师，论文中匿名记为 E1–E3），取逐项均值作为强度值，报告组内相关系数 ICC(2,k) = 0.750（绝对一致性），并说明单人 ICC(2,1) 仅 0.500、三人平均才达到可接受水平，从而证明“三人取均值”不是形式，而是必要的。评审若追问分歧来源，口径是：三人排序高度一致，分歧集中在一位评分者整体偏严（其九项均分 2.78，另两位为 3.56 与 3.33），属评分尺度使用差异而非方面内涵理解差异；剔除该人后 ICC 升至 0.943，可作为佐证。")

body("强度值到人日的换算采用几何连续映射 workdays(w) = 2 × 20^((w−1)/4)，锚点 1→2、2→4.2、3→8.9、4→18.9、5→40 人日。这一处要在方法节写明理由：整数档会在中位数附近撞档（本文若取整数权重，有五个方面同时落在 20 人日），使课内“成本高于/低于中位”的切分退化，从而虚增可行动清单。连续映射规避该问题，同时让专家均值保留小数位的信息不至于被抹掉。")

h2("2.3　结果节的叙述顺序")
body("结果按“先证工具可信、再证结论可信、最后证结论可迁移”推进：先用标注质量与成本—精度确定测量工具站得住，再用成本结构与敏感性证明第三维不是摆设，然后给象限与可行动清单，最后用跨语言与轮次稳定性说明结论不是单一样本的偶然。这个顺序不要打乱，否则读者会在还没确认工具可信时就面对结论。")

h1("3　图表清单")
body("全文图表控制在 4 图 7 表以内。ESWA 审稿人对图表的要求是“每张图都要承担一个论证任务”，装饰性图表会被要求删除，因此旧稿的 10 张图合并为 4 张。")

caption("表2　图件清单")
three_line_table(
    ["编号", "内容", "承担的论证任务", "状态"],
    [["Fig.1", "研究框架流程：语料→方面体系→标注验证→成本→象限→清单", "让读者在 30 秒内看懂方法链", "待绘制（示意图）"],
     ["Fig.2", "成本—精度前沿：词典、微调模型与六个 LLM 的散点", "证明零样本 LLM 在标注稀缺下的性价比", "待绘制（数据齐备）"],
     ["Fig.3", "方面画像：工作量、关注度、绩效三栏", "暴露“低成本且低绩效”的 B2、C2", "已完成"],
     ["Fig.4", "课程级分面：9 个方面的成本—绩效散点", "给出 252 格的分布与显著偏低点", "已完成"]],
)

caption("表3　表格清单")
three_line_table(
    ["编号", "内容", "关键数字"],
    [["Table 1", "语料与样本描述（中英双语、评分分布）", "中文 31,501 条/28 门；英文 22,571 条/20 门"],
     ["Table 2", "定稿 10 个方面的定义、提及率与 CVI", "S-CVI/Ave = 0.9412；10 条承载 96.7% 提及量"],
     ["Table 3", "标注一致性（三分类 κ、极性 κ）与人工金标规模", "κ = 0.759、极性 κ = 0.9915、金标 1,170 条"],
     ["Table 4", "成本—精度对照（含词典与微调基线）", "LLM 0.741 / 词典 0.506 / BERT 0.419"],
     ["Table 5", "专家权重、成本三情景与参数敏感性（方差分解）", "ICC(2,k)=0.750；2,409–4,091 人日；方面 92.8%、规模 5.5%"],
     ["Table 6", "象限分布与显著性判定", "43 偏低 / 68 偏高 / 141 无差异；分半一致率 80.7%"],
     ["Table 7", "可行动清单（低成本·高关注·显著偏低）", "8 格，如有机化学 B2、工程力学 C2、高等数学（一）C2"]],
)

body("Fig.2 是新增项，也是唯一必须新画的图。做法是把成本—精度表转成散点：横轴每千条成本（对数），纵轴宏平均 F1，用形状区分“需标注”与“零样本”，这样“花 25 元买 0.008 个 F1”和“花 1 小时写词表省下全部标注”两句话可以一眼看出。")

h1("4　属性层的呈现方式")
body("10 个方面在 Results 中按单条呈现，不做归并；归并只发生在 Discussion，用三维归纳管理含义。这样处理的原因是：象限、成本与清单都是方面粒度的，若在 Results 就归并成三层，图与表的具体点位会失去对应关系，读者无法核对；而 Discussion 若仍停在 10 条，又会让管理含义显得零碎。")

caption("表4　10 个方面向三维的归并")
three_line_table(
    ["维度", "包含方面", "条数", "在该维度上说的一句话"],
    [["内容", "A2 内容逻辑性、A3 覆盖面与深度、A5 内容实用性、A6 内容吸引力", "4", "内容侧绩效普遍在 0.86 以上，不是当前优先级"],
     ["资源与作业", "B2 资源易用性、C2 作业设计与反馈", "2", "成本最低但绩效最低，是唯一“便宜且差”的区间"],
     ["教学与教师", "D1 教学有效性、D2 创新与适配、E2 责任心与投入", "3", "关注度最高、成本最高，改进需按学期排预算"]],
)

body("需要提醒一处口径：E1 教师专业性已退出成本排序，不进入上表。若审稿人追问“教师维度为何只有两条”，回答口径是“教师个人学术水平不属于课程层面可采购的改进项，本文把它排除在排序之外，但在方面体系中保留用于描述”。这句话要写进方法节，不能等到讨论再补。")

h1("5　写作顺序建议")
body("不建议从引言开始写。推荐顺序是：先写结果（此时数字都在手边，写完即知哪条论证缺图）→ 再写方法（把脚本口径翻译成文字）→ 然后写讨论（对照结果找含义）→ 最后写引言与摘要（此时才知道自己究竟证明了什么）。按这个顺序，引言通常只需两稿，反之往往要改五稿。")

body("每天写作前先跑一次一致性检查：正文提到的每个数字必须能在结果文件里找到出处，凡是没有出处的数字一律删掉或补跑。这一步在方法类期刊尤其重要，审稿人常拿正文数字与表格逐项对。")

h1("6　待确认事项")
body("以下四项需要在动笔前定下来，否则会在中途返工：第一，作者顺序与基金信息，涉及致谢与利益冲突声明；第二，是否公开代码、提示词与人工金标，若公开需准备数据可得性声明，若不公开要给出理由；第三，两位 CVI 专家抬头的姓名与日期已定不具名，全文统一写“三位课程建设与教学管理专家”，成本权重专家同样匿名为 E1–E3，需在伦理声明中说明匿名原因；第四，摘要与结论的数字以专家权重版为准（2,409–4,091 人日、可行动清单 8 格），旧单方权重结果只作敏感性分析，不进入正文主表。")

doc.save(OUT)
print("已生成", OUT)