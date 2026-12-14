# -*- coding: utf-8 -*-
"""监督基线：中文预训练语言模型 5 折交叉验证（有标注才跑得动），OOF 预测交给同一评测口径。

用法（需 torch/transformers 环境）：
    python baseline_bert.py --model D:\\bert-base-chinese --tag bert
    python baseline_bert.py --model D:\\AI_Models\\Steam_Research\\base_models\\roberta --tag roberta
"""
import argparse
import json
import os
import random

import numpy as np
import torch
torch.backends.cudnn.enabled = False
torch.backends.cuda.enable_flash_sdp(False)
torch.backends.cuda.enable_mem_efficient_sdp(False)
torch.backends.cuda.enable_math_sdp(True)  # 本机 cudnn9 dll 缺失，关掉即可用 CUDA
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModel, AutoTokenizer

import eval_vs_human as E

BASE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(BASE, "corpus_v01.jsonl")
ASP = E.ASPECTS


class DS(Dataset):
    def __init__(self, texts, labels, mask, tok, max_len):
        self.texts, self.labels, self.mask = texts, labels, mask
        self.tok, self.max_len = tok, max_len

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, i):
        enc = self.tok(self.texts[i], truncation=True, max_length=self.max_len,
                       padding="max_length", return_tensors="pt")
        return (enc["input_ids"][0], enc["attention_mask"][0],
                torch.tensor(self.labels[i], dtype=torch.float),
                torch.tensor(self.mask[i], dtype=torch.float))


class Head(torch.nn.Module):
    def __init__(self, path):
        super().__init__()
        self.enc = AutoModel.from_pretrained(path, attn_implementation='eager')
        self.drop = torch.nn.Dropout(0.1)
        self.out = torch.nn.Linear(self.enc.config.hidden_size, len(ASP))

    def forward(self, ids, am):
        h = self.enc(input_ids=ids, attention_mask=am).last_hidden_state[:, 0]
        return self.out(self.drop(h))


def train(model_path, tr_idx, texts, labels, mask, tok, args, seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = Head(model_path).to(dev)
    # 正例极少，加了 pos_weight 才不至于全部预测为 0
    pos = (labels[tr_idx] * mask[tr_idx]).sum(0)
    neg = ((1 - labels[tr_idx]) * mask[tr_idx]).sum(0)
    pw = torch.tensor(np.clip(neg / np.maximum(pos, 1), 1.0, args.pw_clip), dtype=torch.float32).to(dev)
    dl = DataLoader(DS([texts[i] for i in tr_idx], [labels[i] for i in tr_idx],
                       [mask[i] for i in tr_idx], tok, args.max_len),
                    batch_size=args.bs, shuffle=True, num_workers=0)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    total = len(dl) * args.epochs
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / max(1, total * 0.1)) * max(0.0, 1 - s / total))
    lossf = torch.nn.BCEWithLogitsLoss(reduction="none", pos_weight=pw)
    model.train()
    for ep in range(args.epochs):
        for ids, am, y, m in dl:
            ids, am, y, m = ids.to(dev), am.to(dev), y.to(dev), m.to(dev)
            logits = model(ids, am)
            loss = (lossf(logits, y) * m).sum() / m.sum().clamp(min=1)
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
    model.eval()
    return model


def predict(model, idx, texts, tok, args):
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    out = {}
    with torch.no_grad():
        for i in idx:
            enc = tok(texts[i], truncation=True, max_length=args.max_len,
                      padding="max_length", return_tensors="pt")
            logits = model(enc["input_ids"].to(dev), enc["attention_mask"].to(dev))
            out[i] = torch.sigmoid(logits)[0].cpu().numpy()
    return out


