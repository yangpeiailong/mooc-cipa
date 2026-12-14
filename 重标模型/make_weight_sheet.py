# -*- coding: utf-8 -*-
"""生成给三位专家独立填写的成本权重打分表。

输出：成本权重专家打分表_v1.xlsx（说明页 + 打分页 + 汇总页模板）
"""
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "成本权重专家打分表_v1.xlsx")

ASPECTS = [
    ("A2", "内容逻辑性", "知识组织是否连贯、层次清楚、前后衔接合理", "一次性"),
    ("A3", "覆盖面与深度", "知识点覆盖是否完整、是否有足够深度与纵深", "一次性"),
    ("A5", "内容实用性", "能否用于实践、案例与真实场景的对接程度", "一次性"),
    ("A6", "内容吸引力", "呈现方式是否生动、能否维持学习动机", "一次性"),
    ("B2", "资源易用性", "课件/视频/字幕/播放等资源是否好用、无障碍", "经常性"),
    ("C2", "作业设计与反馈", "作业题量与难度、批改与反馈的及时性和有效性", "经常性"),
    ("D1", "教学有效性", "讲授是否讲得清、讲得透，学习者能否真正学会", "一次性"),
    ("D2", "创新与适配", "内容是否与时俱进、是否适配不同学习者与场景", "一次性"),
    ("E1", "教师专业性", "学科功底与学术水平（本轮不参与成本排序，置空）", "—"),
    ("E2", "责任心与投入", "答疑、回复、教学投入的持续程度", "经常性"),
]

ANCHORS = [
    ("1", "仅调整表述/文案，不改内容结构", "2 人日"),
    ("2", "局部素材或流程调整（换几张图、改一个案例）", "5 人日"),
    ("3", "单个模块重做（一个章节的内容或一套作业）", "10 人日"),
    ("4", "多模块联动，需要部分重录或重新设计", "20 人日"),
    ("5", "全课级重构（整门课的内容体系或讲授方式）", "40 人日"),
]

HDR = PatternFill("solid", fgColor="1F4E79")
SUB = PatternFill("solid", fgColor="DDEBF7")
GREY = PatternFill("solid", fgColor="EFEFEF")
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def sheet_guide(wb):
    ws = wb.active
    ws.title = "填写说明"
    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 22
    ws.column_dimensions["C"].width = 46
    ws.column_dimensions["D"].width = 14

    ws["B2"] = "课程改进成本：方面权重专家打分表"
    ws["B2"].font = Font(size=14, bold=True, color="1F4E79")
    ws["B3"] = "用途：为 10 个课程属性估计“把它从一般水平提升到多数学习者满意”所需的改进工作量，用于成本维度的计算。"
    ws["B3"].font = Font(size=10, color="595959")

    ws["B5"] = "一、您需要做什么"
    ws["B5"].font = Font(bold=True, size=11)
    lines = [
        "1. 打开“打分表”页签，在“您的打分”列填入 1–5 的整数；如认为某个方面难以判断，可留空并在“理由”里说明。",
        "2. 请独立完成，不要与其他专家讨论，也不要以本表已有数值为参照（表中不提供参考值）。",
        "3. 判断对象是“该属性本身”的改进难度，不是它在本校/本课程中的重要程度。",
        "4. 填写姓名、单位、职称与日期，回传即可。",
    ]
    r = 6
    for t in lines:
        ws.cell(row=r, column=2, value=t).alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=4)
        ws.row_dimensions[r].height = 30
        r += 1

    ws.cell(row=12, column=2, value="二、打分锚点（1–5）").font = Font(bold=True, size=11)
    hr = 13
    for j, h in enumerate(["档位", "含义", "对应人日"], start=2):
        c = ws.cell(row=hr, column=j, value=h)
        c.fill = HDR
        c.font = Font(bold=True, color="FFFFFF")
        c.border = BOX
        c.alignment = Alignment(horizontal="center")
    for i, (lv, desc, days) in enumerate(ANCHORS, start=14):
        ws.cell(row=i, column=2, value=lv).alignment = Alignment(horizontal="center")
        ws.cell(row=i, column=3, value=desc).alignment = Alignment(wrap_text=True, vertical="center")
        ws.cell(row=i, column=4, value=days).alignment = Alignment(horizontal="center")
        for j in range(2, 5):
            ws.cell(row=i, column=j).border = BOX

    ws.cell(row=20, column=2, value="三、几点评分约定").font = Font(bold=True, size=11)
    notes = [
        "· 人日是“一位熟悉该课程的教师，独自完成该改进所需的工作量”，不含学生侧配合时间。",
        "· B2 资源易用性、C2 作业设计与反馈、E2 责任心与投入属于“经常性投入”，即使不重制也需要持续维护，请按其一轮维护的工作量打分。",
        "· E1 教师专业性反映的是教师个人学术水平，课程层面无法通过预算改进，本轮不参与成本排序，已置空。",
        "· 允许不同方面出现相同档位；如两个方面差别不足一档，取更接近的那一档即可。",
    ]
    r = 21
    for t in notes:
        ws.cell(row=r, column=2, value=t).alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=4)
        ws.row_dimensions[r].height = 28
        r += 1
    return ws


