"""End-to-end integration tests for Sub-milestone M23.2 (Reporting Figures Refinement).

Covers acceptance criteria C1–C5 (REF-01..REF-07) with 100% domain-agnostic synthetic data
(RNF02 / AD-012), verifying read-only Stage 6 execution (CA-E6-01) and zero scipy imports (XCUT-02).
"""

from __future__ import annotations

import ast
from dataclasses import replace
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from experimental_ml.core.enums import MetricStatus
from experimental_ml.core.types import ObservationId
from experimental_ml.metrics.types import MetricDirection, MetricEvaluationScope, MetricValue
from experimental_ml.reporting import (
    PackageMode,
    PlotType,
    ReportAudience,
    ReportContentSelection,
    ReportFamily,
    ResearcherDeclarations,
    build_family_d_heatmap_spec,
    build_figure_spec,
    build_leader_oof_figure_spec,
    build_reproducibility_package,
    load_experiment_artifacts_readonly,
    render_figure,
)
from experimental_ml.reporting.figures import render_residuals_diagnostic_figure
from experimental_ml.statistics.comparisons import run_statistical_comparisons
from experimental_ml.statistics.multiobjective import compute_pareto_frontier
from experimental_ml.statistics.storage import save_statistics_artifacts
from experimental_ml.statistics.suitability import evaluate_method_suitability
from experimental_ml.statistics.synthesis import synthesize_conclusions
from experimental_ml.statistics.types import (
    AggregatedMetricStats,
    ComparisonScope,
    ComparisonSpec,
    ConfigurationSummary,
    CoverageStatus,
    DescriptiveConsolidation,
    MultiObjectiveSpec,
    MultiplicityMethod,
    ObjectiveSpec,
)
from experimental_ml.validation.types import (
    EvaluationRegime,
    FoldPartition,
    PartitionConfig,
    PartitionPlan,
    PartitionStrategy,
)


