import csv, statistics as st
from collections import defaultdict, Counter
ASP=["A2","A3","A5","A6","B2","C2","D1","D2","E2"]
rows=[r for r in csv.DictReader(open("CIPA_象限_课程级.csv",encoding="utf-8-sig")) if r["aspect"] in ASP]
pos=defaultdict(list); neg=defaultdict(list); props=defaultdict(list); cost=defaultdict(list)
for r in rows:
    a=r["aspect"]; c=r["course"]; p=int(r["n_pos"]); n=int(r["n_neg"])
    pos[a].append(p); neg[a].append(n)
    if p+n>=3: props[a].append(p/(p+n))
    cost[c].append(float(r["cost_days"]))
norm={}
for a in ASP:
    P=sum(pos[a]); N=sum(neg[a]); mu=P/(P+N); mu=min(0.98,max(0.5,mu))
    v=st.pvariance(props[a]) if len(props[a])>1 else 0.0
    kappa=4.0 if (v<=0 or v>=mu*(1-mu)) else max(0.5,min(200.0,mu*(1-mu)/v-1))
    a0=mu*kappa; b0=(1-mu)*kappa
    norm[a]=(a0+P)/(a0+b0+P+N)
cut={c:st.median(v) for c,v in cost.items()}
cnt=Counter()
for r in rows:
    ch=float(r["cost_days"])>cut[r["course"]]
    ph=float(r["performance"])<=norm[r["aspect"]]
    cnt[("costly" if ch else "cheap","weak" if ph else "strong")]+=1
print(cnt, sum(cnt.values()))
for a in ASP: print(a, round(norm[a],4))
