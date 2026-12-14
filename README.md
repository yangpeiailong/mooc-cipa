# Cost–Importance–Performance Analysis of MOOC Courses

Code and derived results for the paper *Cost–importance–performance analysis of MOOC course
improvement priorities under limited resources* (target: Expert Systems with Applications).

The paper asks a question that frequency-based analyses cannot answer: given limited resources and
imperfect evidence, **which course–aspect cells should be improved first, and at what cost?** The
repository contains the labelling pipeline, the cost model, the posterior/quadrant analysis, and the
exact code that produces the four figures and eight tables of the manuscript.

## What reproduces without any private data

Raw review text is **not** included (platform terms of service). Everything downstream of the
aggregated course-level tables is included, so the analytical results can be re-derived:

```bash
pip install -r requirements.txt
cd 重标模型
python run_all.py
```

This rebuilds the cost scenarios, the action list, Fig. 2–Fig. 4, the 300 dpi TIFFs, and writes
`numbers.json` — which is checked against the values quoted in the paper. A clean run prints
`all expected numbers reproduced`.

Key reproduced numbers: 252 course–aspect cells over 28 courses; quadrant counts
74 / 66 / 63 / 49; performance verdicts 43 low / 68 high / 141 no difference; cost scenarios
2,409 / 3,250 / 4,091 person-days; 8 actionable cells (5 tier A, 3 tier B).

## Repository layout

```
重标模型/                  main pipeline (Chinese MOOC corpus)
  config.py                all constants quoted in Section 3 (weights, thresholds, θ, α)
  prepare_corpus.py        corpus cleaning: 39,726 → 31,501 unique reviews
  label_models.py          resumable zero-shot labelling (concurrent, STOP/lock, retry)
  select_best.py           12-model comparison on the 1,170-review human gold standard
  eval_vs_human.py         per-aspect P/R/F1 and kappa against the gold standard
  build_cipa_input.py      course × aspect aggregation (attention, Beta posterior performance)
  build_cost.py            cost(c,a) = days(w_a) × s_c × θ, three scenarios
  cost_sensitivity.py      variance decomposition; drop-the-scale-factor check
  cipa_quadrant.py         Beta-binomial partial pooling, three-state verdict, split-half reliability
  make_action_list.py      two-tier action list and budget schedule
  make_figures_v2.py       Fig. 3 (aspect profile) and Fig. 4 (course-level CIPA map)
  make_fig2.py             Fig. 2 (cost–accuracy frontier)
  fig1.html                Fig. 1 (framework; rendered by headless Edge, see below)
  export_tiff.py           300 dpi TIFF export at final print width
  lock_numbers.py          recomputes paper numbers from outputs, writes numbers.json
  run_all.py               one-command rebuild of every figure, table and number
  baseline_lexicon.py      keyword-lexicon baseline
  baseline_bert.py         fine-tuned bert-base-chinese baseline (5-fold CV)
  *.csv / *.md             aggregated results, the cost table, model comparison, bilingual checks
英文验证/                  English Coursera side: annotation, gold standard, cross-language checks
archive/                   one-off debugging scripts, kept for provenance, not part of the pipeline
```

## Stage A: rebuilding from raw reviews

Requires the raw review export and model API credentials (not distributed). Order:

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

`fig1.html` is a hand-laid-out HTML/SVG diagram; it is the single source of the framework figure and
is rendered rather than plotted:

```bash
msedge --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=3 \
       --window-size=1320,1250 --screenshot=Fig1_framework.png file:///.../fig1.html
```

## Environment

Python 3.13, numpy 2.5.5, matplotlib 3.11.2, Pillow 13.0.0, openpyxl 3.1.5. The BERT baseline
additionally needs PyTorch and transformers; CUDA is not required (a CPU run takes about an hour on
the 1,170-review gold standard).

## Data availability

Raw MOOC reviews belong to the platforms and cannot be redistributed. The aggregated
course-level tables (`CIPA_课程级输入_中文.csv`, `CIPA_课程级宽表.csv`, `CIPA_象限_课程级.csv`,
`成本_课程级_三情景.csv`), the human gold standard identifiers (`ids_human1170.txt`), prompt
templates, and all code are released here. Requests for the raw text can be directed to the
corresponding author subject to platform permission.

## Citation

See `CITATION.cff`. Code is released under the MIT licence; the figures and tables are released
under CC BY 4.0.
