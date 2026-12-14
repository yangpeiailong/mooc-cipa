# -*- coding: utf-8 -*-
"""抓取 28 门中文课程的课程结构（改进工作量输入）。

做法：用本机 Edge 无头模式 --dump-dom 渲染课程页（大纲是 JS 渲染的，直接 GET 拿不到），
再从 id="j-course-outline" 区块解析讲数、视频节数、单元测验数、PPT/阅读/案例数。
输出：课程结构_中文.csv
"""
import csv
import json
import os
import re
import subprocess
import tempfile

BASE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(BASE, "corpus_v01.jsonl")
OUT = os.path.join(BASE, "课程结构_中文.csv")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def course_ids():
    m = {}
    with open(CORPUS, encoding="utf-8") as f:
        for line in f:
            o = json.loads(line)
            c = o.get("course")
            hit = re.findall(r"([A-Za-z_]+-\d{5,})", o["id"])
            if c and hit:
                m.setdefault(c, hit[0].lstrip("_"))
    return m


def dump(url):
    fd, path = tempfile.mkstemp(suffix=".html")
    os.close(fd)
    with open(path, "w", encoding="utf-8") as f:
        subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--virtual-time-budget=8000",
                        "--dump-dom", url], stdout=f, stderr=subprocess.DEVNULL, timeout=90)
    with open(path, encoding="utf-8", errors="replace") as f:
        t = f.read()
    try:
        os.remove(path)
    except Exception:
        pass
    return t


def parse(t):
    m = re.search(r'id="j-course-outline".*?category-title', t, re.S)
    seg = re.sub(r"<[^>]+>", "\n", m.group(0) if m else t)
    lines = [x.strip() for x in seg.split("\n") if x.strip()]
    units = sum(1 for x in lines if re.match(r"^\d+\.\d+", x))
    weeks = len({re.match(r"^\d+\.(\d+)", x).group(0).split(".")[0]
                 for x in lines if re.match(r"^\d+\.\d+", x)})
    chapters = sum(1 for x in lines if re.match(r"^第[一二三四五六七八九十百]+[讲章]", x)
                   and "PPT" not in x and "测验" not in x and "课件" not in x)
    body = t
    hw = re.search(r"学时安排[：:]\s*([^\n<]{0,20})", body)
    rnd = re.search(r"第(\d+)次开课", body)
    return {"weeks": chapters or weeks, "units": units,
            "quizzes": sum(1 for x in lines if "测验" in x),
            "ppt": sum(1 for x in lines if "PPT" in x or "课件" in x),
            "readings": sum(1 for x in lines if "阅读" in x),
            "cases": sum(1 for x in lines if x.startswith("案例")),
            "hours_per_week": (hw.group(1).strip() if hw else ""),
            "round_no": (int(rnd.group(1)) if rnd else "")}


def main():
    ids = course_ids()
    rows, miss = [], []
    for c, cid in sorted(ids.items()):
        url = "https://www.icourse163.org/course/%s" % cid
        try:
            st = parse(dump(url))
            st.update({"course": c, "platform_id": cid, "url": url})
            rows.append(st)
            print("%-24s %-18s 讲%2d 节%3d 测%2d PPT%2d 读%2d 例%2d 学时 %s 第%s次"
                  % (c, cid, st["weeks"], st["units"], st["quizzes"], st["ppt"],
                     st["readings"], st["cases"], st["hours_per_week"], st["round_no"]))
        except Exception as e:
            miss.append(c)
            print("失败 %s %s" % (c, str(e)[:60]))
    cols = ["course", "platform_id", "weeks", "units", "quizzes", "ppt", "readings",
            "cases", "hours_per_week", "round_no", "url"]
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print("成功 %d 门，失败 %d 门 %s" % (len(rows), len(miss), miss))


if __name__ == "__main__":
    main()