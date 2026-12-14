"""探测各 provider 当前可调用的旗舰模型：是否可用、是否默认思考、耗时。"""
import os, json, time, requests

ENDPOINTS = {
    "qwen": ("https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions", "TONGYI_API_KEY"),
    "deepseek": ("https://api.deepseek.com/chat/completions", "DEEPSEEK_API_KEY"),
    "glm": ("https://open.bigmodel.cn/api/paas/v4/chat/completions", "ZHIPU_API_KEY"),
}

CANDIDATES = [
    "qwen:qwen4-max",
    "qwen:qwen3.8-max",
    "deepseek:deepseek-flash",
    "deepseek:deepseek-v4-pro",
    "glm:glm-5.4",
    "glm:glm-5.3",
]

MSG = [{"role": "user", "content": "只回复两个字符：OK"}]

for tag in CANDIDATES:
    prov, model = tag.split(":", 1)
    url, env = ENDPOINTS[prov]
    key = os.environ.get(env, "")
    body = {"model": model, "messages": MSG, "max_tokens": 200, "temperature": 0}
    t0 = time.time()
    try:
        r = requests.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                          json=body, timeout=120)
        dt = time.time() - t0
        if r.status_code != 200:
            print(f"{tag:28s} HTTP {r.status_code}  {r.text[:180]}")
            continue
        d = r.json()
        u = d.get("usage", {}) or {}
        det = u.get("completion_tokens_details", {}) or {}
        msg = d["choices"][0].get("message", {})
        content = (msg.get("content") or "").strip().replace("\n", " ")
        rc = msg.get("reasoning_content") or ""
        print(f"{tag:28s} OK  {dt:5.1f}s  in={u.get('prompt_tokens')} out={u.get('completion_tokens')} "
              f"think_tok={det.get('reasoning_tokens', len(rc) and 'yes')}  content={content[:40]!r}")
    except Exception as e:
        print(f"{tag:28s} ERR {type(e).__name__}: {e}")