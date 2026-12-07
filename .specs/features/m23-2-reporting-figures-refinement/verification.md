# m23-2-reporting-figures-refinement verification

**Verdict**: PASS
**Proofs**: `proofs.md` at `6985a6e` (round 2 re-verified after `aed44d6`)
**Verifier**: independent sub-agent (author != verifier)

## Checks

| Check | Test | Holds |
| --- | --- | --- |
| C1 | `tests/integration/reporting/test_m23_2_figures_refinement_e2e.py` `test_m23_2_c1_label_disambiguation_and_against_baseline_subtitle` | yes |
| C2 | `tests/integration/reporting/test_m23_2_figures_refinement_e2e.py` `test_m23_2_c2_baseline_semantics_collapse_and_scale_preservation` | yes |
| C3 | `tests/integration/reporting/test_m23_2_figures_refinement_e2e.py` `test_m23_2_c3_zero_centered_bias_ranking_and_diverging_heatmap` | yes (closed in `aed44d6`) |
| C4 | `tests/integration/reporting/test_m23_2_figures_refinement_e2e.py` `test_m23_2_c4_heatmap_robust_norm_forest_terminology_and_pareto_oof_polish` | yes |
| C5 | `tests/integration/reporting/test_m23_2_figures_refinement_e2e.py` `test_m23_2_c5_package_force_cleans_stale_figures_and_invariants` | yes |

## Findings

| Finding | Evidence | Fix | Closed |
| --- | --- | --- | --- |
| C3 does not assert that the rendered `mbe` heatmap uses `RdBu_r` and `TwoSlopeNorm(vcenter=0)` | `tests/integration/reporting/test_m23_2_figures_refinement_e2e.py:378-396` only checks `hm_mbe.metadata.get("diverging_zero") is True` and `render_figure(...).startswith(b"<svg")`; if `_draw_matplotlib_figure` ignored `diverging_zero` and used `viridis_r` with linear normalization, C3 would still pass | Inspect the rendered `AxesImage` via `_draw_matplotlib_figure` (or spy `Axes.imshow`) in `test_m23_2_c3_zero_centered_bias_ranking_and_diverging_heatmap` to assert `im.cmap.name == "RdBu_r"`, `isinstance(im.norm, TwoSlopeNorm)`, `im.norm.vcenter == 0.0`, `im.norm.vmin == -im.norm.vmax`, and `(-1e-9, +1e-9)` bounds on the all-zero `hm_zero` case | `aed44d6` |

## Scope & Diff Review

- **Diff inspected**: `main..6985a6e` (5 commits: `ddff977`, `06ddb97`, `d5d82e2`, `64e0123`, `6985a6e`).
- **Production scope**: Strictly confined to `src/experimental_ml/reporting/figures.py` and `src/experimental_ml/reporting/packaging.py`. Zero edits to Stages 1–5 (`CA-E6-01` preserved), zero `scipy`/`seaborn`/`adjustText` imports (`XCUT-02` preserved), and 100% synthetic domain-agnostic test fixtures (`RNF02`/`AD-012` preserved).
- **Throwaway probes executed at `6985a6e` (all passed)**:
  - `_disambiguate_labels`: empty sequence, identical 70-char duplicates, 80+ char strings differing only in the middle, diverging substring longer than `max_len=56`, and cross-group collision fallback all returned strictly unique labels.
  - `_draw_matplotlib_figure` (`PlotType.HEATMAP` with `diverging_zero=True`): all-zero, all-positive, and all-negative matrices all rendered with `RdBu_r`, `TwoSlopeNorm(vcenter=0.0)`, symmetric `vmin == -vmax`, and `(-1e-9, +1e-9)` fallback on all-zero without `ValueError`.
  - `_competitive_outlier_bounds`: zero-IQR and zero-span constant arrays (`[0, 0, 0]` and `[1.5, 1.5, 1.5]`) produced finite non-degenerate bounds.
  - Directional heatmap with constant competitive values (`competitive_vmin == competitive_vmax`) and outlier baseline row rendered without error and painted outlier cell annotations in white text.
- **Note**: The implementation of `REF-01`–`REF-07` in `figures.py` and `packaging.py` is sound and passed all probes; the sole `FAIL` finding is the loose assertion in `C3`'s E2E test (`test_m23_2_c3_zero_centered_bias_ranking_and_diverging_heatmap`).
