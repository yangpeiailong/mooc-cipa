# -*- coding: utf-8 -*-
"""把四张成图导出投稿用 300 dpi TIFF（LZW 压缩）+ 物理尺寸。"""
import os
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
JOBS = [
    ("Fig1_framework_v8.png", "Fig1_framework.tif", 7.2),
    ("Fig2_cost_accuracy.png", "Fig2_cost_accuracy.tif", 7.0),
    ("Fig4_aspect_profile.png", "Fig3_aspect_profile.tif", 7.2),
    ("Fig5_course_facets.png", "Fig4_course_facets.tif", 7.2),
]

for src, dst, width_in in JOBS:
    im = Image.open(os.path.join(BASE, src)).convert("RGB")
    px = int(round(width_in * 300))
    h = int(round(im.height * px / im.width))
    if im.width != px:
        im = im.resize((px, h), Image.LANCZOS)
    im.save(os.path.join(BASE, dst), format="TIFF",
            compression="tiff_lzw", dpi=(300, 300))
    print("%-28s %d x %d px  %.2f x %.2f in @300 dpi  %.0f KB"
          % (dst, im.width, im.height, im.width / 300, im.height / 300,
             os.path.getsize(os.path.join(BASE, dst)) / 1024))
