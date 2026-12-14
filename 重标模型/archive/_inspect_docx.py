# -*- coding: utf-8 -*-
"""查看取回的 DOCX 正文结构（段落/表格顺序），用于定位插入点。"""
import sys

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

path = sys.argv[1]
doc = Document(path)
body = doc.element.body
i_p = i_t = 0
for child in body.iterchildren():
    tag = child.tag.split('}')[-1]
    if tag == 'p':
        p = Paragraph(child, doc)
        print("P[%d] style=%-12s | %s" % (i_p, p.style.name, (p.text or '')[:70].replace('\n', ' ')))
        i_p += 1
    elif tag == 'tbl':
        t = Table(child, doc)
        print("TABLE[%d] rows=%d cols=%d | 首行: %s" % (i_t, len(t.rows), len(t.columns),
              " / ".join(c.text.strip() for c in t.rows[0].cells)))
        i_t += 1