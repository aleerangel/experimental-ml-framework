"""Unit tests for deterministic pure-Python/NumPy figure builders and renderers (REP-04, XCUT-02)."""

from pathlib import Path
import struct
import pytest

from experimental_ml.core.enums import MetricStatus
from experimental_ml.core.findings import ConfigurationError
from experimental_ml.core.types import ObservationId
from experimental_ml.metrics.types import MetricDirection, MetricEvaluationScope, MetricValue
from experimental_ml.reporting.figures import build_figure_spec, render_figure
from experimental_ml.reporting.loader import load_experiment_artifacts_readonly
from experimental_ml.reporting.types import ReportFamily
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


def _create_fig_experiment(exp_dir: Path) -> None:
    n_folds = 5
    folds = tuple(
        FoldPartition(
            fold_index=i,
            train_ids=tuple(ObservationId(f"tr_{i}_{k}") for k in range(40)),
            val_ids=tuple(ObservationId(f"va_{i}_{k}") for k in range(10)),
        )
        for i in range(n_folds)
    )
    plan = PartitionPlan(
        plan_id="pp_fig",
        source_dataset_hash="a" * 64,
        regime=EvaluationRegime.CV_ONLY,
        strategy=PartitionStrategy.KFOLD,
        development_ids=tuple(ObservationId(f"d_{k}") for k in range(50)),
        holdout_ids=(),
        folds=folds,
        config=PartitionConfig(PartitionStrategy.KFOLD, EvaluationRegime.CV_ONLY, n_splits=n_folds),
    )
    sum1 = ConfigurationSummary(
        model_id="m1",
        scenario_id="s1",
        total_folds=5,
        completed_folds=5,
        failed_folds=0,
        cancelled_folds=0,
        coverage=1.0,
        coverage_status=CoverageStatus.VALID,
        completed_fold_ids=tuple(f"fold_{i}" for i in range(5)),
        failed_fold_ids=(),
        cancelled_fold_ids=(),
        fold_metrics={
            f"fold_{i}": {
                "rmse": MetricValue("rmse", 1.0 + 0.01 * i, MetricStatus.VALID, MetricDirection.MINIMIZE, MetricEvaluationScope.PER_FOLD, 10)
            }
            for i in range(5)
        },
        aggregated_metrics={
            "rmse": AggregatedMetricStats(5, 5, MetricStatus.VALID, 1.02, 0.0158, 1.02, 0.02, 1.01, 1.03, 1.00, 1.04)
        },
        pooled_oof_metrics={},
        aggregated_timing=None,
        feature_stability=None,
    )
    sum_nan = ConfigurationSummary(
        model_id="m_nan",
        scenario_id="s1",
        total_folds=5,
        completed_folds=5,
        failed_folds=0,
        cancelled_folds=0,
        coverage=1.0,
        coverage_status=CoverageStatus.VALID,
        completed_fold_ids=tuple(f"fold_{i}" for i in range(5)),
        failed_fold_ids=(),
        cancelled_fold_ids=(),
        fold_metrics={
            f"fold_{i}": {
                "rmse": MetricValue("rmse", float("nan"), MetricStatus.UNDEFINED_NAN, MetricDirection.MINIMIZE, MetricEvaluationScope.PER_FOLD, 10)
            }
            for i in range(5)
        },
        aggregated_metrics={
            "rmse": AggregatedMetricStats(0, 5, MetricStatus.UNDEFINED_NAN, None, None, None, None, None, None, None, None)
        },
        pooled_oof_metrics={},
        aggregated_timing=None,
        feature_stability=None,
    )
    consol = DescriptiveConsolidation("exp_fig", plan.plan_id, 2, {("m1", "s1"): sum1, ("m_nan", "s1"): sum_nan}, "2026-11-16T00:00:00Z")
    suit = evaluate_method_suitability(plan, consol)
    spec = ComparisonSpec(("rmse",), {"rmse": MetricDirection.MINIMIZE}, ComparisonScope.ALL_PAIRWISE, multiplicity_method=MultiplicityMethod.HOLM_BONFERRONI)
    comp = run_statistical_comparisons(consol, plan, spec, suit)
    pareto = compute_pareto_frontier(consol, MultiObjectiveSpec((ObjectiveSpec("rmse", MetricDirection.MINIMIZE),)))
    conc = synthesize_conclusions(consol, suit, comp, "rmse", MetricDirection.MINIMIZE, pareto)
    save_statistics_artifacts(exp_dir / "statistics", consol, suit, comp, conc, pareto=pareto)


def test_m72_01_build_figure_spec_excludes_nan_and_provenance(tmp_path: Path) -> None:
    """C1: build_figure_spec excludes UNDEFINED_NAN points, logs in notes, and uses relative provenance."""
    _create_fig_experiment(tmp_path)
    loaded = load_experiment_artifacts_readonly(tmp_path)

    plot_d = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded, metric_name="rmse")
    assert all(not Path(p).is_absolute() for p in plot_d.provenance.source_relative_paths)
    assert len(plot_d.series) >= 1
    assert plot_d.series[0].x_values == ("m1/s1",)
    assert any("m_nan/s1" in n and "UNDEFINED_NAN" in n for n in plot_d.notes)


def test_m72_01_render_figure_svg_png_300dpi_pdf_deterministic(tmp_path: Path) -> None:
    """C2: render_figure outputs deterministic valid SVG, 300 DPI PNG (pHYs=11811), and PDF 1.4."""
    _create_fig_experiment(tmp_path)
    loaded = load_experiment_artifacts_readonly(tmp_path)
    plot_d = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded, metric_name="rmse")

    # SVG
    svg1 = render_figure(plot_d, "svg")
    svg2 = render_figure(plot_d, "svg")
    assert svg1 == svg2
    svg_str = svg1.decode("utf-8")
    assert svg_str.startswith("<svg ") and "</svg>" in svg_str

    # PNG with 300 DPI pHYs chunk (11811 px/m)
    png1 = render_figure(plot_d, "png")
    png2 = render_figure(plot_d, "png")
    assert png1 == png2
    assert png1[:8] == b"\x89PNG\r\n\x1a\n"
    assert b"pHYs" in png1
    phys_idx = png1.index(b"pHYs")
    ppu_x, ppu_y, unit = struct.unpack(">IIB", png1[phys_idx + 4 : phys_idx + 13])
    assert ppu_x == 11811 and ppu_y == 11811 and unit == 1

    # PDF 1.4
    pdf1 = render_figure(plot_d, "pdf")
    pdf2 = render_figure(plot_d, "pdf")
    assert pdf1 == pdf2
    assert pdf1.startswith(b"%PDF-1.4")
    assert b"%%EOF" in pdf1


def test_m72_01_unsupported_format_raises(tmp_path: Path) -> None:
    """C3: Unsupported figure format raises ConfigurationError."""
    _create_fig_experiment(tmp_path)
    loaded = load_experiment_artifacts_readonly(tmp_path)
    plot_d = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded, metric_name="rmse")

    with pytest.raises(ConfigurationError):
        render_figure(plot_d, "bmp")


def test_m10_figures_pareto_paired_parity_and_formats(tmp_path: Path) -> None:
    """C2 (M10/M23): Figures use real numeric (x, y) in Pareto, Δ=0 in FOREST_CI, SCATTER_PARITY, and valid PNG/SVG/PDF."""
    from experimental_ml.reporting.types import PlotSeries, PlotSpecification, PlotType

    _create_multimetric_experiment(tmp_path)
    loaded = load_experiment_artifacts_readonly(tmp_path)

    # 1. FOREST_CI has reference_y=0.0 and renders SVG with reference line
    plot_e = build_figure_spec(ReportFamily.E_STATISTICAL_COMPARISONS, loaded, metric_name="rmse")
    assert plot_e is not None
    assert plot_e.plot_type == PlotType.FOREST_CI
    assert plot_e.reference_y == 0.0
    svg_e = render_figure(plot_e, "svg").decode("utf-8")
    assert "Δ = 0" in svg_e

    # 2. PARETO_TRADEOFF preserves real numeric x_values (not index 0..n-1) and point_labels
    plot_f = build_figure_spec(ReportFamily.F_STABILITY_COST_PARETO, loaded, metric_name="rmse")
    assert plot_f is not None
    assert plot_f.plot_type == PlotType.PARETO_TRADEOFF
    assert all(isinstance(x, float) for x in plot_f.series[0].x_values)
    assert len(plot_f.series[0].point_labels) == len(plot_f.series[0].x_values)
    assert render_figure(plot_f, "png")[:8] == b"\x89PNG\r\n\x1a\n"
    assert render_figure(plot_f, "pdf").startswith(b"%PDF-1.4")

    # 3. SCATTER_PARITY renders cleanly in all 3 formats
    prov = plot_e.provenance
    parity_spec = PlotSpecification(
        plot_id="fig_parity",
        family=ReportFamily.D_PREDICTIVE_PERFORMANCE,
        plot_type=PlotType.SCATTER_PARITY,
        title="Paridade Predito vs. Observado",
        x_label="Observado",
        y_label="Predito",
        series=(PlotSeries("OOF", (1.0, 2.0, 3.0), (1.1, 1.9, 3.05)),),
        notes=(),
        provenance=prov,
    )
    assert render_figure(parity_spec, "svg").decode("utf-8").startswith("<svg ")
    assert render_figure(parity_spec, "png")[:8] == b"\x89PNG\r\n\x1a\n"
    assert render_figure(parity_spec, "pdf").startswith(b"%PDF-1.4")


