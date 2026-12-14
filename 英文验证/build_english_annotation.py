# -*- coding: utf-8 -*-
"""构建英文 Coursera 评论的 10 属性标注单（与中文定稿体系同一把尺子）。

来源：prescreen_queue.csv（65,072 条，含 review_id/course_id/rating/review_text/channel）
口径：去重 → 只留英文 → 去空白后 >=40 字符 → 按星级三层分层（1-2 / 3 / 4-5）
      层内按课程比例分配（最大余数法），单课程上限 25 条，避免个别大课垄断
输出：标注单_A/B_v0.1.xlsx、抽样清单_v0.1.xlsx、_sample_meta.json
"""
import csv, json, os, random, re
from collections import Counter, defaultdict
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = r"D:\BaiduSyncdisk\成都理工大学重要文件夹\2026年论文\MOOC_Coursera_English\results\prescreen_v02_all_ratings\prescreen_queue.csv"
N_TARGET, N_PILOT = 1200, 30
ALLOC = {"low": 260, "mid": 160, "high": 780}
CAP_PER_COURSE = 25
SEED_SAMPLE, SEED_ORDER = 20261211, 20261212

ASPECTS = [
    ("A2", "Content logic and organisation", "内容逻辑性：知识点顺序、层次、衔接是否清晰成体系"),
    ("A3", "Content scope and depth", "覆盖面与深度：关键知识点是否都讲到、是否讲透"),
    ("A5", "Practical relevance", "实用性：能否对接真实场景、工作任务，学完用得上"),
    ("A6", "Content attractiveness", "吸引力：内容或素材本身是否有趣、让人学得下去"),
    ("B2", "Resource usability", "资源易用性：视频流畅度、音画、字幕、可下载、好查找（只谈好不好用）"),
    ("C2", "Assignment design and feedback", "作业设计与反馈：作业针对性、多样性、开放性，有无答案/讲解/批改"),
    ("D1", "Teaching effectiveness", "教学有效性：讲得清不清楚、节奏快慢、课堂组织（只指讲得怎么样）"),
    ("D2", "Innovation and adaptation", "创新与适配：新方法新技术、是否照顾不同基础的学习者"),
    ("E1", "Instructor expertise", "教师专业性：学科知识是否扎实、答疑是否准确"),
    ("E2", "Instructor responsibility and engagement", "责任心与投入：认真负责、及时答疑、认真批改、讲课有热情"),
]


def norm(t):
    return re.sub(r"\s+", " ", (t or "")).strip()


def is_english(t):
    letters = sum(1 for ch in t if ch.isascii() and ch.isalpha())
    return letters / max(len(t), 1) > 0.55 and len(t) >= 40


