import os
import re
import io

p = os.path.join(os.environ["TEMP"], "c1.html")
t = io.open(p, encoding="utf-8", errors="replace").read()
m = re.search(r'id="j-course-outline".*?category-title', t, re.S)
seg = m.group(0) if m else t
seg = re.sub(r"<[^>]+>", "\n", seg)
lines = [x.strip() for x in seg.split("\n") if x.strip()]
for i, x in enumerate(lines[:45]):
    print(i, repr(x))
print("total", len(lines))