import csv, statistics as st
from collections import defaultdict, Counter
rows=list(csv.DictReader(open("CIPA_象限_课程级.csv",encoding="utf-8-sig")))
ASP=["A2","A3","A5","A6","B2","C2","D1","D2","E2"]
rows=[r for r in rows if r["aspect"] in ASP]
for r in rows:
    r["c"]=float(r["cost_days"]); r["p"]=float(r["performance"])
med=defaultdict(list)
for r in rows: med[r["course"]].append(r["c"])
medm={k:st.median(v) for k,v in med.items()}
nom=defaultdict(list)
for r in rows: nom[r["aspect"]].append(r["p"])
nomm={k:st.mean(v) for k,v in nom.items()}
print("courses",len(medm))
agree=0
for r in rows:
    cheap = r["c"] <= medm[r["course"]]
    low = r["p"] < nomm[r["aspect"]]
    q=("低成本" if cheap else "高成本")+"·"+("低绩效" if low else "高绩效")
    lab=r["quadrant"].split("·")[0]+"·"+r["quadrant"].split("·")[-1]
    agree += (q==lab)
print("agree",agree,"/",len(rows))
print(Counter(r["quadrant"] for r in rows))