def test_m11_1_figure_d_train_vs_test_series(tmp_path: Path) -> None:
    """M23/M11.1: Figure D renders clean HORIZONTAL_RANKING without raw DEV_CV or merged Treino bars."""
    from dataclasses import replace
    from experimental_ml.core.enums import MetricStatus
    from experimental_ml.reporting.types import PlotType
    from experimental_ml.statistics.types import AggregatedMetricStats

    _create_fig_experiment(tmp_path)
    loaded = load_experiment_artifacts_readonly(tmp_path)
    cfg_key = ("m1", "s1")
    orig_summary = loaded.statistics.consolidation.configurations[cfg_key]
    updated_summary = replace(
        orig_summary,
        aggregated_train_metrics={
            "rmse": AggregatedMetricStats(n_valid=2, n_total=2, status=MetricStatus.VALID, mean=0.2, std=0.02)
        },
    )
    new_configs = dict(loaded.statistics.consolidation.configurations)
    new_configs[cfg_key] = updated_summary
    new_consol = replace(loaded.statistics.consolidation, configurations=new_configs)
    new_stats = replace(loaded.statistics, consolidation=new_consol)
    loaded_with_train = replace(loaded, statistics=new_stats)

    spec_d = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded_with_train, metric_name="rmse")
    assert spec_d is not None
    assert spec_d.plot_type == PlotType.HORIZONTAL_RANKING
    series_names = [s.name for s in spec_d.series]
    assert "Validação Cruzada" in series_names
    assert all("DEV_CV" not in name and "(Treino)" not in name for name in series_names)
    assert render_figure(spec_d, "svg").decode("utf-8").startswith("<svg ")
    assert render_figure(spec_d, "png")[:8] == b"\x89PNG\r\n\x1a\n"
    assert render_figure(spec_d, "pdf").startswith(b"%PDF-1.4")


def test_m11_2_residuals_qq_plot_formats() -> None:
    """M11.2 (T3): render_residuals_diagnostic_figure outputs PNG, SVG, and PDF."""
    import numpy as np
    from experimental_ml.reporting.figures import render_residuals_diagnostic_figure

    rng = np.random.default_rng(10)
    y_pred = rng.normal(10.0, 2.0, 50)
    res = rng.normal(0.0, 0.5, 50)
    payload = {
        "configurations": [
            {
                "model_id": "ridge",
                "scenario_id": "sc1",
                "lilliefors_p": 0.42,
                "preferred_family": "NORMAL",
                "y_pred": y_pred.tolist(),
                "residuals": res.tolist(),
            }
        ]
    }
    assert render_residuals_diagnostic_figure(payload, "png")[:8] == b"\x89PNG\r\n\x1a\n"
    assert render_residuals_diagnostic_figure(payload, "svg").decode("utf-8").startswith("<svg ")
    assert render_residuals_diagnostic_figure(payload, "pdf").startswith(b"%PDF-1.4")


def test_m23_t1_reporting_types_extensions_and_immutability(tmp_path: Path) -> None:
    """M23 (T1): New PlotType members, PlotSeries fields, PlotSpecification.metadata, and LoadedExperimentData.leader_oof_predictions."""
    from dataclasses import replace
    from types import MappingProxyType

    from experimental_ml.reporting.types import (
        ArtifactProvenance,
        PlotSeries,
        PlotSpecification,
        PlotType,
    )

    # 1. New PlotType enum members
    assert PlotType.HORIZONTAL_RANKING == "HORIZONTAL_RANKING"
    assert PlotType.FOREST_CI == "FOREST_CI"
    assert PlotType.DUMBBELL_TRAIN_VAL == "DUMBBELL_TRAIN_VAL"
    assert PlotType.CONFUSION_MATRIX == "CONFUSION_MATRIX"

    # 2. PlotSeries backward-compatible defaults and coercion
    series_default = PlotSeries(name="s0", x_values=("a", "b"), y_values=(1.0, 2.0))
    assert series_default.annotations == ()
    assert series_default.is_baseline == ()
    assert series_default.x_err is None

    series_ext = PlotSeries(
        name="s1",
        x_values=(1.0, 2.0),
        y_values=(0.5, 0.8),
        annotations=["0.50 ± 0.05", 42],  # type: ignore[arg-type]
        is_baseline=[0, 1],  # type: ignore[arg-type]
        x_err=[0.1, 0.2],  # type: ignore[arg-type]
    )
    assert series_ext.annotations == ("0.50 ± 0.05", "42")
    assert series_ext.is_baseline == (False, True)
    assert series_ext.x_err == (0.1, 0.2)

    # 3. PlotSpecification.metadata default & frozen MappingProxyType
    prov = ArtifactProvenance(
        artifact_id="fig_m23_t1",
        artifact_type="figure",
        family=ReportFamily.D_PREDICTIVE_PERFORMANCE,
        experiment_id="exp_fig",
        partition_plan_id="pp_fig",
        model_ids=("m1",),
        scenario_ids=("s1",),
        metrics=("rmse",),
        source_relative_paths=("statistics/descriptive_consolidation.json",),
        created_at_utc="2026-12-07T00:00:00Z",
    )
    spec_default = PlotSpecification(
        plot_id="fig_default",
        family=ReportFamily.D_PREDICTIVE_PERFORMANCE,
        plot_type=PlotType.HORIZONTAL_RANKING,
        title="Ranking",
        x_label="RMSE",
        y_label="Config",
        series=(series_ext,),
        notes=(),
        provenance=prov,
    )
    assert isinstance(spec_default.metadata, MappingProxyType)
    assert dict(spec_default.metadata) == {}

    spec_meta = PlotSpecification(
        plot_id="fig_meta",
        family=ReportFamily.F_STABILITY_COST_PARETO,
        plot_type=PlotType.PARETO_TRADEOFF,
        title="Pareto",
        x_label="X",
        y_label="Y",
        series=(series_ext,),
        notes=(),
        provenance=prov,
        metadata={"n_outliers_clipped": 2, "top_n": 15},
    )
    assert isinstance(spec_meta.metadata, MappingProxyType)
    assert spec_meta.metadata["n_outliers_clipped"] == 2
    with pytest.raises(TypeError):
        spec_meta.metadata["top_n"] = 10  # type: ignore[index]

    # 4. LoadedExperimentData.leader_oof_predictions default & frozen MappingProxyType
    _create_fig_experiment(tmp_path)
    loaded = load_experiment_artifacts_readonly(tmp_path)
    assert loaded.leader_oof_predictions is None

    loaded_with_oof = replace(
        loaded,
        leader_oof_predictions={"model_id": "m1", "scenario_id": "s1", "y_true": [1.0, 2.0]},
    )
    assert isinstance(loaded_with_oof.leader_oof_predictions, MappingProxyType)
    assert loaded_with_oof.leader_oof_predictions["model_id"] == "m1"
    with pytest.raises(TypeError):
        loaded_with_oof.leader_oof_predictions["model_id"] = "m2"  # type: ignore[index]


def _create_multimetric_experiment(exp_dir: Path, primary_metric: str = "rmse") -> None:
    """Create a synthetic multi-model, multi-scenario, multi-metric experiment for M23 T2 tests."""
    n_folds = 3
    folds = tuple(
        FoldPartition(
            fold_index=i,
            train_ids=tuple(ObservationId(f"tr_{i}_{k}") for k in range(20)),
            val_ids=tuple(ObservationId(f"va_{i}_{k}") for k in range(5)),
        )
        for i in range(n_folds)
    )
    plan = PartitionPlan(
        plan_id="pp_m23_t2",
        source_dataset_hash="b" * 64,
        regime=EvaluationRegime.CV_ONLY,
        strategy=PartitionStrategy.KFOLD,
        development_ids=tuple(ObservationId(f"d_{k}") for k in range(25)),
        holdout_ids=(),
        folds=folds,
        config=PartitionConfig(PartitionStrategy.KFOLD, EvaluationRegime.CV_ONLY, n_splits=n_folds),
    )

    configs: dict[tuple[str, str], ConfigurationSummary] = {}
    grid = [
        ("m1", "s1", 1.0, 0.8, 0.90),
        ("m1", "s2", 1.2, 0.9, 0.85),
        ("m2", "s1", 1.5, 1.1, 0.80),
        ("m2", "s2", 1.8, 1.3, 0.75),
    ]
    for m_id, s_id, rmse_v, mae_v, r2_v in grid:
        configs[(m_id, s_id)] = ConfigurationSummary(
            model_id=m_id,
            scenario_id=s_id,
            total_folds=n_folds,
            completed_folds=n_folds,
            failed_folds=0,
            cancelled_folds=0,
            coverage=1.0,
            coverage_status=CoverageStatus.VALID,
            completed_fold_ids=tuple(f"fold_{i}" for i in range(n_folds)),
            failed_fold_ids=(),
            cancelled_fold_ids=(),
            fold_metrics={
                f"fold_{i}": {
                    "rmse": MetricValue("rmse", rmse_v + 0.01 * i, MetricStatus.VALID, MetricDirection.MINIMIZE, MetricEvaluationScope.PER_FOLD, 5),
                    "mae": MetricValue("mae", mae_v + 0.01 * i, MetricStatus.VALID, MetricDirection.MINIMIZE, MetricEvaluationScope.PER_FOLD, 5),
                    "r2": MetricValue("r2", r2_v - 0.01 * i, MetricStatus.VALID, MetricDirection.MAXIMIZE, MetricEvaluationScope.PER_FOLD, 5),
                }
                for i in range(n_folds)
            },
            aggregated_metrics={
                "mae": AggregatedMetricStats(n_folds, n_folds, MetricStatus.VALID, mae_v, 0.01, mae_v, 0.01, mae_v, mae_v, mae_v, mae_v),
                "r2": AggregatedMetricStats(n_folds, n_folds, MetricStatus.VALID, r2_v, 0.01, r2_v, 0.01, r2_v, r2_v, r2_v, r2_v),
                "rmse": AggregatedMetricStats(n_folds, n_folds, MetricStatus.VALID, rmse_v, 0.01, rmse_v, 0.01, rmse_v, rmse_v, rmse_v, rmse_v),
            },
            pooled_oof_metrics={},
            aggregated_timing=None,
            feature_stability=None,
        )

    consol = DescriptiveConsolidation("exp_m23_t2", plan.plan_id, len(configs), configs, "2026-12-07T00:00:00Z")
    suit = evaluate_method_suitability(plan, consol)
    spec = ComparisonSpec(("rmse", "mae", "r2"), {"rmse": MetricDirection.MINIMIZE, "mae": MetricDirection.MINIMIZE, "r2": MetricDirection.MAXIMIZE}, ComparisonScope.ALL_PAIRWISE, multiplicity_method=MultiplicityMethod.HOLM_BONFERRONI)
    comp = run_statistical_comparisons(consol, plan, spec, suit)
    pareto = compute_pareto_frontier(consol, MultiObjectiveSpec((ObjectiveSpec("rmse", MetricDirection.MINIMIZE),)))
    direction = MetricDirection.MAXIMIZE if primary_metric == "r2" else MetricDirection.MINIMIZE
    conc = synthesize_conclusions(consol, suit, comp, primary_metric, direction, pareto)
    save_statistics_artifacts(exp_dir / "statistics", consol, suit, comp, conc, pareto=pareto)


