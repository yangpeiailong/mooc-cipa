# -*- coding: utf-8 -*-
"""英文三人复标单：把 A/B 所有分歧格逐条列出，供第三人裁定。

对齐键用原文（两卷行序与 ID 不同，不能按 ID 对齐）。
输出：三方复标单_英文_v0.1.xlsx
"""
import os
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

BASE = os.path.dirname(os.path.abspath(__file__))
ASPECTS = [("A2", "内容逻辑性"), ("A3", "覆盖面与深度"), ("A5", "实用性"), ("A6", "吸引力"),
           ("B2", "资源易用性"), ("C2", "作业设计与反馈"), ("D1", "教学有效性"),
           ("D2", "创新与适配"), ("E1", "教师专业性"), ("E2", "责任心与投入")]
NAME = dict(ASPECTS)


def read(tag):
    ws = load_workbook(os.path.join(BASE, "标注单_%s_已填.xlsx" % tag), data_only=True)["标注单"]
    head = [str(c.value or "").strip() for c in ws[2]]
    cols = {h.split("\n")[0].strip(): i for i, h in enumerate(head, start=1) if h.split("\n")[0].strip() in NAME}
    ev_col = next((i for i, h in enumerate(head, start=1) if "证据" in h), None)
    nt_col = next((i for i, h in enumerate(head, start=1) if "备注" in h), None)
    out = {}
    for r in ws.iter_rows(min_row=3, values_only=True):
        sid = str(r[0] or "").strip()
        if not sid or sid.startswith("P"):
            continue
        key = " ".join(str(r[3] or "").split()).lower()
        rec = {"text": r[3], "course": r[1], "rating": r[2], "lab": {}, "ev": {}, "nt": {}}
        for a, i in cols.items():
            try:
                v = int(r[i - 1])
            except Exception:
                v = 0
            rec["lab"][a] = 1 if v > 0 else (-1 if v < 0 else 0)
            rec["ev"][a] = r[ev_col - 1] if ev_col else ""
        rec["note"] = r[nt_col - 1] if nt_col else ""
        out[key] = rec
    return out


HEAD_FILL = PatternFill("solid", fgColor="DDEBF7")
DIS_FILL = PatternFill("solid", fgColor="FFC7CE")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def main():
    A, B = read("A"), read("B")
    keys = [k for k in A if k in B]
    rows = []
    for k in keys:
        a, b = A[k], B[k]
        for code, cn in ASPECTS:
            if a["lab"][code] != b["lab"][code]:
                rows.append({"aspect": code, "cn": cn, "text": a["text"], "course": a["course"],
                             "rating": a["rating"], "A": a["lab"][code], "B": b["lab"][code],
                             "evA": a["ev"].get(code) or "", "evB": b["ev"].get(code) or "",
                             "noteA": a["note"] or "", "noteB": b["note"] or ""})
    order = {c: i for i, (c, _) in enumerate(ASPECTS)}
    rows.sort(key=lambda x: (order[x["aspect"]], str(x["course"])))

    wb = Workbook()
    ws = wb.active
    ws.title = "复标单"
    ws.cell(row=1, column=1, value="英文 Coursera 评论 · 三方面分歧复标单 v0.1").font = Font(bold=True, size=13)
    ws.cell(row=2, column=1, value="%d 格分歧（A/B 双标后），按方面分组。请只填“裁定”列：1 = 正面，-1 = 负面，0 = 未提及。" % len(rows))
    ws.cell(row=3, column=1, value="口径：以原文实际表达为准，不按多数派。A、B 谁都不必迁就，判你认为对的。证据引文可留空。")

    head = ["方面", "方面名称", "课程", "星级", "评论原文", "A 判定", "B 判定",
            "A 证据", "B 证据", "A 备注", "B 备注", "裁定", "裁定理由/备注"]
    for c, v in enumerate(head, start=1):
        cell = ws.cell(row=5, column=c, value=v)
        cell.font = Font(bold=True)
        cell.fill = HEAD_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER

    for i, r in enumerate(rows, start=6):
        vals = [r["aspect"], r["cn"], r["course"], r["rating"], r["text"], r["A"], r["B"],
                r["evA"], r["evB"], r["noteA"], r["noteB"], None, None]
        for c, v in enumerate(vals, start=1):
            cell = ws.cell(row=i, column=c, value=v)
            cell.border = BORDER
            if c in (5, 8, 9, 10, 11, 13):
                cell.alignment = Alignment(wrap_text=True, vertical="top")
            elif c in (6, 7):
                cell.alignment = Alignment(horizontal="center")
                if r["A"] != r["B"] and r["aspect"] in ("A6", "D2"):
                    cell.fill = DIS_FILL
            elif c == 12:
                cell.alignment = Alignment(horizontal="center")

    dv = DataValidation(type="list", formula1='"1,-1,0"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add("L6:L%d" % (5 + len(rows)))

    widths = {"A": 7, "B": 16, "C": 26, "D": 6, "E": 76, "F": 8, "G": 8, "H": 26, "I": 26, "J": 16, "K": 16, "L": 8, "M": 22}
    for k, v in widths.items():
        ws.column_dimensions[k].width = v
    ws.freeze_panes = "E6"

    ws2 = wb.create_sheet("按方面汇总")
    ws2.cell(row=1, column=1, value="方面").font = Font(bold=True)
    ws2.cell(row=1, column=2, value="分歧格数").font = Font(bold=True)
    ws2.cell(row=1, column=3, value="A 判非零").font = Font(bold=True)
    ws2.cell(row=1, column=4, value="B 判非零").font = Font(bold=True)
    for i, (code, cn) in enumerate(ASPECTS, start=2):
        sub = [r for r in rows if r["aspect"] == code]
        ws2.cell(row=i, column=1, value="%s %s" % (code, cn))
        ws2.cell(row=i, column=2, value=len(sub))
        ws2.cell(row=i, column=3, value=sum(1 for r in sub if r["A"] != 0))
        ws2.cell(row=i, column=4, value=sum(1 for r in sub if r["B"] != 0))
    for k, v in {"A": 20, "B": 10, "C": 12, "D": 12}.items():
        ws2.column_dimensions[k].width = v

    p = os.path.join(BASE, "三方复标单_英文_v0.1.xlsx")
    wb.save(p)
    print("分歧 %d 格，写入 %s" % (len(rows), os.path.basename(p)))
    from collections import Counter
    print(dict(sorted(Counter(r["aspect"] for r in rows).items(), key=lambda kv: -kv[1])))


if __name__ == "__main__":
    main()