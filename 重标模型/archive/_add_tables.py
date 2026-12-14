# -*- coding: utf-8 -*-
"""在取回的骨架 DOCX 上：更新表3清单、追加表7（A/B 分级）与表8（排预算）两张初稿。"""
import copy
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

path = sys.argv[1]
doc = Document(path)


def set_cell(cell, text, bold=False, size=10.5):
    p = cell.paragraphs[0]
    for r in list(p.runs)[1:]:
        r._element.getparent().remove(r._element)
    if not p.runs:
        run = p.add_run("")
    run = p.runs[0]
    run.text = text
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER


def find_para(doc, prefix):
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    return None


def border(cell, edge, sz):
    tcPr = cell._tc.get_or_add_tcPr()
    bs = tcPr.find(qn("w:tcBorders"))
    if bs is None:
        bs = OxmlElement("w:tcBorders")
        tcPr.append(bs)
    b = OxmlElement("w:%s" % edge)
    b.set(qn("w:val"), "single")
    b.set(qn("w:sz"), str(sz))
    b.set(qn("w:color"), "000000")
    bs.append(b)


def add_caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(10.5)
    r._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")


def add_body(text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.first_line_indent = Pt(24)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)
    r._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")


def add_heading1(text):
    p = doc.add_heading(level=1)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(16)
    r.bold = True
    r._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "黑体")


def add_table(headers, rows):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = True
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        set_cell(c, h, bold=True)
        border(c, "top", 8)
        border(c, "bottom", 4)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            set_cell(cells[i], v)
            border(cells[i], "bottom", 8 if row is rows[-1] else 0)
    return t


# ---------- 1) 正文里“4 图 7 表”改为“4 图 8 表” ----------
p = find_para(doc, "全文图表控制在")
if p is not None:
    for r in p.runs:
        if "7 表" in r.text:
            r.text = r.text.replace("4 图 7 表", "4 图 8 表")

# ---------- 2) 表3 表格清单：改写 Table 7 行、追加 Table 8 行 ----------
tlist = None
for t in doc.tables:
    if t.rows[0].cells[0].text.strip() == "编号" and len(t.columns) == 3:
        tlist = t
        break
if tlist is not None:
    for row in tlist.rows:
        if row.cells[0].text.strip() == "Table 7":
            set_cell(row.cells[1], "可行动清单的两级划分（A 级硬缺口 / B 级相对落后）")
            set_cell(row.cells[2], "A 级 5 格、B 级 3 格")
    last = tlist.rows[-1]._tr
    new_tr = copy.deepcopy(last)
    for cell in new_tr.findall(qn("w:tc")):
        for p_ in cell.findall(qn("w:p")):
            for r_ in p_.findall(qn("w:r")):
                for t_ in r_.findall(qn("w:t")):
                    t_.text = ""
    last.addnext(new_tr)
    tail = tlist.rows[-1]
    set_cell(tail.cells[0], "Table 8")
    set_cell(tail.cells[1], "高成本·高关注·显著偏低项目（排预算用）")
    set_cell(tail.cells[2], "16 格，15–32 人日")

# ---------- 3) 追加第 7 节与两张表 ----------
add_heading1("7　附表：两张待补表的初稿")
add_body("这两张表接在表 6 之后直接进正文。表 7 把可行动清单拆成两级，先堵住“绩效 0.905 为什么算问题”这一问；表 8 列出同类中成本高、关注高、绩效显著偏低的项目，回答“剩下的什么时候做”。成本列为单次改进工作量（人日，基准情景），绩效为 Beta 后验均值，方括号内为 95% 区间，关注度为提及率。")