def _snapshot_tree_hashes(root: Path) -> dict[str, str]:
    """Return relative POSIX path -> SHA-256 digest for all files under root."""
    if not root.exists():
        return {}
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def _build_synthetic_m23_2_experiment(
    exp_dir: Path,
    *,
    models: list[tuple[str, str]] | None = None,
    scenarios: list[str] | None = None,
    comparison_scope: ComparisonScope = ComparisonScope.AGAINST_BASELINE,
    baseline_config: tuple[str, str] | None = None,
    multiplicity_method: MultiplicityMethod = MultiplicityMethod.HOLM_BONFERRONI,
    dummy_rmse: float = 150.0,
    dummy_r2: float = -25.0,
    dummy_mbe: float = 0.0,
    all_zero_mbe: bool = False,
    sci_baseline_rmse: float | None = None,
    n_folds: int = 5,
) -> Path:
    """Create a domain-agnostic synthetic experiment with long colliding labels, dummy baselines, and mbe."""
    if models is None:
        models = [
            ("gbdt_extra_long_architecture_name", "TREE"),
            ("mlp_extra_long_architecture_name", "NEURAL"),
            ("forest_extra_long_architecture_name", "TREE"),
            ("ridge_linear", "LINEAR"),
            ("dummy_mean", "BASELINE"),
        ]
    if scenarios is None:
        scenarios = [
            "selecao_atributos_correlacao_top_15_intra_fold",
            "selecao_atributos_correlacao_top_5_intra_fold",
            "selecao_atributos_correlacao_top_10_intra_fold",
            "selecao_atributos_correlacao_top_20_intra_fold",
            "selecao_atributos_correlacao_top_25_intra_fold",
            "selecao_atributos_correlacao_top_30_intra_fold",
            "selecao_atributos_correlacao_top_35_intra_fold",
        ]

    folds = tuple(
        FoldPartition(
            fold_index=i,
            train_ids=tuple(ObservationId(f"tr_{i}_{k}") for k in range(20)),
            val_ids=tuple(ObservationId(f"va_{i}_{k}") for k in range(5)),
        )
        for i in range(n_folds)
    )
    plan = PartitionPlan(
        plan_id="pp_m23_2_e2e",
        source_dataset_hash="b" * 64,
        regime=EvaluationRegime.CV_ONLY,
        strategy=PartitionStrategy.KFOLD,
        development_ids=tuple(ObservationId(f"d_{k}") for k in range(25)),
        holdout_ids=(),
        folds=folds,
        config=PartitionConfig(PartitionStrategy.KFOLD, EvaluationRegime.CV_ONLY, n_splits=n_folds),
    )

    configs: dict[tuple[str, str], ConfigurationSummary] = {}
    for m_idx, (m_id, family) in enumerate(models):
        for s_idx, sc_id in enumerate(scenarios):
            if family == "BASELINE":
                rmse_base = dummy_rmse
                r2_base = dummy_r2
                mbe_base = 0.0 if all_zero_mbe else dummy_mbe
                fold_rmse = [rmse_base + 0.05 * ((k % 3) - 1) for k in range(n_folds)]
                fold_r2 = [r2_base + 0.01 * ((k % 3) - 1) for k in range(n_folds)]
                fold_mbe = [mbe_base for _ in range(n_folds)]
            else:
                if baseline_config == (m_id, sc_id) and sci_baseline_rmse is not None:
                    rmse_base = sci_baseline_rmse
                else:
                    rmse_base = 1.0 + 0.09 * m_idx + 0.03 * s_idx
                r2_base = max(0.20, 0.94 - 0.04 * m_idx - 0.01 * s_idx)
                if all_zero_mbe:
                    mbe_base = 0.0
                else:
                    sign = -1.0 if (m_idx + s_idx) % 2 == 0 else 1.0
                    mbe_base = sign * (0.04 + 0.02 * m_idx + 0.01 * s_idx)
                fold_rmse = [rmse_base + 0.012 * (k - 2) for k in range(n_folds)]
                fold_r2 = [r2_base + 0.005 * (k - 2) for k in range(n_folds)]
                fold_mbe = [0.0 if all_zero_mbe else (mbe_base + 0.004 * (k - 2)) for k in range(n_folds)]

            fold_metrics = {
                f"fold_{k}": {
                    "rmse": MetricValue(
                        "rmse", fold_rmse[k], MetricStatus.VALID, MetricDirection.MINIMIZE, MetricEvaluationScope.PER_FOLD, 5
                    ),
                    "r2": MetricValue(
                        "r2", fold_r2[k], MetricStatus.VALID, MetricDirection.MAXIMIZE, MetricEvaluationScope.PER_FOLD, 5
                    ),
                    "mbe": MetricValue(
                        "mbe", fold_mbe[k], MetricStatus.VALID, MetricDirection.MINIMIZE, MetricEvaluationScope.PER_FOLD, 5
                    ),
                }
                for k in range(n_folds)
            }

            def _agg(vals: list[float]) -> AggregatedMetricStats:
                arr = np.asarray(vals, dtype=np.float64)
                q1, med, q3 = np.percentile(arr, [25, 50, 75])
                return AggregatedMetricStats(
                    n_folds,
                    n_folds,
                    MetricStatus.VALID,
                    float(np.mean(arr)),
                    float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0,
                    float(med),
                    float(q3 - q1),
                    float(q1),
                    float(q3),
                    float(np.min(arr)),
                    float(np.max(arr)),
                )

            configs[(m_id, sc_id)] = ConfigurationSummary(
                model_id=m_id,
                scenario_id=sc_id,
                total_folds=n_folds,
                completed_folds=n_folds,
                failed_folds=0,
                cancelled_folds=0,
                coverage=1.0,
                coverage_status=CoverageStatus.VALID,
                completed_fold_ids=tuple(f"fold_{k}" for k in range(n_folds)),
                failed_fold_ids=(),
                cancelled_fold_ids=(),
                fold_metrics=fold_metrics,
                aggregated_metrics={
                    "rmse": _agg(fold_rmse),
                    "r2": _agg(fold_r2),
                    "mbe": _agg(fold_mbe),
                },
                pooled_oof_metrics={},
                aggregated_timing=None,
                feature_stability=None,
            )

    desc = DescriptiveConsolidation(
        "exp_m23_2_e2e",
        plan.plan_id,
        len(configs),
        configs,
        "2026-12-07T00:00:00Z",
    )
    suit = evaluate_method_suitability(plan, desc)
    comp_spec = ComparisonSpec(
        ("rmse", "r2"),
        {"rmse": MetricDirection.MINIMIZE, "r2": MetricDirection.MAXIMIZE},
        comparison_scope=comparison_scope,
        baseline_config=baseline_config,
        multiplicity_method=multiplicity_method,
    )
    comp = run_statistical_comparisons(desc, plan, comp_spec, suit)
    mo_spec = MultiObjectiveSpec(
        (
            ObjectiveSpec("rmse", MetricDirection.MINIMIZE),
            ObjectiveSpec("r2", MetricDirection.MAXIMIZE),
        )
    )
    pareto = compute_pareto_frontier(desc, mo_spec)
    synth = synthesize_conclusions(desc, suit, comp, "rmse", MetricDirection.MINIMIZE, pareto)

    save_statistics_artifacts(exp_dir / "statistics", desc, suit, comp, synth, pareto=pareto)

    models_catalog = {
        "models": [
            {"model_id": m_id, "family": family, "display_name": m_id}
            for m_id, family in models
        ]
    }
    (exp_dir / "models_catalog.json").write_text(json.dumps(models_catalog, indent=2), encoding="utf-8")

    # Add synthetic runs/ sentinel and data/ directory to verify read-only CA-E6-01
    runs_dir = exp_dir / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    (runs_dir / "sentinel_readonly.json").write_text(
        json.dumps({"experiment_id": "exp_m23_2_e2e", "global_seed": 42}),
        encoding="utf-8",
    )
    data_dir = exp_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "synthetic_sample.csv").write_text("f0,f1,y\n1.0,2.0,3.0\n", encoding="utf-8")

    return exp_dir


