# -*- coding: utf-8 -*-
"""一键重建论文全部图件与关键数字（公开仓库版：只用已提交的课程级聚合表）。

依赖顺序：
  CIPA_课程级输入_中文.csv ──build_cost──> 成本_课程级_三情景.csv
        └──cost_sensitivity──> 敏感性结果（打印）
  CIPA_象限_课程级.csv ──make_action_list──> 可行动清单
        └──make_figures_v2──> Fig3_aspect_profile.png / Fig5_course_facets.png
  成本精度对照.csv ──make_fig2──> Fig2_cost_accuracy.png
  ──export_tiff──> 四张 300 dpi TIFF
  ──lock_numbers──> numbers.json（并与 config.EXPECTED 校验）

不包含需要原始语料与模型 API 的环节（prepare_corpus → label_models → select_best
→ build_cipa_input → cipa_quadrant），那一段需要申请数据后按 README 的 A 段运行。
"""
import os
import subprocess
import sys

BASE = os.path.dirname(os.path.abspath(__file__))

STEPS = [
    ("build_cost.py", "重建成本三情景"),
    ("cost_sensitivity.py", "成本方差分解与去规模检验"),
    ("make_action_list.py", "可行动清单与排预算"),
    ("make_figures_v2.py", "Fig.3 方面画像 + Fig.4 CIPA 地图"),
    ("make_fig2.py", "Fig.2 成本—精度前沿"),
    ("export_tiff.py", "导出 300 dpi TIFF"),
    ("lock_numbers.py", "数字锁定与校验"),
]


def main():
    for script, desc in STEPS:
        print("\n=== %s :: %s ===" % (script, desc))
        r = subprocess.run([sys.executable, os.path.join(BASE, script)],
                           cwd=BASE, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        out = (r.stdout or "").strip()
        err = (r.stderr or "").strip()
        if out:
            print(out)
        if r.returncode != 0:
            print("FAILED (rc=%d)" % r.returncode)
            if err:
                print(err)
            return r.returncode
        if err:
            print("[stderr]", err.splitlines()[-1])
    print("\nall steps done")


if __name__ == "__main__":
    raise SystemExit(main())
