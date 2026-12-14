# -*- coding: utf-8 -*-
"""
十方面评论标注：可断点续传、可随时中断、可换机继续。

用法（在“重标模型”目录下运行）：
    python label_models.py --status
    python label_models.py --run qwen:qwen-flash
    python label_models.py --run qwen:qwen-flash,deepseek:deepseek-chat,glm:glm-4-flash
    python label_models.py --run qwen:qwen-plus --workers 6 --limit 200      # 试跑
    python label_models.py --run glm:glm-4-flash --ids-file my_ids.txt        # 只跑指定 id

停止：Ctrl+C，或在目录下新建一个名为 STOP 的空文件（下次启动前删掉）。
续跑：同一条命令再跑一次即可，已完成的 id 会自动跳过。

设计要点：
  1. 每条评论一次请求，成功即追加写一行 JSON 到 preds/*.jsonl（append-only）。
     因此任何时刻中断，最多丢失“正在飞”的那几条，不会损坏已有结果。
  2. 续跑的判据是“该 id 是否已有一行 status=ok”，不依赖任何内存状态或进度文件。
  3. 结果文件与语料都放在百度同步盘的论文目录里，换机后同步到位即可继续。
  4. 单机加锁：同一份结果文件只允许一个进程写，换机前请确认另一台已停止。
"""
import argparse
import glob
import json
import os
import random
import re
import socket
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import urllib.request
import urllib.error

BASE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(BASE, "corpus_v01.jsonl")
CORPUS_EN = os.path.join(BASE, "..", "英文验证", "corpus_en.jsonl")
LANG = "zh"
TAG = None
CORPUS_PATH = None
PRED_DIR = os.path.join(BASE, "preds")
STOP_FILE = os.path.join(BASE, "STOP")
LOCK_FILE = os.path.join(BASE, "RUNNING.lock")

ASPECTS = ["A2", "A3", "A5", "A6", "B2", "C2", "D1", "D2", "E1", "E2"]

PROVIDERS = {
    "qwen": {
        "url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        "env": ["TONGYI_API_KEY", "DASHSCOPE_API_KEY"],
        "default_model": "qwen-flash",
    },
    "deepseek": {
        "url": "https://api.deepseek.com/chat/completions",
        "env": ["DEEPSEEK_API_KEY"],
        "default_model": "deepseek-chat",
    },
    "glm": {
        "url": "https://open.bigmodel.cn/api/paas/v4/chat/completions",
        "env": ["ZHIPU_API_KEY", "GLM_API_KEY"],
        "default_model": "glm-4-flash",
    },
}

# 每个模型的实际调用参数：body 追加字段、token 预算、单价（元/百万 tokens，输入/输出，高峰价）
# 说明：2026-12 三家旗舰默认均开启思考模式，glm-5.x 强制思考（仅允许 low/high/max），
#      故比选统一在“思考模式”下进行，max_tokens 必须显著放大，否则思考 token 会挤掉 JSON 输出。
MODEL_OPTS = {
    ("qwen", "qwen4-max"):     {"body": {"enable_thinking": True}, "max_tokens": 4000, "price": (10, 30)},
    ("qwen", "qwen3.8-max"):   {"body": {"enable_thinking": True}, "max_tokens": 4000, "price": (12, 36)},
    ("deepseek", "deepseek-flash"):  {"body": {"thinking": {"type": "enabled"}}, "max_tokens": 8000, "price": (2, 8)},
    ("deepseek", "deepseek-v4-pro"): {"body": {"thinking": {"type": "enabled"}}, "max_tokens": 8000, "price": (9, 27)},
    ("glm", "glm-5.4"):        {"body": {"reasoning_effort": "low"}, "max_tokens": 4000, "price": (8, 28)},
    ("glm", "glm-5.3"):        {"body": {"reasoning_effort": "low"}, "max_tokens": 4000, "price": (8, 28)},
    # 低成本参照组：关闭思考，用于“每千条成本—精度”权衡表
    ("deepseek", "deepseek-flash-fast"): {"body": {"thinking": {"type": "disabled"}}, "max_tokens": 300, "price": (2, 8)},
}
MODEL_ALIAS = {"deepseek-flash-fast": "deepseek-flash"}  # 别名映射到真实模型名


def model_opts(provider, model):
    return MODEL_OPTS.get((provider, model), {"body": {}, "max_tokens": 4000, "price": (0, 0)})