def test_m23_t2_select_report_content_full_lab_filters_and_primary_metric_first(tmp_path: Path) -> None:
    """M23 (T2, FIG-01, FIG-02): FULL_LAB respects non-empty filters and places primary_metric at index 0."""
    from experimental_ml.reporting.loader import select_report_content
    from experimental_ml.reporting.types import ReportAudience, ReportContentSelection

    _create_multimetric_experiment(tmp_path, primary_metric="rmse")
    loaded = load_experiment_artifacts_readonly(tmp_path)

    # 1. Default FULL_LAB keeps all items, with primary_metric ("rmse") at index 0 ahead of "mae", "r2"
    full_default = select_report_content(loaded, ReportContentSelection(audience=ReportAudience.FULL_LAB))
    assert full_default.families == tuple(ReportFamily)
    assert full_default.model_ids == ("m1", "m2")
    assert full_default.scenario_ids == ("s1", "s2")
    assert full_default.metric_ids == ("rmse", "mae", "r2")

    # 2. Filtered FULL_LAB intersects requested families/models/scenarios/metrics with available items
    full_filtered = select_report_content(
        loaded,
        ReportContentSelection(
            audience=ReportAudience.FULL_LAB,
            families=(ReportFamily.F_STABILITY_COST_PARETO, ReportFamily.D_PREDICTIVE_PERFORMANCE),
            model_ids=("m2", "m_nonexistent"),
            scenario_ids=("s2", "s_missing"),
            metric_ids=("r2", "rmse", "metric_missing"),
        ),
    )
    assert full_filtered.audience == ReportAudience.FULL_LAB
    assert full_filtered.families == (
        ReportFamily.D_PREDICTIVE_PERFORMANCE,
        ReportFamily.F_STABILITY_COST_PARETO,
    )
    assert full_filtered.model_ids == ("m2",)
    assert full_filtered.scenario_ids == ("s2",)
    assert full_filtered.metric_ids == ("rmse", "r2")

    # 3. Secondary-only selection omits primary_metric and stays lexicographical
    secondary_only = select_report_content(
        loaded,
        ReportContentSelection(
            audience=ReportAudience.ARTICLE_COMPACT,
            metric_ids=("r2", "mae"),
        ),
    )
    assert secondary_only.metric_ids == ("mae", "r2")


def test_m23_t2_readonly_loader_loads_leader_oof_predictions(tmp_path: Path) -> None:
    """M23 (T2, FIG-08, CA-E6-01): load_experiment_artifacts_readonly loads optional leader OOF strictly read-only."""
    from types import MappingProxyType
    from experimental_ml.core.storage import write_json_atomic

    _create_multimetric_experiment(tmp_path, primary_metric="rmse")

    # Without OOF file on disk -> leader_oof_predictions is None
    loaded_absent = load_experiment_artifacts_readonly(tmp_path)
    assert loaded_absent.statistics.conclusion.observed_leader == ("m1", "s1")
    assert loaded_absent.leader_oof_predictions is None

    # Create leader OOF artifact on disk
    oof_path = tmp_path / "runs" / "oof" / "oof_m1__s1.json"
    oof_path.parent.mkdir(parents=True, exist_ok=True)
    oof_payload = {
        "model_id": "m1",
        "scenario_id": "s1",
        "task_type": "REGRESSION",
        "y_true": [1.0, 2.0, 3.0],
        "y_pred": [1.05, 1.95, 3.02],
        "y_std": [0.05, 0.04, 0.06],
    }
    write_json_atomic(oof_path, oof_payload, overwrite=True)

    snapshot_before = sorted(
        (str(p.relative_to(tmp_path)), p.stat().st_mtime_ns)
        for p in tmp_path.rglob("*")
        if p.is_file()
    )

    loaded_present = load_experiment_artifacts_readonly(tmp_path)

    snapshot_after = sorted(
        (str(p.relative_to(tmp_path)), p.stat().st_mtime_ns)
        for p in tmp_path.rglob("*")
        if p.is_file()
    )
    assert snapshot_after == snapshot_before
    assert isinstance(loaded_present.leader_oof_predictions, MappingProxyType)
    assert loaded_present.leader_oof_predictions["model_id"] == "m1"
    assert loaded_present.leader_oof_predictions["scenario_id"] == "s1"
    assert loaded_present.leader_oof_predictions["y_true"] == [1.0, 2.0, 3.0]


def _create_high_cardinality_experiment(
    exp_dir: Path,
    *,
    n_models: int = 8,
    n_scenarios: int = 3,
    include_extreme_baseline: bool = True,
    baseline_wins: bool = False,
) -> None:
    """Create a synthetic high-cardinality experiment for M23 T3/T4/T5 unit tests."""
    n_folds = 3
    folds = tuple(
        FoldPartition(
            fold_index=i,
            train_ids=tuple(ObservationId(f"tr_{i}_{k}") for k in range(20)),
            val_ids=tuple(ObservationId(f"va_{i}_{k}") for k in range(5)),
        )
        for i in range(n_folds)
    )
    plan = PartitionPlan(
        plan_id="pp_m23_hc",
        source_dataset_hash="c" * 64,
        regime=EvaluationRegime.CV_ONLY,
        strategy=PartitionStrategy.KFOLD,
        development_ids=tuple(ObservationId(f"d_{k}") for k in range(25)),
        holdout_ids=(),
        folds=folds,
        config=PartitionConfig(PartitionStrategy.KFOLD, EvaluationRegime.CV_ONLY, n_splits=n_folds),
    )

    configs: dict[tuple[str, str], ConfigurationSummary] = {}
    model_names = [f"modelo_experimental_muito_longo_{i:02d}_alpha_beta" for i in range(n_models)]
    if include_extreme_baseline:
        model_names.append("dummy_baseline_ref")
    scenario_names = [f"cenario_sintetico_{j:02d}" for j in range(n_scenarios)]

    for m_idx, m_id in enumerate(model_names):
        is_base = "dummy" in m_id
        for s_idx, s_id in enumerate(scenario_names):
            if is_base:
                rmse_v = 0.05 if baseline_wins else (120.0 + s_idx * 5.0)
                r2_v = 0.99 if baseline_wins else (-5.0 - s_idx)
            else:
                rmse_v = 1.0 + 0.15 * m_idx + 0.05 * s_idx
                r2_v = 0.92 - 0.03 * m_idx - 0.01 * s_idx

            configs[(m_id, s_id)] = ConfigurationSummary(
                model_id=m_id,
                scenario_id=s_id,
                total_folds=n_folds,
                completed_folds=n_folds,
                failed_folds=0,
                cancelled_folds=0,
                coverage=1.0,
                coverage_status=CoverageStatus.VALID,
                completed_fold_ids=tuple(f"fold_{i}" for i in range(n_folds)),
                failed_fold_ids=(),
                cancelled_fold_ids=(),
                fold_metrics={
                    f"fold_{i}": {
                        "rmse": MetricValue("rmse", rmse_v + 0.01 * i, MetricStatus.VALID, MetricDirection.MINIMIZE, MetricEvaluationScope.PER_FOLD, 5),
                        "r2": MetricValue("r2", r2_v - 0.005 * i, MetricStatus.VALID, MetricDirection.MAXIMIZE, MetricEvaluationScope.PER_FOLD, 5),
                    }
                    for i in range(n_folds)
                },
                aggregated_metrics={
                    "rmse": AggregatedMetricStats(n_folds, n_folds, MetricStatus.VALID, rmse_v, 0.01, rmse_v, 0.01, rmse_v, rmse_v, rmse_v, rmse_v),
                    "r2": AggregatedMetricStats(n_folds, n_folds, MetricStatus.VALID, r2_v, 0.005, r2_v, 0.005, r2_v, r2_v, r2_v, r2_v),
                },
                pooled_oof_metrics={},
                aggregated_timing=None,
                feature_stability=None,
            )

    consol = DescriptiveConsolidation("exp_m23_hc", plan.plan_id, len(configs), configs, "2026-12-07T00:00:00Z")
    suit = evaluate_method_suitability(plan, consol)
    spec = ComparisonSpec(
        ("rmse", "r2"),
        {"rmse": MetricDirection.MINIMIZE, "r2": MetricDirection.MAXIMIZE},
        ComparisonScope.ALL_PAIRWISE,
        multiplicity_method=MultiplicityMethod.HOLM_BONFERRONI,
    )
    comp = run_statistical_comparisons(consol, plan, spec, suit)
    pareto = compute_pareto_frontier(
        consol,
        MultiObjectiveSpec((ObjectiveSpec("rmse", MetricDirection.MINIMIZE), ObjectiveSpec("r2", MetricDirection.MAXIMIZE))),
    )
    conc = synthesize_conclusions(consol, suit, comp, "rmse", MetricDirection.MINIMIZE, pareto)
    save_statistics_artifacts(exp_dir / "statistics", consol, suit, comp, conc, pareto=pareto)


