"""Scientific figure builders and Matplotlib (Agg) renderers for PNG (300 DPI), SVG, and PDF (REP-04, AD-033)."""

from __future__ import annotations

import io
import math
import struct
from typing import Any, Mapping
import zlib

import numpy as np

from experimental_ml.core.enums import MetricDirection, MetricStatus
from experimental_ml.core.findings import ConfigurationError
from experimental_ml.metrics.catalog import get_metric_spec
from experimental_ml.reporting.loader import select_report_content
from experimental_ml.reporting.types import (
    ArtifactProvenance,
    LoadedExperimentData,
    PlotSeries,
    PlotSpecification,
    PlotType,
    ReportContentSelection,
    ReportFamily,
)


_DPI_300_PX_PER_METER = 11811  # round(300 / 0.0254)
_DEFAULT_LABEL_MAX_LEN = 38
_HEATMAP_TEXT_MAX_CELLS = 120

# Colorblind-safe Okabe-Ito palette (FIG-09)
_OKABE_ITO_PALETTE: tuple[str, ...] = (
    "#0072B2",  # Blue
    "#D55E00",  # Vermilion
    "#009E73",  # Bluish green
    "#E69F00",  # Orange
    "#CC79A7",  # Reddish purple
    "#56B4E9",  # Sky blue
    "#F0E442",  # Yellow
    "#000000",  # Black
)

# Unified scientific Matplotlib theme applied exclusively via mpl.rc_context (never mutates global rcParams)
_SCIENTIFIC_THEME_RC: dict[str, Any] = {
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 11.0,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.linestyle": "--",
    "grid.alpha": 0.32,
    "grid.color": "#94a3b8",
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "legend.fontsize": 8.2,
    "legend.frameon": True,
    "legend.edgecolor": "#cbd5e1",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "figure.constrained_layout.use": True,
    "svg.hashsalt": "experimental-ml-framework",
}