def real_model_name(model):
    return MODEL_ALIAS.get(model, model)


SYSTEM_PROMPT = """你是课程评论标注员。给你一条慕课评论，判断它是否评价了下列 10 个方面，并对每个方面给出情感极性。

规则（务必遵守）：
1. 没有具体评价对象、只有笼统好坏的（“很好”“不错”“强烈推荐”“还行”），10 个方面全部记 0。这是最重要的一条，绝大多数评论都是这种情况。
2. 一条评论可以同时命中多个方面，不要挑主次。
3. 评论中没有与某方面含义相近的表述，就记 0，不要因为“整体好评”推定各方面都好。
4. 只判评论文字本身表达的意思，不推测言外之意，不替评论者补全。
5. 数值含义：1 = 正面评价，-1 = 负面评价，0 = 未提及。

10 个方面（判断主语归属）：
A2 内容逻辑性：知识点组织顺序、层次与衔接是否清晰成体系。（“章节跨度太大”“前后衔接自然”）
A3 内容覆盖面与深度：是否覆盖关键知识点、是否讲到足够深度。（“该讲的都讲了”“太浅”“跳过难点”）
A5 内容实用性：内容能否对接真实场景、职业需求，学完用不用得上。（“案例是真实项目”“太理论没用”）
A6 内容吸引力：内容或素材本身是否有趣、学得下去。（“用甄嬛传讲博弈论”“像念教材，看两节就困”）
B2 资源易用性：视频/讲义的流畅度、字幕、清晰度、下载查找是否方便。只谈好不好用，不谈内容质量。
C2 作业设计与反馈：作业的针对性、多样性、开放性，以及有没有答案、讲解、批改反馈。
D1 教学有效性：讲得清不清楚、节奏快慢、课堂组织。只指“讲得怎么样”，不含教师学识与态度。
D2 教学创新与适配：是否用了新方法新技术（翻转课堂、在线编程环境），是否照顾不同基础的学习者。
E1 教师专业性：教师学科知识是否扎实、答疑是否准确。
E2 教师责任心与投入：是否认真负责、及时答疑、认真批改、讲课有热情。

只输出一个 JSON 对象，不要任何解释、不要代码块标记，键必须齐全：
{"A2":0,"A3":0,"A5":0,"A6":0,"B2":0,"C2":0,"D1":0,"D2":0,"E1":0,"E2":0}"""

USER_TMPL = "评论：%s"

SYSTEM_PROMPT_EN = """You are annotating MOOC course reviews. For each review, decide whether it evaluates any of the following 10 aspects, and give the sentiment for each aspect.

Rules (must follow):
1. If the review only gives an overall verdict with no specific object ("great course", "very helpful", "highly recommend", "not bad"), mark ALL 10 aspects as 0. This is the most important rule; most reviews are like this.
2. One review can hit several aspects. Do not pick a "main" one.
3. If there is no expression close in meaning to an aspect, mark 0. Never infer "all aspects are good" from an overall positive rating.
4. Judge only what the text says. Do not infer implications or complete the reviewer's thought.
5. Values: 1 = positive evaluation, -1 = negative evaluation, 0 = not mentioned.

10 aspects:
A2 Content logic and organisation: order, hierarchy and coherence of the knowledge points. ("jumps around", "well structured")
A3 Content scope and depth: covers the key topics, goes deep enough. ("covers everything", "too shallow", "skipped the hard parts")
A5 Practical relevance: connects to real tasks, jobs or projects. ("real projects", "useful at work", "too theoretical")
A6 Content attractiveness: the content or materials themselves are interesting and keep you going. ("engaging", "fun examples", "so boring I quit")
B2 Resource usability: video smoothness, audio/video quality, subtitles, download, easy to find. Only how usable, not content quality.
C2 Assignment design and feedback: relevance, variety and openness of assignments, plus whether solutions, explanations or graded feedback exist.
D1 Teaching effectiveness: how clearly it is explained, pace, class organisation. Only "how well it is taught", not the instructor's knowledge or attitude.
D2 Innovation and adaptation: new methods or technology (hands-on labs, interactive demos), and whether different learner levels are accommodated.
E1 Instructor expertise: solid subject knowledge, accurate answers to questions.
E2 Instructor responsibility and engagement: conscientious, replies promptly, grades carefully, teaches with enthusiasm.

Output ONLY one JSON object, no explanation, no code fences, all keys present:
{"A2":0,"A3":0,"A5":0,"A6":0,"B2":0,"C2":0,"D1":0,"D2":0,"E1":0,"E2":0}"""