def sheet_score(wb):
    ws = wb.create_sheet("打分表")
    widths = {"A": 6, "B": 18, "C": 44, "D": 12, "E": 12, "F": 34}
    for k, v in widths.items():
        ws.column_dimensions[k].width = v

    ws["B2"] = "专家姓名："
    ws["D2"] = "单位/职称："
    ws["B3"] = "填写日期："
    ws["D3"] = "联系方式（选填）："
    for c in ["B2", "D2", "B3", "D3"]:
        ws[c].font = Font(bold=True)

    heads = ["序号", "属性", "判断要点", "您的打分", "档位", "理由（选填）"]
    hr = 5
    for j, h in enumerate(heads, start=1):
        c = ws.cell(row=hr, column=j, value=h)
        c.fill = HDR
        c.font = Font(bold=True, color="FFFFFF")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = BOX
    ws.row_dimensions[hr].height = 22

    dv = DataValidation(type="list", formula1='"1,2,3,4,5"', allow_blank=True, showDropDown=False)
    ws.add_data_validation(dv)

    for i, (code, name, desc, kind) in enumerate(ASPECTS, start=1):
        r = hr + i
        ws.cell(row=r, column=1, value=i).alignment = Alignment(horizontal="center")
        ws.cell(row=r, column=2, value="%s %s" % (code, name))
        ws.cell(row=r, column=3, value=desc).alignment = Alignment(wrap_text=True, vertical="center")
        cell = ws.cell(row=r, column=4)
        cell.alignment = Alignment(horizontal="center")
        if code == "E1":
            cell.value = None
            cell.fill = GREY
            ws.cell(row=r, column=5, value="置空").alignment = Alignment(horizontal="center")
            ws.cell(row=r, column=5).fill = GREY
            ws.cell(row=r, column=2).fill = GREY
        else:
            dv.add(cell)
            ws.cell(row=r, column=5, value="一次性" if kind == "一次性" else "经常性").alignment = Alignment(horizontal="center")
            ws.cell(row=r, column=5).font = Font(size=9, color="7F7F7F")
        for j in range(1, 7):
            ws.cell(row=r, column=j).border = BOX
        ws.row_dimensions[r].height = 34

    note_r = hr + len(ASPECTS) + 2
    ws.cell(row=note_r, column=2,
            value="说明：判断对象是“把该属性提升到多数学习者满意”所需的工作量；E1 教师专业性课程层面不可改进，已置空。").font = Font(size=9, color="7F7F7F")
    ws.merge_cells(start_row=note_r, start_column=2, end_row=note_r, end_column=6)
    ws.freeze_panes = "A6"
    return ws


def sheet_icc(wb):
    ws = wb.create_sheet("汇总（主持者用）")
    ws["B2"] = "三位专家回表后由主持者汇总；本页无需专家填写。"
    ws["B2"].font = Font(bold=True, color="C00000")
    heads = ["序号", "属性", "专家1", "专家2", "专家3", "均值", "极差", "建议权重"]
    for j, h in enumerate(heads, start=1):
        c = ws.cell(row=4, column=j, value=h)
        c.fill = HDR
        c.font = Font(bold=True, color="FFFFFF")
        c.alignment = Alignment(horizontal="center")
        c.border = BOX
    for i, (code, name, _, _) in enumerate(ASPECTS, start=1):
        r = 4 + i
        ws.cell(row=r, column=1, value=i).alignment = Alignment(horizontal="center")
        ws.cell(row=r, column=2, value="%s %s" % (code, name))
        for j in range(1, 9):
            ws.cell(row=r, column=j).border = BOX
    ws.column_dimensions["B"].width = 24
    return ws


def main():
    wb = Workbook()
    sheet_guide(wb)
    sheet_score(wb)
    sheet_icc(wb)
    wb.save(OUT)
    print("已生成 %s" % os.path.basename(OUT))


if __name__ == "__main__":
    main()