def best_thresholds(probs, idx, labels, mask):
    """在内部验证集上逐方面挑 F1 最大的阈值。"""
    thrs = {}
    for k in range(len(ASP)):
        known = [i for i in idx if mask[i][k]]
        if not known:
            thrs[k] = 0.5
            continue
        y = np.array([labels[i][k] for i in known])
        p = np.array([probs[i][k] for i in known])
        best, bt = -1, 0.5
        for t in np.arange(0.05, 0.96, 0.01):
            pred = (p > t).astype(int)
            tp = int(((pred == 1) & (y == 1)).sum())
            fp = int(((pred == 1) & (y == 0)).sum())
            fn = int(((pred == 0) & (y == 1)).sum())
            f = 2 * tp / (2 * tp + fp + fn) if tp else 0.0
            if f > best:
                best, bt = f, float(t)
        thrs[k] = bt
    return thrs


def run_fold(model_path, tr_idx, te_idx, texts, labels, mask, tok, args, seed):
    rng = np.random.RandomState(seed)
    perm = rng.permutation(len(tr_idx))
    n_val = max(40, int(0.2 * len(tr_idx)))
    inner_tr = [tr_idx[i] for i in perm[n_val:]]
    inner_va = [tr_idx[i] for i in perm[:n_val]]
    m1 = train(model_path, inner_tr, texts, labels, mask, tok, args, seed)
    pv = predict(m1, inner_va, texts, tok, args)
    thrs = best_thresholds(pv, inner_va, labels, mask)
    del m1
    torch.cuda.empty_cache()
    m2 = train(model_path, tr_idx, texts, labels, mask, tok, args, seed + 1)
    pt = predict(m2, te_idx, texts, tok, args)
    preds = {i: {a: (1 if pt[i][k] > thrs[k] else 0) for k, a in enumerate(ASP)} for i in te_idx}
    print("    fold thresholds: " + " ".join("%s=%.2f" % (ASP[k], thrs[k]) for k in range(len(ASP))))
    del m2
    torch.cuda.empty_cache()
    return preds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--bs", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--max-len", type=int, default=192)
    ap.add_argument("--thr", type=float, default=0.5)
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--pw-clip", type=float, default=30.0, help="正例权重上限，设 1 即不加权")
    args = ap.parse_args()

    gold = E.human_gold()
    ids = sorted(gold)
    texts_all = {}
    with open(CORPUS, encoding="utf-8") as f:
        for line in f:
            o = json.loads(line)
            if o["id"] in gold:
                texts_all[o["id"]] = o["text"]
    ids = [i for i in ids if i in texts_all]
    texts = [texts_all[i] for i in ids]
    labels, mask = [], []
    for i in ids:
        labels.append([gold[i].get(a, 0) for a in ASP])
        mask.append([1.0 if a in gold[i] else 0.0 for a in ASP])
    labels = np.array(labels, dtype=np.float32)
    mask = np.array(mask, dtype=np.float32)
    print("样本 %d 条，已知格 %d / %d" % (len(ids), int(mask.sum()), mask.size))

    tok = AutoTokenizer.from_pretrained(args.model)
    rng = np.random.RandomState(20261210)
    order = rng.permutation(len(ids))
    folds = np.array_split(order, args.folds)
    oof = {}
    for k in range(args.folds):
        te = [int(i) for i in folds[k]]
        tr = [int(i) for j, f in enumerate(folds) if j != k for i in f]
        print("  fold %d/%d  train %d test %d" % (k + 1, args.folds, len(tr), len(te)))
        p = run_fold(args.model, tr, te, texts, labels, mask, tok, args, 100 + k)
        for i, lab in p.items():
            oof[ids[i]] = lab

    out = os.path.join(BASE, "preds", "pred_%s_cv.jsonl" % args.tag)
    with open(out, "w", encoding="utf-8") as f:
        for i in ids:
            f.write(json.dumps({"id": i, "status": "ok", "labels": oof[i]}, ensure_ascii=False) + "\n")
    print("OOF 预测写入 %s" % os.path.basename(out))
    E.eval_one(out, gold)


if __name__ == "__main__":
    main()


