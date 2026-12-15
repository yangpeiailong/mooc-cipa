# Cost–Importance–Performance Analysis of MOOC Courses

Code, derived tables and figures for the paper **“Cost–importance–performance analysis of MOOC course
aspects: replacing the importance axis of IPA with the measured cost of improvement”** (Pei Yang,
Yong Qin, Yuyan Luo; Chengdu University of Technology; target journal: *Expert Systems with
Applications*). Release `v1.1` corresponds to the submitted manuscript: six figures, nine tables.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25217179.svg)](https://doi.org/10.5281/zenodo.25217179)

The question is not *what students complain about* but *what a course team should fix first, and at
what cost*. The repository contains the two-gate aspect system, the zero-shot labelling pipeline with
its double-coded validation, the expert-weight cost model, the Beta–binomial posterior and quadrant
rule, the two-tier action list, and the exact code that produces every figure, table and number in
the manuscript.

## What reproduces without any private data

Raw review text is **not** included (platform terms of service). Everything downstream of the label
layer is included, so every reported result can be re-derived:

```bash
pip install -r requirements.txt
cd 重标模型
python run_all.py
```

This rebuilds the cost scenarios, the action list, Fig. 2–Fig. 5, and writes `numbers.json`, which is
checked against the values quoted in the paper; a clean run prints `all expected numbers reproduced`.

Key reproduced numbers: 252 course–aspect cells over 28 courses; 31,501 cleaned reviews;
quadrant counts 66 / 74 / 49 / 63 and verdicts 43 low / 68 high / 141 no difference (56.0% unplaced);
cost scenarios 2,409 / 3,250 / 4,091 person-days; 8 actionable cells (5 tier A, 3 tier B) worth
56.7 person-days; 16 costly-and-weak cells worth 395 person-days.

## Repository layout

```
重标模型/                  main pipeline (Chinese MOOC corpus)
  config.py                every constant quoted in Section 3 (weights, thresholds, θ, α, κ gates)
  prepare_corpus.py        corpus cleaning: 39,726 → 31,501 unique reviews
  label_models.py          resumable zero-shot labelling (concurrent, retry, STOP/lock)
  select_best.py           12-model comparison on the 1,170-review gold standard
  eval_vs_human.py         per-aspect P/R/F1 and κ against the double-coded gold standard
  build_cipa_input.py      course × aspect aggregation (attention, Beta posterior performance)
  build_cost.py            cost(c,a) = days(w_a) × s_c × θ, three scenarios
  cost_sensitivity.py      variance decomposition; drop-the-scale-factor check
  cipa_quadrant.py         Beta-binomial partial pooling, three-state verdict, split-half reliability
  make_action_list.py      two-tier action list and budget schedule
  make_fig2_cipa.py        Fig. 2   make_fig2.py         Fig. 3
  make_figures_v2.py       Fig. 4   make_fig5_v3.py      Fig. 5
  make_fig5.py             Fig. 6
  fig1.html                Fig. 1 source (HTML/SVG, rendered headless; see below)
  export_tiff.py           print-resolution TIFF export
  lock_numbers.py          recomputes every paper number, writes numbers.json
  run_all.py               one-command rebuild of all figures, tables and numbers
  baseline_lexicon.py      keyword-lexicon baseline
  baseline_bert.py         fine-tuned bert-base-chinese baseline (5-fold CV)
  *.csv / *.md             aggregated results: cells, costs, model comparison, bilingual checks
data/                      de-identified release tables (see data/README.md)
figures/                   the six figures of the paper under paper numbering (see figures/README.md)
results/                   table-level outputs (per-aspect agreement)
英文验证/                  English Coursera side: annotation, gold standard, cross-language checks
archive/                   one-off scripts, kept for provenance only
```

## Figure numbering

Working file names in `重标模型/` predate the final layout and are **not** the paper numbers. The
release copies in `figures/` are authoritative:

| Paper | `figures/` | produced by | working file in `重标模型/` |
|---|---|---|---|
| Fig. 1 | `fig1_framework.png` | `fig1.html` (headless render) | `Fig1_framework_v8.png` |
| Fig. 2 | `fig2_cipa_template.{png,eps}` | `make_fig2_cipa.py` | `Fig2_cipa_schematic.*` |
| Fig. 3 | `fig3_cost_accuracy.{png,eps}` | `make_fig2.py` | `Fig2_cost_accuracy.*` |
| Fig. 4 | `fig4_aspect_profile.{png,eps}` | `make_figures_v2.py` | `Fig4_aspect_profile.*` |
| Fig. 5 | `fig5_cipa_map.{png,eps}` | `make_fig5_v3.py` | `Fig5_course_facets_v3.*` |
| Fig. 6 | `fig6_english_robustness.{png,eps}` | `make_fig5.py` | `Fig5_english_robustness.*` |

## Stage A: rebuilding from raw reviews

Requires the raw review export and model API credentials (neither is distributed). Order:

```bash
python prepare_corpus.py
python label_models.py --run <provider:model,...> --ids-file ids_human1170.txt
python select_best.py
python label_models.py --run-best
python eval_vs_human.py
python build_cipa_input.py
python cipa_quadrant.py
```

Then `python run_all.py` regenerates every figure and number.

## Fig. 1

`fig1.html` is a hand-laid-out HTML/SVG diagram — the single source of the framework figure, rendered
rather than plotted:

```bash
msedge --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=3 \
       --window-size=1320,1250 --screenshot=Fig1_framework.png file:///.../fig1.html
```

## Environment

Python 3.13, numpy 2.5.5, matplotlib 3.11.2, Pillow 13.0.0, openpyxl 3.1.5. The BERT baseline
additionally needs PyTorch and transformers; CUDA is not required (a CPU run takes about an hour on
the 1,170-review gold standard).

## Data and code availability

Raw MOOC reviews belong to the platforms and are not redistributed. Released here:

- `data/gold_standard_cn_1170.csv` — the double-coded gold standard: 1,170 reviews × 17 candidate
  aspects (19,890 codings), both coders' labels, plus the consensus label used for evaluation
  (19,497 cells where the two coders agree; the 393 disagreements are flagged and were adjudicated).
- `data/predictions_on_gold.csv` — every model's labels on those 1,170 reviews, ids and labels only.
- `data/cipa_cells_252.csv` — the 252 course–aspect cells with attention, performance, 95% interval,
  cost in person-days and quadrant.
- `results/table3_agreement_by_aspect.csv` — per-aspect agreement, κ, Jaccard and polarity κ.
- `重标模型/CIPA_*.csv`, `成本_*.csv`, `成本精度对照.csv`, `精度_*.csv`, `numbers.json` — intermediate
  aggregates, and all code.

Requests for raw text can be directed to the corresponding author, subject to platform permission.

## Citation and licence

Archived release: **https://doi.org/10.5281/zenodo.25217179**. See `CITATION.cff`. Code is released under the MIT licence; the tables and figures under CC BY 4.0.