def test_m23_t3_family_d_horizontal_ranking_top_n_baseline_and_theme(tmp_path: Path) -> None:
    """M23 (T3, FIG-04, FIG-09): Family D horizontal ranking, direction order, baseline separator, Okabe-Ito, no rcParams leak."""
    import matplotlib.pyplot as plt
    from experimental_ml.reporting.types import PlotType

    _create_high_cardinality_experiment(tmp_path / "exp1", n_models=6, n_scenarios=3, include_extreme_baseline=True)
    loaded = load_experiment_artifacts_readonly(tmp_path / "exp1")

    with pytest.raises(ConfigurationError):
        build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded, metric_name="rmse", top_n=0)

    # MINIMIZE metric (rmse): best (lowest) first, capped at top_n=5; extreme dummy outliers omitted in notes (REF-02)
    spec_rmse = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded, metric_name="rmse", top_n=5)
    assert spec_rmse is not None
    assert spec_rmse.plot_type == PlotType.HORIZONTAL_RANKING
    s0 = spec_rmse.series[0]
    assert len(s0.x_values) == 5
    assert list(s0.y_values[:5]) == sorted(s0.y_values[:5])
    assert all(not b for b in s0.is_baseline[:5])
    assert "omitted_outlier_baselines" in spec_rmse.metadata
    assert any("fora da escala competitiva" in n for n in spec_rmse.notes)
    assert all(len(lbl) <= 56 for lbl in s0.x_values)
    assert len(set(s0.x_values)) == len(s0.x_values)
    assert all("±" in ann for ann in s0.annotations)

    # Scientific baseline_config outside Top-N -> appended as 1 bar below separator with Okabe-Ito vermilion
    from dataclasses import replace
    sci_base_cfg = ("modelo_experimental_muito_longo_05_alpha_beta", "cenario_sintetico_02")
    new_comp_spec = replace(loaded.statistics.comparisons.comparison_spec, baseline_config=sci_base_cfg)
    loaded_sci = replace(
        loaded,
        statistics=replace(
            loaded.statistics,
            comparisons=replace(loaded.statistics.comparisons, comparison_spec=new_comp_spec),
        ),
    )
    spec_rmse_sci = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded_sci, metric_name="rmse", top_n=5)
    assert spec_rmse_sci is not None
    assert spec_rmse_sci.metadata["separator_after_index"] == 4
    assert len(spec_rmse_sci.series[0].x_values) == 6
    assert spec_rmse_sci.series[0].is_baseline == (False, False, False, False, False, True)

    # MAXIMIZE metric (r2): best (highest) first
    spec_r2 = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded, metric_name="r2", top_n=5)
    assert spec_r2 is not None
    assert spec_r2.plot_id == "fig_family_d_r2"
    assert list(spec_r2.series[0].y_values[:5]) == sorted(spec_r2.series[0].y_values[:5], reverse=True)

    # Baseline already inside Top-N -> highlighted in-place without duplication or separator
    _create_high_cardinality_experiment(tmp_path / "exp2", n_models=4, n_scenarios=1, include_extreme_baseline=True, baseline_wins=True)
    loaded_bw = load_experiment_artifacts_readonly(tmp_path / "exp2")
    spec_bw = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded_bw, metric_name="rmse", top_n=3)
    assert spec_bw is not None
    assert "separator_after_index" not in spec_bw.metadata
    assert len(spec_bw.series[0].x_values) == 3
    assert spec_bw.series[0].is_baseline == (True, False, False)

    # Render SVG and verify Okabe-Ito colors, zero raw tokens, no global rcParams mutation, no open figures
    rc_before = dict(plt.rcParams)
    svg_str = render_figure(spec_rmse_sci, "svg").decode("utf-8")
    assert "#0072b2" in svg_str.lower()
    assert "#d55e00" in svg_str.lower()
    for forbidden in ("DEV_CV", "FINAL_HOLDOUT", "A_DATA_CHARACTERIZATION", "total_configs"):
        assert forbidden not in svg_str
    assert plt.get_fignums() == []
    assert plt.rcParams["figure.constrained_layout.use"] == rc_before["figure.constrained_layout.use"]


def test_m23_t3_family_d_heatmap_and_text_suppression(tmp_path: Path) -> None:
    """M23 (T3, FIG-04): build_family_d_heatmap_spec requires >=2x2 and suppresses cell text when >120 cells."""
    from experimental_ml.reporting.figures import build_family_d_heatmap_spec
    from experimental_ml.reporting.types import PlotType

    # Single scenario -> returns None
    _create_fig_experiment(tmp_path / "single_sc")
    loaded_single = load_experiment_artifacts_readonly(tmp_path / "single_sc")
    assert build_family_d_heatmap_spec(loaded_single, metric_name="rmse") is None

    # 3x2 = 6 cells <= 120 -> text enabled
    _create_high_cardinality_experiment(tmp_path / "small_grid", n_models=2, n_scenarios=2, include_extreme_baseline=True)
    loaded_small = load_experiment_artifacts_readonly(tmp_path / "small_grid")
    hm_small = build_family_d_heatmap_spec(loaded_small, metric_name="rmse")
    assert hm_small is not None
    assert hm_small.plot_type == PlotType.HEATMAP
    assert hm_small.metadata["suppress_cell_text"] is False
    assert render_figure(hm_small, "svg").decode("utf-8").startswith("<svg ")

    # 12x11 = 132 cells > 120 -> text suppressed
    _create_high_cardinality_experiment(tmp_path / "large_grid", n_models=11, n_scenarios=11, include_extreme_baseline=True)
    loaded_large = load_experiment_artifacts_readonly(tmp_path / "large_grid")
    hm_large = build_family_d_heatmap_spec(loaded_large, metric_name="rmse")
    assert hm_large is not None
    assert hm_large.metadata["n_rows"] == 12
    assert hm_large.metadata["n_cols"] == 11
    assert hm_large.metadata["suppress_cell_text"] is True
    assert render_figure(hm_large, "png")[:8] == b"\x89PNG\r\n\x1a\n"


def test_m23_t3_zero_placeholders_for_empty_families_and_g_ranking(tmp_path: Path) -> None:
    """M23 (T3, FIG-03): Families A/B/C and empty G return None (zero total_configs); populated G uses HORIZONTAL_RANKING."""
    from dataclasses import replace
    from experimental_ml.reporting.types import PlotType

    _create_fig_experiment(tmp_path)
    loaded = load_experiment_artifacts_readonly(tmp_path)

    for empty_fam in (
        ReportFamily.A_DATA_CHARACTERIZATION,
        ReportFamily.B_FEATURE_SCENARIOS,
        ReportFamily.C_MODELS_CONFIG,
        ReportFamily.G_MODEL_SPECIFIC_ARTIFACTS,
    ):
        assert build_figure_spec(empty_fam, loaded, metric_name="rmse") is None

    loaded_with_g = replace(
        loaded,
        cell_diagnostics=(
            {"model_id": "m1", "scenario_id": "s1", "diagnostics": {"feature_importances": {"feat_a": 0.6, "feat_b": 0.4}}},
            {"model_id": "m1", "scenario_id": "s1", "diagnostics": {"feature_importances": {"feat_a": 0.8, "feat_b": 0.2}}},
        ),
    )
    spec_g = build_figure_spec(ReportFamily.G_MODEL_SPECIFIC_ARTIFACTS, loaded_with_g)
    assert spec_g is not None
    assert spec_g.plot_type == PlotType.HORIZONTAL_RANKING
    assert spec_g.series[0].x_values == ("feat_a", "feat_b")
    assert render_figure(spec_g, "svg").decode("utf-8").startswith("<svg ")