add_caption("表7　可行动清单的两级划分")
add_table(
    ["级别", "课程·方面", "关注度", "绩效 [95% CI]", "成本（人日）", "处置口径"],
    [["A 级", "有机化学·B2 资源易用性", "6.5%", "0.207 [0.090, 0.324]", "3.1", "立即整改，单次投入最低"],
     ["A 级", "生理学·B2 资源易用性", "7.2%", "0.291 [0.179, 0.402]", "3.3", "立即整改"],
     ["A 级", "工程力学·C2 作业设计与反馈", "2.5%", "0.267 [0.040, 0.495]", "4.8", "立即整改，区间偏宽须复核题量"],
     ["A 级", "高等数学（一）·C2 作业设计与反馈", "5.0%", "0.373 [0.218, 0.528]", "5.2", "立即整改"],
     ["A 级", "C语言程序设计(上)·C2 作业设计与反馈", "5.3%", "0.292 [0.171, 0.412]", "5.5", "立即整改"],
     ["B 级", "宏观经济学·A5 内容实用性", "5.4%", "0.786 [0.699, 0.874]", "9.8", "随案例与作业更新一并处理"],
     ["B 级", "摄影基础·A5 内容实用性", "12.6%", "0.905 [0.876, 0.933]", "11.6", "关注度高但差距小，常规迭代"],
     ["B 级", "细胞生物学·A2 内容逻辑性", "7.6%", "0.878 [0.828, 0.927]", "13.4", "常规迭代，可随章节重排处理"]],
)

add_body("分级判据要写进结果节，不能只给名单：A 级要求绩效后验均值低于 0.75，即过半评论为负面；B 级只要求显著低于该方面的一般水平。这样一句话就能回答为什么 0.905 也进了清单——它相对自身方面落后，但不是绝对意义上的失败，因此处置口径是“随常规迭代处理”，而不是“立项整改”。")

add_caption("表8　高成本·高关注·显著偏低项目（排预算用）")
add_table(
    ["课程·方面", "关注度", "绩效 [95% CI]", "成本（人日）"],
    [["中国古代文学·A6 内容吸引力", "6.2%", "0.884 [0.806, 0.962]", "14.9"],
     ["数据结构·D2 创新与适配", "4.6%", "0.678 [0.592, 0.765]", "17.8"],
     ["遗传学·D1 教学有效性", "31.7%", "0.879 [0.809, 0.949]", "18.2"],
     ["摄影基础·A6 内容吸引力", "6.7%", "0.930 [0.896, 0.964]", "19.1"],
     ["有机化学·A3 覆盖面与深度", "6.5%", "0.752 [0.634, 0.871]", "22.8"],
     ["高等数学（一）·D1 教学有效性", "13.5%", "0.873 [0.810, 0.935]", "23.2"],
     ["数据库原理及应用·D1 教学有效性", "20.2%", "0.913 [0.869, 0.956]", "23.3"],
     ["生理学·D1 教学有效性", "33.0%", "0.824 [0.780, 0.868]", "24.1"],
     ["大学物理（力学、振动与波动）·D1 教学有效性", "8.1%", "0.849 [0.781, 0.917]", "25.4"],
     ["宏观经济学·A3 覆盖面与深度", "13.4%", "0.553 [0.483, 0.623]", "26.6"],
     ["微观经济学·A3 覆盖面与深度", "8.5%", "0.747 [0.678, 0.817]", "27.6"],
     ["细胞生物学·A3 覆盖面与深度", "13.7%", "0.778 [0.728, 0.828]", "28.3"],
     ["数据结构·A3 覆盖面与深度", "7.7%", "0.777 [0.716, 0.837]", "29.4"],
     ["摄影基础·A3 覆盖面与深度", "14.4%", "0.588 [0.543, 0.633]", "31.4"],
     ["摄影基础·D1 教学有效性", "22.6%", "0.884 [0.861, 0.908]", "31.4"],
     ["大学英语Ⅱ·D1 教学有效性", "3.7%", "0.863 [0.806, 0.920]", "31.7"]],
)

add_body("表 8 在讨论节的用途是与表 7 拼成一条行动顺序：先做 3–6 人日的 B2 与 C2，再排 15–32 人日的 D1 与 A3。全表只有宏观经济学与摄影基础的 A3 两格低于 0.60，其余多为相对落后，这既解释了为什么“教学与教师”维度需要按学期排预算，也解释了纵向数据里改进响应性测不出来——评分集中在 5 星、绩效贴近上限，天花板效应在这些高绩效方面尤其明显。")

doc.save(path)
print("saved", path)