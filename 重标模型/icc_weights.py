# -*- coding: utf-8 -*-
"""回收专家权重打分表，算 ICC(2,k) 与最终权重。

用法：
    python icc_weights.py                       # 自动读取本目录下 成本权重专家打分表_*已填*.xlsx
    python icc_weights.py a.xlsx b.xlsx c.xlsx  # 指定三个文件
输出：成本权重_专家汇总.csv、成本权重_ICC.txt
"""
import glob
import os
import sys

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
ASP = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E2"]
CUR = {"A2": 4, "A3": 5, "A5": 3, "A6": 3, "B2": 2, "C2": 4, "D1": 5, "D2": 4, "E2": 2}


def read_one(path):
    ws = openpyxl.load_workbook(path, data_only=True)["打分表"]
    out = {}
    for r in range(6, 16):
        name = ws.cell(row=r, column=2).value
        val = ws.cell(row=r, column=4).value
        if not name:
            continue
        code = str(name).split()[0]
        try:
            out[code] = float(val)
        except (TypeError, ValueError):
            continue
    return out


def icc_2k(mat):
    """mat: n(目标) x k(评分者)。ICC(2,k) 绝对一致性、平均测量。"""
    n, k = len(mat), len(mat[0])
    grand = sum(sum(row) for row in mat) / (n * k)
    msr = k * sum((sum(row) / k - grand) ** 2 for row in mat) / (n - 1)
    msc = n * sum((sum(mat[i][j] for i in range(n)) / n - grand) ** 2 for j in range(k)) / (k - 1)
    sse = sum((mat[i][j] - sum(mat[i]) / k - sum(mat[i2][j] for i2 in range(n)) / n + grand) ** 2
              for i in range(n) for j in range(k))
    mse = sse / ((n - 1) * (k - 1))
    if msr + (msc - mse) / n == 0:
        return float("nan")
    return (msr - mse) / (msr + (msc - mse) / n)


def kendall(a, b):
    n = len(a)
    s = 0
    for i in range(n):
        for j in range(i + 1, n):
            s += 1 if (a[i] - a[j]) * (b[i] - b[j]) > 0 else (-1 if (a[i] - a[j]) * (b[i] - b[j]) < 0 else 0)
    return 2 * s / (n * (n - 1))


def main():
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(BASE, "成本权重专家打分表_*已填*.xlsx")))
    if not files:
        print("没有找到已回的打分表（文件名需含“已填”，如 成本权重专家打分表_张老师_已填.xlsx）")
        print("模板：成本权重专家打分表_v1.xlsx")
        return
    data = [read_one(f) for f in files]
    print("回收 %d 份：%s" % (len(files), "；".join(os.path.basename(f) for f in files)))
    mat = [[d[a] for d in data] for a in ASP]
    lines = ["| 属性 | " + " | ".join("专家%d" % (i + 1) for i in range(len(data))) + " | 均值 | 极差 | 现用权重 |",
             "|---|" + "---|" * len(data) + "---|---|---|"]
    for i, a in enumerate(ASP):
        row = mat[i]
        lines.append("| %s | %s | %.2f | %.2f | %d |" % (
            a, " | ".join("%.0f" % v for v in row), sum(row) / len(row), max(row) - min(row), CUR[a]))
    icc = icc_2k(mat)
    means = [sum(r) / len(r) for r in mat]
    tau = kendall(means, [CUR[a] for a in ASP])
    lines += ["", "ICC(2,k) = %.3f（%d 位评分者平均水平，绝对一致性）" % (icc, len(data)),
              "专家均值与现用权重的 Kendall τ = %.3f" % tau]
    txt = "\n".join(lines)
    print(txt)
    open(os.path.join(BASE, "成本权重_ICC.txt"), "w", encoding="utf-8").write(txt + "\n")

    import csv
    with open(os.path.join(BASE, "成本权重_专家汇总.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["aspect"] + ["expert%d" % (i + 1) for i in range(len(data))] + ["mean", "range", "current_w"])
        for i, a in enumerate(ASP):
            w.writerow([a] + ["%.0f" % v for v in mat[i]] + ["%.2f" % means[i],
                                                            "%.0f" % (max(mat[i]) - min(mat[i])), CUR[a]])
    print("\n已写入 成本权重_专家汇总.csv / 成本权重_ICC.txt")


if __name__ == "__main__":
    main()