def test_m23_2_c1_label_disambiguation_and_against_baseline_subtitle(tmp_path: Path) -> None:
    """C1 (REF-01): Zero colliding truncated labels in Family D & E; AGAINST_BASELINE moves reference to subtitle."""
    colliding_scenarios = [
        "selecao_atributos_correlacao_top_15_intra_fold",
        "selecao_atributos_correlacao_top_5_intra_fold",
        "selecao_atributos_correlacao_top_25_intra_fold",
    ]
    sci_base = ("ridge_linear", colliding_scenarios[0])

    # 1. AGAINST_BASELINE
    exp_ab = _build_synthetic_m23_2_experiment(
        tmp_path / "exp_c1_ab",
        scenarios=colliding_scenarios,
        comparison_scope=ComparisonScope.AGAINST_BASELINE,
        baseline_config=sci_base,
    )
    loaded_ab = load_experiment_artifacts_readonly(exp_ab)

    fig_d = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded_ab, metric_name="rmse", top_n=15)
    assert fig_d is not None
    d_labels = fig_d.series[0].x_values
    assert len(d_labels) >= 6
    assert len(set(d_labels)) == len(d_labels), f"Colliding labels in Family D: {d_labels}"
    assert all(len(str(lbl)) <= 56 for lbl in d_labels)

    fig_e_ab = build_figure_spec(ReportFamily.E_STATISTICAL_COMPARISONS, loaded_ab, metric_name="rmse", top_n=15)
    assert fig_e_ab is not None
    assert f"Referência: {sci_base[0]}/{sci_base[1]}" in fig_e_ab.subtitle
    e_ab_labels = fig_e_ab.series[0].x_values
    assert len(set(e_ab_labels)) == len(e_ab_labels), f"Colliding labels in Family E: {e_ab_labels}"
    assert all(" vs " not in str(lbl) for lbl in e_ab_labels)
    assert all(len(str(lbl)) <= 56 for lbl in e_ab_labels)

    # 2. ALL_PAIRWISE keeps "A vs B" format with unique disambiguated labels
    exp_all = _build_synthetic_m23_2_experiment(
        tmp_path / "exp_c1_all",
        scenarios=colliding_scenarios[:2],
        comparison_scope=ComparisonScope.ALL_PAIRWISE,
        baseline_config=None,
    )
    loaded_all = load_experiment_artifacts_readonly(exp_all)
    fig_e_all = build_figure_spec(ReportFamily.E_STATISTICAL_COMPARISONS, loaded_all, metric_name="rmse", top_n=10)
    assert fig_e_all is not None
    assert "Referência:" not in fig_e_all.subtitle
    e_all_labels = fig_e_all.series[0].x_values
    assert all(" vs " in str(lbl) for lbl in e_all_labels)
    assert len(set(e_all_labels)) == len(e_all_labels)


