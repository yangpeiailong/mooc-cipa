# figures/ — the six figures under paper numbering

These are the release copies (PNG at the plotting resolution used in the manuscript, EPS as vector).
The pipeline in `重标模型/` writes them under older working names; the mapping is in the root
README, and is repeated here because the working names are easy to misread:

| Paper | file | working name in `重标模型/` | script |
|---|---|---|---|
| Fig. 1 | `fig1_framework.png` | `Fig1_framework_v8.png` | `fig1.html` rendered headless |
| Fig. 2 | `fig2_cipa_template.png` / `.eps` | `Fig2_cipa_schematic.*` | `make_fig2_cipa.py` |
| Fig. 3 | `fig3_cost_accuracy.png` / `.eps` | `Fig2_cost_accuracy.*` | `make_fig2.py` |
| Fig. 4 | `fig4_aspect_profile.png` / `.eps` | `Fig4_aspect_profile.*` | `make_figures_v2.py` |
| Fig. 5 | `fig5_cipa_map.png` / `.eps` | `Fig5_course_facets_v3.*` | `make_fig5_v3.py` |
| Fig. 6 | `fig6_english_robustness.png` / `.eps` | `Fig5_english_robustness.*` | `make_fig5.py` |

Print-resolution TIFFs of all six are provided as assets on the `v1.0` release rather than committed
here, so that the repository history stays small.

Licence: CC BY 4.0.
