import csv, statistics as st
from collections import defaultdict, Counter
rows=list(csv.DictReader(open("CIPA_象限_课程级.csv",encoding="utf-8-sig")))
ASP=["A2","A3","A5","A6","B2","C2","D1","D2","E2"]
rows=[r for r in rows if r["aspect"] in ASP]
for r in rows:
    r["c"]=float(r["cost_days"]); r["p"]=float(r["performance"])
med=defaultdict(list); nom=defaultdict(list)
for r in rows: med[r["course"]].append(r["c"]); nom[r["aspect"]].append(r["p"])
medm={k:st.median(v) for k,v in med.items()}; nomm={k:st.mean(v) for k,v in nom.items()}
cnt=Counter()
for r in rows:
    cnt[("cheap" if r["c"]<=medm[r["course"]] else "costly", "weak" if r["p"]<nomm[r["aspect"]] else "strong")]+=1
print(cnt, sum(cnt.values()))
print("rel cost range", min(r["c"]/medm[r["course"]] for r in rows), max(r["c"]/medm[r["course"]] for r in rows))
print("rel perf range", min(r["p"]-nomm[r["aspect"]] for r in rows), max(r["p"]-nomm[r["aspect"]] for r in rows))