def test_m23_t4_family_e_forest_plot_competitive_rank_and_p_adj(tmp_path: Path) -> None:
    """M23 (T4, FIG-05): Family E uses FOREST_CI sorted by competitive_rank, capped at top_n, with p_adj and Δ=0."""
    from experimental_ml.reporting.types import PlotType

    # Single valid config -> no comparisons -> returns None
    _create_fig_experiment(tmp_path / "empty_e")
    loaded_empty = load_experiment_artifacts_readonly(tmp_path / "empty_e")
    assert build_figure_spec(ReportFamily.E_STATISTICAL_COMPARISONS, loaded_empty, metric_name="rmse") is None

    # High-cardinality experiment -> Forest Plot capped at top_n=6, rank-1 config appears first
    _create_high_cardinality_experiment(tmp_path / "hc_e", n_models=5, n_scenarios=2, include_extreme_baseline=True)
    loaded_hc = load_experiment_artifacts_readonly(tmp_path / "hc_e")
    spec_e = build_figure_spec(ReportFamily.E_STATISTICAL_COMPARISONS, loaded_hc, metric_name="rmse", top_n=6)
    assert spec_e is not None
    assert spec_e.plot_type == PlotType.FOREST_CI
    assert spec_e.reference_y == 0.0
    s0 = spec_e.series[0]
    assert len(s0.x_values) == 6
    assert s0.x_err is not None and len(s0.x_err) == 6
    assert len(s0.annotations) == 6
    assert all("p_adj" in a for a in s0.annotations)
    # First comparison must involve the rank-1 configuration (modelo_experimental_muito_longo_00...)
    assert "00" in s0.x_values[0]

    svg_e = render_figure(spec_e, "svg").decode("utf-8")
    assert "Δ = 0" in svg_e
    assert "p_adj" in svg_e
    assert render_figure(spec_e, "png")[:8] == b"\x89PNG\r\n\x1a\n"
    assert render_figure(spec_e, "pdf").startswith(b"%PDF-1.4")


def test_m23_t4_family_f_pareto_selection_filter_labels_and_auto_zoom(tmp_path: Path) -> None:
    """M23 (T4, FIG-01, FIG-06): Family F filters by selection, labels frontier only (<=8 and >8), and zooms Tukey outliers."""
    from dataclasses import replace
    from experimental_ml.reporting.types import (
        PlotSeries,
        PlotSpecification,
        PlotType,
        ReportAudience,
        ReportContentSelection,
    )

    _create_high_cardinality_experiment(tmp_path / "hc_f", n_models=6, n_scenarios=2, include_extreme_baseline=True)
    loaded = load_experiment_artifacts_readonly(tmp_path / "hc_f")

    # 1. Full Pareto with extreme baseline outlier -> auto_zoom_outliers clips outlier and annotates count
    spec_zoom = build_figure_spec(ReportFamily.F_STABILITY_COST_PARETO, loaded, auto_zoom_outliers=True)
    assert spec_zoom is not None
    assert spec_zoom.plot_type == PlotType.PARETO_TRADEOFF
    assert spec_zoom.metadata["n_clipped_outliers"] >= 1
    assert "zoom_xlim" in spec_zoom.metadata and "zoom_ylim" in spec_zoom.metadata
    # Frontier has point_labels; Dominated has empty point_labels
    assert len(spec_zoom.series[0].point_labels) == len(spec_zoom.series[0].x_values)
    if len(spec_zoom.series) > 1:
        assert spec_zoom.series[1].point_labels == ()

    svg_zoom = render_figure(spec_zoom, "svg").decode("utf-8")
    assert "outlier" in svg_zoom.lower()

    # 2. auto_zoom_outliers=False disables clipping
    spec_no_zoom = build_figure_spec(ReportFamily.F_STABILITY_COST_PARETO, loaded, auto_zoom_outliers=False)
    assert spec_no_zoom is not None
    assert spec_no_zoom.metadata["n_clipped_outliers"] == 0
    assert "zoom_xlim" not in spec_no_zoom.metadata

    # 3. FIG-01 selection filtering restricts Pareto frontier & dominated points
    sel_subset = ReportContentSelection(
        audience=ReportAudience.FULL_LAB,
        model_ids=("modelo_experimental_muito_longo_00_alpha_beta",),
        scenario_ids=("cenario_sintetico_00",),
    )
    spec_filtered = build_figure_spec(ReportFamily.F_STABILITY_COST_PARETO, loaded, selection=sel_subset)
    assert spec_filtered is not None
    total_pts = sum(len(s.x_values) for s in spec_filtered.series)
    assert total_pts == 1

    # 4. |P| > 8 numbered markers + compact legend rendering
    many_x = tuple(float(i) for i in range(1, 11))
    many_y = tuple(float(11 - i) for i in range(1, 11))
    many_lbls = tuple(f"cfg_{i}/sc_{i}" for i in range(1, 11))
    spec_many = PlotSpecification(
        plot_id="fig_family_f_many",
        family=ReportFamily.F_STABILITY_COST_PARETO,
        plot_type=PlotType.PARETO_TRADEOFF,
        title="Fronteira Densa",
        x_label="Obj 1",
        y_label="Obj 2",
        series=(
            PlotSeries("Fronteira de Pareto", many_x, many_y, point_labels=many_lbls),
            PlotSeries("Dominadas", (12.0, 13.0), (12.0, 13.0), point_labels=()),
        ),
        notes=(),
        provenance=spec_zoom.provenance,
        metadata={"n_clipped_outliers": 0, "frontier_count": 10},
    )
    svg_many = render_figure(spec_many, "svg").decode("utf-8")
    assert "1: cfg_1/sc_1" in svg_many
    assert "10: cfg_10/sc_10" in svg_many
    assert render_figure(spec_many, "png")[:8] == b"\x89PNG\r\n\x1a\n"

    # 5. Zero-IQR / uniform points guard: no false clipping
    spec_const = replace(
        spec_many,
        series=(PlotSeries("Fronteira de Pareto", (1.0, 1.0, 1.0, 1.0), (2.0, 2.0, 2.0, 2.0), point_labels=("a", "b", "c", "d")),),
        metadata={"n_clipped_outliers": 0, "frontier_count": 4},
    )
    assert render_figure(spec_const, "svg").decode("utf-8").startswith("<svg ")


def test_m23_t5_train_val_dumbbell_spec_and_render(tmp_path: Path) -> None:
    """M23 (T5, FIG-07): build_train_val_dumbbell_spec builds DUMBBELL_TRAIN_VAL sorted by validation rank."""
    from dataclasses import replace
    from experimental_ml.reporting import build_train_val_dumbbell_spec
    from experimental_ml.reporting.types import PlotType

    _create_multimetric_experiment(tmp_path)
    loaded = load_experiment_artifacts_readonly(tmp_path)

    # Absent train metrics -> None
    assert build_train_val_dumbbell_spec(loaded, metric_name="rmse") is None

    with pytest.raises(ConfigurationError):
        build_train_val_dumbbell_spec(loaded, metric_name="rmse", top_n=0)

    # Populate train metrics for all 4 configs
    new_configs = {}
    for key, summary in loaded.statistics.consolidation.configurations.items():
        val_m = summary.aggregated_metrics["rmse"].mean
        assert val_m is not None
        new_configs[key] = replace(
            summary,
            aggregated_train_metrics={
                "rmse": AggregatedMetricStats(3, 3, MetricStatus.VALID, val_m * 0.7, 0.01)
            },
        )
    loaded_tr = replace(
        loaded,
        statistics=replace(loaded.statistics, consolidation=replace(loaded.statistics.consolidation, configurations=new_configs)),
    )

    spec_db = build_train_val_dumbbell_spec(loaded_tr, metric_name="rmse", top_n=3)
    assert spec_db is not None
    assert spec_db.plot_id == "fig_family_d_train_val"
    assert spec_db.plot_type == PlotType.DUMBBELL_TRAIN_VAL
    assert len(spec_db.series) == 2
    assert spec_db.series[0].name == "Treino"
    assert spec_db.series[1].name == "Validação Cruzada"
    assert len(spec_db.series[0].x_values) == 3
    # Sorted by validation rmse ascending
    assert list(spec_db.series[1].y_values) == sorted(spec_db.series[1].y_values)
    assert all("Δ =" in a for a in spec_db.series[1].annotations)

    assert render_figure(spec_db, "svg").decode("utf-8").startswith("<svg ")
    assert render_figure(spec_db, "png")[:8] == b"\x89PNG\r\n\x1a\n"
    assert render_figure(spec_db, "pdf").startswith(b"%PDF-1.4")


