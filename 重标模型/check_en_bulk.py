import json, io, os
BASE = os.path.dirname(os.path.abspath(__file__))
corpus = os.path.join(BASE, "..", "英文验证", "corpus_en_bulk.jsonl")
pred = os.path.join(BASE, "preds", "pred_deepseek_deepseek-flash_bulk.jsonl")
allids = [json.loads(l)["id"] for l in io.open(corpus, encoding="utf-8")]
ok = set()
bad = []
for line in io.open(pred, encoding="utf-8", errors="replace"):
    line = line.strip()
    if not line:
        continue
    try:
        o = json.loads(line)
    except Exception:
        continue
    if o.get("status") == "ok" and o.get("labels"):
        ok.add(o["id"])
    else:
        bad.append(o["id"])
missing = [i for i in allids if i not in ok]
print("语料", len(allids), "成功", len(ok), "缺失", len(missing), "坏JSON行", len(bad))
with io.open(os.path.join(BASE, "ids_en_bulk_retry.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(missing))
print("前5个缺失:", missing[:5])