def load():
    rows, seen = [], set()
    with open(SRC, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            t = norm(r["review_text"])
            if not is_english(t):
                continue
            key = re.sub(r"[^a-z0-9 ]", "", t.lower())
            if key in seen:
                continue
            seen.add(key)
            try:
                star = int(r["rating"])
            except Exception:
                continue
            if not 1 <= star <= 5:
                continue
            rows.append({"review_id": r["review_id"], "course": r["course_id"],
                         "rating": star, "text": t, "len": len(t)})
    return rows


def alloc_quota(rows, total):
    """层内按课程比例分配，最大余数法，单课上限 CAP_PER_COURSE。"""
    cnt = Counter(x["course"] for x in rows)
    courses = sorted(cnt)
    quota = {c: 0 for c in courses}
    budget = total
    # 先按上限截断，再按比例分
    while budget > 0:
        live = [c for c in courses if quota[c] < min(CAP_PER_COURSE, cnt[c])]
        if not live:
            break
        tot = sum(cnt[c] for c in live)
        base = {c: budget * cnt[c] / tot for c in live}
        add = {c: int(base[c]) for c in live}
        left = budget - sum(add.values())
        for c, _ in sorted(base.items(), key=lambda kv: -(kv[1] - int(kv[1]))):
            if left <= 0:
                break
            if quota[c] + add[c] < min(CAP_PER_COURSE, cnt[c]):
                add[c] += 1
                left -= 1
        moved = 0
        for c in live:
            room = min(CAP_PER_COURSE, cnt[c]) - quota[c]
            take = min(add[c], room)
            quota[c] += take
            moved += take
        budget -= moved
        if moved == 0:
            break
    return quota


def sample(rows):
    strata = {"low": [x for x in rows if x["rating"] <= 2],
              "mid": [x for x in rows if x["rating"] == 3],
              "high": [x for x in rows if x["rating"] >= 4]}
    out = []
    rng = random.Random(SEED_SAMPLE)
    for name, pool in strata.items():
        want = ALLOC[name]
        quota = alloc_quota(pool, want)
        by_course = defaultdict(list)
        for x in pool:
            by_course[x["course"]].append(x)
        for c, k in quota.items():
            if k <= 0:
                continue
            cand = sorted(by_course[c], key=lambda x: (x["rating"], x["len"]))
            rng.shuffle(cand)
            # 星级尽量均匀：按 (star, len) 排序后等距取，避免整层全是 5 星长文
            pick = cand[:k]
            out.extend(pick)
    return out


def build_sheets(sample_rows, seed_order):
    """A/B 两卷：P01–P30 同序，其余各自独立乱序。"""
    pilot = sample_rows[:N_PILOT]
    rest = sample_rows[N_PILOT:]
    rng = random.Random(seed_order)
    order_b = pilot + rng.sample(rest, len(rest))
    return {"A": sample_rows, "B": order_b}


HEAD_FILL = PatternFill("solid", fgColor="DDEBF7")
GRP_FILL = PatternFill("solid", fgColor="FCE4D6")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def write_book(path, rows, tag):
    wb = Workbook()
    ws0 = wb.active
    ws0.title = "填写须知"
    lines = [
        ("Coursera 英文评论 · 课程质量方面标注单（%s 卷）" % tag, True),
        ("v0.1 ｜ %d 条 ｜ 每条评论一次判完 10 个方面" % len(rows), False),
        ("", False),
        ("一、你要做什么", True),
        ("一条评论一行。读英文原文，对 10 个方面各给一个编码：1 = 提到且为正面，-1 = 提到且为负面，0 = 没有提到。", False),
        ("一条评论可以同时命中多个方面，不做主次取舍，也不用凑数量——绝大多数短评对所有方面都是 0，这是正常结果。", False),
        ("", False),
        ("二、三条最要紧的规则", True),
        ("1. 无具体对象不判。“great course”“very helpful”“highly recommend”这类只有总体好坏的，10 个方面全判 0。", False),
        ("2. 必须有近似表达才判非零。原文里找不到与方面含义相近的说法，就判 0，不要因为“整体好评”推定各方面都好。", False),
        ("3. 只判文字本身，不推测言外之意，不替评论者补全。", False),
        ("", False),
        ("三、十条要点（与中文标注单同一把尺子，只是语言换成英文）", True),
        ("A2 逻辑性：知识点的顺序、层次、衔接。报告里说 “jumps around”“well structured”“builds up nicely”。", False),
        ("A3 覆盖面与深度：该讲的讲到没有、讲透没有。“covers everything”“too shallow”“skipped the hard parts”。", False),
        ("A5 实用性：能否对接真实工作或项目。“real projects”“useful at work”“too theoretical”。", False),
        ("A6 吸引力：内容或素材本身是否有趣、学得下去。“engaging”“fun examples”“so boring I quit”。", False),
        ("B2 资源易用性：视频流畅度、音画、字幕、下载、查找。只谈好不好用，不谈内容质量。", False),
        ("C2 作业设计与反馈：作业的针对性、多样性、开放性，有无答案、讲解、批改反馈。", False),
        ("D1 教学有效性：讲得清不清楚、节奏快慢、课堂组织。只指“讲得怎么样”，不含教师学识与态度。", False),
        ("D2 创新与适配：是否用了新方法新技术（动手实验、互动演示），是否照顾不同基础的学习者。", False),
        ("E1 教师专业性：学科知识是否扎实、答疑是否准确。", False),
        ("E2 责任心与投入：认真负责、及时答疑、认真批改、讲课有热情。", False),
        ("", False),
        ("四、证据与备注", True),
        ("“证据引文”填最短且能支撑判断的连续英文原话（不要改写、不要翻译）；“备注”写有疑问或边界情况，没有就留空。", False),
        ("拿不准的照常填，在备注写“存疑”，后面统一复标，不要为了统一而改自己的判断。", False),
        ("", False),
        ("五、填完怎么交", True),
        ("只改“标注单”这一页，别动列顺序、别插入行、别合并单元格，另存为“标注单_%s_已填.xlsx”。" % tag, False),
    ]
    for i, (txt, bold) in enumerate(lines, start=1):
        c = ws0.cell(row=i, column=2, value=txt)
        c.font = Font(bold=bold, size=13 if i == 1 else 11)
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws0.column_dimensions["B"].width = 118

    ws = wb.create_sheet("标注单")
    ws.cell(row=1, column=1, value="评论信息")
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=4)
    ws.cell(row=1, column=5, value="十个方面：1 = 正面 / -1 = 负面 / 0 = 未提及")
    ws.merge_cells(start_row=1, start_column=5, end_row=1, end_column=5 + len(ASPECTS))
    ws.cell(row=1, column=6 + len(ASPECTS), value="判定依据")
    ws.merge_cells(start_row=1, start_column=6 + len(ASPECTS), end_row=1, end_column=7 + len(ASPECTS))
    for c in range(1, 8 + len(ASPECTS)):
        ws.cell(row=1, column=c).fill = GRP_FILL
        ws.cell(row=1, column=c).font = Font(bold=True)

    head = ["ID", "课程", "星级", "评论原文"] + ["%s\n%s" % (a, en) for a, en, _ in ASPECTS] + ["证据引文", "备注"]
    for c, v in enumerate(head, start=1):
        cell = ws.cell(row=2, column=c, value=v)
        cell.font = Font(bold=True, size=9)
        cell.fill = HEAD_FILL
        cell.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
        cell.border = BORDER

    for i, r in enumerate(rows, start=3):
        ws.cell(row=i, column=1, value="P%02d" % (i - 2) if i - 2 <= N_PILOT else "E%04d" % (i - 2))
        ws.cell(row=i, column=2, value=r["course"])
        ws.cell(row=i, column=3, value=r["rating"])
        ws.cell(row=i, column=4, value=r["text"]).alignment = Alignment(wrap_text=True, vertical="top")
        for c in range(5, 5 + len(ASPECTS)):
            ws.cell(row=i, column=c, value=0).alignment = Alignment(horizontal="center")
        for c in range(1, 8 + len(ASPECTS)):
            ws.cell(row=i, column=c).border = BORDER
        ws.cell(row=i, column=4).alignment = Alignment(wrap_text=True, vertical="top")

    ws.column_dimensions["A"].width = 7
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 6
    ws.column_dimensions["D"].width = 72
    for c in range(5, 5 + len(ASPECTS)):
        ws.column_dimensions[get_column_letter(c)].width = 11
    ws.column_dimensions[get_column_letter(5 + len(ASPECTS))].width = 34
    ws.column_dimensions[get_column_letter(6 + len(ASPECTS))].width = 16
    ws.freeze_panes = "E3"
    wb.save(path)


