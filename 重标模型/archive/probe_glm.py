import os, requests
URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
K = os.environ["ZHIPU_API_KEY"]
MSG = [{"role": "user", "content": "只回复两个字符：OK"}]
VARIANTS = [
    {"reasoning_effort": "low"},
    {"thinking": {"type": "enabled", "effort": "low"}},
    {"thinking": {"type": "low", "enabled": True}},
    {"thinking": "low"},
    {"thinking_budget": 128},
    {},
]
for v in VARIANTS:
    b = {"model": "glm-5.4", "messages": MSG, "max_tokens": 400, "temperature": 0}
    b.update(v)
    r = requests.post(URL, headers={"Authorization": "Bearer " + K}, json=b, timeout=120)
    if r.status_code == 200:
        d = r.json(); det = (d.get("usage") or {}).get("completion_tokens_details") or {}
        print(f"OK   {v}  out={(d['usage']).get('completion_tokens')} think={det.get('reasoning_tokens')}")
    else:
        print(f"FAIL {v}  {r.text[:150]}")