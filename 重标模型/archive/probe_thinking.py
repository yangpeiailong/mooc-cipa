"""测试三家在 OpenAI 兼容接口下关闭思考模式的参数写法。"""
import os, time, requests

ENDPOINTS = {
    "qwen": ("https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions", "TONGYI_API_KEY"),
    "deepseek": ("https://api.deepseek.com/chat/completions", "DEEPSEEK_API_KEY"),
    "glm": ("https://open.bigmodel.cn/api/paas/v4/chat/completions", "ZHIPU_API_KEY"),
}
MSG = [{"role": "user", "content": "只回复两个字符：OK"}]

TRIALS = [
    ("qwen", "qwen4-max", {"enable_thinking": False}),
    ("qwen", "qwen4-max", {"extra_body": {"enable_thinking": False}}),
    ("deepseek", "deepseek-flash", {"thinking": {"type": "disabled"}}),
    ("deepseek", "deepseek-flash", {"reasoning_effort": "none"}),
    ("glm", "glm-5.4", {"thinking": {"type": "disabled"}}),
]

for prov, model, extra in TRIALS:
    url, env = ENDPOINTS[prov]
    body = {"model": model, "messages": MSG, "max_tokens": 200, "temperature": 0}
    body.update(extra)
    t0 = time.time()
    r = requests.post(url, headers={"Authorization": f"Bearer {os.environ[env]}", "Content-Type": "application/json"},
                      json=body, timeout=120)
    dt = time.time() - t0
    label = f"{prov}:{model} + {list(extra)[0]}"
    if r.status_code != 200:
        print(f"{label:46s} HTTP {r.status_code} {r.text[:110]}")
        continue
    d = r.json(); u = d.get("usage", {}) or {}
    det = u.get("completion_tokens_details", {}) or {}
    print(f"{label:46s} OK {dt:5.1f}s out={u.get('completion_tokens')} think={det.get('reasoning_tokens')} "
          f"content={(d['choices'][0]['message'].get('content') or '').strip()[:30]!r}")