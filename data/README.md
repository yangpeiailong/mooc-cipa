# data/ — de-identified release tables

Nothing here contains review text, platform ids beyond the internal corpus key, annotator names or
expert identities. All files are UTF-8 CSV with a header row.

## `gold_standard_cn_1170.csv`

The double-coded gold standard of Section 3.5. One row per (review × candidate aspect):
1,170 reviews × 17 candidates = **19,890 codings**.

| column | meaning |
|---|---|
| `review_id` | sample id used in the annotation forms (`R0001`–`R1170`) |
| `corpus_id` | internal corpus key, joins to `predictions_on_gold.csv` |
| `course`, `term`, `stars` | course title, offering, star rating |
| `aspect` | candidate aspect id (`A2`, `B2`, `D2`, …) |
| `aspect_name_en` | English gloss of the aspect |
| `in_eval_set` | `yes` for the ten retained aspects on which the paper evaluates models |
| `label_A`, `label_B` | the two coders' independent judgements: `1` positive, `-1` negative, `0` not mentioned |
| `consensus_label` | the judgement used as gold: `label_A` when the coders agree, empty when they disagree |
| `coder_agreement` | `agree` (19,497 cells) or `disagree` (393 cells, adjudicated by a third coder) |

Evaluation follows the manuscript: only `in_eval_set == yes` and `consensus_label != ""` rows are
scored, which is exactly the agreement subset the paper reports.

## `predictions_on_gold.csv`

Model output on the same 1,170 reviews, `corpus_id, model, aspect, label` (`label` as above).
Models present: the four zero-shot LLMs compared in Table 4 (`deepseek_deepseek-flash`,
`qwen_qwen3.8-max`, `glm_glm-5.4`, `qwen_qwen-plus`) plus the remaining candidates of the 12-model
screen, the fine-tuned BERT baselines (`bert_cv`, `bert_fair_cv`) and the keyword lexicon
(`lexicon_rule`). Scores can be recomputed directly against `consensus_label`.

## `cipa_cells_252.csv`

The 252 course–aspect cells of Sections 4 and 5.

| column | meaning |
|---|---|
| `attention` | mention share of the course's reviews (A(c,a)/N(c)) |
| `performance` | Beta-binomial posterior mean of polarity, scaled to [0,1] |
| `ci_low`, `ci_high` | 95% posterior interval for the polarity proportion |
| `cost_days` | cost of improvement in person-days at the base scenario |
| `cost_level`, `attention_level`, `performance_level` | `low`/`high` and `weak`/`strong` relative to the course median and the aspect norm |
| `perf_state` | three-state verdict: `below_norm`, `no_difference`, `above_norm` |
| `interval_spans_norm` | `yes` where the interval spans the norm, i.e. the cell is left unplaced |
| `quadrant_label_zh` | original Chinese quadrant label, kept for traceability |

Caveat: `可行动清单_专家权重.csv` in `重标模型/` lists all 24 salient-and-weak candidates; the paper's
eight actionable cells are the Tier A / Tier B split reported in Table 7.