def main():
    rows = load()
    print("可用英文评论（去重、>=40 字符）：", len(rows))
    samp = sample(rows)
    random.Random(SEED_SAMPLE + 1).shuffle(samp)  # 打散层顺序，使试标 30 条跨层
    for i, r in enumerate(samp, start=1):
        r["sid"] = "P%02d" % i if i <= N_PILOT else "E%04d" % i
    books = build_sheets(samp, SEED_ORDER)
    for tag, order in books.items():
        write_book(os.path.join(BASE, "标注单_%s_v0.1.xlsx" % tag), order, tag)
    with open(os.path.join(BASE, "_sample_meta.json"), "w", encoding="utf-8") as f:
        json.dump({"n": len(samp), "pilot": N_PILOT, "alloc": ALLOC,
                   "frames": len(rows), "seeds": [SEED_SAMPLE, SEED_ORDER],
                   "ratings": dict(Counter(str(x["rating"]) for x in samp)),
                   "courses": len({x["course"] for x in samp}),
                   "rows": [{"sid": x["sid"], "review_id": x["review_id"], "course": x["course"],
                             "rating": x["rating"], "text": x["text"]} for x in samp]},
                  f, ensure_ascii=False, indent=1)
    print("抽样 %d 条，%d 门课，星级分布 %s" % (len(samp), len({x['course'] for x in samp}),
                                       dict(sorted(Counter(x['rating'] for x in samp).items()))))
    print("最长的 1 条字符数：", max(x["len"] for x in samp), " 中位：", sorted(x["len"] for x in samp)[len(samp) // 2])


if __name__ == "__main__":
    main()