USER_TMPL_EN = "Review: %s"



# ---------------- 结果文件 ----------------
def slug(s):
    return re.sub(r"[^0-9A-Za-z._-]", "_", s)


def pred_path(provider, model):
    suffix = ("_" + TAG) if TAG else ("_en" if LANG == "en" else "")
    return os.path.join(PRED_DIR, "pred_%s_%s%s.jsonl" % (provider, slug(model), suffix))


def load_done(path):
    """返回已成功标注的 id 集合；坏行（半行/损坏）忽略，下次会重跑。"""
    done = set()
    if not os.path.exists(path):
        return done
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("status") == "ok" and o.get("id"):
                done.add(o["id"])
    return done


# ---------------- 语料 ----------------
def load_corpus(ids_file=None):
    path = CORPUS_PATH or (CORPUS_EN if LANG == "en" else CORPUS)
    if not os.path.exists(path):
        sys.exit("缺少语料文件 %s" % path)
    items = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    if ids_file:
        want = set()
        with open(ids_file, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if s:
                    want.add(s.split("\t")[0])
        items = [x for x in items if x["id"] in want]
        missing = want - {x["id"] for x in items}
        if missing:
            print("提示：%d 个指定 id 不在语料中（已跳过）" % len(missing))
    return items


# ---------------- 请求 ----------------
def get_key(provider):
    for name in PROVIDERS[provider]["env"]:
        v = os.environ.get(name)
        if v:
            return v.strip()
    sys.exit("环境变量未设置：%s" % " / ".join(PROVIDERS[provider]["env"]))


def call_once(url, key, model, text, opts=None, timeout=180):
    opts = opts or {}
    body = {
        "model": real_model_name(model),
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT_EN if LANG == "en" else SYSTEM_PROMPT},
            {"role": "user", "content": (USER_TMPL_EN if LANG == "en" else USER_TMPL) % text},
        ],
        "temperature": 0,
        "max_tokens": opts.get("max_tokens", 2000),
        "stream": False,
    }
    body.update(opts.get("body") or {})
    req = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", "replace")
    obj = json.loads(raw)
    msg = obj["choices"][0]["message"]
    content = msg.get("content") or ""
    usage = obj.get("usage") or {}
    det = usage.get("completion_tokens_details") or {}
    usage["reasoning_tokens"] = det.get("reasoning_tokens") or 0
    return content, usage


def parse_labels(content):
    """从模型输出里抠出 10 个键；缺失的键按 0 处理。"""
    m = re.search(r"\{[^{}]*\}", content)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
    except Exception:
        return None
    out = {}
    for a in ASPECTS:
        v = obj.get(a, 0)
        try:
            v = int(v)
        except Exception:
            v = 0
        out[a] = 1 if v > 0 else (-1 if v < 0 else 0)
    return out