def _truncate_label(text: str, max_len: int = _DEFAULT_LABEL_MAX_LEN) -> str:
    """Truncate long configuration/feature labels cleanly with middle ellipsis preserving suffixes."""
    if len(text) <= max_len:
        return text
    if max_len <= 1:
        return "…"
    if max_len >= 12:
        tail = max(4, (max_len - 1) // 3)
        head = max_len - 1 - tail
        return f"{text[:head].rstrip()}…{text[-tail:].lstrip()}"
    return text[: max_len - 1].rstrip() + "…"


def _format_metric_value(val: float) -> str:
    """Format finite numeric metric values cleanly according to magnitude."""
    if not math.isfinite(val):
        return "—"
    abs_v = abs(val)
    if abs_v == 0.0:
        return "0.000"
    if abs_v >= 1000.0:
        return f"{val:.1f}"
    if abs_v >= 100.0:
        return f"{val:.2f}"
    if abs_v >= 1.0:
        return f"{val:.3f}"
    return f"{val:.4f}"


def _format_mean_std(mean: float, std: float) -> str:
    """Format mean ± std annotation string."""
    return f"{_format_metric_value(mean)} ± {_format_metric_value(std)}"


def _resolve_metric_direction(
    loaded_data: LoadedExperimentData,
    metric_name: str,
) -> tuple[MetricDirection, bool]:
    """Resolve (MetricDirection, compare_by_abs) for a metric from catalog or experiment artifacts."""
    try:
        spec = get_metric_spec(metric_name)
        return spec.direction, spec.compare_by_abs
    except ConfigurationError:
        pass

    comp_spec = loaded_data.statistics.comparisons.spec
    if comp_spec is not None and metric_name in comp_spec.metric_directions:
        return comp_spec.metric_directions[metric_name], False

    conc = loaded_data.statistics.conclusion
    if conc is not None and conc.primary_metric == metric_name:
        return conc.primary_metric_direction, False

    for summary in loaded_data.statistics.consolidation.configurations.values():
        for fold_map in summary.fold_metrics.values():
            mv = fold_map.get(metric_name)
            if mv is not None:
                return mv.direction, False

    return MetricDirection.MINIMIZE, False


def _is_baseline_model(
    model_id: str,
    models_catalog: Mapping[str, Any] | None,
) -> bool:
    """Identify whether a model_id represents a baseline configuration."""
    if models_catalog is not None:
        candidates: list[Mapping[str, Any]] = []
        raw_models = models_catalog.get("models")
        if isinstance(raw_models, list):
            candidates.extend(m for m in raw_models if isinstance(m, Mapping))
        elif isinstance(raw_models, Mapping):
            entry = raw_models.get(model_id)
            if isinstance(entry, Mapping):
                candidates.append(entry)
        direct = models_catalog.get(model_id)
        if isinstance(direct, Mapping):
            candidates.append(direct)

        for entry in candidates:
            entry_id = str(entry.get("model_id", entry.get("id", "")))
            if entry_id and entry_id != model_id:
                continue
            if bool(entry.get("is_baseline")):
                return True
            if str(entry.get("role", "")).strip().lower() == "baseline":
                return True
            factory = str(entry.get("estimator_factory", "")).upper()
            if "DUMMY_BASELINE" in factory or "DUMMY" in factory:
                return True
            if str(entry.get("family", "")).strip().lower() == "baseline":
                return True

    lowered = model_id.lower()
    return "dummy" in lowered or "baseline" in lowered


def _format_p_adj(p_val: float | None) -> str:
    """Format adjusted p-value cleanly for Forest Plot annotations."""
    if p_val is None or not math.isfinite(p_val):
        return ""
    if p_val < 0.001:
        return "p_adj < 0.001"
    return f"p_adj = {p_val:.3f}"


def _compute_competitive_ranks(
    loaded_data: LoadedExperimentData,
    target_metric: str,
) -> dict[tuple[str, str], int]:
    """Rank all valid configurations by optimization direction (1 = best)."""
    direction, compare_by_abs = _resolve_metric_direction(loaded_data, target_metric)
    valid_items: list[tuple[tuple[str, str], float]] = []
    for cfg_key, summary in sorted(loaded_data.statistics.consolidation.configurations.items()):
        agg = summary.aggregated_metrics.get(target_metric)
        if agg is None or agg.status == MetricStatus.UNDEFINED_NAN or agg.mean is None or not math.isfinite(agg.mean):
            continue
        valid_items.append((cfg_key, float(agg.mean)))

    if compare_by_abs:
        valid_items.sort(key=lambda item: (abs(item[1]), item[0][0], item[0][1]))
    elif direction == MetricDirection.MAXIMIZE:
        valid_items.sort(key=lambda item: (-item[1], item[0][0], item[0][1]))
    else:
        valid_items.sort(key=lambda item: (item[1], item[0][0], item[0][1]))

    return {cfg_key: rank for rank, (cfg_key, _) in enumerate(valid_items, start=1)}


def _tukey_fences(values: np.ndarray) -> tuple[float, float] | None:
    """Compute Tukey extreme outlier fences (Q1 - 3*IQR, Q3 + 3*IQR) with safe zero-IQR guard."""
    if values.size < 4:
        return None
    q1, q3 = float(np.percentile(values, 25.0)), float(np.percentile(values, 75.0))
    iqr = q3 - q1
    if not math.isfinite(iqr) or iqr <= 1e-12:
        return None
    return (q1 - 3.0 * iqr, q3 + 3.0 * iqr)


def _repel_labels_2d(
    xs: np.ndarray,
    ys: np.ndarray,
    x_lim: tuple[float, float],
    y_lim: tuple[float, float],
) -> list[tuple[float, float]]:
    """Deterministic pure-NumPy 2D label repulsion returning (dx_pts, dy_pts) offsets."""
    n = len(xs)
    if n == 0:
        return []
    x_span = max(x_lim[1] - x_lim[0], 1e-12)
    y_span = max(y_lim[1] - y_lim[0], 1e-12)
    px = (xs - x_lim[0]) / x_span
    py = (ys - y_lim[0]) / y_span

    # Initial deterministic offsets in normalized space
    lx = px + 0.025
    ly = py + 0.025
    min_dx, min_dy = 0.16, 0.075

    for _ in range(60):
        moved = False
        for i in range(n):
            for j in range(i + 1, n):
                dx = lx[i] - lx[j]
                dy = ly[i] - ly[j]
                if abs(dx) < min_dx and abs(dy) < min_dy:
                    moved = True
                    # Deterministic push apart (tie-break by index)
                    push_y = 0.5 * (min_dy - abs(dy)) + 0.004
                    if dy >= 0.0:
                        ly[i] += push_y
                        ly[j] -= push_y
                    else:
                        ly[i] -= push_y
                        ly[j] += push_y
                    push_x = 0.25 * (min_dx - abs(dx))
                    if dx >= 0.0:
                        lx[i] += push_x
                        lx[j] -= push_x
                    else:
                        lx[i] -= push_x
                        lx[j] += push_x
        # Mild spring toward anchor + clamp inside canvas
        lx = np.clip(lx * 0.96 + (px + 0.02) * 0.04, 0.02, 0.94)
        ly = np.clip(ly * 0.96 + (py + 0.02) * 0.04, 0.04, 0.94)
        if not moved:
            break

    # Convert normalized delta to approximate offset points (typical axes ~420x280 pt)
    offsets: list[tuple[float, float]] = []
    for i in range(n):
        dx_pts = float(np.clip((lx[i] - px[i]) * 360.0, -55.0, 55.0))
        dy_pts = float(np.clip((ly[i] - py[i]) * 240.0, -38.0, 38.0))
        if abs(dx_pts) < 4.0 and abs(dy_pts) < 4.0:
            dx_pts, dy_pts = 6.0, 6.0
        offsets.append((dx_pts, dy_pts))
    return offsets


def _make_fig_provenance(
    plot_id: str,
    family: ReportFamily,
    loaded: LoadedExperimentData,
    sel: ReportContentSelection,
    rel_paths: tuple[str, ...],
) -> ArtifactProvenance:
    return ArtifactProvenance(
        artifact_id=plot_id,
        artifact_type="figure",
        family=family,
        experiment_id=loaded.experiment_id,
        partition_plan_id=loaded.partition_plan_id,
        model_ids=sel.model_ids,
        scenario_ids=sel.scenario_ids,
        metrics=sel.metric_ids,
        source_relative_paths=rel_paths,
        created_at_utc=loaded.statistics.consolidation.timestamp_utc,
    )


def _metric_plot_id(
    base_id: str,
    target_metric: str,
    loaded_data: LoadedExperimentData,
    sel: ReportContentSelection,
) -> str:
    """Return canonical plot_id keeping primary metric without suffix for backward compatibility."""
    primary = (
        loaded_data.statistics.conclusion.primary_metric
        if loaded_data.statistics.conclusion is not None
        else None
    )
    if primary is None and sel.metric_ids:
        primary = sel.metric_ids[0]
    if primary is None or target_metric == primary:
        return base_id
    return f"{base_id}_{target_metric}"


def build_figure_spec(
    family: ReportFamily,
    loaded_data: LoadedExperimentData,
    selection: ReportContentSelection | None = None,
    metric_name: str | None = None,
    *,
    top_n: int = 15,
    auto_zoom_outliers: bool = True,
) -> PlotSpecification | None:
    """Build an immutable PlotSpecification from LoadedExperimentData (CA-E6-01, REP-04, M23).

    Returns ``None`` when the requested family has no valid finite data to plot
    (eliminating empty placeholder charts).
    """
    if top_n < 1:
        raise ConfigurationError(f"top_n must be >= 1; got {top_n}.")
    if not isinstance(family, ReportFamily):
        family = ReportFamily(family)
    sel = select_report_content(loaded_data, selection)
    target_metric = metric_name or (sel.metric_ids[0] if sel.metric_ids else None)
    notes: list[str] = []

    if family == ReportFamily.D_PREDICTIVE_PERFORMANCE:
        if target_metric is None:
            return None
        direction, compare_by_abs = _resolve_metric_direction(loaded_data, target_metric)
        records: list[dict[str, Any]] = []
        for (m_id, sc_id), summary in sorted(loaded_data.statistics.consolidation.configurations.items()):
            if (sel.model_ids and m_id not in sel.model_ids) or (sel.scenario_ids and sc_id not in sel.scenario_ids):
                continue
            agg = summary.aggregated_metrics.get(target_metric)
            if agg is None or agg.status == MetricStatus.UNDEFINED_NAN or agg.mean is None or not math.isfinite(agg.mean):
                notes.append(
                    f"Configuração {m_id}/{sc_id} excluída de '{target_metric}' por valor UNDEFINED_NAN ou ausente."
                )
                continue
            mean_val = float(agg.mean)
            std_val = float(agg.std) if agg.std is not None and math.isfinite(agg.std) else 0.0
            hmv = summary.holdout_metrics.get(target_metric)
            holdout_val = (
                float(hmv.value)
                if hmv is not None and hmv.status != MetricStatus.UNDEFINED_NAN and math.isfinite(hmv.value)
                else float("nan")
            )
            records.append(
                {
                    "model_id": m_id,
                    "scenario_id": sc_id,
                    "raw_label": f"{m_id}/{sc_id}",
                    "display_label": _truncate_label(f"{m_id}/{sc_id}"),
                    "mean": mean_val,
                    "std": std_val,
                    "holdout": holdout_val,
                    "is_baseline": _is_baseline_model(m_id, loaded_data.models_catalog),
                }
            )

        if not records:
            return None

        if compare_by_abs:
            records.sort(key=lambda r: (abs(r["mean"]), r["model_id"], r["scenario_id"]))
        elif direction == MetricDirection.MAXIMIZE:
            records.sort(key=lambda r: (-r["mean"], r["model_id"], r["scenario_id"]))
        else:
            records.sort(key=lambda r: (r["mean"], r["model_id"], r["scenario_id"]))

        total_valid = len(records)
        selected = list(records[:top_n])
        outside_baselines = [r for r in records[top_n:] if r["is_baseline"]]
        separator_after_index: int | None = None
        if outside_baselines:
            separator_after_index = len(selected) - 1
            selected.extend(outside_baselines)

        x_vals = tuple(r["display_label"] for r in selected)
        y_vals = tuple(r["mean"] for r in selected)
        y_errs = tuple(r["std"] for r in selected)
        annotations = tuple(_format_mean_std(r["mean"], r["std"]) for r in selected)
        baseline_flags = tuple(bool(r["is_baseline"]) for r in selected)

        series_list: list[PlotSeries] = [
            PlotSeries(
                name="Validação Cruzada",
                x_values=x_vals,
                y_values=y_vals,
                y_err=y_errs,
                annotations=annotations,
                is_baseline=baseline_flags,
            )
        ]

        holdout_vals = tuple(r["holdout"] for r in selected)
        if any(math.isfinite(v) for v in holdout_vals):
            series_list.append(
                PlotSeries(
                    name="Holdout",
                    x_values=x_vals,
                    y_values=holdout_vals,
                )
            )

        plot_id = _metric_plot_id("fig_family_d", target_metric, loaded_data, sel)
        dir_label = "maior é melhor" if direction == MetricDirection.MAXIMIZE else "menor é melhor"
        if total_valid > top_n:
            subtitle = f"Top {top_n} de {total_valid} configurações ({dir_label}) | Média ± dp"
        else:
            subtitle = f"Média ± desvio padrão entre dobras ({dir_label})"

        meta: dict[str, Any] = {
            "top_n": top_n,
            "total_valid": total_valid,
            "metric_name": target_metric,
            "compare_by_abs": compare_by_abs,
        }
        if separator_after_index is not None:
            meta["separator_after_index"] = separator_after_index

        prov = _make_fig_provenance(
            plot_id,
            family,
            loaded_data,
            sel,
            ("statistics/descriptive_consolidation.json",),
        )
        return PlotSpecification(
            plot_id=plot_id,
            family=family,
            plot_type=PlotType.HORIZONTAL_RANKING,
            title=f"Ranking de Desempenho Preditivo — {target_metric}",
            subtitle=subtitle,
            x_label=target_metric,
            y_label="Configuração",
            series=tuple(series_list),
            notes=tuple(notes),
            provenance=prov,
            metric_direction=direction.value,
            metadata=meta,
        )

    if family == ReportFamily.E_STATISTICAL_COMPARISONS:
        if target_metric is None:
            return None
        rank_map = _compute_competitive_ranks(loaded_data, target_metric)
        default_rank = len(rank_map) + 1
        valid_cmps: list[tuple[tuple[int, int, str], Any, float, float, str]] = []

        for cmp_res in loaded_data.statistics.comparisons.comparisons:
            if cmp_res.metric_name != target_metric:
                continue
            if sel.model_ids and (cmp_res.config_a[0] not in sel.model_ids or cmp_res.config_b[0] not in sel.model_ids):
                continue
            if sel.scenario_ids and (cmp_res.config_a[1] not in sel.scenario_ids or cmp_res.config_b[1] not in sel.scenario_ids):
                continue
            diff = cmp_res.observed_difference
            ci_lo, ci_hi = cmp_res.nadeau_bengio.confidence_interval
            if not (math.isfinite(diff) and math.isfinite(ci_lo) and math.isfinite(ci_hi)):
                notes.append(f"Comparação {cmp_res.comparison_id} excluída por diferença/IC não finito.")
                continue

            rank_a = rank_map.get(cmp_res.config_a, default_rank)
            rank_b = rank_map.get(cmp_res.config_b, default_rank)
            sort_key = (min(rank_a, rank_b), max(rank_a, rank_b), str(cmp_res.comparison_id))

            p_adj_val: float | None = None
            if math.isfinite(cmp_res.nadeau_bengio_adjusted_p):
                p_adj_val = float(cmp_res.nadeau_bengio_adjusted_p)
            elif math.isfinite(cmp_res.wilcoxon_adjusted_p):
                p_adj_val = float(cmp_res.wilcoxon_adjusted_p)
            elif math.isfinite(cmp_res.nadeau_bengio.p_value):
                p_adj_val = float(cmp_res.nadeau_bengio.p_value)

            valid_cmps.append(
                (
                    sort_key,
                    cmp_res,
                    float(diff),
                    0.5 * abs(float(ci_hi) - float(ci_lo)),
                    _format_p_adj(p_adj_val),
                )
            )

        if not valid_cmps:
            return None

        valid_cmps.sort(key=lambda item: item[0])
        total_valid = len(valid_cmps)
        selected_cmps = valid_cmps[:top_n]

        x_vals_e: list[str] = []
        y_vals_e: list[float] = []
        x_errs_e: list[float] = []
        p_anns_e: list[str] = []
        for _, cmp_res, diff_val, half_ci, p_lbl in selected_cmps:
            lbl_a = _truncate_label(f"{cmp_res.config_a[0]}/{cmp_res.config_a[1]}", 18)
            lbl_b = _truncate_label(f"{cmp_res.config_b[0]}/{cmp_res.config_b[1]}", 18)
            x_vals_e.append(f"{lbl_a} vs {lbl_b}")
            y_vals_e.append(diff_val)
            x_errs_e.append(half_ci)
            p_anns_e.append(p_lbl)

        series = (
            PlotSeries(
                name=f"Diferença ({target_metric})",
                x_values=tuple(x_vals_e),
                y_values=tuple(y_vals_e),
                x_err=tuple(x_errs_e),
                annotations=tuple(p_anns_e),
            ),
        )
        plot_id = _metric_plot_id("fig_family_e", target_metric, loaded_data, sel)
        subtitle = (
            f"Top {top_n} de {total_valid} comparações por ranking competitivo | Teste t de Nadeau-Bengio"
            if total_valid > top_n
            else "Ordenadas por ranking competitivo | Teste t corrigido de Nadeau-Bengio"
        )
        prov = _make_fig_provenance(plot_id, family, loaded_data, sel, ("statistics/statistical_comparisons.json",))
        return PlotSpecification(
            plot_id=plot_id,
            family=family,
            plot_type=PlotType.FOREST_CI,
            title=f"Comparações Estatísticas Pareadas — {target_metric}",
            subtitle=subtitle,
            x_label=f"Δ ({target_metric}) ± IC 95%",
            y_label="Comparação Pareada",
            series=series,
            notes=tuple(notes),
            provenance=prov,
            reference_y=0.0,
            reference_label="Δ = 0 (equivalência)",
            metadata={
                "top_n": top_n,
                "total_valid": total_valid,
                "metric_name": target_metric,
                "comparison_ids": tuple(str(c[1].comparison_id) for c in selected_cmps),
            },
        )

    if family == ReportFamily.F_STABILITY_COST_PARETO:
        pareto_x: list[float] = []
        pareto_y: list[float] = []
        pareto_labels: list[str] = []
        dom_x: list[float] = []
        dom_y: list[float] = []
        pareto = loaded_data.statistics.pareto
        if pareto is not None and len(pareto.objectives) >= 2:
            o1, o2 = pareto.objectives[0].name, pareto.objectives[1].name
            for pt in pareto.pareto_frontier:
                m_id, sc_id = pt.config_id
                if (sel.model_ids and m_id not in sel.model_ids) or (sel.scenario_ids and sc_id not in sel.scenario_ids):
                    continue
                xv = float(pt.objective_values[o1])
                yv = float(pt.objective_values[o2])
                if not (math.isfinite(xv) and math.isfinite(yv)):
                    continue
                pareto_x.append(xv)
                pareto_y.append(yv)
                pareto_labels.append(_truncate_label(f"{m_id}/{sc_id}", 30))
            for pt in pareto.dominated_configurations:
                m_id, sc_id = pt.config_id
                if (sel.model_ids and m_id not in sel.model_ids) or (sel.scenario_ids and sc_id not in sel.scenario_ids):
                    continue
                xv = float(pt.objective_values[o1])
                yv = float(pt.objective_values[o2])
                if not (math.isfinite(xv) and math.isfinite(yv)):
                    continue
                dom_x.append(xv)
                dom_y.append(yv)
            x_lbl, y_lbl = o1, o2
        else:
            if target_metric is None:
                return None
            x_lbl, y_lbl = "Tempo médio por célula (s)", target_metric
            for (m_id, sc_id), summary in sorted(loaded_data.statistics.consolidation.configurations.items()):
                if (sel.model_ids and m_id not in sel.model_ids) or (sel.scenario_ids and sc_id not in sel.scenario_ids):
                    continue
                agg = summary.aggregated_metrics.get(target_metric)
                if agg is not None and agg.mean is not None and math.isfinite(agg.mean):
                    t_val = summary.aggregated_timing.total_cell_mean_s if summary.aggregated_timing else float(len(pareto_x) + 1)
                    if math.isfinite(t_val):
                        pareto_x.append(float(t_val))
                        pareto_y.append(float(agg.mean))
                        pareto_labels.append(_truncate_label(f"{m_id}/{sc_id}", 30))

        if not pareto_x and not dom_x:
            return None

        # Automatic Tukey IQR zoom onto competitive region when extreme outliers compress axes
        all_x_arr = np.asarray(pareto_x + dom_x, dtype=np.float64)
        all_y_arr = np.asarray(pareto_y + dom_y, dtype=np.float64)
        n_clipped = 0
        zoom_xlim: tuple[float, float] | None = None
        zoom_ylim: tuple[float, float] | None = None

        if auto_zoom_outliers and all_x_arr.size >= 4:
            x_fence = _tukey_fences(all_x_arr)
            y_fence = _tukey_fences(all_y_arr)
            inlier_mask = np.ones(all_x_arr.size, dtype=bool)
            if x_fence is not None:
                inlier_mask &= (all_x_arr >= x_fence[0]) & (all_x_arr <= x_fence[1])
            if y_fence is not None:
                inlier_mask &= (all_y_arr >= y_fence[0]) & (all_y_arr <= y_fence[1])
            n_out = int(np.sum(~inlier_mask))
            if n_out > 0 and int(np.sum(inlier_mask)) >= 2:
                n_clipped = n_out
                in_x = all_x_arr[inlier_mask]
                in_y = all_y_arr[inlier_mask]
                x_lo, x_hi = float(np.min(in_x)), float(np.max(in_x))
                y_lo, y_hi = float(np.min(in_y)), float(np.max(in_y))
                x_pad = max((x_hi - x_lo) * 0.14, abs(x_lo) * 0.05, 1e-6)
                y_pad = max((y_hi - y_lo) * 0.14, abs(y_lo) * 0.05, 1e-6)
                zoom_xlim = (x_lo - x_pad, x_hi + x_pad)
                zoom_ylim = (y_lo - y_pad, y_hi + y_pad)

        # Label ONLY Pareto frontier points; Dominated points receive empty point_labels (FIG-06)
        series_list_f: list[PlotSeries] = [
            PlotSeries(
                "Fronteira de Pareto",
                tuple(pareto_x),
                tuple(pareto_y),
                point_labels=tuple(pareto_labels),
            ),
        ]
        if dom_x:
            series_list_f.append(
                PlotSeries(
                    "Dominadas",
                    tuple(dom_x),
                    tuple(dom_y),
                    point_labels=(),
                )
            )

        meta_f: dict[str, Any] = {
            "auto_zoom_outliers": auto_zoom_outliers,
            "n_clipped_outliers": n_clipped,
            "frontier_count": len(pareto_x),
        }
        if zoom_xlim is not None and zoom_ylim is not None:
            meta_f["zoom_xlim"] = zoom_xlim
            meta_f["zoom_ylim"] = zoom_ylim

        subtitle_f = (
            f"Fronteira de Pareto ({len(pareto_x)} pontos) | Zoom automático ({n_clipped} outlier(s) fora dos limites)"
            if n_clipped > 0
            else f"Fronteira de Pareto ({len(pareto_x)} pontos) e configurações dominadas"
        )
        prov = _make_fig_provenance("fig_family_f", family, loaded_data, sel, ("statistics/pareto_summary.json",))
        return PlotSpecification(
            plot_id="fig_family_f",
            family=family,
            plot_type=PlotType.PARETO_TRADEOFF,
            title="Trade-off Multiobjetivo e Fronteira de Pareto",
            subtitle=subtitle_f,
            x_label=x_lbl,
            y_label=y_lbl,
            series=tuple(series_list_f),
            notes=tuple(notes),
            provenance=prov,
            metadata=meta_f,
        )

    if family == ReportFamily.G_MODEL_SPECIFIC_ARTIFACTS and loaded_data.cell_diagnostics:
        feat_vals: dict[str, list[float]] = {}
        for entry in loaded_data.cell_diagnostics:
            m_id = str(entry.get("model_id", ""))
            sc_id = str(entry.get("scenario_id", ""))
            if sel.model_ids and m_id not in sel.model_ids:
                continue
            if sel.scenario_ids and sc_id not in sel.scenario_ids:
                continue
            diags = entry.get("diagnostics", {})
            if not isinstance(diags, Mapping):
                continue
            for key in ("feature_importances", "importances", "coefficients"):
                val = diags.get(key)
                if isinstance(val, Mapping):
                    for f_name, f_val in val.items():
                        if isinstance(f_val, (int, float)) and math.isfinite(float(f_val)):
                            feat_vals.setdefault(str(f_name), []).append(abs(float(f_val)))
        if feat_vals:
            ranked_feats = sorted(
                (
                    (f, float(np.mean(vs)), float(np.std(vs, ddof=1)) if len(vs) > 1 else 0.0)
                    for f, vs in feat_vals.items()
                ),
                key=lambda item: (-item[1], item[0]),
            )
            total_feats = len(ranked_feats)
            top_feats = ranked_feats[:top_n]
            prov = _make_fig_provenance("fig_family_g", family, loaded_data, sel, ("runs/cells",))
            subtitle = (
                f"Top {top_n} de {total_feats} atributos | Média ± desvio padrão entre dobras"
                if total_feats > top_n
                else "Média ± desvio padrão entre dobras"
            )
            return PlotSpecification(
                plot_id="fig_family_g",
                family=family,
                plot_type=PlotType.HORIZONTAL_RANKING,
                title="Diagnósticos de Modelo — Importância Média de Atributos",
                subtitle=subtitle,
                x_label="Importância média (|valor|)",
                y_label="Atributo",
                series=(
                    PlotSeries(
                        name="Importância média",
                        x_values=tuple(_truncate_label(r[0]) for r in top_feats),
                        y_values=tuple(r[1] for r in top_feats),
                        y_err=tuple(r[2] for r in top_feats),
                        annotations=tuple(_format_mean_std(r[1], r[2]) for r in top_feats),
                    ),
                ),
                notes=tuple(notes),
                provenance=prov,
                metric_direction=MetricDirection.MAXIMIZE.value,
                metadata={"top_n": top_n, "total_valid": total_feats},
            )
        return None

    # Families A, B, C (or G without numeric diagnostics) have no plottable chart -> omit cleanly (FIG-03)
    return None


def build_family_d_heatmap_spec(
    loaded_data: LoadedExperimentData,
    selection: ReportContentSelection | None = None,
    metric_name: str | None = None,
) -> PlotSpecification | None:
    """Build a Model × Scenario heatmap specification for Family D (FIG-04).

    Returns ``None`` when fewer than 2 distinct models or fewer than 2 distinct scenarios
    have valid finite values for the target metric.
    """
    sel = select_report_content(loaded_data, selection)
    target_metric = metric_name or (sel.metric_ids[0] if sel.metric_ids else None)
    if target_metric is None:
        return None

    direction, compare_by_abs = _resolve_metric_direction(loaded_data, target_metric)
    grid: dict[tuple[str, str], float] = {}
    for (m_id, sc_id), summary in sorted(loaded_data.statistics.consolidation.configurations.items()):
        if (sel.model_ids and m_id not in sel.model_ids) or (sel.scenario_ids and sc_id not in sel.scenario_ids):
            continue
        agg = summary.aggregated_metrics.get(target_metric)
        if agg is None or agg.status == MetricStatus.UNDEFINED_NAN or agg.mean is None or not math.isfinite(agg.mean):
            continue
        grid[(m_id, sc_id)] = float(agg.mean)

    models = sorted({m for m, _ in grid})
    scenarios = sorted({s for _, s in grid})
    if len(models) < 2 or len(scenarios) < 2:
        return None

    def _model_sort_key(m_id: str) -> tuple[float, str]:
        vals = [grid[(m_id, s)] for s in scenarios if (m_id, s) in grid]
        if not vals:
            return (float("inf"), m_id)
        if compare_by_abs:
            return (min(abs(v) for v in vals), m_id)
        if direction == MetricDirection.MAXIMIZE:
            return (-max(vals), m_id)
        return (min(vals), m_id)

    models.sort(key=_model_sort_key)
    n_rows = len(models)
    n_cols = len(scenarios)
    suppress_cell_text = (n_rows * n_cols) > _HEATMAP_TEXT_MAX_CELLS
    trunc_scenarios = tuple(_truncate_label(s, 26) for s in scenarios)

    series_list = tuple(
        PlotSeries(
            name=_truncate_label(m_id),
            x_values=trunc_scenarios,
            y_values=tuple(grid.get((m_id, s_id), float("nan")) for s_id in scenarios),
        )
        for m_id in models
    )

    plot_id = _metric_plot_id("fig_family_d_heatmap", target_metric, loaded_data, sel)
    dir_label = "maior é melhor" if direction == MetricDirection.MAXIMIZE else "menor é melhor"
    prov = _make_fig_provenance(
        plot_id,
        ReportFamily.D_PREDICTIVE_PERFORMANCE,
        loaded_data,
        sel,
        ("statistics/descriptive_consolidation.json",),
    )
    return PlotSpecification(
        plot_id=plot_id,
        family=ReportFamily.D_PREDICTIVE_PERFORMANCE,
        plot_type=PlotType.HEATMAP,
        title=f"Mapa de Calor Modelo × Cenário — {target_metric}",
        subtitle=f"{n_rows} modelos × {n_cols} cenários ({dir_label})",
        x_label="Cenário",
        y_label="Modelo",
        series=series_list,
        notes=(),
        provenance=prov,
        metric_direction=direction.value,
        metadata={
            "n_rows": n_rows,
            "n_cols": n_cols,
            "suppress_cell_text": suppress_cell_text,
            "metric_name": target_metric,
        },
    )


def _ensure_png_300dpi_phys(png_bytes: bytes) -> bytes:
    """Ensure PNG bytes contain deterministic pHYs chunk at 300 DPI (11811 px/m)."""
    phys_data = struct.pack(">IIB", _DPI_300_PX_PER_METER, _DPI_300_PX_PER_METER, 1)
    phys_chunk = struct.pack(">I", len(phys_data)) + b"pHYs" + phys_data + struct.pack(">I", zlib.crc32(b"pHYs" + phys_data) & 0xFFFFFFFF)
    if b"pHYs" in png_bytes:
        idx = png_bytes.index(b"pHYs")
        chunk_start = idx - 4
        chunk_len = struct.unpack(">I", png_bytes[chunk_start:idx])[0]
        chunk_end = idx + 4 + chunk_len + 4
        return png_bytes[:chunk_start] + phys_chunk + png_bytes[chunk_end:]
    ihdr_end = 8 + 4 + 4 + 13 + 4
    return png_bytes[:ihdr_end] + phys_chunk + png_bytes[ihdr_end:]


def _draw_matplotlib_figure(spec: PlotSpecification) -> Any:
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    palette = _OKABE_ITO_PALETTE
    legend_handles_override: list[Any] | None = None

    if spec.plot_type == PlotType.HORIZONTAL_RANKING:
        primary_series = spec.series[0] if spec.series else None
        n_items = len(primary_series.x_values) if primary_series is not None else 0
        fig_h = max(3.4, min(14.0, 1.8 + 0.42 * max(1, n_items)))
        fig, ax = plt.subplots(figsize=(9.4, fig_h))

        if primary_series is not None and n_items > 0:
            y_pos = np.arange(n_items, dtype=float)
            vals = np.asarray(primary_series.y_values, dtype=float)
            errs = (
                np.asarray(primary_series.y_err, dtype=float)
                if primary_series.y_err is not None
                else np.zeros(n_items, dtype=float)
            )
            base_flags = (
                primary_series.is_baseline
                if len(primary_series.is_baseline) == n_items
                else (False,) * n_items
            )
            has_baseline = any(base_flags)
            colors = [palette[1] if is_b else palette[0] for is_b in base_flags]

            ax.barh(
                y_pos,
                vals,
                xerr=errs if np.any(errs > 0) else None,
                height=0.64,
                color=colors,
                edgecolor="#1e293b",
                linewidth=0.45,
                capsize=3.0,
                error_kw={"ecolor": "#334155", "elinewidth": 1.0},
                zorder=3,
            )

            has_holdout = False
            if len(spec.series) > 1:
                h_series = spec.series[1]
                h_vals = np.asarray(h_series.y_values, dtype=float)
                h_mask = np.isfinite(h_vals)
                if np.any(h_mask):
                    has_holdout = True
                    ax.scatter(
                        h_vals[h_mask],
                        y_pos[h_mask],
                        marker="D",
                        s=46,
                        color=palette[2],
                        edgecolor="#0f172a",
                        linewidth=0.6,
                        zorder=5,
                        label=h_series.name,
                    )

            ax.set_yticks(y_pos)
            ax.set_yticklabels([str(x) for x in primary_series.x_values], fontsize=8.5)
            ax.invert_yaxis()

            # Compute data extent including error bars and holdout markers
            finite_vals = vals[np.isfinite(vals)]
            ext_hi_arr = vals + np.where(np.isfinite(errs), errs, 0.0)
            ext_lo_arr = vals - np.where(np.isfinite(errs), errs, 0.0)
            hi_bound = float(np.nanmax(ext_hi_arr)) if finite_vals.size else 1.0
            lo_bound = float(np.nanmin(ext_lo_arr)) if finite_vals.size else 0.0
            if len(spec.series) > 1:
                h_vals_all = np.asarray(spec.series[1].y_values, dtype=float)
                h_fin = h_vals_all[np.isfinite(h_vals_all)]
                if h_fin.size:
                    hi_bound = max(hi_bound, float(np.max(h_fin)))
                    lo_bound = min(lo_bound, float(np.min(h_fin)))

            x_min = min(0.0, lo_bound)
            x_max = max(0.0, hi_bound)
            span = max(x_max - x_min, 1e-9)
            pad_right = span * 0.28
            pad_left = span * 0.05 if x_min < 0.0 else 0.0
            ax.set_xlim(x_min - pad_left, x_max + pad_right)

            annotations = (
                primary_series.annotations
                if len(primary_series.annotations) == n_items
                else tuple(_format_metric_value(float(v)) for v in vals)
            )
            offset_x = span * 0.018
            for idx in range(n_items):
                v = float(vals[idx])
                e = float(errs[idx]) if math.isfinite(errs[idx]) else 0.0
                if not math.isfinite(v):
                    continue
                text_x = (v + e + offset_x) if v >= 0.0 else (max(0.0, v + e) + offset_x)
                ax.text(
                    text_x,
                    y_pos[idx],
                    annotations[idx],
                    va="center",
                    ha="left",
                    fontsize=7.8,
                    color="#1e293b",
                )

            sep_idx = spec.metadata.get("separator_after_index")
            if isinstance(sep_idx, int) and 0 <= sep_idx < n_items - 1:
                ax.axhline(
                    sep_idx + 0.5,
                    color="#64748b",
                    linestyle="--",
                    linewidth=1.0,
                    zorder=4,
                )

            if has_baseline or has_holdout:
                legend_handles_override = [
                    Patch(facecolor=palette[0], edgecolor="#1e293b", linewidth=0.45, label=primary_series.name),
                ]
                if has_baseline:
                    legend_handles_override.append(
                        Patch(facecolor=palette[1], edgecolor="#1e293b", linewidth=0.45, label="Baseline")
                    )
                if has_holdout:
                    legend_handles_override.append(
                        Line2D(
                            [0],
                            [0],
                            marker="D",
                            color="none",
                            markerfacecolor=palette[2],
                            markeredgecolor="#0f172a",
                            markersize=6.5,
                            label=spec.series[1].name,
                        )
                    )

        ax.grid(True, axis="x", linestyle="--", alpha=0.32, color="#94a3b8")
        ax.grid(False, axis="y")

    elif spec.plot_type == PlotType.FOREST_CI:
        primary_series = spec.series[0] if spec.series else None
        n_items = len(primary_series.x_values) if primary_series is not None else 0
        fig_h = max(3.4, min(14.0, 1.8 + 0.44 * max(1, n_items)))
        fig, ax = plt.subplots(figsize=(9.8, fig_h))

        ref_x = 0.0 if spec.reference_y is None else float(spec.reference_y)
        ax.axvline(
            ref_x,
            color=palette[1],
            linestyle="--",
            linewidth=1.2,
            zorder=2,
            label=spec.reference_label or f"Δ = {ref_x:g}",
        )

        if primary_series is not None and n_items > 0:
            y_pos = np.arange(n_items, dtype=float)
            vals = np.asarray(primary_series.y_values, dtype=float)
            xerrs = (
                np.asarray(primary_series.x_err, dtype=float)
                if primary_series.x_err is not None
                else (
                    np.asarray(primary_series.y_err, dtype=float)
                    if primary_series.y_err is not None
                    else np.zeros(n_items, dtype=float)
                )
            )
            ax.errorbar(
                vals,
                y_pos,
                xerr=xerrs,
                fmt="o",
                color=palette[0],
                ecolor="#334155",
                elinewidth=1.4,
                capsize=3.5,
                markersize=5.8,
                zorder=3,
                label=primary_series.name,
            )
            ax.set_yticks(y_pos)
            ax.set_yticklabels([str(x) for x in primary_series.x_values], fontsize=8.3)
            ax.invert_yaxis()

            lo_x = float(np.nanmin(vals - xerrs)) if vals.size else ref_x - 1.0
            hi_x = float(np.nanmax(vals + xerrs)) if vals.size else ref_x + 1.0
            lo_x = min(lo_x, ref_x)
            hi_x = max(hi_x, ref_x)
            span = max(hi_x - lo_x, 1e-9)
            ax.set_xlim(lo_x - span * 0.08, hi_x + span * 0.32)

            if primary_series.annotations:
                pad_x = span * 0.022
                for idx in range(min(n_items, len(primary_series.annotations))):
                    ann = primary_series.annotations[idx]
                    if not ann:
                        continue
                    ax.text(
                        float(vals[idx] + xerrs[idx]) + pad_x,
                        y_pos[idx],
                        ann,
                        va="center",
                        ha="left",
                        fontsize=7.6,
                        color="#1e293b",
                    )

        ax.grid(True, axis="x", linestyle="--", alpha=0.32, color="#94a3b8")
        ax.grid(False, axis="y")

    elif spec.plot_type == PlotType.PARETO_TRADEOFF:
        frontier_series = spec.series[0] if spec.series else None
        dominated_series = spec.series[1] if len(spec.series) > 1 else None
        f_count = len(frontier_series.x_values) if frontier_series is not None else 0
        fig_w = 10.6 if f_count > 8 else 8.8
        fig, ax = plt.subplots(figsize=(fig_w, 5.2))

        zoom_xlim = spec.metadata.get("zoom_xlim")
        zoom_ylim = spec.metadata.get("zoom_ylim")
        n_clipped = int(spec.metadata.get("n_clipped_outliers", 0))

        # Plot dominated points first (muted, no labels)
        if dominated_series is not None and dominated_series.x_values:
            dx = np.asarray(dominated_series.x_values, dtype=float)
            dy = np.asarray(dominated_series.y_values, dtype=float)
            ax.scatter(
                dx,
                dy,
                s=42,
                marker="o",
                color="#94a3b8",
                alpha=0.55,
                edgecolor="#475569",
                linewidth=0.4,
                label=dominated_series.name,
                zorder=2,
            )

        # Apply zoom limits before computing repulsion offsets
        if zoom_xlim is not None and zoom_ylim is not None and n_clipped > 0:
            ax.set_xlim(float(zoom_xlim[0]), float(zoom_xlim[1]))
            ax.set_ylim(float(zoom_ylim[0]), float(zoom_ylim[1]))

        if frontier_series is not None and f_count > 0:
            fx = np.asarray(frontier_series.x_values, dtype=float)
            fy = np.asarray(frontier_series.y_values, dtype=float)
            f_labels = frontier_series.point_labels or tuple(f"P{i + 1}" for i in range(f_count))

            if f_count <= 8:
                ax.scatter(
                    fx,
                    fy,
                    s=125,
                    marker="*",
                    color=palette[0],
                    edgecolor="#0f172a",
                    linewidth=0.55,
                    label=frontier_series.name,
                    zorder=4,
                )
                cur_xlim = ax.get_xlim()
                cur_ylim = ax.get_ylim()
                offsets = _repel_labels_2d(fx, fy, cur_xlim, cur_ylim)
                for px, py, lbl, (dx_pt, dy_pt) in zip(fx, fy, f_labels, offsets):
                    if zoom_xlim is not None and zoom_ylim is not None and n_clipped > 0:
                        if not (cur_xlim[0] <= px <= cur_xlim[1] and cur_ylim[0] <= py <= cur_ylim[1]):
                            continue
                    ax.annotate(
                        lbl,
                        (px, py),
                        textcoords="offset points",
                        xytext=(dx_pt, dy_pt),
                        fontsize=7.6,
                        color="#0f172a",
                        arrowprops={"arrowstyle": "-", "color": "#94a3b8", "lw": 0.6},
                        zorder=5,
                    )
            else:
                ax.scatter(
                    fx,
                    fy,
                    s=165,
                    marker="o",
                    color=palette[0],
                    edgecolor="#0f172a",
                    linewidth=0.6,
                    label=frontier_series.name,
                    zorder=4,
                )
                cur_xlim = ax.get_xlim()
                cur_ylim = ax.get_ylim()
                numbered_handles: list[Any] = [
                    Line2D(
                        [0],
                        [0],
                        marker="o",
                        color="none",
                        markerfacecolor=palette[0],
                        markeredgecolor="#0f172a",
                        markersize=7.0,
                        label=f"{idx}: {lbl}",
                    )
                    for idx, lbl in enumerate(f_labels, start=1)
                ]
                for idx, (px, py) in enumerate(zip(fx, fy), start=1):
                    if zoom_xlim is not None and zoom_ylim is not None and n_clipped > 0:
                        if not (cur_xlim[0] <= px <= cur_xlim[1] and cur_ylim[0] <= py <= cur_ylim[1]):
                            continue
                    ax.text(
                        px,
                        py,
                        str(idx),
                        ha="center",
                        va="center",
                        fontsize=7.0,
                        fontweight="bold",
                        color="white",
                        zorder=5,
                    )
                if dominated_series is not None and dominated_series.x_values:
                    numbered_handles.append(
                        Line2D(
                            [0],
                            [0],
                            marker="o",
                            color="none",
                            markerfacecolor="#94a3b8",
                            markeredgecolor="#475569",
                            markersize=6.0,
                            label=dominated_series.name,
                        )
                    )
                ax.legend(
                    handles=numbered_handles,
                    title="Fronteira de Pareto",
                    title_fontsize=8.2,
                    fontsize=7.4,
                    frameon=True,
                    loc="upper left",
                    bbox_to_anchor=(1.02, 1.0),
                )
                legend_handles_override = []

        if n_clipped > 0:
            ax.text(
                0.98,
                0.03,
                f"Zoom ativo: {n_clipped} outlier(s) fora dos limites",
                transform=ax.transAxes,
                ha="right",
                va="bottom",
                fontsize=7.6,
                color="#7c2d12",
                bbox={"boxstyle": "round,pad=0.3", "facecolor": "#fff7ed", "edgecolor": palette[1], "linewidth": 0.7},
                zorder=6,
            )

    elif spec.plot_type == PlotType.HEATMAP:
        n_rows = len(spec.series)
        n_cols = len(spec.series[0].x_values) if spec.series else 0
        fig_w = max(5.6, min(13.0, 2.8 + 0.65 * max(1, n_cols)))
        fig_h = max(4.0, min(12.0, 2.0 + 0.48 * max(1, n_rows)))
        fig, ax = plt.subplots(figsize=(fig_w, fig_h))
        if spec.series and n_cols > 0:
            mat = np.array([list(s.y_values) for s in spec.series], dtype=float)
            cmap_name = "viridis" if spec.metric_direction == MetricDirection.MAXIMIZE.value else "viridis_r"
            cmap = plt.get_cmap(cmap_name).with_extremes(bad="#e2e8f0")
            masked = np.ma.masked_invalid(mat)
            im = ax.imshow(masked, cmap=cmap, aspect="auto")
            cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
            cbar_lbl = str(spec.metadata.get("metric_name", spec.title))
            cbar.set_label(cbar_lbl, fontsize=8.5)

            ax.set_yticks(np.arange(n_rows))
            row_fs = 8.5 if n_rows <= 15 else (7.0 if n_rows <= 30 else 6.0)
            ax.set_yticklabels([s.name for s in spec.series], fontsize=row_fs)
            x_lbls = spec.series[0].x_values
            ax.set_xticks(np.arange(n_cols))
            col_fs = 8.5 if n_cols <= 12 else (7.0 if n_cols <= 24 else 6.0)
            ax.set_xticklabels([str(x) for x in x_lbls], rotation=35, ha="right", rotation_mode="anchor", fontsize=col_fs)

            suppress_text = bool(spec.metadata.get("suppress_cell_text", (n_rows * n_cols) > _HEATMAP_TEXT_MAX_CELLS))
            if not suppress_text:
                finite_mat = mat[np.isfinite(mat)]
                vmin = float(np.min(finite_mat)) if finite_mat.size else 0.0
                vmax = float(np.max(finite_mat)) if finite_mat.size else 1.0
                vspan = max(vmax - vmin, 1e-12)
                ann_fs = 8.0 if (n_rows * n_cols) <= 40 else 6.8
                for i in range(n_rows):
                    for j in range(n_cols):
                        val = mat[i, j]
                        if not math.isfinite(val):
                            continue
                        norm_v = (val - vmin) / vspan
                        r_c, g_c, b_c, _ = cmap(norm_v)
                        luminance = 0.299 * r_c + 0.587 * g_c + 0.114 * b_c
                        txt_color = "#0f172a" if luminance >= 0.55 else "white"
                        ax.text(
                            j,
                            i,
                            _format_metric_value(float(val)),
                            ha="center",
                            va="center",
                            fontsize=ann_fs,
                            color=txt_color,
                        )
        ax.grid(False)

    else:
        fig, ax = plt.subplots(figsize=(8.6, 4.8))

        if spec.plot_type == PlotType.BAR_COMPARISON:
            n_series = max(1, len(spec.series))
            first_x = spec.series[0].x_values if spec.series else ()
            n_cats = len(first_x)
            x_idx = np.arange(n_cats, dtype=float)
            bar_w = 0.72 / n_series
            for s_idx, s in enumerate(spec.series):
                offset = (s_idx - (n_series - 1) / 2.0) * bar_w
                y_arr = np.array(s.y_values, dtype=float)
                valid_mask = np.isfinite(y_arr)
                if np.any(valid_mask):
                    yerr_arr = np.array(s.y_err, dtype=float) if s.y_err else None
                    ax.bar(
                        x_idx[valid_mask] + offset,
                        y_arr[valid_mask],
                        width=bar_w * 0.92,
                        yerr=yerr_arr[valid_mask] if yerr_arr is not None else None,
                        capsize=3.5,
                        color=palette[s_idx % len(palette)],
                        edgecolor="#1e293b",
                        linewidth=0.4,
                        label=s.name,
                    )
            ax.set_xticks(x_idx)
            rot = 30 if n_cats > 4 or any(len(str(x)) > 14 for x in first_x) else 0
            ax.set_xticklabels([str(x) for x in first_x], rotation=rot, ha="right" if rot else "center", fontsize=8.5)

        elif spec.plot_type == PlotType.PAIRED_DIFF_CI:
            for s_idx, s in enumerate(spec.series):
                x_idx = np.arange(len(s.x_values), dtype=float)
                ax.errorbar(
                    x_idx,
                    s.y_values,
                    yerr=s.y_err,
                    fmt="o",
                    color=palette[s_idx % len(palette)],
                    ecolor="#334155",
                    elinewidth=1.4,
                    capsize=4,
                    markersize=6,
                    label=s.name,
                )
                ax.set_xticks(x_idx)
                rot = 25 if len(s.x_values) > 3 or any(len(str(x)) > 16 for x in s.x_values) else 0
                ax.set_xticklabels([str(x) for x in s.x_values], rotation=rot, ha="right" if rot else "center", fontsize=8.5)
            ref_y = 0.0 if spec.reference_y is None else spec.reference_y
            ax.axhline(ref_y, color=palette[1], linestyle="--", linewidth=1.1, label=spec.reference_label or f"y = {ref_y}")

        elif spec.plot_type == PlotType.SCATTER_PARITY:
            all_x: list[float] = []
            all_y: list[float] = []
            for s_idx, s in enumerate(spec.series):
                xs = [float(v) for v in s.x_values]
                ys = [float(v) for v in s.y_values]
                all_x.extend(xs)
                all_y.extend(ys)
                ax.scatter(
                    xs,
                    ys,
                    s=50,
                    marker="o",
                    color=palette[s_idx % len(palette)],
                    edgecolor="#1e293b",
                    linewidth=0.5,
                    label=s.name,
                    zorder=3,
                )
            if all_x and all_y:
                lo = min(min(all_x), min(all_y))
                hi = max(max(all_x), max(all_y))
                ax.plot([lo, hi], [lo, hi], linestyle="--", color="#64748b", linewidth=1.0, label="Identidade (y = x)")

        elif spec.plot_type == PlotType.LINE_LEARNING:
            for s_idx, s in enumerate(spec.series):
                xs = [float(v) for v in s.x_values] if all(isinstance(v, (int, float)) for v in s.x_values) else np.arange(len(s.y_values), dtype=float)
                ys = np.array(s.y_values, dtype=float)
                col = palette[s_idx % len(palette)]
                ax.plot(xs, ys, marker="o", color=col, linewidth=1.6, label=s.name)
                if s.y_err is not None:
                    err = np.array(s.y_err, dtype=float)
                    ax.fill_between(xs, ys - err, ys + err, color=col, alpha=0.18)

    ax.set_xlabel(spec.x_label, fontsize=9.5)
    ax.set_ylabel(spec.y_label, fontsize=9.5)

    full_title = f"{spec.title}\n{spec.subtitle}" if spec.subtitle else spec.title
    ax.set_title(full_title, fontsize=11, fontweight="bold", loc="left", pad=10)

    if legend_handles_override is not None:
        if len(legend_handles_override) > 1:
            ax.legend(handles=legend_handles_override, frameon=True, fontsize=8.2, loc="best")
    else:
        handles, labels = ax.get_legend_handles_labels()
        if len(handles) > 1:
            ax.legend(handles, labels, frameon=True, fontsize=8.2, loc="best")

    if spec.notes:
        note_txt = "Nota: " + "; ".join(spec.notes[:2])
        fig.text(0.01, 0.005, note_txt, fontsize=7.5, color="#64748b")

    return fig


def render_figure(plot_spec: PlotSpecification, fmt: str = "svg") -> bytes:
    """Render PlotSpecification deterministically to 'svg', 'png' (300 DPI), or 'pdf' (REP-04, AD-033)."""
    fmt_norm = fmt.strip().lower()
    if fmt_norm not in ("svg", "png", "pdf"):
        raise ConfigurationError(f"Unsupported figure format '{fmt}'; expected 'svg', 'png', or 'pdf'.")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    with matplotlib.rc_context(_SCIENTIFIC_THEME_RC):
        fig = _draw_matplotlib_figure(plot_spec)
        buf = io.BytesIO()
        try:
            if fmt_norm == "svg":
                fig.savefig(
                    buf,
                    format="svg",
                    bbox_inches="tight",
                    facecolor="white",
                    metadata={"Date": None, "Creator": "experimental-ml-framework"},
                )
                svg_text = buf.getvalue().decode("utf-8")
                idx = svg_text.find("<svg ")
                return (svg_text[idx:] if idx >= 0 else svg_text).encode("utf-8")
            if fmt_norm == "png":
                fig.savefig(
                    buf,
                    format="png",
                    dpi=300,
                    bbox_inches="tight",
                    facecolor="white",
                    metadata={"Software": "experimental-ml-framework"},
                )
                return _ensure_png_300dpi_phys(buf.getvalue())
            fig.savefig(
                buf,
                format="pdf",
                bbox_inches="tight",
                facecolor="white",
                metadata={"CreationDate": None, "Creator": "experimental-ml-framework"},
            )
            return buf.getvalue()
        finally:
            plt.close(fig)


def _norm_ppf_approx(p: np.ndarray) -> np.ndarray:
    """Acklam rational approximation for standard normal inverse CDF (pure NumPy)."""
    a = (-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02, 1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00)
    b = (-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02, 6.680131188771972e01, -1.328068155288572e01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00, -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00, 3.754408661907416e00)
    p_low, p_high = 0.02425, 1.0 - 0.02425
    out = np.empty_like(p, dtype=np.float64)
    for idx, val in enumerate(p):
        if val < p_low:
            q = math.sqrt(-2.0 * math.log(val))
            out[idx] = (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1.0)
        elif val <= p_high:
            q = val - 0.5
            r = q * q
            out[idx] = (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1.0)
        else:
            q = math.sqrt(-2.0 * math.log(1.0 - val))
            out[idx] = -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1.0)
    return out


