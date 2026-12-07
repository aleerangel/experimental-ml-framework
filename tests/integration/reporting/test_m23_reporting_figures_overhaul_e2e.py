"""End-to-end and stress integration suite for Marco M23 (Reporting Figures Overhaul).

Covers C1–C5 (FIG-01 through FIG-09) with 100% domain-agnostic synthetic fixtures
(RNF02/AD-012), strict Stage 6 read-only verification (CA-E6-01), and XCUT-02 purity.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pytest

from experimental_ml.cli.cmd_report import handle_report_generate
from experimental_ml.core.enums import MetricStatus, TaskType
from experimental_ml.core.types import ObservationId
from experimental_ml.features.types import (
    METHODOLOGICAL_WARNINGS,
    SCOPE_EXPLORATORY_FULL_DATA,
    AssociationMeasure,
    ExploratoryFeatureReport,
)
from experimental_ml.features.visualization import (
    _format_redundancy_heatmap_title,
    _prepare_redundancy_heatmap_data,
    render_exploratory_redundancy_heatmap,
)
from experimental_ml.metrics.types import MetricDirection, MetricEvaluationScope, MetricValue
from experimental_ml.pipeline import run_experiment
from experimental_ml.reporting import (
    LoadedExperimentData,
    PackageMode,
    PlotType,
    ReportAudience,
    ReportContentSelection,
    ReportFamily,
    build_all_report_figures,
    build_family_d_heatmap_spec,
    build_figure_spec,
    build_leader_oof_figure_spec,
    build_reproducibility_package,
    build_train_val_dumbbell_spec,
    load_experiment_artifacts_readonly,
    render_figure,
    render_residuals_diagnostic_figure,
    select_report_content,
)
from experimental_ml.stages.stage_gates import verify_report_gate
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


class _SyntheticLinearRegressor:
    """Minimal pure-NumPy ridge regressor for synthetic E2E benchmarks."""

    def __init__(self, reg: float = 0.05) -> None:
        self.reg = reg
        self.w: np.ndarray | None = None

    def fit(self, X: np.ndarray, y: np.ndarray) -> "_SyntheticLinearRegressor":
        x_aug = np.column_stack([np.ones(X.shape[0]), X.astype(np.float64)])
        xtx = x_aug.T @ x_aug + self.reg * np.eye(x_aug.shape[1])
        self.w = np.linalg.solve(xtx, x_aug.T @ y.astype(np.float64))
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        assert self.w is not None
        x_aug = np.column_stack([np.ones(X.shape[0]), X.astype(np.float64)])
        return x_aug @ self.w


class _SyntheticNearestCentroidClassifier:
    """Minimal pure-NumPy nearest-centroid classifier for synthetic E2E benchmarks."""

    def __init__(self, jitter: float = 0.0) -> None:
        self.jitter = jitter
        self.classes_: np.ndarray | None = None
        self.centroids_: np.ndarray | None = None

    def fit(self, X: np.ndarray, y: np.ndarray) -> "_SyntheticNearestCentroidClassifier":
        x_arr = np.asarray(X, dtype=np.float64)
        y_arr = np.asarray(y)
        self.classes_ = np.unique(y_arr)
        centroids = []
        for idx, cls in enumerate(self.classes_):
            c = x_arr[y_arr == cls].mean(axis=0)
            centroids.append(c + self.jitter * (idx + 1))
        self.centroids_ = np.vstack(centroids)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        assert self.classes_ is not None and self.centroids_ is not None
        x_arr = np.asarray(X, dtype=np.float64)
        dists = np.linalg.norm(x_arr[:, None, :] - self.centroids_[None, :, :], axis=2)
        return self.classes_[np.argmin(dists, axis=1)]


def _write_synthetic_regression_csv(path: Path, n_rows: int = 48, seed: int = 123) -> Path:
    rng = np.random.default_rng(seed)
    lines = ["feat_a,feat_b,feat_c,target_y"]
    for i in range(n_rows):
        x1 = float(i) * 0.1 + float(rng.normal(0.0, 0.08))
        x2 = float(rng.normal(0.0, 1.0))
        x3 = float(rng.uniform(-1.0, 1.0))
        y = 2.4 * x1 - 0.7 * x2 + 0.4 * x3 + float(rng.normal(0.0, 0.15))
        lines.append(f"{x1:.5f},{x2:.5f},{x3:.5f},{y:.5f}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _write_synthetic_classification_csv(path: Path, n_rows: int = 60, seed: int = 321) -> Path:
    rng = np.random.default_rng(seed)
    centers = {
        0: (-2.0, -1.5),
        1: (0.0, 2.0),
        2: (2.2, -1.2),
    }
    labels = list(centers.keys())
    lines = ["f1,f2,label"]
    for i in range(n_rows):
        cls = labels[i % len(labels)]
        cx, cy = centers[cls]
        x1 = cx + float(rng.normal(0.0, 0.55))
        x2 = cy + float(rng.normal(0.0, 0.55))
        lines.append(f"{x1:.5f},{x2:.5f},{cls}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _snapshot_tree(root: Path) -> dict[str, tuple[int, str]]:
    """Return {rel_posix: (mtime_ns, sha256)} for every file under root."""
    snap: dict[str, tuple[int, str]] = {}
    if not root.exists():
        return snap
    for fpath in sorted(root.rglob("*")):
        if fpath.is_file():
            rel = fpath.relative_to(root).as_posix()
            snap[rel] = (fpath.stat().st_mtime_ns, hashlib.sha256(fpath.read_bytes()).hexdigest())
    return snap


def _build_high_cardinality_loaded_data(
    exp_dir: Path,
    n_models: int = 8,
    n_scenarios: int = 7,
    n_pareto_frontier: int = 6,
) -> LoadedExperimentData:
    """Build synthetic LoadedExperimentData with >= 56 configs, >40-char names, and 100x extreme baseline."""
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
        plan_id="plan_m23_stress",
        source_dataset_hash="c" * 64,
        regime=EvaluationRegime.CV_ONLY,
        strategy=PartitionStrategy.KFOLD,
        development_ids=tuple(ObservationId(f"d_{k}") for k in range(25)),
        holdout_ids=(),
        folds=folds,
        config=PartitionConfig(PartitionStrategy.KFOLD, EvaluationRegime.CV_ONLY, n_splits=n_folds),
    )

    models = [
        f"modelo_sintetico_alta_cardinalidade_estresse_v{i:02d}_arquitetura"
        for i in range(n_models - 1)
    ]
    baseline_model = "dummy_baseline_extremo_referencia_alta_cardinalidade_v99"
    models.append(baseline_model)
    scenarios = [
        f"cenario_sintetico_selecao_atributos_estresse_s{j:02d}_normalizado"
        for j in range(n_scenarios)
    ]

    configs: dict[tuple[str, str], ConfigurationSummary] = {}
    idx = 0
    for mi, m_id in enumerate(models):
        is_base = m_id == baseline_model
        for si, sc_id in enumerate(scenarios):
            if is_base:
                rmse_v = 120.0 + si * 3.0
                r2_v = -8.0 - si * 0.5
            elif idx < n_pareto_frontier:
                # Strictly non-dominated tradeoff along (min rmse, max r2)
                rmse_v = 1.0 + idx * 0.08
                r2_v = 0.80 + idx * 0.015
            else:
                # Strictly dominated by frontier points
                rmse_v = 2.5 + mi * 0.12 + si * 0.04
                r2_v = 0.72 - mi * 0.01 - si * 0.005

            configs[(m_id, sc_id)] = ConfigurationSummary(
                model_id=m_id,
                scenario_id=sc_id,
                total_folds=n_folds,
                completed_folds=n_folds,
                failed_folds=0,
                cancelled_folds=0,
                coverage=1.0,
                coverage_status=CoverageStatus.VALID,
                completed_fold_ids=tuple(f"fold_{f}" for f in range(n_folds)),
                failed_fold_ids=(),
                cancelled_fold_ids=(),
                fold_metrics={
                    f"fold_{f}": {
                        "rmse": MetricValue(
                            "rmse",
                            rmse_v + 0.01 * f,
                            MetricStatus.VALID,
                            MetricDirection.MINIMIZE,
                            MetricEvaluationScope.PER_FOLD,
                            5,
                        ),
                        "r2": MetricValue(
                            "r2",
                            r2_v - 0.004 * f,
                            MetricStatus.VALID,
                            MetricDirection.MAXIMIZE,
                            MetricEvaluationScope.PER_FOLD,
                            5,
                        ),
                    }
                    for f in range(n_folds)
                },
                aggregated_metrics={
                    "rmse": AggregatedMetricStats(
                        n_folds, n_folds, MetricStatus.VALID, rmse_v, 0.02, rmse_v, 0.02, rmse_v, rmse_v, rmse_v, rmse_v
                    ),
                    "r2": AggregatedMetricStats(
                        n_folds, n_folds, MetricStatus.VALID, r2_v, 0.005, r2_v, 0.005, r2_v, r2_v, r2_v, r2_v
                    ),
                },
                pooled_oof_metrics={},
                aggregated_timing=None,
                feature_stability=None,
            )
            idx += 1

    consol = DescriptiveConsolidation("exp_m23_stress", plan.plan_id, len(configs), configs, "2026-12-07T00:00:00Z")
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
    return load_experiment_artifacts_readonly(exp_dir)


def test_m23_c1_filters_and_multimetric_primary_first(tmp_path: Path) -> None:
    """C1 (FIG-01, FIG-02): FULL_LAB/CUSTOM & Family F filters, primary_metric at index 0, multi-metric E2E."""
    csv_path = _write_synthetic_regression_csv(tmp_path / "reg.csv", n_rows=45, seed=11)
    exp_dir = tmp_path / "exp_c1"

    summary = run_experiment(
        data=csv_path,
        target="target_y",
        task=TaskType.REGRESSION,
        models={
            "reg_alpha": _SyntheticLinearRegressor(0.01),
            "reg_beta": _SyntheticLinearRegressor(0.5),
            "reg_gamma": _SyntheticLinearRegressor(3.0),
        },
        metrics=["rmse", "mae", "r2"],
        output_dir=exp_dir,
        cv_folds=3,
        master_seed=11,
    )

    loaded = load_experiment_artifacts_readonly(exp_dir)
    primary = loaded.statistics.conclusion.primary_metric
    assert primary == "rmse"  # NOT lexicographically first among ["mae", "r2", "rmse"]

    # 1. FULL_LAB with non-empty filters MUST intersect (never ignore filters)
    sel_full_filtered = select_report_content(
        loaded,
        ReportContentSelection(
            audience=ReportAudience.FULL_LAB,
            families=(ReportFamily.D_PREDICTIVE_PERFORMANCE, ReportFamily.F_STABILITY_COST_PARETO),
            model_ids=("reg_alpha", "reg_beta"),
            metric_ids=("r2", "mae", "rmse"),
        ),
    )
    assert sel_full_filtered.families == (
        ReportFamily.D_PREDICTIVE_PERFORMANCE,
        ReportFamily.F_STABILITY_COST_PARETO,
    )
    assert sel_full_filtered.model_ids == ("reg_alpha", "reg_beta")
    # primary_metric ("rmse") forced to index 0 ahead of lexicographical order ("mae", "r2")
    assert sel_full_filtered.metric_ids == ("rmse", "mae", "r2")

    # 2. CUSTOM filter respects subset and preserves primary_metric at index 0
    sel_custom = select_report_content(
        loaded,
        ReportContentSelection(
            audience=ReportAudience.CUSTOM,
            families=(ReportFamily.D_PREDICTIVE_PERFORMANCE, ReportFamily.F_STABILITY_COST_PARETO),
            model_ids=("reg_alpha",),
            metric_ids=("mae", "rmse"),
        ),
    )
    assert sel_custom.model_ids == ("reg_alpha",)
    assert sel_custom.metric_ids == ("rmse", "mae")

    # 2b. Empty filter intersection MUST return None / OMITTED_NO_DATA (never fall back to all models)
    sel_nonexistent = ReportContentSelection(
        audience=ReportAudience.FULL_LAB,
        model_ids=("does_not_exist",),
    )
    assert build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded, sel_nonexistent) is None
    assert build_family_d_heatmap_spec(loaded, sel_nonexistent) is None
    assert build_train_val_dumbbell_spec(loaded, sel_nonexistent) is None
    assert build_leader_oof_figure_spec(loaded, sel_nonexistent) is None
    empty_specs, empty_omitted = build_all_report_figures(loaded, sel_nonexistent)
    assert empty_specs == ()
    assert len(empty_omitted) > 0
    assert all(o["status"] == "OMITTED_NO_DATA" for o in empty_omitted)

    # 3. Family F Pareto strictly filters to selected model_ids (inspecting point_labels)
    fig_f_filtered = build_figure_spec(
        ReportFamily.F_STABILITY_COST_PARETO,
        loaded,
        sel_full_filtered,
    )
    assert fig_f_filtered is not None
    frontier_labels = list(fig_f_filtered.series[0].point_labels)
    assert len(frontier_labels) > 0
    all_f_labels = [lbl for s in fig_f_filtered.series for lbl in s.point_labels]
    assert all("reg_gamma" not in lbl for lbl in all_f_labels)
    total_f_points = sum(len(s.x_values) for s in fig_f_filtered.series)
    assert total_f_points == 2

    # 4. Multi-metric figures generated & embedded in run_experiment
    secondary_metrics = [m for m in ("mae", "r2", "rmse") if m != primary]
    figs_dir = exp_dir / "reports" / "figures"
    md_text = summary.report_md_path.read_text(encoding="utf-8")
    html_text = summary.report_html_path.read_text(encoding="utf-8")
    assert (figs_dir / "fig_family_d.png").is_file()
    assert "figures/fig_family_d.png" in md_text
    assert "figures/fig_family_d.png" in html_text
    for sec_m in secondary_metrics:
        assert (figs_dir / f"fig_family_d_{sec_m}.png").is_file()
        assert f"figures/fig_family_d_{sec_m}.png" in md_text
        assert f"figures/fig_family_d_{sec_m}.png" in html_text

    # 5. Multi-metric parity in cmd_report (handle_report_generate)
    cli_out = tmp_path / "cli_reports"
    rc = handle_report_generate(
        argparse.Namespace(
            experiment_dir=str(exp_dir),
            output_dir=str(cli_out),
            format="both",
            audience="FULL_LAB",
            families=None,
            objective="Multi-metric CLI parity",
            force=True,
        )
    )
    assert rc == 0
    cli_md = (cli_out / "report.md").read_text(encoding="utf-8")
    assert (cli_out / "figures" / "fig_family_d.png").is_file()
    for sec_m in secondary_metrics:
        assert (cli_out / "figures" / f"fig_family_d_{sec_m}.png").is_file()
        assert f"figures/fig_family_d_{sec_m}.png" in cli_md

    # 6. Multi-metric parity in build_reproducibility_package (SVG/PNG/PDF)
    pkg_dir = tmp_path / "pkg_c1"
    manifest = build_reproducibility_package(
        loaded,
        output_dir=pkg_dir,
        mode=PackageMode.REDUCED_NO_RAW_DATA,
        force=True,
    )
    for fmt in ("svg", "png", "pdf"):
        assert f"figures/fig_family_d.{fmt}" in manifest.exported_files
        for sec_m in secondary_metrics:
            assert f"figures/fig_family_d_{sec_m}.{fmt}" in manifest.exported_files
    pkg_md = (pkg_dir / "reports" / "report.md").read_text(encoding="utf-8")
    for sec_m in secondary_metrics:
        assert f"figures/fig_family_d_{sec_m}.svg" in pkg_md


def test_m23_c2_zero_placeholders_and_sanitized_residuals_title(tmp_path: Path) -> None:
    """C2 (FIG-03): Zero total_configs placeholders, OMITTED_NO_DATA in manifest, clean residuals title."""
    csv_path = _write_synthetic_regression_csv(tmp_path / "reg_c2.csv", n_rows=36, seed=22)
    exp_dir = tmp_path / "exp_c2"
    run_experiment(
        data=csv_path,
        target="target_y",
        task=TaskType.REGRESSION,
        models={"lin_a": _SyntheticLinearRegressor(0.05), "lin_b": _SyntheticLinearRegressor(1.0)},
        output_dir=exp_dir,
        cv_folds=3,
        master_seed=22,
    )
    loaded = load_experiment_artifacts_readonly(exp_dir)

    # 1. Families A, B, C and G (no numeric diagnostics) return None (zero placeholders)
    for fam in (
        ReportFamily.A_DATA_CHARACTERIZATION,
        ReportFamily.B_FEATURE_SCENARIOS,
        ReportFamily.C_MODELS_CONFIG,
        ReportFamily.G_MODEL_SPECIFIC_ARTIFACTS,
    ):
        assert build_figure_spec(fam, loaded) is None

    # 2. Packaging records OMITTED_NO_DATA without writing placeholder files, and passes verify_report_gate
    pkg_dir = tmp_path / "pkg_c2"
    manifest = build_reproducibility_package(
        loaded,
        output_dir=pkg_dir,
        mode=PackageMode.REDUCED_NO_RAW_DATA,
        force=True,
    )
    for rel in manifest.exported_files:
        assert "fig_a_" not in rel and "fig_b_" not in rel and "fig_c_" not in rel and "fig_family_g" not in rel
        if rel.endswith(".svg"):
            svg_txt = (pkg_dir / rel).read_text(encoding="utf-8")
            assert "total_configs" not in svg_txt

    prov_doc = json.loads((pkg_dir / "reproducibility" / "artifact_provenance.json").read_text(encoding="utf-8"))
    omitted_entries = [a for a in prov_doc["artifacts"] if a.get("status") == "OMITTED_NO_DATA"]
    assert len(omitted_entries) >= 4
    omitted_families = {e["family"] for e in omitted_entries}
    assert ReportFamily.A_DATA_CHARACTERIZATION.value in omitted_families
    assert ReportFamily.G_MODEL_SPECIFIC_ARTIFACTS.value in omitted_families
    assert all(e["output_relative_path"] is None and e["reason"] for e in omitted_entries)

    gate_summary = verify_report_gate(pkg_dir)
    assert gate_summary["status"] == "VERIFIED"

    # 3. Sanitized residuals title when lilliefors_p is NaN/None and preferred_family is missing/N/A
    rng = np.random.default_rng(77)
    for bad_p, bad_fam in ((float("nan"), None), (None, "N/A"), (float("nan"), "")):
        diag_payload = {
            "configurations": [
                {
                    "model_id": "lin_a",
                    "scenario_id": "all_features",
                    "y_pred": rng.normal(0.0, 1.0, size=60).tolist(),
                    "residuals": rng.normal(0.0, 0.3, size=60).tolist(),
                    "lilliefors_p": bad_p,
                    "preferred_family": bad_fam,
                }
            ]
        }
        svg_bytes = render_residuals_diagnostic_figure(diag_payload, fmt="svg")
        svg_text = svg_bytes.decode("utf-8")
        assert "nan" not in svg_text.lower()
        assert "N/A" not in svg_text


def test_m23_c3_high_cardinality_stress_and_stage2_redundancy(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """C3 (FIG-04, FIG-05, FIG-06, FIG-09): Stress >=56 configs, >40 chars, 100x baseline, p=40 Stage 2."""
    import matplotlib.axes

    loaded_stress = _build_high_cardinality_loaded_data(tmp_path / "stress_6", n_models=8, n_scenarios=7, n_pareto_frontier=6)
    assert len(loaded_stress.statistics.consolidation.configurations) == 56

    # 1. Family D: Horizontal Top-N + extreme outlier baseline omitted into note (M23.2 REF-01/REF-02) + Heatmap
    fig_d = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded_stress, metric_name="rmse", top_n=15)
    assert fig_d is not None
    assert fig_d.plot_type == PlotType.HORIZONTAL_RANKING
    assert len(fig_d.series[0].x_values) == 15
    assert len(set(fig_d.series[0].x_values)) == len(fig_d.series[0].x_values)
    assert fig_d.metadata.get("omitted_outlier_baselines")
    assert any("fora da escala competitiva" in n for n in fig_d.notes)
    assert all(len(lbl) <= 56 for lbl in fig_d.series[0].x_values)
    assert all("±" in ann for ann in fig_d.series[0].annotations)

    fig_hm = build_family_d_heatmap_spec(loaded_stress, metric_name="rmse")
    assert fig_hm is not None
    assert fig_hm.plot_type == PlotType.HEATMAP
    assert fig_hm.metadata["n_rows"] == 8 and fig_hm.metadata["n_cols"] == 7
    assert fig_hm.metadata["suppress_cell_text"] is False  # 56 <= 120

    # 2. Family E: Horizontal Forest Plot ordered by competitive_rank + reference_y == 0.0 + p_adj
    fig_e = build_figure_spec(ReportFamily.E_STATISTICAL_COMPARISONS, loaded_stress, metric_name="rmse", top_n=15)
    assert fig_e is not None
    assert fig_e.plot_type == PlotType.FOREST_CI
    assert fig_e.reference_y == 0.0
    assert len(fig_e.series[0].x_values) == 15
    assert all("p_adj" in ann for ann in fig_e.series[0].annotations)
    # Verify competitive_rank ordering and unique disambiguated labels (M23.2 REF-01)
    assert len(set(fig_e.series[0].x_values)) == len(fig_e.series[0].x_values)
    assert "0_arquitetura" in str(fig_e.series[0].x_values[0])
    assert "s00" in str(fig_e.series[0].x_values[0])

    # 3. Family F: |P| <= 8 (repulsion, frontier-only point_labels) + auto_zoom_outliers=True annotated
    fig_f_small = build_figure_spec(
        ReportFamily.F_STABILITY_COST_PARETO,
        loaded_stress,
        auto_zoom_outliers=True,
    )
    assert fig_f_small is not None
    assert fig_f_small.metadata["frontier_count"] == 6
    assert fig_f_small.metadata["n_clipped_outliers"] > 0
    assert "outlier" in fig_f_small.subtitle.lower()
    frontier_series = fig_f_small.series[0]
    assert len(frontier_series.point_labels) == 6
    dom_series = [s for s in fig_f_small.series if "Dominada" in s.name]
    assert dom_series and dom_series[0].point_labels == ()

    # Family F: |P| > 8 (numbered frontier markers + compact legend)
    loaded_many_p = _build_high_cardinality_loaded_data(tmp_path / "stress_11", n_models=8, n_scenarios=7, n_pareto_frontier=11)
    fig_f_large = build_figure_spec(
        ReportFamily.F_STABILITY_COST_PARETO,
        loaded_many_p,
        auto_zoom_outliers=True,
    )
    assert fig_f_large is not None
    assert fig_f_large.metadata["frontier_count"] == 11
    assert len(fig_f_large.series[0].point_labels) == 11
    dom_series_large = [s for s in fig_f_large.series if "Dominada" in s.name]
    assert dom_series_large and dom_series_large[0].point_labels == ()

    # Render all stress figures in SVG, PNG (300 DPI pHYs), and PDF
    for spec in (fig_d, fig_hm, fig_e, fig_f_small, fig_f_large):
        svg_bytes = render_figure(spec, "svg")
        png_bytes = render_figure(spec, "png")
        pdf_bytes = render_figure(spec, "pdf")
        assert svg_bytes.decode("utf-8").startswith("<svg ")
        assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
        assert b"pHYs" in png_bytes
        assert pdf_bytes.startswith(b"%PDF-1.4")

    # 4. Stage 2 redundancy heatmap with p = 40 (> 30) truncated to top_n = 30 and cell text suppressed
    p = 40
    feats = [f"pred_{i:02d}" for i in range(p)]
    matrix: dict[str, dict[str, float]] = {}
    for i, fa in enumerate(feats):
        matrix[fa] = {
            fb: (1.0 if i == j else (0.90 if i < 10 and j < 10 else 0.12))
            for j, fb in enumerate(feats)
        }
    report_40 = ExploratoryFeatureReport(
        scope=SCOPE_EXPLORATORY_FULL_DATA,
        dataset_hash="e" * 64,
        task_type=TaskType.REGRESSION,
        target_associations=(AssociationMeasure("pred_00", "target_y", "PEARSON", 0.6, MetricStatus.VALID),),
        pairwise_redundancy_matrix=matrix,
        high_redundancy_pairs=(),
        warnings=METHODOLOGICAL_WARNINGS,
    )
    sel_feats, sel_mat = _prepare_redundancy_heatmap_data(report_40, top_n=30)
    assert len(sel_feats) == 30 and sel_mat.shape == (30, 30)
    assert "Top 30 de 40 preditores" in _format_redundancy_heatmap_title(report_40.scope, 30, 40)

    orig_text = matplotlib.axes.Axes.text
    text_calls: list[str] = []

    def _spy_text(self: Any, x: Any, y: Any, s: Any, *args: Any, **kwargs: Any) -> Any:
        text_calls.append(str(s))
        return orig_text(self, x, y, s, *args, **kwargs)

    monkeypatch.setattr(matplotlib.axes.Axes, "text", _spy_text)
    png_stage2 = render_exploratory_redundancy_heatmap(report_40, fmt="png", top_n=30)
    assert png_stage2[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(text_calls) == 0  # 30*30 = 900 > 120 -> cell text suppressed


def test_m23_c4_dumbbell_and_leader_oof_readonly(tmp_path: Path) -> None:
    """C4 (FIG-07, FIG-08, CA-E6-01): Dumbbell, Regression OOF (y_std + hexbin), Classification Confusion Matrix, read-only."""
    # 1. Regression E2E with collect_train_metrics=True -> Dumbbell + Regression OOF 1:1 parity
    reg_csv = _write_synthetic_regression_csv(tmp_path / "reg_c4.csv", n_rows=48, seed=44)
    exp_reg = tmp_path / "exp_reg_c4"
    reg_summary = run_experiment(
        data=reg_csv,
        target="target_y",
        task=TaskType.REGRESSION,
        models={
            "lin_low": _SyntheticLinearRegressor(0.01),
            "lin_high": _SyntheticLinearRegressor(4.0),
        },
        output_dir=exp_reg,
        cv_folds=3,
        master_seed=44,
        collect_train_metrics=True,
    )

    # Snapshot runs/ and statistics/ before Stage 6 read-only operations (CA-E6-01)
    runs_before = _snapshot_tree(exp_reg / "runs")
    stats_before = _snapshot_tree(exp_reg / "statistics")

    loaded_reg = load_experiment_artifacts_readonly(exp_reg)
    assert loaded_reg.leader_oof_predictions is not None
    assert loaded_reg.leader_oof_predictions["task_type"] == "REGRESSION"

    db_spec = build_train_val_dumbbell_spec(loaded_reg)
    assert db_spec is not None and db_spec.plot_type == PlotType.DUMBBELL_TRAIN_VAL
    oof_reg_spec = build_leader_oof_figure_spec(loaded_reg)
    assert oof_reg_spec is not None and oof_reg_spec.plot_type == PlotType.SCATTER_PARITY
    assert oof_reg_spec.metadata["use_hexbin"] is False

    # Verify embedded in report.md and report.html
    reg_md = reg_summary.report_md_path.read_text(encoding="utf-8")
    reg_html = reg_summary.report_html_path.read_text(encoding="utf-8")
    assert (exp_reg / "reports" / "figures" / "fig_family_d_train_val.png").is_file()
    assert (exp_reg / "reports" / "figures" / "fig_leader_oof_diagnostic.png").is_file()
    assert "figures/fig_family_d_train_val.png" in reg_md and "figures/fig_family_d_train_val.png" in reg_html
    assert "figures/fig_leader_oof_diagnostic.png" in reg_md and "figures/fig_leader_oof_diagnostic.png" in reg_html

    # Package build also stays strictly read-only on source experiment
    pkg_reg = tmp_path / "pkg_reg_c4"
    build_reproducibility_package(loaded_reg, output_dir=pkg_reg, mode=PackageMode.REDUCED_NO_RAW_DATA, force=True)
    assert _snapshot_tree(exp_reg / "runs") == runs_before
    assert _snapshot_tree(exp_reg / "statistics") == stats_before

    # 2. Regression OOF with y_std (n <= 1000) and hexbin (n > 1000)
    rng = np.random.default_rng(55)
    leader_m = str(loaded_reg.leader_oof_predictions["model_id"])
    leader_sc = str(loaded_reg.leader_oof_predictions["scenario_id"])
    y_true_small = rng.normal(10.0, 2.0, size=120)
    y_pred_small = y_true_small + rng.normal(0.0, 0.4, size=120)
    y_std_small = np.full(120, 0.25)
    loaded_ystd = LoadedExperimentData(
        experiment_id=loaded_reg.experiment_id,
        partition_plan_id=loaded_reg.partition_plan_id,
        statistics=loaded_reg.statistics,
        leader_oof_predictions={
            "model_id": leader_m,
            "scenario_id": leader_sc,
            "task_type": "REGRESSION",
            "y_true": y_true_small.tolist(),
            "y_pred": y_pred_small.tolist(),
            "y_std": y_std_small.tolist(),
        },
    )
    spec_ystd = build_leader_oof_figure_spec(loaded_ystd)
    assert spec_ystd is not None and spec_ystd.metadata["has_y_std"] is True and spec_ystd.metadata["use_hexbin"] is False
    assert render_figure(spec_ystd, "svg").decode("utf-8").startswith("<svg ")

    y_true_big = rng.normal(10.0, 2.0, size=1500)
    y_pred_big = y_true_big + rng.normal(0.0, 0.5, size=1500)
    loaded_hex = LoadedExperimentData(
        experiment_id=loaded_reg.experiment_id,
        partition_plan_id=loaded_reg.partition_plan_id,
        statistics=loaded_reg.statistics,
        leader_oof_predictions={
            "model_id": leader_m,
            "scenario_id": leader_sc,
            "task_type": "REGRESSION",
            "y_true": y_true_big.tolist(),
            "y_pred": y_pred_big.tolist(),
        },
    )
    spec_hex = build_leader_oof_figure_spec(loaded_hex)
    assert spec_hex is not None and spec_hex.metadata["use_hexbin"] is True
    assert "hexbin" in spec_hex.subtitle.lower()
    assert render_figure(spec_hex, "png")[:8] == b"\x89PNG\r\n\x1a\n"

    # 3. Classification E2E -> Leader OOF Confusion Matrix
    cls_csv = _write_synthetic_classification_csv(tmp_path / "cls_c4.csv", n_rows=60, seed=66)
    exp_cls = tmp_path / "exp_cls_c4"
    cls_summary = run_experiment(
        data=cls_csv,
        target="label",
        task=TaskType.MULTICLASS_CLASSIFICATION,
        metrics=["accuracy", "balanced_accuracy"],
        models={
            "nc_clean": _SyntheticNearestCentroidClassifier(0.0),
            "nc_noisy": _SyntheticNearestCentroidClassifier(1.2),
        },
        output_dir=exp_cls,
        cv_folds=3,
        master_seed=66,
    )
    cls_runs_before = _snapshot_tree(exp_cls / "runs")
    cls_stats_before = _snapshot_tree(exp_cls / "statistics")

    loaded_cls = load_experiment_artifacts_readonly(exp_cls)
    oof_cls_spec = build_leader_oof_figure_spec(loaded_cls)
    assert oof_cls_spec is not None and oof_cls_spec.plot_type == PlotType.CONFUSION_MATRIX
    assert len(oof_cls_spec.metadata["classes"]) == 3
    assert render_figure(oof_cls_spec, "svg").decode("utf-8").startswith("<svg ")
    assert (exp_cls / "reports" / "figures" / "fig_leader_oof_diagnostic.png").is_file()
    assert "figures/fig_leader_oof_diagnostic.png" in cls_summary.report_md_path.read_text(encoding="utf-8")

    # Strict read-only invariant preserved
    assert _snapshot_tree(exp_cls / "runs") == cls_runs_before
    assert _snapshot_tree(exp_cls / "statistics") == cls_stats_before


def test_m23_c5_unified_theme_clean_labels_and_xcut02(tmp_path: Path) -> None:
    """C5 (FIG-09, XCUT-02): Okabe-Ito theme, no rcParams mutation, no raw tokens, no redundant legends, n>1000 residuals, zero scipy."""
    loaded_stress = _build_high_cardinality_loaded_data(tmp_path / "stress_c5", n_models=4, n_scenarios=3, n_pareto_frontier=4)
    rc_before = {
        "axes.spines.top": plt.rcParams["axes.spines.top"],
        "axes.spines.right": plt.rcParams["axes.spines.right"],
        "figure.constrained_layout.use": plt.rcParams["figure.constrained_layout.use"],
    }

    specs, _omitted = build_all_report_figures(loaded_stress)
    assert len(specs) > 0

    forbidden_tokens = ("DEV_CV", "FINAL_HOLDOUT", "A_DATA_CHARACTERIZATION", "total_configs")
    okabe_ito_hex = ("#0072b2", "#d55e00", "#009e73", "#e69f00", "#56b4e9", "#cc79a7")
    found_okabe_ito = False

    for spec in specs:
        svg_text = render_figure(spec, "svg").decode("utf-8")
        svg_lower = svg_text.lower()
        if any(color in svg_lower for color in okabe_ito_hex):
            found_okabe_ito = True
        for tok in forbidden_tokens:
            assert tok not in svg_text, f"Raw token {tok!r} leaked into {spec.plot_id}"
        # Single-series charts without baseline differentiation must not emit redundant legend box
        if (
            len(spec.series) == 1
            and spec.plot_type == PlotType.HORIZONTAL_RANKING
            and not any(spec.series[0].is_baseline)
        ):
            assert 'id="legend_' not in svg_text

    # Explicitly verify zero redundant legend on a pure single-series Family D (without baseline)
    non_base_models = tuple(
        m for m, _ in loaded_stress.statistics.consolidation.configurations.keys() if "dummy" not in m
    )
    sel_no_base = ReportContentSelection(
        audience=ReportAudience.FULL_LAB,
        families=(ReportFamily.D_PREDICTIVE_PERFORMANCE,),
        model_ids=tuple(sorted(set(non_base_models))),
    )
    fig_d_single = build_figure_spec(ReportFamily.D_PREDICTIVE_PERFORMANCE, loaded_stress, sel_no_base)
    assert fig_d_single is not None
    assert 'id="legend_' not in render_figure(fig_d_single, "svg").decode("utf-8")

    assert found_okabe_ito is True
    assert plt.get_fignums() == []
    for k, v in rc_before.items():
        assert plt.rcParams[k] == v

    # Overplotting mitigation for residuals diagnostic with n = 1500 (> 1000)
    rng = np.random.default_rng(99)
    large_diag = {
        "configurations": [
            {
                "model_id": "synth_reg",
                "scenario_id": "all_features",
                "y_pred": rng.normal(0.0, 2.0, size=1500).tolist(),
                "residuals": rng.normal(0.0, 0.4, size=1500).tolist(),
                "lilliefors_p": 0.42,
                "preferred_family": "Normal",
            }
        ]
    }
    res_svg = render_residuals_diagnostic_figure(large_diag, fmt="svg").decode("utf-8")
    assert res_svg.startswith("<svg ")
    assert "nan" not in res_svg.lower()
    assert plt.get_fignums() == []

    # XCUT-02: Zero scipy imports anywhere in src/experimental_ml/
    src_root = Path(__file__).resolve().parents[3] / "src" / "experimental_ml"
    assert src_root.is_dir()
    scipy_imports: list[str] = []
    for py_file in sorted(src_root.rglob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "scipy" or alias.name.startswith("scipy."):
                        scipy_imports.append(f"{py_file}:{node.lineno}:{alias.name}")
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                if mod == "scipy" or mod.startswith("scipy."):
                    scipy_imports.append(f"{py_file}:{node.lineno}:{mod}")
    assert scipy_imports == [], f"XCUT-02 violation — scipy imported: {scipy_imports}"
