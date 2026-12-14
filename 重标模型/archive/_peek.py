import openpyxl, glob, os
for f in ["成本权重专家打分表_v1_樊超_已填.xlsx","成本权重专家打分表_v1-cxl.xlsx","成本权重专家打分表_秦勇.xlsx"]:
    wb = openpyxl.load_workbook(f, data_only=True)
    print("=== ", f, wb.sheetnames)
    ws = wb["打分表"] if "打分表" in wb.sheetnames else wb[wb.sheetnames[0]]
    print("dims", ws.max_row, ws.max_column)
    for r in range(1, min(ws.max_row,20)+1):
        row = [ws.cell(row=r, column=c).value for c in range(1, min(ws.max_column,8)+1)]
        print(r, row)