def render_residuals_diagnostic_figure(oof_diagnostics: dict[str, Any], fmt: str = "png") -> bytes:
    """Render dual-panel OOF Residuals vs. Predicted and Normal Q-Q Plot in PNG/SVG/PDF (VAL-ENH-006)."""
    fmt_norm = fmt.strip().lower()
    if fmt_norm not in ("svg", "png", "pdf"):
        raise ConfigurationError(f"Unsupported figure format '{fmt}'; expected 'svg', 'png', or 'pdf'.")

    configs = oof_diagnostics.get("configurations", [])
    target_cfg = next((c for c in configs if c.get("residuals") and c.get("y_pred")), None)
    if target_cfg is None:
        raise ConfigurationError("OOF residuals diagnostic payload does not contain 'y_pred' and 'residuals'.")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    y_pred = np.asarray(target_cfg["y_pred"], dtype=np.float64)
    res = np.asarray(target_cfg["residuals"], dtype=np.float64)
    mask = np.isfinite(y_pred) & np.isfinite(res)
    y_pred, res = y_pred[mask], res[mask]

    with matplotlib.rc_context(_SCIENTIFIC_THEME_RC):
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.4))
        try:
            ax1.scatter(y_pred, res, s=28, color=_OKABE_ITO_PALETTE[0], alpha=0.75, edgecolor="#1e293b", linewidth=0.35)
            ax1.axhline(0.0, color=_OKABE_ITO_PALETTE[1], linestyle="--", linewidth=1.1)
            ax1.set_title("Resíduos OOF vs. Predito", fontsize=10.5, fontweight="bold", loc="left")
            ax1.set_xlabel("Valor Predito", fontsize=9)
            ax1.set_ylabel("Resíduo (y - ŷ)", fontsize=9)

            n = len(res)
            sorted_res = np.sort(res)
            probs = (np.arange(1, n + 1, dtype=np.float64) - 0.5) / float(n)
            theo_q = _norm_ppf_approx(probs)
            mu_r, std_r = float(np.mean(sorted_res)), max(float(np.std(sorted_res, ddof=1)), 1e-12)
            ax2.scatter(theo_q, sorted_res, s=28, color=_OKABE_ITO_PALETTE[2], alpha=0.75, edgecolor="#1e293b", linewidth=0.35)
            ax2.plot(
                [theo_q[0], theo_q[-1]],
                [mu_r + std_r * theo_q[0], mu_r + std_r * theo_q[-1]],
                color=_OKABE_ITO_PALETTE[1],
                linestyle="--",
                linewidth=1.1,
                label="Referência Normal",
            )
            ax2.set_title("Q-Q Plot Normal (Resíduos OOF)", fontsize=10.5, fontweight="bold", loc="left")
            ax2.set_xlabel("Quantis Teóricos N(0, 1)", fontsize=9)
            ax2.set_ylabel("Quantis Amostrais dos Resíduos", fontsize=9)
            ax2.legend(fontsize=8, frameon=True)

            cfg_lbl = f"{target_cfg.get('model_id', '')}/{target_cfg.get('scenario_id', '')}"
            lill_p = float(target_cfg.get("lilliefors_p", float("nan")))
            pref = str(target_cfg.get("preferred_family", "N/A"))
            fig.suptitle(f"Diagnóstico de Resíduos OOF — {cfg_lbl} (Lilliefors p={lill_p:.4f} | AIC: {pref})", fontsize=11, fontweight="bold")

            buf = io.BytesIO()
            if fmt_norm == "svg":
                fig.savefig(buf, format="svg", bbox_inches="tight", facecolor="white", metadata={"Date": None, "Creator": "experimental-ml-framework"})
                svg_text = buf.getvalue().decode("utf-8")
                idx = svg_text.find("<svg ")
                return (svg_text[idx:] if idx >= 0 else svg_text).encode("utf-8")
            if fmt_norm == "png":
                fig.savefig(buf, format="png", dpi=300, bbox_inches="tight", facecolor="white", metadata={"Software": "experimental-ml-framework"})
                return _ensure_png_300dpi_phys(buf.getvalue())
            fig.savefig(buf, format="pdf", bbox_inches="tight", facecolor="white", metadata={"CreationDate": None, "Creator": "experimental-ml-framework"})
            return buf.getvalue()
        finally:
            plt.close(fig)