def test_m23_t5_leader_oof_regression_and_classification(tmp_path: Path) -> None:
    """M23 (T5, FIG-08): build_leader_oof_figure_spec handles regression (y_std & hexbin n>1000) and classification CM."""
    from dataclasses import replace
    import numpy as np
    from experimental_ml.reporting import build_leader_oof_figure_spec
    from experimental_ml.reporting.types import PlotType

    _create_multimetric_experiment(tmp_path)
    loaded = load_experiment_artifacts_readonly(tmp_path)
    assert build_leader_oof_figure_spec(loaded) is None

    # 1. Regression n <= 1000 with y_std
    rng = np.random.default_rng(42)
    y_t = rng.normal(5.0, 1.5, 40)
    y_p = y_t + rng.normal(0.0, 0.2, 40)
    y_s = np.abs(rng.normal(0.1, 0.03, 40))
    loaded_reg_small = replace(
        loaded,
        leader_oof_predictions={
            "model_id": "m1",
            "scenario_id": "s1",
            "task_type": "REGRESSION",
            "y_true": y_t.tolist(),
            "y_pred": y_p.tolist(),
            "y_std": y_s.tolist(),
        },
    )
    spec_reg = build_leader_oof_figure_spec(loaded_reg_small)
    assert spec_reg is not None
    assert spec_reg.plot_id == "fig_leader_oof_diagnostic"
    assert spec_reg.plot_type == PlotType.SCATTER_PARITY
    assert spec_reg.metadata["use_hexbin"] is False
    assert spec_reg.metadata["has_y_std"] is True
    assert render_figure(spec_reg, "svg").decode("utf-8").startswith("<svg ")
    assert render_figure(spec_reg, "png")[:8] == b"\x89PNG\r\n\x1a\n"

    # 2. Regression n > 1000 -> hexbin
    y_t_big = rng.normal(0.0, 1.0, 1200)
    y_p_big = y_t_big + rng.normal(0.0, 0.25, 1200)
    loaded_reg_big = replace(
        loaded,
        leader_oof_predictions={
            "model_id": "m1",
            "scenario_id": "s1",
            "task_type": "REGRESSION",
            "y_true": y_t_big.tolist(),
            "y_pred": y_p_big.tolist(),
        },
    )
    spec_reg_big = build_leader_oof_figure_spec(loaded_reg_big)
    assert spec_reg_big is not None
    assert spec_reg_big.metadata["use_hexbin"] is True
    assert render_figure(spec_reg_big, "png")[:8] == b"\x89PNG\r\n\x1a\n"

    # 3. Classification -> pure-NumPy confusion matrix with counts and row-%
    loaded_cls = replace(
        loaded,
        leader_oof_predictions={
            "model_id": "m1",
            "scenario_id": "s1",
            "task_type": "CLASSIFICATION",
            "y_true": ["A", "A", "A", "B", "B", "C", "C", "C", "C"],
            "y_pred": ["A", "A", "B", "B", "B", "C", "C", "A", "C"],
        },
    )
    spec_cls = build_leader_oof_figure_spec(loaded_cls)
    assert spec_cls is not None
    assert spec_cls.plot_type == PlotType.CONFUSION_MATRIX
    assert spec_cls.metadata["counts_matrix"] == ((2, 1, 0), (0, 2, 0), (1, 0, 3))
    assert "66.7%" in spec_cls.series[0].annotations[0]
    assert "100.0%" in spec_cls.series[1].annotations[1]
    assert render_figure(spec_cls, "svg").decode("utf-8").startswith("<svg ")
    assert render_figure(spec_cls, "png")[:8] == b"\x89PNG\r\n\x1a\n"
    assert render_figure(spec_cls, "pdf").startswith(b"%PDF-1.4")


def test_m23_t5_residuals_title_sanitization_and_overplotting() -> None:
    """M23 (T5, FIG-03, FIG-09): render_residuals_diagnostic_figure omits nan/N/A in title and mitigates overplotting for n > 1000."""
    import numpy as np
    from experimental_ml.reporting.figures import render_residuals_diagnostic_figure

    rng = np.random.default_rng(7)
    # 1. Missing/NaN lilliefors_p and N/A preferred_family -> zero nan/N/A in SVG title
    payload_missing = {
        "configurations": [
            {
                "model_id": "ridge",
                "scenario_id": "sc1",
                "lilliefors_p": float("nan"),
                "preferred_family": "N/A",
                "y_pred": rng.normal(0.0, 1.0, 40).tolist(),
                "residuals": rng.normal(0.0, 0.2, 40).tolist(),
            }
        ]
    }
    svg_clean = render_residuals_diagnostic_figure(payload_missing, "svg").decode("utf-8")
    assert "nan" not in svg_clean.lower().split("diagnóstico")[1][:120]
    assert "N/A" not in svg_clean
    assert "Lilliefors" not in svg_clean
    assert "AIC:" not in svg_clean

    # 2. Large n = 1500 -> hexbin + deterministic Q-Q subsampling
    payload_large = {
        "configurations": [
            {
                "model_id": "gbdt",
                "scenario_id": "sc_big",
                "lilliefors_p": 0.15,
                "preferred_family": None,
                "y_pred": rng.normal(10.0, 2.0, 1500).tolist(),
                "residuals": rng.normal(0.0, 0.5, 1500).tolist(),
            }
        ]
    }
    svg_large = render_residuals_diagnostic_figure(payload_large, "svg").decode("utf-8")
    assert "Lilliefors p=0.1500" in svg_large
    assert "AIC:" not in svg_large
    assert render_residuals_diagnostic_figure(payload_large, "png")[:8] == b"\x89PNG\r\n\x1a\n"


def test_m23_t5_build_all_report_figures_multimetric_and_omitted(tmp_path: Path) -> None:
    """M23 (T5, FIG-02, FIG-03): build_all_report_figures emits multi-metric specs with primary first and OMITTED_NO_DATA entries."""
    from dataclasses import replace
    from experimental_ml.reporting import build_all_report_figures

    _create_multimetric_experiment(tmp_path, primary_metric="rmse")
    loaded = load_experiment_artifacts_readonly(tmp_path)
    loaded_with_oof = replace(
        loaded,
        leader_oof_predictions={
            "model_id": "m1",
            "scenario_id": "s1",
            "task_type": "REGRESSION",
            "y_true": [1.0, 2.0, 3.0, 4.0],
            "y_pred": [1.1, 1.9, 3.05, 3.95],
        },
    )

    specs, omitted = build_all_report_figures(loaded_with_oof)
    plot_ids = [s.plot_id for s in specs]

    # Primary metric keeps canonical IDs without suffix; secondary metrics get _{metric} suffix
    assert "fig_family_d" in plot_ids
    assert "fig_family_d_mae" in plot_ids
    assert "fig_family_d_r2" in plot_ids
    assert plot_ids.index("fig_family_d") < plot_ids.index("fig_family_d_mae")
    assert "fig_family_d_heatmap" in plot_ids
    assert "fig_family_d_heatmap_mae" in plot_ids
    assert "fig_family_d_heatmap_r2" in plot_ids
    assert "fig_leader_oof_diagnostic" in plot_ids
    assert "fig_family_e" in plot_ids
    assert "fig_family_e_mae" in plot_ids
    assert "fig_family_e_r2" in plot_ids
    assert "fig_family_f" in plot_ids

    # Families A, B, C, G (no diagnostics), and Train/Val Dumbbell (no train metrics) are OMITTED_NO_DATA
    assert all(entry["status"] == "OMITTED_NO_DATA" for entry in omitted)
    omitted_fams = {entry["family"] for entry in omitted}
    assert ReportFamily.A_DATA_CHARACTERIZATION.value in omitted_fams
    assert ReportFamily.B_FEATURE_SCENARIOS.value in omitted_fams
    assert ReportFamily.C_MODELS_CONFIG.value in omitted_fams
    assert ReportFamily.G_MODEL_SPECIFIC_ARTIFACTS.value in omitted_fams
    assert all("total_configs" not in s.plot_id for s in specs)


