# m23-reporting-figures-overhaul verification

**Verdict**: PASS
**Proofs**: `proofs.md` at `758ed03` (round 2 re-verified after `0fa253a`)
**Verifier**: independent sub-agent (author != verifier)

## Checks

| Check | Test | Holds |
| --- | --- | --- |
| C1 | `tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py` `test_m23_c1_filters_and_multimetric_primary_first` | yes (closed in `0fa253a`) |
| C2 | `tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py` `test_m23_c2_zero_placeholders_and_sanitized_residuals_title` | yes |
| C3 | `tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py` `test_m23_c3_high_cardinality_stress_and_stage2_redundancy` | yes (closed in `0fa253a`) |
| C4 | `tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py` `test_m23_c4_dumbbell_and_leader_oof_readonly` | yes |
| C5 | `tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py` `test_m23_c5_unified_theme_clean_labels_and_xcut02` | yes |

## Findings

| Finding | Evidence | Fix | Closed |
| --- | --- | --- | --- |
| `C1` does not actually prove `primary_metric` is forced to index `0` ahead of lexicographical order | `tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py:303,329-330,343` — `metrics=["mae", "r2", "rmse"]` makes `primary_metric == "mae"`, which is already lexicographically smallest (`sorted(["mae", "r2", "rmse"])[0] == "mae"`). Removing primary-first logic in `select_report_content` would still leave `C1` green. | Configure `C1` with a primary metric that is NOT lexicographically first (e.g., `metrics=["rmse", "mae", "r2"]` so `primary == "rmse"`) and assert `metric_ids == ("rmse", "mae", "r2")` for both `FULL_LAB` and `CUSTOM`. | `0fa253a` |
| `C1` Family F model exclusion check is vacuous (`s.annotations` is always empty for `PARETO_TRADEOFF`) | `tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py:352-353` iterates `s.annotations`, whereas `src/experimental_ml/reporting/figures.py:628-644` populates `PlotSeries.point_labels` and leaves `annotations=()`. `all_f_annotations` is `[]`, making `all("reg_gamma" not in ann ...)` vacuously `True`. | Assert on `s.point_labels` (ensuring non-empty frontier `point_labels` and that `"reg_gamma"` is absent from all `point_labels`). | `0fa253a` |
| `C3` Family F dominated-point label suppression check inspects the wrong attribute (`annotations` instead of `point_labels`) | `tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py:520-521` asserts `len(dom_series[0].annotations) == 0`, while `src/experimental_ml/reporting/figures.py:628-644,1583` uses `point_labels` for Pareto rendering. Populating `point_labels` on dominated points would not fail `C3`. | Assert `dom_series[0].point_labels == ()` and `len(frontier_series.point_labels) == 6` in `C3` (and verify frontier count > 8 renders numbered legend markers). | `0fa253a` |
| `C3` Family E check does not verify `competitive_rank` ordering or `reference_y == 0.0` | `tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py:504-508` asserts only `plot_type == PlotType.FOREST_CI`, `len == 15`, and `"p_adj" in ann`, without checking that rank-1/top-ranked configurations appear first or that `reference_y == 0.0`. | Assert `fig_e.reference_y == 0.0` and verify that the top comparison(s) in `fig_e.series[0].x_values` / `fig_e.metadata["comparison_ids"]` correspond to the lowest `(min(rank_a, rank_b), max(rank_a, rank_b))` pairs. | `0fa253a` |
| Empty filter intersection in `ReportContentSelection` silently falls back to plotting all configurations instead of returning `None` | Own-example probe at `758ed03`: calling `build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded, ReportContentSelection(audience=ReportAudience.FULL_LAB, model_ids=("does_not_exist",)))` resolves `sel.model_ids == ()` via `select_report_content`, and `src/experimental_ml/reporting/figures.py:341,463,562,587,680,755,843,956` checks `if sel.model_ids and m_id not in sel.model_ids:`, returning all 3 models instead of `None`. | When the caller supplies a non-empty `selection.model_ids` / `selection.scenario_ids` / `selection.metric_ids` whose intersection in `select_report_content` is empty (`()`), return `None` from `build_figure_spec`, `build_family_d_heatmap_spec`, `build_train_val_dumbbell_spec`, and `build_leader_oof_figure_spec` (recording `OMITTED_NO_DATA` in `build_all_report_figures`), and cover this edge case in tests. | `0fa253a` |

## Scope & Diff Review

- **Diff inspected**: `main..758ed03` (19 files changed, +4351/-377 lines).
- **XCUT-02 (`scipy` purity)**: Verified clean — zero `scipy` imports anywhere under `src/experimental_ml/`.
- **RNF02 / AD-012 (domain-agnostic synthetic fixtures)**: Verified clean — all unit and E2E fixtures use purely synthetic NumPy generators.
- **CA-E6-01 (Stage 6 strictly read-only)**: Verified clean — `load_experiment_artifacts_readonly` and `build_reproducibility_package` perform zero mutations to `runs/` or `statistics/`, and no model retraining occurs.
- **Boundary probes run at `758ed03`**:
  - `top_n=0` raises `ConfigurationError` in `build_figure_spec`, `build_train_val_dumbbell_spec`, `build_all_report_figures`, and `render_exploratory_redundancy_heatmap` (PASS).
  - Baseline already inside `top_n` in Family D is highlighted in-place without duplication or separator (PASS).
  - Family D heatmap text suppression boundary: `12×10 = 120` keeps text (`suppress_cell_text=False`), `11×11 = 121` suppresses text (`suppress_cell_text=True`) (PASS).
  - Stage 2 redundancy heatmap boundary: `p=30` keeps 30, `p=31` truncates to 30 (PASS).
  - Residuals diagnostic boundary: `n=1000` uses scatter, `n=1001` switches to `hexbin`; `lilliefors_p=inf` and `preferred_family="nan"` are cleanly omitted from title (PASS).
  - Non-matching `model_ids=("does_not_exist",)` filter with `FULL_LAB` silently returned all 3 models instead of `None` (**FAIL — recorded as Finding 5**).
