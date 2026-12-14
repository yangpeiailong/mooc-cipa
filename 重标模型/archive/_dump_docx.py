# -*- coding: utf-8 -*-
import docx

path = r"D:\BaiduSyncdisk\成都理工大学重要文件夹\2025论文\2cost importance performanc analysis\重构_v01\正文骨架_ESWA_v0.2.docx"
d = docx.Document(path)

for i, p in enumerate(d.paragraphs):
    if p.text.strip():
        print(f"[P{i}] <{p.style.name}> {p.text}")
print("\n=== TABLES ===")
for ti, tb in enumerate(d.tables):
    print(f"\n--- T{ti} ---")
    for ri, row in enumerate(tb.rows):
        print(f"R{ri}: " + " || ".join(c.text.strip() for c in row.cells))