def _create_m23_2_synthetic_experiment(
    exp_dir: Path,
    *,
    dummy_rmse: float = 150.0,
    include_mbe: bool = True,
    comparison_scope: ComparisonScope = ComparisonScope.AGAINST_BASELINE,
    baseline_config: tuple[str, str] | None = ("ridge_linear", "selecao_atributos_correlacao_top_15_intra_fold"),
    multiplicity_method: MultiplicityMethod = MultiplicityMethod.HOLM_BONFERRONI,
    all_dummy_only: bool = False,
) -> None:
    """Create a synthetic experiment for M23.2 unit tests (RNF02/AD-012)."""
    n_folds = 3
    folds = tuple(
        FoldPartition(
            fold_index=i,
            train_ids=tuple(ObservationId(f"tr_{i}_{k}") for k in range(20)),
            val_ids=tuple(ObservationId(f"va_{i}_{k}") for k in range(5)),
        )
        for i in range(n_folds)
    )
    plan = PartitionPlan(
        plan_id="pp_m23_2",
        source_dataset_hash="d" * 64,
        regime=EvaluationRegime.CV_ONLY,
        strategy=PartitionStrategy.KFOLD,
        development_ids=tuple(ObservationId(f"d_{k}") for k in range(25)),
        holdout_ids=(),
        folds=folds,
        config=PartitionConfig(PartitionStrategy.KFOLD, EvaluationRegime.CV_ONLY, n_splits=n_folds),
    )

    scenarios = [
        "selecao_atributos_correlacao_top_5_intra_fold",
        "selecao_atributos_correlacao_top_10_intra_fold",
        "selecao_atributos_correlacao_top_15_intra_fold",
        "selecao_atributos_correlacao_top_20_intra_fold",
    ]
    models = ["dummy_mean"] if all_dummy_only else ["gbdt_extra_long_architecture_name", "rf_extra_long_architecture_name", "ridge_linear", "dummy_mean"]

    configs: dict[tuple[str, str], ConfigurationSummary] = {}
    for m_idx, m_id in enumerate(models):
        is_dummy = m_id == "dummy_mean"
        for s_idx, s_id in enumerate(scenarios):
            if is_dummy:
                rmse_v = dummy_rmse
                r2_v = -4.5 if dummy_rmse > 50.0 else 0.65
                mbe_v = 0.0
            else:
                rmse_v = 1.0 + 0.25 * m_idx + 0.04 * s_idx
                r2_v = 0.92 - 0.05 * m_idx - 0.01 * s_idx
                mbe_v = (-0.15 + 0.08 * m_idx) + (0.02 * (s_idx - 1.5))

            fold_metrics = {}
            for i in range(n_folds):
                fm = {
                    "rmse": MetricValue("rmse", rmse_v + 0.01 * i, MetricStatus.VALID, MetricDirection.MINIMIZE, MetricEvaluationScope.PER_FOLD, 5),
                    "r2": MetricValue("r2", r2_v - 0.005 * i, MetricStatus.VALID, MetricDirection.MAXIMIZE, MetricEvaluationScope.PER_FOLD, 5),
                }
                if include_mbe:
                    fm["mbe"] = MetricValue("mbe", mbe_v + 0.005 * (i - 1), MetricStatus.VALID, MetricDirection.MINIMIZE, MetricEvaluationScope.PER_FOLD, 5)
                fold_metrics[f"fold_{i}"] = fm

            agg_metrics = {
                "rmse": AggregatedMetricStats(n_folds, n_folds, MetricStatus.VALID, rmse_v, 0.01, rmse_v, 0.01, rmse_v, rmse_v, rmse_v, rmse_v),
                "r2": AggregatedMetricStats(n_folds, n_folds, MetricStatus.VALID, r2_v, 0.005, r2_v, 0.005, r2_v, r2_v, r2_v, r2_v),
            }
            if include_mbe:
                agg_metrics["mbe"] = AggregatedMetricStats(n_folds, n_folds, MetricStatus.VALID, mbe_v, 0.005, mbe_v, 0.005, mbe_v, mbe_v, mbe_v, mbe_v)

            configs[(m_id, s_id)] = ConfigurationSummary(
                model_id=m_id,
                scenario_id=s_id,
                total_folds=n_folds,
                completed_folds=n_folds,
                failed_folds=0,
                cancelled_folds=0,
                coverage=1.0,
                coverage_status=CoverageStatus.VALID,
                completed_fold_ids=tuple(f"fold_{i}" for i in range(n_folds)),
                failed_fold_ids=(),
                cancelled_fold_ids=(),
                fold_metrics=fold_metrics,
                aggregated_metrics=agg_metrics,
                pooled_oof_metrics={},
                aggregated_timing=None,
                feature_stability=None,
            )

    consol = DescriptiveConsolidation("exp_m23_2", plan.plan_id, len(configs), configs, "2026-12-07T00:00:00Z")
    suit = evaluate_method_suitability(plan, consol)
    metrics_tuple = ("rmse", "r2", "mbe") if include_mbe else ("rmse", "r2")
    dirs_map = {"rmse": MetricDirection.MINIMIZE, "r2": MetricDirection.MAXIMIZE}
    if include_mbe:
        dirs_map["mbe"] = MetricDirection.MINIMIZE
    eff_scope = ComparisonScope.ALL_PAIRWISE if all_dummy_only else comparison_scope
    eff_base = None if all_dummy_only or eff_scope != ComparisonScope.AGAINST_BASELINE else baseline_config
    spec = ComparisonSpec(
        metrics_tuple,
        dirs_map,
        eff_scope,
        baseline_config=eff_base,
        multiplicity_method=multiplicity_method,
    )
    comp = run_statistical_comparisons(consol, plan, spec, suit)
    pareto = compute_pareto_frontier(
        consol,
        MultiObjectiveSpec((ObjectiveSpec("rmse", MetricDirection.MINIMIZE), ObjectiveSpec("r2", MetricDirection.MAXIMIZE))),
    )
    conc = synthesize_conclusions(consol, suit, comp, "rmse", MetricDirection.MINIMIZE, pareto)
    save_statistics_artifacts(exp_dir / "statistics", consol, suit, comp, conc, pareto=pareto)


def test_m23_2_t1_disambiguate_labels_unique_and_diverging_preserved() -> None:
    """M23.2 (T1, REF-01): _disambiguate_labels eliminates collisions and preserves diverging substrings."""
    from experimental_ml.reporting.figures import _disambiguate_labels

    assert _disambiguate_labels([]) == []

    raw = [
        "random_forest_regressor/selecao_atributos_correlacao_top_5_intra_fold",
        "random_forest_regressor/selecao_atributos_correlacao_top_10_intra_fold",
        "random_forest_regressor/selecao_atributos_correlacao_top_15_intra_fold",
        "ridge/short",
    ]
    out = _disambiguate_labels(raw, max_len=56)
    assert len(out) == len(raw)
    assert len(set(out)) == len(raw)
    assert "5" in out[0] and "10" in out[1] and "15" in out[2]
    assert out[3] == "ridge/short"
    assert all(len(lbl) <= 56 for lbl in out)

    # Identical raw inputs still produce strictly unique labels
    dups = _disambiguate_labels(["same_label", "same_label", "same_label"], max_len=56)
    assert len(set(dups)) == 3


def test_m23_2_t1_family_d_sci_baseline_collapse_and_outlier_omission(tmp_path: Path) -> None:
    """M23.2 (T1, REF-01, REF-02): Family D prioritizes baseline_config, collapses dummy_*, and omits >3*IQR outliers."""
    # 1. Extreme dummy outlier (150.0 vs 1.0..1.62) + scientific baseline outside top_n=4
    _create_m23_2_synthetic_experiment(tmp_path / "exp_outlier", dummy_rmse=150.0)
    loaded = load_experiment_artifacts_readonly(tmp_path / "exp_outlier")

    spec = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded, metric_name="rmse", top_n=4)
    assert spec is not None
    s0 = spec.series[0]
    assert len(set(s0.x_values)) == len(s0.x_values)
    assert len(s0.x_values) == 5  # top_n=4 + 1 scientific baseline below separator
    assert spec.metadata["separator_after_index"] == 3
    assert s0.is_baseline == (False, False, False, False, True)
    assert "ridge_linear" in str(s0.x_values[4])
    assert all("dummy_mean" not in str(lbl) for lbl in s0.x_values)
    assert max(s0.y_values) < 5.0  # competitive scale preserved
    assert len(spec.metadata["omitted_outlier_baselines"]) == 1
    assert any("dummy_mean (todos os cenários)" in n and "fora da escala competitiva" in n for n in spec.notes)

    # 2. In-scale invariant dummy across 4 scenarios -> collapsed into 1 bar "(todos os cenários)"
    _create_m23_2_synthetic_experiment(tmp_path / "exp_inscale", dummy_rmse=1.9)
    loaded_in = load_experiment_artifacts_readonly(tmp_path / "exp_inscale")
    spec_in = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded_in, metric_name="rmse", top_n=15)
    assert spec_in is not None
    dummy_labels = [str(lbl) for lbl in spec_in.series[0].x_values if "dummy_mean" in str(lbl)]
    assert dummy_labels == ["dummy_mean (todos os cenários)"]
    assert "omitted_outlier_baselines" not in spec_in.metadata

    # 3. Edge case: all configs are ModelFamily.BASELINE -> NOT omitted
    _create_m23_2_synthetic_experiment(tmp_path / "exp_all_dummy", dummy_rmse=150.0, all_dummy_only=True)
    loaded_all_dummy = load_experiment_artifacts_readonly(tmp_path / "exp_all_dummy")
    spec_all_dummy = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded_all_dummy, metric_name="rmse")
    assert spec_all_dummy is not None
    assert len(spec_all_dummy.series[0].x_values) == 1
    assert "dummy_mean (todos os cenários)" in str(spec_all_dummy.series[0].x_values[0])


def test_m23_2_t1_family_d_mbe_zero_centered_no_dummy_no_orphan_legend(tmp_path: Path) -> None:
    """M23.2 (T1, REF-03): Family D for mbe uses (mais próximo de 0 é melhor), x=0, excludes dummy_*, no orphan Baseline legend."""
    _create_m23_2_synthetic_experiment(
        tmp_path / "exp_mbe",
        dummy_rmse=150.0,
        include_mbe=True,
        comparison_scope=ComparisonScope.ALL_PAIRWISE,
        baseline_config=None,
    )
    loaded = load_experiment_artifacts_readonly(tmp_path / "exp_mbe")

    spec_mbe = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded, metric_name="mbe", top_n=6)
    assert spec_mbe is not None
    assert "(mais próximo de 0 é melhor)" in spec_mbe.subtitle
    assert "(menor é melhor)" not in spec_mbe.subtitle
    assert spec_mbe.reference_y == 0.0
    assert spec_mbe.metadata["compare_by_abs"] is True
    assert spec_mbe.metadata["excluded_trivial_bias_count"] == 4
    assert all("dummy_mean" not in str(lbl) for lbl in spec_mbe.series[0].x_values)
    assert all(not b for b in spec_mbe.series[0].is_baseline)

    svg_mbe = render_figure(spec_mbe, "svg").decode("utf-8")
    assert "Baseline" not in svg_mbe
    assert "mais próximo de 0 é melhor" in svg_mbe


