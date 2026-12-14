import re
import subprocess
import tempfile
import os

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
TESTS = {
    "“爱上广告”——广告艺术鉴赏": "NJUPT-1001753421",
    "电路分析基础": "NJUPT-1001656002",
    "自然地理学": "FUDAN-1003402003",
    "正常人体解剖学": "NJUTCM-1206432813",
    "组织行为学": "ZUEL-1001646001",
}


def dump(url, budget="15000"):
    fd, path = tempfile.mkstemp(suffix=".html")
    os.close(fd)
    with open(path, "w", encoding="utf-8") as f:
        subprocess.run([EDGE, "--headless=new", "--disable-gpu",
                        "--virtual-time-budget=%s" % budget, "--dump-dom", url],
                       stdout=f, stderr=subprocess.DEVNULL, timeout=120)
    with open(path, encoding="utf-8", errors="replace") as f:
        t = f.read()
    try:
        os.remove(path)
    except Exception:
        pass
    return t


for name, cid in TESTS.items():
    t = dump("https://www.icourse163.org/course/%s" % cid)
    m = re.search(r'id="j-course-outline".*?category-title', t, re.S)
    seg = re.sub(r"<[^>]+>", "\n", m.group(0) if m else "")
    lines = [x.strip() for x in seg.split("\n") if x.strip()]
    chapters = [x for x in lines if re.match(r"^第[一二三四五六七八九十百0-9]+[讲章节]", x)]
    units = [x for x in lines if re.match(r"^\d+\.\d+", x)]
    print("%-22s 行%3d 章%d 节%d 测验%d 首行=%s"
          % (name, len(lines), len(chapters), len(units),
             sum(1 for x in lines if "测验" in x), (lines[1][:24] if len(lines) > 1 else "-")))