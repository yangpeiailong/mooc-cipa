# -*- coding: utf-8 -*-
"""论文《Cost–importance–performance analysis of MOOC courses》的统一常量表。

这些值在正文第 3 节（方法）逐项引用，也是复现四张图与全部表格的唯一口径。
注意：下游脚本目前各自持有同名常量（历史原因，冻结版不改逻辑），本文件是
论文与代码之间的对照表，并由 lock_numbers.py 校验输出与之一致。
"""

# ---------- 方面体系（26 → 17 → 10，定稿 9 条参与成本排序，E1 置空） ----------
ASPECTS = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E2"]
ALL_ASPECTS = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E1", "E2"]

NAME_EN = {
    "A2": "Content logic",
    "A3": "Coverage & depth",
    "A5": "Practical value",
    "A6": "Attractiveness",
    "B2": "Resource usability",
    "C2": "Assignment & feedback",
    "D1": "Teaching effectiveness",
    "D2": "Innovation & adaptation",
    "E1": "Teacher expertise",
    "E2": "Responsibility & engagement",
}

NAME_ZH = {
    "A2": "内容逻辑性", "A3": "覆盖面与深度", "A5": "内容实用性", "A6": "内容吸引力",
    "B2": "资源易用性", "C2": "作业设计与反馈", "D1": "教学有效性",
    "D2": "创新与适配", "E1": "教师专业性", "E2": "责任心与投入",
}

# ---------- 成本模型 ----------
# 三位专家（论文匿名 E1–E3）逐项打分的均值；E1 方面不在课程层面可改进，置 None
WEIGHTS = {
    "A2": 3.33, "A3": 4.33, "A5": 3.00, "A6": 3.67,
    "B2": 1.67, "C2": 2.33, "D1": 4.33, "D2": 3.67, "E2": 2.67,
    "E1": None,
}

# days(w) = 2 × 20^((w-1)/4)：1→2、2→4.2、3→8.9、4→18.9、5→40 人日
WORKDAY_BASE = 2.0
WORKDAY_RATIO = 20.0 ** 0.25

SCALE_ALPHA = 0.2          # s_c = (N_c / median N)^alpha
SCALE_CLIP = (0.75, 1.35)  # 裁剪区间，避免规模主导成本

THETA = {"low": 0.7, "base": 1.0, "high": 1.3}   # 只作用于一次性属性
RECURRING = {"B2", "C2", "E2"}                   # 经常性投入，不随 θ 变化

# ---------- 效度与判定阈值 ----------
KAPPA_MENTION_PER_ASPECT = 0.60
KAPPA_MENTION_POOLED = 0.65
KAPPA_POLARITY = 0.75
F1_MIN = 0.75
CI_HALF_WIDTH_MAX = 0.08
JACCARD_MIN = 0.60
MIN_CELL_N = 30

# Beta 先验矩估计：mu 裁剪区间与 kappa 上下界
PRIOR_MU_CLIP = (0.50, 0.98)
PRIOR_KAPPA_CLIP = (0.5, 200.0)
PRIOR_KAPPA_FALLBACK = 4.0

# 三态判定：P(本课低于该方面一般水平) 的阈值
P_LOW = 0.9
P_HIGH = 0.1

# ---------- 论文级关键数字（由 lock_numbers.py 从输出文件复算校验） ----------
EXPECTED = {
    "n_cells": 252,
    "n_courses": 28,
    "perf_low": 43,
    "perf_high": 68,
    "perf_none": 141,
    "quad_cheap_strong": 74,
    "quad_cheap_weak": 66,
    "quad_costly_strong": 63,
    "quad_costly_weak": 49,
    "tier_A": 5,
    "tier_B": 3,
}