def test_m23_2_t2_heatmap_diverging_zero_mbe_and_all_zero_guard(tmp_path: Path) -> None:
    """M23.2 (T2, REF-03): Heatmap D for compare_by_abs=True uses RdBu_r + TwoSlopeNorm(0) and guards all-zero matrix."""
    from dataclasses import replace
    from experimental_ml.reporting.figures import build_family_d_heatmap_spec
    from experimental_ml.reporting.types import PlotSeries

    _create_m23_2_synthetic_experiment(tmp_path / "exp_hm_mbe", dummy_rmse=150.0, include_mbe=True)
    loaded = load_experiment_artifacts_readonly(tmp_path / "exp_hm_mbe")

    hm_mbe = build_family_d_heatmap_spec(loaded, metric_name="mbe")
    assert hm_mbe is not None
    assert hm_mbe.metadata["diverging_zero"] is True
    assert "(mais próximo de 0 é melhor)" in hm_mbe.subtitle
    assert "(menor é melhor)" not in hm_mbe.subtitle
    assert "outlier_mask" not in hm_mbe.metadata
    assert render_figure(hm_mbe, "svg").decode("utf-8").startswith("<svg ")
    assert render_figure(hm_mbe, "png")[:8] == b"\x89PNG\r\n\x1a\n"

    # Edge case: all-zero matrix must not raise ValueError in TwoSlopeNorm
    zero_series = tuple(
        PlotSeries(name=s.name, x_values=s.x_values, y_values=tuple(0.0 for _ in s.y_values))
        for s in hm_mbe.series
    )
    hm_zero = replace(hm_mbe, series=zero_series)
    assert render_figure(hm_zero, "svg").decode("utf-8").startswith("<svg ")


def test_m23_2_t2_heatmap_directional_robust_norm_and_outlier_gray_cells(tmp_path: Path) -> None:
    """M23.2 (T2, REF-04): Directional Heatmap D anchors vmin/vmax on competitive cells and masks baseline outliers in #475569."""
    from experimental_ml.reporting.figures import build_family_d_heatmap_spec

    _create_m23_2_synthetic_experiment(tmp_path / "exp_hm_dir", dummy_rmse=150.0, include_mbe=False)
    loaded = load_experiment_artifacts_readonly(tmp_path / "exp_hm_dir")

    hm_rmse = build_family_d_heatmap_spec(loaded, metric_name="rmse")
    assert hm_rmse is not None
    assert "diverging_zero" not in hm_rmse.metadata
    assert "outlier_mask" in hm_rmse.metadata
    assert hm_rmse.metadata["competitive_vmin"] >= 0.9
    assert hm_rmse.metadata["competitive_vmax"] < 5.0

    mask = hm_rmse.metadata["outlier_mask"]
    row_names = [s.name for s in hm_rmse.series]
    dummy_idx = next(i for i, name in enumerate(row_names) if "dummy_mean" in name)
    assert all(mask[dummy_idx])
    for i in range(len(row_names)):
        if i != dummy_idx:
            assert not any(mask[i])

    svg_hm = render_figure(hm_rmse, "svg").decode("utf-8")
    assert "#475569" in svg_hm.lower()
    assert render_figure(hm_rmse, "png")[:8] == b"\x89PNG\r\n\x1a\n"


def test_m23_2_t3_family_e_against_baseline_subtitle_terminology_and_direction(tmp_path: Path) -> None:
    """M23.2 (T3, REF-01, REF-05): Family E moves common ref to subtitle, uses H0 label, direction arrow, and IC 95% marginal."""
    # 1. AGAINST_BASELINE + HOLM_BONFERRONI
    _create_m23_2_synthetic_experiment(
        tmp_path / "exp_e_base",
        comparison_scope=ComparisonScope.AGAINST_BASELINE,
        baseline_config=("ridge_linear", "selecao_atributos_correlacao_top_15_intra_fold"),
        multiplicity_method=MultiplicityMethod.HOLM_BONFERRONI,
    )
    loaded = load_experiment_artifacts_readonly(tmp_path / "exp_e_base")

    spec_rmse = build_figure_spec(ReportFamily.E_STATISTICAL_COMPARISONS, loaded, metric_name="rmse", top_n=10)
    assert spec_rmse is not None
    assert "Referência: ridge_linear/selecao_atributos_correlacao_top_15_intra_fold" in spec_rmse.subtitle
    assert "IC 95% marginal | p_adj (Holm)" in spec_rmse.subtitle
    assert spec_rmse.reference_label == "Δ = 0 (sem diferença / H0)"
    assert "equivalência" not in spec_rmse.reference_label.lower()
    assert "← favorece candidato" in spec_rmse.x_label
    y_lbls = spec_rmse.series[0].x_values
    assert all(" vs " not in str(lbl) for lbl in y_lbls)
    assert len(set(y_lbls)) == len(y_lbls)
    assert all(len(str(lbl)) <= 56 for lbl in y_lbls)

    spec_r2 = build_figure_spec(ReportFamily.E_STATISTICAL_COMPARISONS, loaded, metric_name="r2", top_n=10)
    assert spec_r2 is not None
    assert "favorece candidato →" in spec_r2.x_label

    svg_e = render_figure(spec_rmse, "svg").decode("utf-8")
    assert "sem diferença / H0" in svg_e
    assert "equivalência" not in svg_e.lower()

    # 2. ALL_PAIRWISE + BENJAMINI_HOCHBERG -> keeps "A vs B" on Y-axis
    _create_m23_2_synthetic_experiment(
        tmp_path / "exp_e_all",
        comparison_scope=ComparisonScope.ALL_PAIRWISE,
        baseline_config=None,
        multiplicity_method=MultiplicityMethod.BENJAMINI_HOCHBERG,
    )
    loaded_all = load_experiment_artifacts_readonly(tmp_path / "exp_e_all")
    spec_all = build_figure_spec(ReportFamily.E_STATISTICAL_COMPARISONS, loaded_all, metric_name="rmse", top_n=8)
    assert spec_all is not None
    assert "Referência:" not in spec_all.subtitle
    assert "IC 95% marginal | p_adj (BH)" in spec_all.subtitle
    assert all(" vs " in str(lbl) for lbl in spec_all.series[0].x_values)
    assert len(set(spec_all.series[0].x_values)) == len(spec_all.series[0].x_values)


def test_m23_2_t3_family_f_axis_directions_singular_plural_and_64char_frontier(tmp_path: Path) -> None:
    """M23.2 (T3, REF-06): Family F shows axis directions, singular '1 ponto', and up to 64 chars when |P| <= 3."""
    from experimental_ml.reporting.types import ReportAudience, ReportContentSelection

    _create_m23_2_synthetic_experiment(tmp_path / "exp_f_polish", dummy_rmse=150.0)
    loaded = load_experiment_artifacts_readonly(tmp_path / "exp_f_polish")

    # Select single frontier point with a long (>40, <=64 chars) config name
    sel_one = ReportContentSelection(
        audience=ReportAudience.FULL_LAB,
        model_ids=("gbdt_extra_long_architecture_name",),
        scenario_ids=("selecao_atributos_correlacao_top_5_intra_fold",),
    )
    spec_f1 = build_figure_spec(ReportFamily.F_STABILITY_COST_PARETO, loaded, selection=sel_one)
    assert spec_f1 is not None
    assert "(menor é melhor)" in spec_f1.x_label
    assert "(maior é melhor)" in spec_f1.y_label
    assert "(1 ponto)" in spec_f1.subtitle
    assert "1 pontos" not in spec_f1.subtitle
    # Label length is 79 chars > 64, truncated to 64 (not 30!)
    assert len(spec_f1.series[0].point_labels[0]) == 64


def test_m23_2_t3_oof_titles_64char_and_qq_high_contrast_tails(tmp_path: Path) -> None:
    """M23.2 (T3, REF-06): OOF titles allow >= 64 chars and Q-Q plot highlights extreme tails (|z| >= 2.0) with alpha >= 0.70."""
    from dataclasses import replace
    import numpy as np
    from experimental_ml.reporting import build_leader_oof_figure_spec
    from experimental_ml.reporting.figures import render_residuals_diagnostic_figure

    _create_m23_2_synthetic_experiment(tmp_path / "exp_oof_64")
    loaded = load_experiment_artifacts_readonly(tmp_path / "exp_oof_64")
    matched_model = "ridge_linear"
    matched_scen = "selecao_atributos_correlacao_top_15_intra_fold"  # combined: 59 chars (<= 64, > 42)
    matched_full = f"{matched_model}/{matched_scen}"
    assert 42 < len(matched_full) <= 64
    loaded_oof = replace(
        loaded,
        leader_oof_predictions={
            "model_id": matched_model,
            "scenario_id": matched_scen,
            "task_type": "REGRESSION",
            "y_true": [1.0, 2.0, 3.0, 4.0],
            "y_pred": [1.1, 1.9, 3.05, 3.95],
        },
    )
    spec_oof = build_leader_oof_figure_spec(loaded_oof)
    assert spec_oof is not None
    assert matched_full in spec_oof.title

    rng = np.random.default_rng(123)
    res_vals = rng.normal(0.0, 1.0, 1500)
    res_vals[:15] -= 4.5
    res_vals[-15:] += 4.5
    payload = {
        "configurations": [
            {
                "model_id": matched_model,
                "scenario_id": matched_scen,
                "lilliefors_p": 0.0123,
                "preferred_family": "STUDENT_T",
                "y_pred": rng.normal(10.0, 2.0, 1500).tolist(),
                "residuals": res_vals.tolist(),
            }
        ]
    }
    svg_res = render_residuals_diagnostic_figure(payload, "svg").decode("utf-8")
    assert matched_full in svg_res
    assert "#004d40" in svg_res.lower()
    assert render_residuals_diagnostic_figure(payload, "png")[:8] == b"\x89PNG\r\n\x1a\n"