def test_m23_2_c2_baseline_semantics_collapse_and_scale_preservation(tmp_path: Path) -> None:
    """C2 (REF-02): Scientific baseline appended below separator; 7 identical dummy_mean collapsed & omitted if >3*IQR; all-baseline edge case preserved."""
    sci_base = ("ridge_linear", "selecao_atributos_correlacao_top_35_intra_fold")
    # Place scientific baseline outside Top-15 (worse RMSE than top 15 competitive models, but within competitive scale)
    exp_dir = _build_synthetic_m23_2_experiment(
        tmp_path / "exp_c2",
        comparison_scope=ComparisonScope.AGAINST_BASELINE,
        baseline_config=sci_base,
        dummy_rmse=150.0,
        sci_baseline_rmse=2.25,
    )
    loaded = load_experiment_artifacts_readonly(exp_dir)

    fig_d = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded, metric_name="rmse", top_n=15)
    assert fig_d is not None
    # Top-15 + 1 scientific baseline below separator (dummy_mean omitted as > 3*IQR outlier)
    assert fig_d.metadata["separator_after_index"] == 14
    assert len(fig_d.series[0].x_values) == 16
    assert fig_d.series[0].is_baseline[-1] is True
    assert "ridge_linear" in str(fig_d.series[0].x_values[-1])
    assert not any("dummy_mean" in str(lbl) for lbl in fig_d.series[0].x_values)
    # Competitive X-axis scale preserved (max bar value << 150.0)
    assert max(float(v) for v in fig_d.series[0].y_values) < 10.0

    # 7 identical dummy_mean collapsed into 1 omitted entry reported in metadata & notes
    omitted = fig_d.metadata.get("omitted_outlier_baselines")
    assert omitted is not None and len(omitted) == 1
    assert omitted[0]["model_id"] == "dummy_mean"
    assert "todos os cenários" in omitted[0]["label"]
    assert any("fora da escala competitiva" in n and "dummy_mean" in n for n in fig_d.notes)

    # Edge case: all configurations are ModelFamily.BASELINE -> must NOT omit them
    exp_all_base = _build_synthetic_m23_2_experiment(
        tmp_path / "exp_c2_all_base",
        models=[("dummy_mean", "BASELINE"), ("dummy_median", "BASELINE")],
        scenarios=["sc_a", "sc_b", "sc_c"],
        comparison_scope=ComparisonScope.ALL_PAIRWISE,
        baseline_config=None,
        dummy_rmse=150.0,
    )
    loaded_all_base = load_experiment_artifacts_readonly(exp_all_base)
    fig_d_base = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded_all_base, metric_name="rmse", top_n=15)
    assert fig_d_base is not None
    assert len(fig_d_base.series[0].x_values) == 2
    assert "omitted_outlier_baselines" not in fig_d_base.metadata
    assert render_figure(fig_d_base, "svg").startswith(b"<svg")


