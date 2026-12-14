# 重标模型：可断点续传的十方面标注

用 3 家（可更多）大模型对 31,501 条唯一评论按定稿的 10 个方面打标，全程可随时中断、换机续跑。
流程按“先选型、后全量”：多个候选模型只在 1,170 条人工金标准上跑，比出最优的那个，再由它跑全量。

## 一、三步流程

```powershell
cd "D:\BaiduSyncdisk\成都理工大学重要文件夹\2025论文\2cost importance performanc analysis\重构_v01\重标模型"

# 1. 重建语料（只需一次，31,501 条，结果可核对）
python prepare_corpus.py

# 2. 候选模型在人工金标准上跑（1,170 条；跑过的会自动跳过）
python label_models.py --run qwen:qwen-flash,deepseek:deepseek-chat,glm:glm-4-flash,qwen:qwen-plus,glm:glm-4-air --ids-file ids_human1170.txt

# 3. 比出冠军，写入 best_model.json
python select_best.py

# 4. 冠军模型跑全量（31,501 条）
python label_models.py --run-best
```

想换候选模型，只改第 2 步 `--run` 后面那串，格式 `provider:model`，逗号分隔。

## 二、随时停止与换机续跑

- **停止**：`Ctrl+C`；或在目录下新建一个空文件 `STOP`（程序在每条完成后检查一次，会自然收尾）。
- **续跑**：原命令再跑一次即可。程序按“该条是否已有一行 `status=ok` 结果”判断，不依赖任何内存状态或进度文件。
- **换机**：所有结果落在 `preds\*.jsonl`，随百度同步盘走。换机前确认另一台已经停止，等同步图标转完再开工。
- **单机锁**：目录下会出现 `RUNNING.lock`，记录机器名与 pid。若上次是强制关机留下的，删掉它或加 `--force`。
- **最坏情况**：断电只丢“正在飞”的那几条，已写行不会损坏（每 10 条 flush 一次，退出前 fsync）。

常用辅助命令：

```powershell
python label_models.py --status                     # 每个模型已完成/待跑/坏JSON/错误
python label_models.py --run deepseek:deepseek-chat --retry-only   # 只补上次失败与坏 JSON
python label_models.py --run qwen:qwen-flash --limit 200 --shuffle # 随机试跑 200 条（不打乱就总跑同一门课）
python eval_vs_human.py                            # 逐方面 P/R/F1、κ，写 精度_*.csv
python eval_vs_human.py --ids-file pilot200.txt    # 只在固定对比集上评
```

## 三、文件说明

| 文件 | 作用 |
| --- | --- |
| `corpus_v01.jsonl` | 31,501 条唯一评论（id/text/rating/course/term），由 `prepare_corpus.py` 生成 |
| `prepare_corpus.py` | 语料重建：`duplicate_status=first` → 去空白后不足 4 字剔除 → 跨课程重复文本只留首条 |
| `label_models.py` | 主程序：并发请求、断点续传、STOP/锁、失败重试、状态汇总 |
| `select_best.py` | 在 1,170 条金标准上给候选模型排序，写 `best_model.json` 与 `选模结果.md` |
| `eval_vs_human.py` | 逐方面 P/R/F1、三分类 κ、极性，输出 `精度_<模型>.csv` |
| `export_ids.py` | 把标注单的样本号（R0510…）映射回语料 id，产出 `ids_human1170.txt` 与 `human/id_map.csv` |
| `sample_pilot.py` | 固定抽 200 条做快速对比集 |
| `preds\pred_<provider>_<model>.jsonl` | 结果，append-only，一行一条（含 labels、token、时间戳） |
| `human\` | 两位标注者的回传件与 id 对照表 |

## 四、口径要点

- **模型输入只有评论正文**，不传星级、不传课程名。星级会诱导模型按“好评/差评”整体偏移，破坏 R1（无具体对象不判）。
- **输出十个键必须齐全**，缺键按 0 补齐；解析失败记 `badjson` 并保留原文，下次自动重跑。
- **temperature=0**，同一个模型重跑应基本稳定；若要报告稳定性，抽 100 条重跑两遍算自身一致性。
- **评测用两人一致子集**（1,170 条，剔除试标 30 条），因为 B3/E3 已退出体系，三方裁定只覆盖这三条，无法作为统一真值。

## 五、成本与时间参考

单条请求约 600–800 tokens 输入、约 30 tokens 输出。实测吞吐（10 并发）：

| 模型 | 吞吐 | 31,501 条预计 |
| --- | --- | --- |
| qwen-flash | 约 10 条/秒 | 约 55 分钟 |
| deepseek-chat | 约 13 条/秒 | 约 40 分钟 |
| glm-4-flash | 约 2.4 条/秒 | 约 3.7 小时 |
| qwen-plus | 约 5 条/秒 | 约 1.7 小时 |
| glm-4-air | 约 9 条/秒 | 约 1 小时 |

所以“先选型、后全量”不只是省钱，更是把 3 小时的等待压到 1 小时以内。并发可用 `--workers` 调，遇到限流程序会退避重试。

## 六、已知限制

- 语料 id 形如 `legacy_11:C语言程序设计(上)_reviews.xlsx:3`，含中文与冒号，作为主键只做字符串比较，不做路径解析。
- 结果文件按模型名分文件；改名或换模型名会另起一份，不会互相污染。
- 百度同步盘对“同一文件同时被两台机器写”没有冲突合并能力，务必先停再换机。