def label_one(item, url, key, model, stop_evt, opts=None):
    """返回记录 dict。失败返回 status=error/badjson，下一轮会自动重试。"""
    last_err = None
    for attempt in range(4):
        if stop_evt.is_set():
            return {"id": item["id"], "status": "aborted"}
        try:
            content, usage = call_once(url, key, model, item["text"], opts)
            labels = parse_labels(content)
            if labels is None:
                return {"id": item["id"], "status": "badjson",
                        "raw": content[:300], "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
            return {"id": item["id"], "status": "ok", "labels": labels,
                    "tok": usage.get("total_tokens"),
                    "tok_in": usage.get("prompt_tokens") or 0,
                    "tok_out": usage.get("completion_tokens") or 0,
                    "tok_think": usage.get("reasoning_tokens") or 0,
                    "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        except urllib.error.HTTPError as e:
            last_err = "HTTP %s" % e.code
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(min(30, 2 ** attempt + random.random()))
                continue
            try:
                detail = e.read().decode("utf-8", "replace")[:200]
            except Exception:
                detail = ""
            return {"id": item["id"], "status": "error", "err": last_err + " " + detail,
                    "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        except Exception as e:
            last_err = "%s: %s" % (type(e).__name__, e)
            time.sleep(min(20, 2 ** attempt + random.random()))
    return {"id": item["id"], "status": "error", "err": str(last_err),
            "ts": time.strftime("%Y-%m-%d %H:%M:%S")}


# ---------------- 单模型跑完一整轮 ----------------
def run_model(provider, model, workers, limit, ids_file, retry_only, shuffle=False, seed=20261210):
    path = pred_path(provider, model)
    os.makedirs(PRED_DIR, exist_ok=True)
    items = load_corpus(ids_file)
    done = load_done(path)
    todo = [x for x in items if x["id"] not in done]

    if retry_only:
        # 只补跑上次失败/坏 JSON 的条目
        bad = set()
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        o = json.loads(line)
                    except Exception:
                        continue
                    if o.get("status") != "ok" and o.get("id"):
                        bad.add(o["id"])
        todo = [x for x in todo if x["id"] in bad]

    if shuffle:
        random.Random(seed).shuffle(todo)

    if limit:
        todo = todo[:limit]

    total_plan = len(todo)
    print("=" * 66)
    print("模型 %s:%s   语料 %d 条   已完成 %d 条   本轮待跑 %d 条   并发 %d"
          % (provider, model, len(items), len(done), total_plan, workers))
    print("结果文件 %s" % path)
    if total_plan == 0:
        print("没有待跑条目，直接看 --status。")
        return

    key = get_key(provider)
    url = PROVIDERS[provider]["url"]
    opts = model_opts(provider, model)
    stop_evt = threading.Event()
    write_lock = threading.Lock()
    stat = {"ok": 0, "badjson": 0, "error": 0, "aborted": 0}
    acct = {"in": 0, "out": 0, "think": 0}
    t0 = time.time()
    fh = open(path, "a", encoding="utf-8", newline="\n")
    counter = {"n": 0}

    def on_sigint(signum, frame):
        print("\n收到中断信号，正在收尾（已写入的结果都在，下次自动续跑）…")
        stop_evt.set()

    import signal
    try:
        signal.signal(signal.SIGINT, on_sigint)
    except Exception:
        pass

    try:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(label_one, it, url, key, model, stop_evt, opts): it for it in todo}
            for fut in as_completed(futs):
                if os.path.exists(STOP_FILE):
                    stop_evt.set()
                rec = fut.result()
                stat[rec["status"]] = stat.get(rec["status"], 0) + 1
                if rec["status"] == "ok":
                    acct["in"] += rec.get("tok_in") or 0
                    acct["out"] += rec.get("tok_out") or 0
                    acct["think"] += rec.get("tok_think") or 0
                if rec["status"] != "aborted":
                    with write_lock:
                        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        counter["n"] += 1
                        if counter["n"] % 10 == 0:
                            fh.flush()
                if stop_evt.is_set():
                    for f2 in futs:
                        f2.cancel()
                    break
                if counter["n"] % 50 == 0 and counter["n"]:
                    el = time.time() - t0
                    rate = (stat["ok"] + stat["badjson"] + stat["error"]) / max(el, 1e-6)
                    left = total_plan - sum(stat.values())
                    eta = left / rate / 60 if rate > 0 else 0
                    print("  进度 %d/%d  ok=%d 坏JSON=%d 错=%d  %.1f 条/秒  预计剩余 %.0f 分钟"
                          % (sum(stat.values()), total_plan, stat["ok"], stat["badjson"],
                             stat["error"], rate, eta), flush=True)
    finally:
        with write_lock:
            fh.flush()
            os.fsync(fh.fileno())
        fh.close()

    el = time.time() - t0
    print("本轮结束：ok=%d 坏JSON=%d 错误=%d 中断=%d 用时 %.1f 分钟"
          % (stat["ok"], stat["badjson"], stat["error"], stat["aborted"], el / 60))
    pin, pout = opts.get("price", (0, 0))
    if stat["ok"] and pin:
        cost = (acct["in"] * pin + acct["out"] * pout) / 1e6
        print("本轮 token：输入 %d、输出 %d（其中思考 %d）；本批费用约 %.2f 元，折合每千条 %.2f 元"
              % (acct["in"], acct["out"], acct["think"], cost, cost / stat["ok"] * 1000))
    if stat["badjson"] or stat["error"]:
        print("有失败条目，重跑同一命令（或加 --retry-only）会只补这些。")


# ---------------- 状态 ----------------
def show_status():
    items = load_corpus()
    ids = {x["id"] for x in items}
    files = sorted(glob.glob(os.path.join(PRED_DIR, "pred_*.jsonl")))
    if not files:
        print("还没有任何结果文件。语料 %d 条。" % len(ids))
        return
    print("语料 %d 条\n" % len(ids))
    print("%-28s %8s %8s %8s %8s" % ("模型", "完成", "待跑", "坏JSON", "错误"))
    print("-" * 66)
    for p in files:
        done = load_done(p)
        ok_in = len(done & ids)
        n_bad = n_err = 0
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    o = json.loads(line)
                except Exception:
                    continue
                if o.get("status") == "badjson":
                    n_bad += 1
                elif o.get("status") == "error":
                    n_err += 1
        print("%-28s %8d %8d %8d %8d" % (os.path.basename(p)[5:-6], ok_in,
                                         len(ids) - ok_in, n_bad, n_err))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", help="provider:model，逗号分隔多个，如 qwen:qwen-flash,deepseek:deepseek-chat")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0, help="本轮最多跑多少条（试跑用）")
    ap.add_argument("--ids-file", help="只跑这个文件里的 id，一行一个")
    ap.add_argument("--retry-only", action="store_true", help="只补跑上次失败/坏 JSON 的条目")
    ap.add_argument("--shuffle", action="store_true", help="先打乱待跑顺序（试跑时用，避免只跑同一门课）")
    ap.add_argument("--seed", type=int, default=20261210)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--run-best", action="store_true",
                    help="读取 best_model.json，只用选出的冠军模型跑全量语料")
    ap.add_argument("--force", action="store_true", help="忽略已有的运行锁")
    ap.add_argument("--lang", default="zh", choices=["zh", "en"], help="语料与提示词语言")
    ap.add_argument("--corpus", help="直接指定语料 jsonl 路径（覆盖 --lang 的默认语料）")
    ap.add_argument("--tag", help="结果文件后缀标记，如 bulk，产出 pred_<run>_bulk.jsonl")
    args = ap.parse_args()

    global LANG, TAG, CORPUS_PATH
    LANG = args.lang
    TAG = args.tag
    CORPUS_PATH = args.corpus

    os.makedirs(PRED_DIR, exist_ok=True)
    if args.status:
        show_status()
        return

    if args.run_best:
        best = os.path.join(BASE, "best_model.json")
        if not os.path.exists(best):
            sys.exit("还没有 best_model.json，先跑 select_best.py 选出冠军模型。")
        with open(best, "r", encoding="utf-8") as f:
            info = json.load(f)
        args.run = info["run"]
        args.ids_file = None
        args.limit = 0
        print("冠军模型：%s（宏F1 %s，κ %s，评测 %s 条）→ 本次跑全量"
              % (info["run"], info.get("macro_f1"), info.get("kappa"), info.get("n_eval")))

    if not args.run:
        ap.print_help()
        return

    if os.path.exists(LOCK_FILE) and not args.force:
        with open(LOCK_FILE, "r", encoding="utf-8") as f:
            info = f.read().strip()
        sys.exit("检测到运行锁（%s）。若确认另一台机器已停止，删除 %s 后重试，或加 --force。" % (info, LOCK_FILE))

    with open(LOCK_FILE, "w", encoding="utf-8") as f:
        f.write("%s %s pid=%d 启动=%s" % (socket.gethostname(), os.getcwd(), os.getpid(),
                                          time.strftime("%Y-%m-%d %H:%M:%S")))
    if os.path.exists(STOP_FILE):
        print("提示：目录下存在 STOP 文件，本轮不会开始。确认要继续请先删除它。")
        os.remove(LOCK_FILE)
        return

    try:
        for spec in args.run.split(","):
            spec = spec.strip()
            if not spec:
                continue
            if ":" in spec:
                provider, model = spec.split(":", 1)
            else:
                provider, model = spec, PROVIDERS[spec]["default_model"]
            provider = provider.strip().lower()
            model = model.strip()
            if provider not in PROVIDERS:
                sys.exit("不支持的 provider：%s（可选 %s）" % (provider, "/".join(PROVIDERS)))
            run_model(provider, model, args.workers, args.limit, args.ids_file, args.retry_only,
                      args.shuffle, args.seed)
    finally:
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)
    print("全部任务处理完毕。用 --status 查看汇总。")


if __name__ == "__main__":
    main()