def test_m23_2_c3_zero_centered_bias_ranking_and_diverging_heatmap(tmp_path: Path) -> None:
    """C3 (REF-03): Zero-centered mbe ranking (x=0, no dummy_*, no orphan Baseline legend) and RdBu_r + TwoSlopeNorm heatmap (incl. all-zero edge case)."""
    exp_dir = _build_synthetic_m23_2_experiment(
        tmp_path / "exp_c3",
        comparison_scope=ComparisonScope.ALL_PAIRWISE,
        baseline_config=None,
        dummy_mbe=0.0,
    )
    loaded = load_experiment_artifacts_readonly(exp_dir)

    # 1. Family D ranking for mbe (compare_by_abs=True)
    fig_d_mbe = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded, metric_name="mbe", top_n=15)
    assert fig_d_mbe is not None
    assert fig_d_mbe.metadata["compare_by_abs"] is True
    assert "(mais próximo de 0 é melhor)" in fig_d_mbe.subtitle
    assert fig_d_mbe.reference_y == 0.0
    assert fig_d_mbe.metadata["excluded_trivial_bias_count"] == 7
    assert not any("dummy_mean" in str(lbl) for lbl in fig_d_mbe.series[0].x_values)
    assert not any(fig_d_mbe.series[0].is_baseline)

    # Rendered SVG must NOT show an orphan "Baseline" legend entry when no baseline bar is drawn
    svg_d_mbe = render_figure(fig_d_mbe, "svg").decode("utf-8")
    assert "Baseline" not in svg_d_mbe

    # 2. Heatmap D for mbe (diverging_zero=True -> RdBu_r + TwoSlopeNorm(vcenter=0))
    import matplotlib.pyplot as plt
    from matplotlib.colors import TwoSlopeNorm
    from experimental_ml.reporting.figures import _draw_matplotlib_figure

    hm_mbe = build_family_d_heatmap_spec(loaded, metric_name="mbe")
    assert hm_mbe is not None
    assert hm_mbe.metadata.get("diverging_zero") is True
    fig_hm_mbe = _draw_matplotlib_figure(hm_mbe)
    try:
        assert fig_hm_mbe.axes[0].images
        im_mbe = fig_hm_mbe.axes[0].images[0]
        assert im_mbe.cmap.name == "RdBu_r"
        assert isinstance(im_mbe.norm, TwoSlopeNorm)
        assert im_mbe.norm.vcenter == 0.0
        assert im_mbe.norm.vmin == pytest.approx(-im_mbe.norm.vmax)
        assert im_mbe.norm.vmax > 0.0
    finally:
        plt.close(fig_hm_mbe)
    assert render_figure(hm_mbe, "svg").startswith(b"<svg")
    assert render_figure(hm_mbe, "png")[:8] == b"\x89PNG\r\n\x1a\n"

    # 3. All-zero matrix edge case must render cleanly without ValueError in TwoSlopeNorm
    exp_zero = _build_synthetic_m23_2_experiment(
        tmp_path / "exp_c3_zero",
        scenarios=["sc_0", "sc_1"],
        comparison_scope=ComparisonScope.ALL_PAIRWISE,
        baseline_config=None,
        all_zero_mbe=True,
    )
    loaded_zero = load_experiment_artifacts_readonly(exp_zero)
    hm_zero = build_family_d_heatmap_spec(loaded_zero, metric_name="mbe")
    assert hm_zero is not None
    assert hm_zero.metadata.get("diverging_zero") is True
    fig_hm_zero = _draw_matplotlib_figure(hm_zero)
    try:
        assert fig_hm_zero.axes[0].images
        im_zero = fig_hm_zero.axes[0].images[0]
        assert im_zero.cmap.name == "RdBu_r"
        assert isinstance(im_zero.norm, TwoSlopeNorm)
        assert im_zero.norm.vcenter == 0.0
        assert im_zero.norm.vmin == pytest.approx(-1e-9)
        assert im_zero.norm.vmax == pytest.approx(1e-9)
    finally:
        plt.close(fig_hm_zero)
    assert render_figure(hm_zero, "svg").startswith(b"<svg")


