# -*- coding: utf-8 -*-
import docx, re

path = r"D:\BaiduSyncdisk\成都理工大学重要文件夹\2025论文\2cost importance performanc analysis\重构_v01\正文骨架_ESWA_v0.2.docx"
d = docx.Document(path)

pat = re.compile(r"\(d\)|\(e\)|\(j\)|\(k\)|Fig\.?\s*4|Fig\.?\s*3|秦勇|\(a\)|图\s*4")

print("=== paragraphs: total", len(d.paragraphs))
for i, p in enumerate(d.paragraphs):
    t = p.text
    if pat.search(t):
        print(f"[P{i}] <{p.style.name}> {t[:400]}")

print("=== tables:", len(d.tables))
for ti, tb in enumerate(d.tables):
    for ri, row in enumerate(tb.rows):
        cells = [c.text.strip() for c in row.cells]
        line = " || ".join(cells)
        if pat.search(line):
            print(f"[T{ti} R{ri}] {line[:400]}")