def test_m23_2_c4_heatmap_robust_norm_forest_terminology_and_pareto_oof_polish(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """C4 (REF-04..REF-06): Robust directional heatmap (#475569 outlier), Forest Plot H0/direction/p_adj, Pareto axis/plural/64ch, and OOF 64ch + Q-Q tail alpha >= 0.70."""
    import matplotlib.axes

    sci_base = ("ridge_linear", "selecao_atributos_correlacao_top_15_intra_fold")
    exp_dir = _build_synthetic_m23_2_experiment(
        tmp_path / "exp_c4",
        comparison_scope=ComparisonScope.AGAINST_BASELINE,
        baseline_config=sci_base,
        multiplicity_method=MultiplicityMethod.HOLM_BONFERRONI,
        dummy_rmse=150.0,
    )
    loaded = load_experiment_artifacts_readonly(exp_dir)

    # 1. Directional Heatmap D with extreme dummy_* outlier (REF-04)
    hm_rmse = build_family_d_heatmap_spec(loaded, metric_name="rmse")
    assert hm_rmse is not None
    outlier_mask = hm_rmse.metadata.get("outlier_mask")
    assert outlier_mask is not None
    assert any(any(row) for row in outlier_mask)
    assert hm_rmse.metadata["competitive_vmax"] < 10.0
    assert hm_rmse.metadata["competitive_vmin"] >= 0.0
    svg_hm = render_figure(hm_rmse, "svg").decode("utf-8")
    assert "#475569" in svg_hm.lower()

    # 2. Family E terminology, directional arrows (MINIMIZE & MAXIMIZE), and Holm/BH subtitle (REF-05)
    fig_e_min = build_figure_spec(ReportFamily.E_STATISTICAL_COMPARISONS, loaded, metric_name="rmse", top_n=10)
    assert fig_e_min is not None
    assert fig_e_min.reference_label == "Δ = 0 (sem diferença / H0)"
    assert "equivalência" not in fig_e_min.reference_label.lower()
    assert "← favorece candidato" in fig_e_min.x_label
    assert "IC 95% marginal | p_adj (Holm)" in fig_e_min.subtitle
    svg_e = render_figure(fig_e_min, "svg").decode("utf-8")
    assert "sem diferença / H0" in svg_e
    assert "equivalência" not in svg_e.lower()

    fig_e_max = build_figure_spec(ReportFamily.E_STATISTICAL_COMPARISONS, loaded, metric_name="r2", top_n=10)
    assert fig_e_max is not None
    assert "favorece candidato →" in fig_e_max.x_label

    exp_bh = _build_synthetic_m23_2_experiment(
        tmp_path / "exp_c4_bh",
        scenarios=["sc_0", "sc_1"],
        comparison_scope=ComparisonScope.ALL_PAIRWISE,
        baseline_config=None,
        multiplicity_method=MultiplicityMethod.BENJAMINI_HOCHBERG,
    )
    loaded_bh = load_experiment_artifacts_readonly(exp_bh)
    fig_e_bh = build_figure_spec(ReportFamily.E_STATISTICAL_COMPARISONS, loaded_bh, metric_name="rmse", top_n=8)
    assert fig_e_bh is not None
    assert "IC 95% marginal | p_adj (BH)" in fig_e_bh.subtitle

    # 3. Family F: axis directions, singular "1 ponto" vs plural "2 pontos", max_len=64 for |P| <= 3 (REF-06)
    sel_one = ReportContentSelection(
        audience=ReportAudience.FULL_LAB,
        model_ids=("gbdt_extra_long_architecture_name",),
        scenario_ids=("selecao_atributos_correlacao_top_15_intra_fold",),
    )
    fig_f1 = build_figure_spec(ReportFamily.F_STABILITY_COST_PARETO, loaded, selection=sel_one)
    assert fig_f1 is not None
    assert "(menor é melhor)" in fig_f1.x_label
    assert "(maior é melhor)" in fig_f1.y_label
    assert "(1 ponto)" in fig_f1.subtitle
    assert "1 pontos" not in fig_f1.subtitle
    assert len(fig_f1.series[0].point_labels[0]) == 64

    # Construct 2-point frontier for plural "2 pontos"
    sel_two_exp = _build_synthetic_m23_2_experiment(
        tmp_path / "exp_c4_f2",
        models=[("model_alpha_long_name", "TREE"), ("model_beta_long_name", "LINEAR")],
        scenarios=["sc_0"],
        comparison_scope=ComparisonScope.ALL_PAIRWISE,
        baseline_config=None,
    )
    # Give model_beta better r2 and worse rmse so both are non-dominated
    loaded_two = load_experiment_artifacts_readonly(sel_two_exp)
    cfg_a = loaded_two.statistics.consolidation.configurations[("model_alpha_long_name", "sc_0")]
    cfg_b = loaded_two.statistics.consolidation.configurations[("model_beta_long_name", "sc_0")]
    cfg_b_pareto = replace(
        cfg_b,
        aggregated_metrics={
            **cfg_b.aggregated_metrics,
            "rmse": replace(cfg_b.aggregated_metrics["rmse"], mean=1.5),
            "r2": replace(cfg_b.aggregated_metrics["r2"], mean=0.98),
        },
    )
    desc_two = replace(
        loaded_two.statistics.consolidation,
        configurations={
            ("model_alpha_long_name", "sc_0"): cfg_a,
            ("model_beta_long_name", "sc_0"): cfg_b_pareto,
        },
    )
    pareto_two = compute_pareto_frontier(
        desc_two,
        MultiObjectiveSpec(
            (
                ObjectiveSpec("rmse", MetricDirection.MINIMIZE),
                ObjectiveSpec("r2", MetricDirection.MAXIMIZE),
            )
        ),
    )
    loaded_two_p = replace(
        loaded_two,
        statistics=replace(loaded_two.statistics, consolidation=desc_two, pareto=pareto_two),
    )
    fig_f2 = build_figure_spec(ReportFamily.F_STABILITY_COST_PARETO, loaded_two_p)
    assert fig_f2 is not None
    assert "(2 pontos)" in fig_f2.subtitle

    # 4. OOF diagnostics: 64-char titles + Q-Q tail contrast alpha >= 0.70 for |z| >= 2.0 (REF-06)
    oof_model = "ridge_linear"
    oof_scen = "selecao_atributos_correlacao_top_15_intra_fold"
    oof_full = f"{oof_model}/{oof_scen}"
    assert 42 < len(oof_full) <= 64
    loaded_oof = replace(
        loaded,
        leader_oof_predictions={
            "model_id": oof_model,
            "scenario_id": oof_scen,
            "task_type": "REGRESSION",
            "y_true": [1.0, 2.0, 3.0, 4.0],
            "y_pred": [1.1, 1.9, 3.05, 3.95],
        },
    )
    spec_oof = build_leader_oof_figure_spec(loaded_oof)
    assert spec_oof is not None
    assert oof_full in spec_oof.title

    scatter_calls: list[dict[str, Any]] = []
    orig_scatter = matplotlib.axes.Axes.scatter

    def _spy_scatter(self: Any, *args: Any, **kwargs: Any) -> Any:
        scatter_calls.append(dict(kwargs))
        return orig_scatter(self, *args, **kwargs)

    monkeypatch.setattr(matplotlib.axes.Axes, "scatter", _spy_scatter)

    rng = np.random.default_rng(2026)
    res_vals = rng.normal(0.0, 1.0, size=1500)
    res_vals[:15] -= 4.5
    res_vals[-15:] += 4.5
    diag_payload = {
        "configurations": [
            {
                "model_id": oof_model,
                "scenario_id": oof_scen,
                "lilliefors_p": 0.0142,
                "preferred_family": "STUDENT_T",
                "y_pred": rng.normal(10.0, 2.0, size=1500).tolist(),
                "residuals": res_vals.tolist(),
            }
        ]
    }
    svg_res = render_residuals_diagnostic_figure(diag_payload, "svg").decode("utf-8")
    assert oof_full in svg_res
    assert "#004d40" in svg_res.lower()
    tail_calls = [c for c in scatter_calls if str(c.get("color", "")).lower() == "#004d40"]
    assert tail_calls, "Expected high-contrast Q-Q tail scatter call"
    assert all(float(c.get("alpha", 0.0)) >= 0.70 for c in tail_calls)


def test_m23_2_c5_package_force_cleans_stale_figures_and_invariants(tmp_path: Path) -> None:
    """C5 (REF-07, CA-E6-01, XCUT-02): force=True cleans stale figures/fig_*, preserves non-fig_*, keeps Stage 6 read-only, and zero scipy imports."""
    exp_dir = _build_synthetic_m23_2_experiment(
        tmp_path / "exp_c5",
        scenarios=["sc_0", "sc_1"],
        comparison_scope=ComparisonScope.ALL_PAIRWISE,
        baseline_config=None,
    )
    runs_before = _snapshot_tree_hashes(exp_dir / "runs")
    stats_before = _snapshot_tree_hashes(exp_dir / "statistics")

    loaded = load_experiment_artifacts_readonly(exp_dir)
    pkg_dir = tmp_path / "pkg_c5"
    build_reproducibility_package(
        loaded,
        output_dir=pkg_dir,
        mode=PackageMode.FULL_PACKAGE,
        declarations=ResearcherDeclarations(scientific_objective="M23.2 E2E check"),
        source_experiment_dir=exp_dir,
    )

    # Plant stale fig_* artifacts and a custom non-fig_* user file
    figures_dir = pkg_dir / "figures"
    stale_1 = figures_dir / "fig_d_predictive_performance.png"
    stale_2 = figures_dir / "fig_g_model_specific_artifacts.svg"
    custom_note = figures_dir / "custom_notes.txt"
    stale_1.write_bytes(b"stale-png-bytes")
    stale_2.write_text("<svg>stale</svg>", encoding="utf-8")
    custom_note.write_text("keep-me", encoding="utf-8")

    manifest = build_reproducibility_package(
        loaded,
        output_dir=pkg_dir,
        mode=PackageMode.FULL_PACKAGE,
        declarations=ResearcherDeclarations(scientific_objective="M23.2 E2E check"),
        source_experiment_dir=exp_dir,
        force=True,
    )
    assert manifest.experiment_id == "exp_m23_2_e2e"
    assert not stale_1.exists()
    assert not stale_2.exists()
    assert custom_note.is_file() and custom_note.read_text(encoding="utf-8") == "keep-me"
    assert any(p.startswith("figures/fig_") for p in manifest.exported_files)

    # CA-E6-01: Stage 6 must never mutate runs/ or statistics/
    assert _snapshot_tree_hashes(exp_dir / "runs") == runs_before
    assert _snapshot_tree_hashes(exp_dir / "statistics") == stats_before

    # XCUT-02: Zero scipy imports in Stage 6 modified modules
    repo_root = Path(__file__).resolve().parents[3]
    for rel_mod in (
        "src/experimental_ml/reporting/figures.py",
        "src/experimental_ml/reporting/packaging.py",
    ):
        tree = ast.parse((repo_root / rel_mod).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith("scipy"), f"Forbidden scipy import in {rel_mod}"
            elif isinstance(node, ast.ImportFrom):
                mod_name = node.module or ""
                assert not mod_name.startswith("scipy"), f"Forbidden scipy import in {rel_mod}"
