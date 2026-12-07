"""Scientific figure builders and Matplotlib (Agg) renderers for PNG (300 DPI), SVG, and PDF (REP-04, AD-033)."""

from __future__ import annotations

import io
import math
import struct
from typing import Any, Mapping, Sequence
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


def _disambiguate_labels(raw_labels: Sequence[str], max_len: int = 56) -> list[str]:
    """Truncate labels to ``max_len`` and disambiguate any collisions by preserving diverging substrings."""
    originals = [str(lbl) for lbl in raw_labels]
    if not originals:
        return []
    result = [_truncate_label(lbl, max_len) for lbl in originals]

    groups: dict[str, list[int]] = {}
    for idx, truncated in enumerate(result):
        groups.setdefault(truncated, []).append(idx)

    for idxs in groups.values():
        if len(idxs) <= 1:
            continue
        group_strs = [originals[i] for i in idxs]
        if len(set(group_strs)) <= 1:
            continue

        min_len = min(len(s) for s in group_strs)
        lcp = 0
        while lcp < min_len and len({s[lcp] for s in group_strs}) == 1:
            lcp += 1

        max_lcs = min_len - lcp
        lcs = 0
        while lcs < max_lcs and len({s[len(s) - 1 - lcs] for s in group_strs}) == 1:
            lcs += 1

        for idx in idxs:
            s = originals[idx]
            mid = s[lcp : len(s) - lcs if lcs > 0 else len(s)]
            if len(s) <= max_len:
                result[idx] = s
                continue

            avail = max_len - len(mid)
            if avail >= 4:
                if lcp == 0:
                    p_budget = 0
                    s_budget = avail
                elif lcs == 0:
                    p_budget = avail
                    s_budget = 0
                else:
                    s_budget = min(lcs, max(4, avail // 3))
                    p_budget = avail - s_budget
                    if lcp < p_budget:
                        s_budget = avail - lcp
                        p_budget = lcp

                if lcp == 0:
                    p_part = ""
                elif lcp <= p_budget:
                    p_part = s[:lcp]
                elif p_budget >= 2:
                    p_part = s[: p_budget - 1] + "…"
                else:
                    p_part = "…"

                if lcs == 0:
                    s_part = ""
                elif lcs <= s_budget:
                    s_part = s[len(s) - lcs :]
                elif s_budget >= 2:
                    s_part = "…" + s[len(s) - (s_budget - 1) :]
                else:
                    s_part = "…"

                result[idx] = f"{p_part}{mid}{s_part}"
            else:
                left_el = "…" if lcp > 0 else ""
                right_el = "…" if lcs > 0 else ""
                result[idx] = f"{left_el}{mid}{right_el}"

    # Fallback pass 1: if any collision still exists among distinct originals, use untruncated strings
    if len(set(result)) < len(result):
        seen_map: dict[str, list[int]] = {}
        for idx, lbl in enumerate(result):
            seen_map.setdefault(lbl, []).append(idx)
        for idxs in seen_map.values():
            if len(idxs) > 1 and len({originals[i] for i in idxs}) > 1:
                for idx in idxs:
                    result[idx] = originals[idx]

    # Fallback pass 2: guarantee strict uniqueness even for duplicate raw inputs
    if len(set(result)) < len(result):
        seen_map2: dict[str, list[int]] = {}
        for idx, lbl in enumerate(result):
            seen_map2.setdefault(lbl, []).append(idx)
        for idxs in seen_map2.values():
            if len(idxs) > 1:
                for rank, idx in enumerate(idxs, start=1):
                    result[idx] = f"{result[idx]} ({rank})"

    return result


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

    comp_spec = getattr(
        loaded_data.statistics.comparisons,
        "comparison_spec",
        getattr(loaded_data.statistics.comparisons, "spec", None),
    )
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


def _competitive_outlier_bounds(values: np.ndarray) -> tuple[float, float] | None:
    """Compute robust Tukey 3*IQR bounds for competitive values with safe zero-IQR fallback."""
    finite = values[np.isfinite(values)]
    if finite.size == 0:
        return None
    q1 = float(np.percentile(finite, 25.0))
    q3 = float(np.percentile(finite, 75.0))
    iqr = q3 - q1
    if math.isfinite(iqr) and iqr > 1e-12:
        return (q1 - 3.0 * iqr, q3 + 3.0 * iqr)
    val_span = float(np.max(finite) - np.min(finite))
    spread = val_span if val_span > 1e-12 else max(abs(q1), 1e-9)
    return (q1 - 3.0 * spread, q3 + 3.0 * spread)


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
    if not sel.model_ids or not sel.scenario_ids:
        return None
    if selection is not None and selection.metric_ids and not sel.metric_ids:
        return None
    target_metric = metric_name or (sel.metric_ids[0] if sel.metric_ids else None)
    notes: list[str] = []

    if family == ReportFamily.D_PREDICTIVE_PERFORMANCE:
        if target_metric is None:
            return None
        direction, compare_by_abs = _resolve_metric_direction(loaded_data, target_metric)
        comp_spec_d = getattr(
            loaded_data.statistics.comparisons,
            "comparison_spec",
            getattr(loaded_data.statistics.comparisons, "spec", None),
        )
        raw_sci_base = getattr(comp_spec_d, "baseline_config", None)
        sci_baseline: tuple[str, str] | None = (
            (str(raw_sci_base[0]), str(raw_sci_base[1]))
            if isinstance(raw_sci_base, (tuple, list)) and len(raw_sci_base) == 2
            else None
        )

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
            is_trivial = _is_baseline_model(m_id, loaded_data.models_catalog)
            is_sci = sci_baseline is not None and (m_id, sc_id) == sci_baseline
            records.append(
                {
                    "model_id": m_id,
                    "scenario_id": sc_id,
                    "raw_label": f"{m_id}/{sc_id}",
                    "mean": mean_val,
                    "std": std_val,
                    "holdout": holdout_val,
                    "is_trivial_baseline": is_trivial,
                    "is_sci_baseline": is_sci,
                    "is_baseline": is_sci,
                }
            )

        if not records:
            return None

        omitted_outlier_baselines: list[dict[str, Any]] = []
        excluded_trivial_bias_count = 0

        if compare_by_abs:
            non_trivial = [r for r in records if not r["is_trivial_baseline"]]
            trivial_only = [r for r in records if r["is_trivial_baseline"]]
            if non_trivial:
                plottable = non_trivial
                if trivial_only:
                    excluded_trivial_bias_count = len(trivial_only)
                    notes.append(
                        f"{excluded_trivial_bias_count} configuração(ões) de baseline trivial excluída(s) do ranking de viés."
                    )
            else:
                plottable = records
            plottable.sort(key=lambda r: (abs(r["mean"]), r["model_id"], r["scenario_id"]))
        else:
            competitive_records = [
                r for r in records if (not r["is_trivial_baseline"]) or r["is_sci_baseline"]
            ]
            trivial_baselines = [
                r for r in records if r["is_trivial_baseline"] and not r["is_sci_baseline"]
            ]

            # Collapse invariant ModelFamily.BASELINE entries with identical (mean, std) across scenarios
            collapsed_groups: dict[tuple[str, float, float], list[dict[str, Any]]] = {}
            for r in trivial_baselines:
                g_key = (r["model_id"], round(r["mean"], 9), round(r["std"], 9))
                collapsed_groups.setdefault(g_key, []).append(r)

            collapsed_trivial: list[dict[str, Any]] = []
            for group in collapsed_groups.values():
                rep = dict(group[0])
                rep["is_baseline"] = True
                if len(group) > 1:
                    rep["raw_label"] = f"{rep['model_id']} (todos os cenários)"
                collapsed_trivial.append(rep)

            if competitive_records:
                comp_means = np.asarray([r["mean"] for r in competitive_records], dtype=np.float64)
                bounds = _competitive_outlier_bounds(comp_means)
                comp_min = float(np.min(comp_means))
                comp_max = float(np.max(comp_means))
                kept_trivial: list[dict[str, Any]] = []
                for r in collapsed_trivial:
                    val = r["mean"]
                    is_outside_tukey = bounds is not None and (val < bounds[0] or val > bounds[1])
                    expands_scale = (val > max(0.0, comp_max)) or (val < min(0.0, comp_min))
                    if is_outside_tukey and expands_scale:
                        omitted_outlier_baselines.append(
                            {
                                "label": r["raw_label"],
                                "model_id": r["model_id"],
                                "mean": val,
                                "std": r["std"],
                            }
                        )
                        notes.append(
                            f"Baseline {r['raw_label']}: {_format_mean_std(val, r['std'])} fora da escala competitiva"
                        )
                    else:
                        kept_trivial.append(r)
                plottable = competitive_records + kept_trivial
            else:
                plottable = collapsed_trivial

            if direction == MetricDirection.MAXIMIZE:
                plottable.sort(key=lambda r: (-r["mean"], r["model_id"], r["scenario_id"]))
            else:
                plottable.sort(key=lambda r: (r["mean"], r["model_id"], r["scenario_id"]))

        total_valid = len(plottable)
        selected = list(plottable[:top_n])
        outside_sci = [r for r in plottable[top_n:] if r["is_sci_baseline"]]
        outside_other_base = [
            r for r in plottable[top_n:] if r["is_baseline"] and not r["is_sci_baseline"]
        ]
        outside_baselines = outside_sci + outside_other_base
        separator_after_index: int | None = None
        if outside_baselines:
            separator_after_index = len(selected) - 1
            selected.extend(outside_baselines)

        x_vals = tuple(_disambiguate_labels([r["raw_label"] for r in selected], max_len=56))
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
        if compare_by_abs:
            dir_label = "mais próximo de 0 é melhor"
        elif direction == MetricDirection.MAXIMIZE:
            dir_label = "maior é melhor"
        else:
            dir_label = "menor é melhor"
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
        if omitted_outlier_baselines:
            meta["omitted_outlier_baselines"] = tuple(omitted_outlier_baselines)
        if excluded_trivial_bias_count > 0:
            meta["excluded_trivial_bias_count"] = excluded_trivial_bias_count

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
            reference_y=0.0 if compare_by_abs else None,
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

        direction_e, compare_by_abs_e = _resolve_metric_direction(loaded_data, target_metric)
        comp_spec_e = getattr(
            loaded_data.statistics.comparisons,
            "comparison_spec",
            getattr(loaded_data.statistics.comparisons, "spec", None),
        )
        comp_scope_e = getattr(comp_spec_e, "comparison_scope", None)
        scope_val_e = str(getattr(comp_scope_e, "value", comp_scope_e or "")).upper()
        distinct_b = {cmp_res.config_b for _, cmp_res, _, _, _ in selected_cmps}
        common_ref: tuple[str, str] | None = (
            next(iter(distinct_b))
            if len(distinct_b) == 1 and (scope_val_e == "AGAINST_BASELINE" or len(selected_cmps) > 1)
            else None
        )

        if common_ref is not None:
            raw_labels_e = [f"{cmp_res.config_a[0]}/{cmp_res.config_a[1]}" for _, cmp_res, _, _, _ in selected_cmps]
            x_vals_e = _disambiguate_labels(raw_labels_e, max_len=56)
            y_label_e = "Candidato"
        else:
            raw_a = [f"{cmp_res.config_a[0]}/{cmp_res.config_a[1]}" for _, cmp_res, _, _, _ in selected_cmps]
            raw_b = [f"{cmp_res.config_b[0]}/{cmp_res.config_b[1]}" for _, cmp_res, _, _, _ in selected_cmps]
            uniq_cfgs = list(dict.fromkeys(raw_a + raw_b))
            disamb_map = dict(zip(uniq_cfgs, _disambiguate_labels(uniq_cfgs, max_len=26)))
            x_vals_e = [f"{disamb_map[a]} vs {disamb_map[b]}" for a, b in zip(raw_a, raw_b)]
            if len(set(x_vals_e)) < len(x_vals_e):
                x_vals_e = _disambiguate_labels(x_vals_e, max_len=56)
            y_label_e = "Comparação Pareada"

        y_vals_e = [diff_val for _, _, diff_val, _, _ in selected_cmps]
        x_errs_e = [half_ci for _, _, _, half_ci, _ in selected_cmps]
        p_anns_e = [p_lbl for _, _, _, _, p_lbl in selected_cmps]

        mult_raw = getattr(comp_spec_e, "multiplicity_method", None)
        mult_val = str(getattr(mult_raw, "value", mult_raw or "")).upper()
        mult_label_map = {
            "HOLM_BONFERRONI": "Holm",
            "BENJAMINI_HOCHBERG": "BH",
            "NONE": "sem ajuste",
        }
        mult_lbl = mult_label_map.get(mult_val, "Holm")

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
        base_sub_e = (
            f"Top {top_n} de {total_valid} comparações"
            if total_valid > top_n
            else "Ordenadas por ranking competitivo"
        )
        stat_sub_e = f"IC 95% marginal | p_adj ({mult_lbl})"
        if common_ref is not None:
            ref_str = _truncate_label(f"{common_ref[0]}/{common_ref[1]}", 64)
            subtitle = f"{base_sub_e} | Referência: {ref_str} | {stat_sub_e}"
        else:
            subtitle = f"{base_sub_e} | {stat_sub_e}"

        if direction_e == MetricDirection.MAXIMIZE and not compare_by_abs_e:
            x_label_e = f"Δ ({target_metric})  [favorece candidato →]"
        else:
            x_label_e = f"Δ ({target_metric})  [← favorece candidato]"

        meta_e: dict[str, Any] = {
            "top_n": top_n,
            "total_valid": total_valid,
            "metric_name": target_metric,
            "comparison_ids": tuple(str(c[1].comparison_id) for c in selected_cmps),
            "multiplicity_method": mult_lbl,
        }
        if common_ref is not None:
            meta_e["common_reference"] = f"{common_ref[0]}/{common_ref[1]}"

        prov = _make_fig_provenance(plot_id, family, loaded_data, sel, ("statistics/statistical_comparisons.json",))
        return PlotSpecification(
            plot_id=plot_id,
            family=family,
            plot_type=PlotType.FOREST_CI,
            title=f"Comparações Estatísticas Pareadas — {target_metric}",
            subtitle=subtitle,
            x_label=x_label_e,
            y_label=y_label_e,
            series=series,
            notes=tuple(notes),
            provenance=prov,
            reference_y=0.0,
            reference_label="Δ = 0 (sem diferença / H0)",
            metric_direction=direction_e.value,
            metadata=meta_e,
        )

    if family == ReportFamily.F_STABILITY_COST_PARETO:
        pareto_x: list[float] = []
        pareto_y: list[float] = []
        raw_pareto_labels: list[str] = []
        dom_x: list[float] = []
        dom_y: list[float] = []
        pareto = loaded_data.statistics.pareto
        if pareto is not None and len(pareto.objectives) >= 2:
            o1_obj, o2_obj = pareto.objectives[0], pareto.objectives[1]
            o1, o2 = o1_obj.name, o2_obj.name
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
                raw_pareto_labels.append(f"{m_id}/{sc_id}")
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
            d1_lbl = "maior é melhor" if o1_obj.direction == MetricDirection.MAXIMIZE else "menor é melhor"
            d2_lbl = "maior é melhor" if o2_obj.direction == MetricDirection.MAXIMIZE else "menor é melhor"
            x_lbl, y_lbl = f"{o1} ({d1_lbl})", f"{o2} ({d2_lbl})"
        else:
            if target_metric is None:
                return None
            d_metric_f, cmp_abs_f = _resolve_metric_direction(loaded_data, target_metric)
            d2_lbl = (
                "mais próximo de 0 é melhor"
                if cmp_abs_f
                else ("maior é melhor" if d_metric_f == MetricDirection.MAXIMIZE else "menor é melhor")
            )
            x_lbl, y_lbl = "Tempo médio por célula (s) (menor é melhor)", f"{target_metric} ({d2_lbl})"
            for (m_id, sc_id), summary in sorted(loaded_data.statistics.consolidation.configurations.items()):
                if (sel.model_ids and m_id not in sel.model_ids) or (sel.scenario_ids and sc_id not in sel.scenario_ids):
                    continue
                agg = summary.aggregated_metrics.get(target_metric)
                if agg is not None and agg.mean is not None and math.isfinite(agg.mean):
                    t_val = summary.aggregated_timing.total_cell_mean_s if summary.aggregated_timing else float(len(pareto_x) + 1)
                    if math.isfinite(t_val):
                        pareto_x.append(float(t_val))
                        pareto_y.append(float(agg.mean))
                        raw_pareto_labels.append(f"{m_id}/{sc_id}")

        if not pareto_x and not dom_x:
            return None

        frontier_max_len = 64 if len(raw_pareto_labels) <= 3 else 30
        pareto_labels = _disambiguate_labels(raw_pareto_labels, max_len=frontier_max_len)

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

        pts_txt = "1 ponto" if len(pareto_x) == 1 else f"{len(pareto_x)} pontos"
        subtitle_f = (
            f"Fronteira de Pareto ({pts_txt}) | Zoom automático ({n_clipped} outlier(s) fora dos limites)"
            if n_clipped > 0
            else f"Fronteira de Pareto ({pts_txt}) e configurações dominadas"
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
    if not sel.model_ids or not sel.scenario_ids:
        return None
    if selection is not None and selection.metric_ids and not sel.metric_ids:
        return None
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
    trunc_scenarios = tuple(_disambiguate_labels(scenarios, max_len=26))

    series_list = tuple(
        PlotSeries(
            name=_truncate_label(m_id),
            x_values=trunc_scenarios,
            y_values=tuple(grid.get((m_id, s_id), float("nan")) for s_id in scenarios),
        )
        for m_id in models
    )

    plot_id = _metric_plot_id("fig_family_d_heatmap", target_metric, loaded_data, sel)
    if compare_by_abs:
        dir_label = "mais próximo de 0 é melhor"
    elif direction == MetricDirection.MAXIMIZE:
        dir_label = "maior é melhor"
    else:
        dir_label = "menor é melhor"

    hm_meta: dict[str, Any] = {
        "n_rows": n_rows,
        "n_cols": n_cols,
        "suppress_cell_text": suppress_cell_text,
        "metric_name": target_metric,
        "compare_by_abs": compare_by_abs,
    }
    hm_notes: list[str] = []

    if compare_by_abs:
        hm_meta["diverging_zero"] = True
    else:
        comp_vals = np.asarray(
            [
                grid[(m_id, s_id)]
                for m_id in models
                if not _is_baseline_model(m_id, loaded_data.models_catalog)
                for s_id in scenarios
                if (m_id, s_id) in grid
            ],
            dtype=np.float64,
        )
        if comp_vals.size > 0:
            bounds = _competitive_outlier_bounds(comp_vals)
            outlier_mask_rows: list[tuple[bool, ...]] = []
            any_outlier = False
            for m_id in models:
                is_base_row = _is_baseline_model(m_id, loaded_data.models_catalog)
                row_flags: list[bool] = []
                for s_id in scenarios:
                    val = grid.get((m_id, s_id), float("nan"))
                    is_out = (
                        is_base_row
                        and math.isfinite(val)
                        and bounds is not None
                        and (val < bounds[0] or val > bounds[1])
                    )
                    if is_out:
                        any_outlier = True
                    row_flags.append(is_out)
                outlier_mask_rows.append(tuple(row_flags))
            if any_outlier:
                hm_meta["outlier_mask"] = tuple(outlier_mask_rows)
                hm_meta["competitive_vmin"] = float(np.min(comp_vals))
                hm_meta["competitive_vmax"] = float(np.max(comp_vals))
                hm_notes.append(
                    "Escala cromática ancorada nos modelos competitivos; células de baseline fora de 3×IQR exibidas em cinza neutro."
                )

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
        notes=tuple(hm_notes),
        provenance=prov,
        metric_direction=direction.value,
        metadata=hm_meta,
    )


def build_train_val_dumbbell_spec(
    loaded_data: LoadedExperimentData,
    selection: ReportContentSelection | None = None,
    metric_name: str | None = None,
    *,
    top_n: int = 15,
) -> PlotSpecification | None:
    """Build a dedicated horizontal Train vs. Validation Dumbbell specification (FIG-07).

    Returns ``None`` when no configurations have valid finite training metrics.
    """
    if top_n < 1:
        raise ConfigurationError(f"top_n must be >= 1; got {top_n}.")
    sel = select_report_content(loaded_data, selection)
    if not sel.model_ids or not sel.scenario_ids:
        return None
    if selection is not None and selection.metric_ids and not sel.metric_ids:
        return None
    target_metric = metric_name or (sel.metric_ids[0] if sel.metric_ids else None)
    if target_metric is None:
        return None

    direction, compare_by_abs = _resolve_metric_direction(loaded_data, target_metric)
    records: list[dict[str, Any]] = []
    for (m_id, sc_id), summary in sorted(loaded_data.statistics.consolidation.configurations.items()):
        if (sel.model_ids and m_id not in sel.model_ids) or (sel.scenario_ids and sc_id not in sel.scenario_ids):
            continue
        v_agg = summary.aggregated_metrics.get(target_metric)
        t_agg = summary.aggregated_train_metrics.get(target_metric)
        if (
            v_agg is None
            or v_agg.status == MetricStatus.UNDEFINED_NAN
            or v_agg.mean is None
            or not math.isfinite(v_agg.mean)
        ):
            continue
        if (
            t_agg is None
            or t_agg.status == MetricStatus.UNDEFINED_NAN
            or t_agg.mean is None
            or not math.isfinite(t_agg.mean)
        ):
            continue
        v_mean = float(v_agg.mean)
        t_mean = float(t_agg.mean)
        v_std = float(v_agg.std) if v_agg.std is not None and math.isfinite(v_agg.std) else 0.0
        t_std = float(t_agg.std) if t_agg.std is not None and math.isfinite(t_agg.std) else 0.0
        records.append(
            {
                "model_id": m_id,
                "scenario_id": sc_id,
                "label": _truncate_label(f"{m_id}/{sc_id}"),
                "train_mean": t_mean,
                "train_std": t_std,
                "val_mean": v_mean,
                "val_std": v_std,
                "gap": v_mean - t_mean,
            }
        )

    if not records:
        return None

    if compare_by_abs:
        records.sort(key=lambda r: (abs(r["val_mean"]), r["model_id"], r["scenario_id"]))
    elif direction == MetricDirection.MAXIMIZE:
        records.sort(key=lambda r: (-r["val_mean"], r["model_id"], r["scenario_id"]))
    else:
        records.sort(key=lambda r: (r["val_mean"], r["model_id"], r["scenario_id"]))

    total_valid = len(records)
    selected = records[:top_n]
    labels = tuple(r["label"] for r in selected)
    gap_anns = tuple(f"Δ = {r['gap']:+.3f}" for r in selected)

    plot_id = _metric_plot_id("fig_family_d_train_val", target_metric, loaded_data, sel)
    subtitle = (
        f"Top {top_n} de {total_valid} configurações por validação | Gap = Validação − Treino"
        if total_valid > top_n
        else "Ordenadas por validação | Gap = Validação − Treino"
    )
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
        plot_type=PlotType.DUMBBELL_TRAIN_VAL,
        title=f"Diagnóstico de Generalização: Treino vs. Validação — {target_metric}",
        subtitle=subtitle,
        x_label=target_metric,
        y_label="Configuração",
        series=(
            PlotSeries(
                name="Treino",
                x_values=labels,
                y_values=tuple(r["train_mean"] for r in selected),
                y_err=tuple(r["train_std"] for r in selected),
            ),
            PlotSeries(
                name="Validação Cruzada",
                x_values=labels,
                y_values=tuple(r["val_mean"] for r in selected),
                y_err=tuple(r["val_std"] for r in selected),
                annotations=gap_anns,
            ),
        ),
        notes=(),
        provenance=prov,
        metric_direction=direction.value,
        metadata={
            "top_n": top_n,
            "total_valid": total_valid,
            "metric_name": target_metric,
        },
    )


def build_leader_oof_figure_spec(
    loaded_data: LoadedExperimentData,
    selection: ReportContentSelection | None = None,
) -> PlotSpecification | None:
    """Build read-only OOF diagnostic figure for the observed leader (FIG-08, CA-E6-01).

    - ``REGRESSION``: symmetric 1:1 Predicted vs. Observed parity plot (with ``y_std`` or ``hexbin`` if n > 1000).
    - ``CLASSIFICATION``: pure-NumPy OOF Confusion Matrix with counts and row-normalized percentages.
    """
    oof = loaded_data.leader_oof_predictions
    if not oof:
        return None

    sel = select_report_content(loaded_data, selection)
    if not sel.model_ids or not sel.scenario_ids:
        return None
    if selection is not None and selection.metric_ids and not sel.metric_ids:
        return None
    model_id = str(oof.get("model_id", "")).strip()
    scenario_id = str(oof.get("scenario_id", "")).strip()
    if sel.model_ids and model_id and model_id not in sel.model_ids:
        return None
    if sel.scenario_ids and scenario_id and scenario_id not in sel.scenario_ids:
        return None

    y_true_raw = oof.get("y_true")
    y_pred_raw = oof.get("y_pred")
    if not y_true_raw or not y_pred_raw or len(y_true_raw) != len(y_pred_raw):
        return None

    task_type = str(oof.get("task_type", "")).strip().upper()
    leader_lbl = _truncate_label(f"{model_id}/{scenario_id}", 64) if (model_id or scenario_id) else "Líder"
    rel_oof = f"runs/oof/oof_{model_id}__{scenario_id}.json" if (model_id and scenario_id) else "runs/oof"
    prov = _make_fig_provenance(
        "fig_leader_oof_diagnostic",
        ReportFamily.D_PREDICTIVE_PERFORMANCE,
        loaded_data,
        sel,
        (rel_oof,),
    )

    if task_type == "REGRESSION":
        yt = np.asarray(y_true_raw, dtype=np.float64)
        yp = np.asarray(y_pred_raw, dtype=np.float64)
        mask = np.isfinite(yt) & np.isfinite(yp)
        yt, yp = yt[mask], yp[mask]
        n = int(yt.size)
        if n == 0:
            return None

        y_std_raw = oof.get("y_std")
        y_err_tuple: tuple[float, ...] | None = None
        has_y_std = False
        if y_std_raw is not None and len(y_std_raw) == len(y_true_raw):
            ys = np.asarray(y_std_raw, dtype=np.float64)[mask]
            ys_clean = np.where(np.isfinite(ys) & (ys > 0.0), ys, 0.0)
            if np.any(ys_clean > 0.0):
                has_y_std = True
                y_err_tuple = tuple(float(v) for v in ys_clean)

        lo = float(min(np.min(yt), np.min(yp)))
        hi = float(max(np.max(yt), np.max(yp)))
        pad = max((hi - lo) * 0.06, 1e-6)
        parity_limits = (lo - pad, hi + pad)
        use_hexbin = n > 1000
        mode_note = "densidade hexbin" if use_hexbin else ("barras ± dp" if has_y_std else "dispersão OOF")

        return PlotSpecification(
            plot_id="fig_leader_oof_diagnostic",
            family=ReportFamily.D_PREDICTIVE_PERFORMANCE,
            plot_type=PlotType.SCATTER_PARITY,
            title=f"Diagnóstico OOF do Líder — {leader_lbl}",
            subtitle=f"Predito vs. Observado (n = {n}, {mode_note}) | Identidade y = x",
            x_label="Valor Observado (y)",
            y_label="Valor Predito OOF (ŷ)",
            series=(
                PlotSeries(
                    name="Predições OOF",
                    x_values=tuple(float(v) for v in yt),
                    y_values=tuple(float(v) for v in yp),
                    y_err=y_err_tuple,
                ),
            ),
            notes=(),
            provenance=prov,
            metadata={
                "task_type": "REGRESSION",
                "n_samples": n,
                "use_hexbin": use_hexbin,
                "has_y_std": has_y_std,
                "parity_limits": parity_limits,
            },
        )

    if task_type in ("CLASSIFICATION", "BINARY_CLASSIFICATION", "MULTICLASS_CLASSIFICATION"):
        pairs: list[tuple[str, str]] = []
        for yt_item, yp_item in zip(y_true_raw, y_pred_raw):
            if yt_item is None or yp_item is None:
                continue
            if isinstance(yt_item, float) and not math.isfinite(yt_item):
                continue
            if isinstance(yp_item, float) and not math.isfinite(yp_item):
                continue
            pairs.append((str(yt_item), str(yp_item)))
        if not pairs:
            return None

        raw_classes = oof.get("classes")
        if isinstance(raw_classes, (list, tuple)) and raw_classes:
            classes = [str(c) for c in raw_classes]
            seen = set(classes)
            for yt_s, yp_s in pairs:
                for tok in (yt_s, yp_s):
                    if tok not in seen:
                        classes.append(tok)
                        seen.add(tok)
        else:
            classes = sorted({yt_s for yt_s, _ in pairs} | {yp_s for _, yp_s in pairs})

        k = len(classes)
        cls_to_idx = {c: i for i, c in enumerate(classes)}
        cm = np.zeros((k, k), dtype=np.int64)
        for yt_s, yp_s in pairs:
            cm[cls_to_idx[yt_s], cls_to_idx[yp_s]] += 1

        row_sums = cm.sum(axis=1, keepdims=True)
        cm_pct = np.where(row_sums > 0, (cm / np.maximum(row_sums, 1)) * 100.0, 0.0)
        trunc_classes = tuple(_truncate_label(c, 22) for c in classes)

        cm_series = tuple(
            PlotSeries(
                name=trunc_classes[i],
                x_values=trunc_classes,
                y_values=tuple(float(cm_pct[i, j]) for j in range(k)),
                annotations=tuple(f"{int(cm[i, j])}\n({cm_pct[i, j]:.1f}%)" for j in range(k)),
            )
            for i in range(k)
        )
        return PlotSpecification(
            plot_id="fig_leader_oof_diagnostic",
            family=ReportFamily.D_PREDICTIVE_PERFORMANCE,
            plot_type=PlotType.CONFUSION_MATRIX,
            title=f"Matriz de Confusão OOF do Líder — {leader_lbl}",
            subtitle=f"Contagens e percentuais normalizados por linha (n = {len(pairs)})",
            x_label="Classe Predita (OOF)",
            y_label="Classe Verdadeira",
            series=cm_series,
            notes=(),
            provenance=prov,
            metadata={
                "task_type": "CLASSIFICATION",
                "n_samples": len(pairs),
                "classes": tuple(classes),
                "counts_matrix": tuple(tuple(int(v) for v in row) for row in cm),
            },
        )

    return None


def build_all_report_figures(
    loaded_data: LoadedExperimentData,
    selection: ReportContentSelection | None = None,
    *,
    top_n: int = 15,
    auto_zoom_outliers: bool = True,
) -> tuple[tuple[PlotSpecification, ...], tuple[dict[str, Any], ...]]:
    """Build all multi-metric and diagnostic figures plus OMITTED_NO_DATA provenance entries (M23)."""
    if top_n < 1:
        raise ConfigurationError(f"top_n must be >= 1; got {top_n}.")
    sel = select_report_content(loaded_data, selection)
    specs: list[PlotSpecification] = []
    omitted: list[dict[str, Any]] = []

    def _omit(fam: ReportFamily, plot_id: str, reason: str) -> None:
        omitted.append(
            {
                "family": fam.value,
                "plot_id": plot_id,
                "status": "OMITTED_NO_DATA",
                "reason": reason,
            }
        )

    if (
        not sel.model_ids
        or not sel.scenario_ids
        or (selection is not None and selection.metric_ids and not sel.metric_ids)
    ):
        for fam in sel.families:
            _omit(fam, f"fig_{fam.value.lower()}", "Seleção de filtros sem interseção com dados do experimento.")
        return (), tuple(omitted)

    for fam in sel.families:
        if fam in (
            ReportFamily.A_DATA_CHARACTERIZATION,
            ReportFamily.B_FEATURE_SCENARIOS,
            ReportFamily.C_MODELS_CONFIG,
        ):
            _omit(fam, f"fig_{fam.value.lower()}", "Família tabular sem figura numérica dedicada.")
            continue

        if fam == ReportFamily.D_PREDICTIVE_PERFORMANCE:
            if not sel.metric_ids:
                _omit(fam, "fig_family_d", "Nenhuma métrica selecionada disponível.")
            else:
                for m_id in sel.metric_ids:
                    d_spec = build_figure_spec(fam, loaded_data, sel, metric_name=m_id, top_n=top_n)
                    if d_spec is not None:
                        specs.append(d_spec)
                    else:
                        _omit(
                            fam,
                            _metric_plot_id("fig_family_d", m_id, loaded_data, sel),
                            f"Sem valores finitos para a métrica '{m_id}'.",
                        )

                    hm_spec = build_family_d_heatmap_spec(loaded_data, sel, metric_name=m_id)
                    if hm_spec is not None:
                        specs.append(hm_spec)
                    else:
                        _omit(
                            fam,
                            _metric_plot_id("fig_family_d_heatmap", m_id, loaded_data, sel),
                            f"Grade Modelo × Cenário inferior a 2×2 para '{m_id}'.",
                        )

                    db_spec = build_train_val_dumbbell_spec(loaded_data, sel, metric_name=m_id, top_n=top_n)
                    if db_spec is not None:
                        specs.append(db_spec)
                    else:
                        _omit(
                            fam,
                            _metric_plot_id("fig_family_d_train_val", m_id, loaded_data, sel),
                            f"Métricas de treino ausentes ou não finitas para '{m_id}'.",
                        )

            oof_spec = build_leader_oof_figure_spec(loaded_data, sel)
            if oof_spec is not None:
                specs.append(oof_spec)
            else:
                _omit(
                    fam,
                    "fig_leader_oof_diagnostic",
                    "Predições OOF do líder ausentes ou fora da seleção.",
                )
            continue

        if fam == ReportFamily.E_STATISTICAL_COMPARISONS:
            if not sel.metric_ids:
                _omit(fam, "fig_family_e", "Nenhuma métrica selecionada disponível.")
            else:
                for m_id in sel.metric_ids:
                    e_spec = build_figure_spec(fam, loaded_data, sel, metric_name=m_id, top_n=top_n)
                    if e_spec is not None:
                        specs.append(e_spec)
                    else:
                        _omit(
                            fam,
                            _metric_plot_id("fig_family_e", m_id, loaded_data, sel),
                            f"Sem comparações estatísticas finitas para '{m_id}'.",
                        )
            continue

        if fam == ReportFamily.F_STABILITY_COST_PARETO:
            f_spec = build_figure_spec(
                fam,
                loaded_data,
                sel,
                top_n=top_n,
                auto_zoom_outliers=auto_zoom_outliers,
            )
            if f_spec is not None:
                specs.append(f_spec)
            else:
                _omit(fam, "fig_family_f", "Sem pontos finitos para a análise de Pareto.")
            continue

        if fam == ReportFamily.G_MODEL_SPECIFIC_ARTIFACTS:
            g_spec = build_figure_spec(fam, loaded_data, sel, top_n=top_n)
            if g_spec is not None:
                specs.append(g_spec)
            else:
                _omit(fam, "fig_family_g", "Sem diagnósticos numéricos de atributos disponíveis.")
            continue

    return tuple(specs), tuple(omitted)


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
            if spec.reference_y is not None and math.isfinite(float(spec.reference_y)):
                ref_val = float(spec.reference_y)
                x_min = min(x_min, ref_val)
                x_max = max(x_max, ref_val)
                ax.axvline(
                    ref_val,
                    color="#475569",
                    linestyle="--",
                    linewidth=1.1,
                    zorder=2,
                )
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

    elif spec.plot_type == PlotType.DUMBBELL_TRAIN_VAL:
        train_s = spec.series[0] if len(spec.series) >= 1 else None
        val_s = spec.series[1] if len(spec.series) >= 2 else None
        n_items = len(train_s.x_values) if train_s is not None else 0
        fig_h = max(3.4, min(14.0, 1.8 + 0.44 * max(1, n_items)))
        fig, ax = plt.subplots(figsize=(9.6, fig_h))

        if train_s is not None and val_s is not None and n_items > 0:
            y_pos = np.arange(n_items, dtype=float)
            t_vals = np.asarray(train_s.y_values, dtype=float)
            v_vals = np.asarray(val_s.y_values, dtype=float)

            for idx in range(n_items):
                if math.isfinite(t_vals[idx]) and math.isfinite(v_vals[idx]):
                    ax.plot(
                        [t_vals[idx], v_vals[idx]],
                        [y_pos[idx], y_pos[idx]],
                        color="#94a3b8",
                        linewidth=2.2,
                        zorder=2,
                    )

            ax.scatter(
                t_vals,
                y_pos,
                s=64,
                marker="o",
                color=palette[3],
                edgecolor="#1e293b",
                linewidth=0.6,
                zorder=4,
                label=train_s.name,
            )
            ax.scatter(
                v_vals,
                y_pos,
                s=66,
                marker="s",
                color=palette[0],
                edgecolor="#1e293b",
                linewidth=0.6,
                zorder=5,
                label=val_s.name,
            )

            ax.set_yticks(y_pos)
            ax.set_yticklabels([str(x) for x in train_s.x_values], fontsize=8.5)
            ax.invert_yaxis()

            both = np.concatenate([t_vals[np.isfinite(t_vals)], v_vals[np.isfinite(v_vals)]])
            lo_x = float(np.min(both)) if both.size else 0.0
            hi_x = float(np.max(both)) if both.size else 1.0
            span = max(hi_x - lo_x, 1e-9)
            ax.set_xlim(lo_x - span * 0.08, hi_x + span * 0.28)

            if val_s.annotations:
                pad_x = span * 0.024
                for idx in range(min(n_items, len(val_s.annotations))):
                    ann = val_s.annotations[idx]
                    if not ann:
                        continue
                    anchor_x = max(t_vals[idx], v_vals[idx])
                    if math.isfinite(anchor_x):
                        ax.text(
                            float(anchor_x) + pad_x,
                            y_pos[idx],
                            ann,
                            va="center",
                            ha="left",
                            fontsize=7.6,
                            color="#1e293b",
                        )

        ax.grid(True, axis="x", linestyle="--", alpha=0.32, color="#94a3b8")
        ax.grid(False, axis="y")

    elif spec.plot_type == PlotType.CONFUSION_MATRIX:
        n_rows = len(spec.series)
        n_cols = len(spec.series[0].x_values) if spec.series else 0
        side = max(4.6, min(11.5, 2.4 + 0.85 * max(1, n_rows)))
        fig, ax = plt.subplots(figsize=(side + 1.2, side))
        if spec.series and n_cols > 0:
            mat = np.array([list(s.y_values) for s in spec.series], dtype=float)
            im = ax.imshow(mat, cmap="Blues", vmin=0.0, vmax=100.0, aspect="equal")
            cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
            cbar.set_label("Percentual por classe verdadeira (%)", fontsize=8.5)

            ax.set_yticks(np.arange(n_rows))
            ax.set_yticklabels([s.name for s in spec.series], fontsize=8.5)
            x_lbls = spec.series[0].x_values
            ax.set_xticks(np.arange(n_cols))
            rot = 35 if n_cols > 4 or any(len(str(x)) > 10 for x in x_lbls) else 0
            ax.set_xticklabels([str(x) for x in x_lbls], rotation=rot, ha="right" if rot else "center", fontsize=8.5)

            ann_fs = 8.2 if n_rows <= 6 else (7.0 if n_rows <= 10 else 6.0)
            for i, s in enumerate(spec.series):
                for j in range(n_cols):
                    pct = float(mat[i, j])
                    txt = s.annotations[j] if j < len(s.annotations) else f"{pct:.1f}%"
                    txt_color = "white" if pct >= 55.0 else "#0f172a"
                    ax.text(j, i, txt, ha="center", va="center", fontsize=ann_fs, color=txt_color)
        ax.grid(False)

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
        from matplotlib.colors import TwoSlopeNorm
        from matplotlib.patches import Rectangle

        n_rows = len(spec.series)
        n_cols = len(spec.series[0].x_values) if spec.series else 0
        fig_w = max(5.6, min(13.0, 2.8 + 0.65 * max(1, n_cols)))
        fig_h = max(4.0, min(12.0, 2.0 + 0.48 * max(1, n_rows)))
        fig, ax = plt.subplots(figsize=(fig_w, fig_h))
        if spec.series and n_cols > 0:
            mat = np.array([list(s.y_values) for s in spec.series], dtype=float)
            diverging_zero = bool(spec.metadata.get("diverging_zero", False))
            raw_outlier_mask = spec.metadata.get("outlier_mask")
            outlier_bool = np.zeros((n_rows, n_cols), dtype=bool)
            if (
                not diverging_zero
                and isinstance(raw_outlier_mask, (tuple, list))
                and len(raw_outlier_mask) == n_rows
            ):
                for i in range(n_rows):
                    row_m = raw_outlier_mask[i]
                    if isinstance(row_m, (tuple, list)) and len(row_m) == n_cols:
                        for j in range(n_cols):
                            outlier_bool[i, j] = bool(row_m[j])

            if diverging_zero:
                cmap = plt.get_cmap("RdBu_r").with_extremes(bad="#e2e8f0")
                masked = np.ma.masked_invalid(mat)
                finite_mat = mat[np.isfinite(mat)]
                lim = max(float(np.max(np.abs(finite_mat))) if finite_mat.size else 0.0, 1e-9)
                norm = TwoSlopeNorm(vmin=-lim, vcenter=0.0, vmax=lim)
                im = ax.imshow(masked, cmap=cmap, norm=norm, aspect="auto")
            else:
                cmap_name = "viridis" if spec.metric_direction == MetricDirection.MAXIMIZE.value else "viridis_r"
                cmap = plt.get_cmap(cmap_name).with_extremes(bad="#e2e8f0")
                combined_mask = (~np.isfinite(mat)) | outlier_bool
                masked = np.ma.masked_array(mat, mask=combined_mask)
                comp_vmin = spec.metadata.get("competitive_vmin")
                comp_vmax = spec.metadata.get("competitive_vmax")
                if comp_vmin is not None and comp_vmax is not None:
                    vmin_use = float(comp_vmin)
                    vmax_use = float(comp_vmax)
                    if vmax_use <= vmin_use:
                        vmax_use = vmin_use + 1e-9
                    im = ax.imshow(masked, cmap=cmap, vmin=vmin_use, vmax=vmax_use, aspect="auto")
                else:
                    im = ax.imshow(masked, cmap=cmap, aspect="auto")
                if np.any(outlier_bool):
                    for i in range(n_rows):
                        for j in range(n_cols):
                            if outlier_bool[i, j]:
                                ax.add_patch(
                                    Rectangle(
                                        (j - 0.5, i - 0.5),
                                        1.0,
                                        1.0,
                                        facecolor="#475569",
                                        edgecolor="none",
                                        zorder=2,
                                    )
                                )
                norm = None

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
                if not diverging_zero:
                    if spec.metadata.get("competitive_vmin") is not None and spec.metadata.get("competitive_vmax") is not None:
                        vmin = float(spec.metadata["competitive_vmin"])
                        vmax = float(spec.metadata["competitive_vmax"])
                    else:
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
                        if outlier_bool[i, j]:
                            txt_color = "white"
                        elif diverging_zero and norm is not None:
                            r_c, g_c, b_c, _ = cmap(float(norm(val)))
                            luminance = 0.299 * r_c + 0.587 * g_c + 0.114 * b_c
                            txt_color = "#0f172a" if luminance >= 0.55 else "white"
                        else:
                            norm_v = max(0.0, min(1.0, (val - vmin) / vspan))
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
                            zorder=3,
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
            use_hexbin = bool(spec.metadata.get("use_hexbin", False))
            for s_idx, s in enumerate(spec.series):
                xs = np.asarray(s.x_values, dtype=float)
                ys = np.asarray(s.y_values, dtype=float)
                valid_m = np.isfinite(xs) & np.isfinite(ys)
                xs, ys = xs[valid_m], ys[valid_m]
                all_x.extend(xs.tolist())
                all_y.extend(ys.tolist())
                if use_hexbin or xs.size > 1000:
                    hb = ax.hexbin(xs, ys, gridsize=36, cmap="cividis", mincnt=1, linewidths=0.2, zorder=2)
                    cbar = fig.colorbar(hb, ax=ax, fraction=0.046, pad=0.04)
                    cbar.set_label("Contagem", fontsize=8.5)
                elif s.y_err is not None and len(s.y_err) == len(s.x_values):
                    yerr_arr = np.asarray(s.y_err, dtype=float)[valid_m]
                    if np.any(np.isfinite(yerr_arr) & (yerr_arr > 0.0)):
                        ax.errorbar(
                            xs,
                            ys,
                            yerr=np.where(np.isfinite(yerr_arr), yerr_arr, 0.0),
                            fmt="o",
                            color=palette[s_idx % len(palette)],
                            ecolor="#64748b",
                            alpha=0.82,
                            markersize=4.8,
                            elinewidth=0.9,
                            capsize=2.0,
                            label=s.name,
                            zorder=3,
                        )
                    else:
                        ax.scatter(
                            xs,
                            ys,
                            s=42,
                            marker="o",
                            color=palette[s_idx % len(palette)],
                            alpha=0.80,
                            edgecolor="#1e293b",
                            linewidth=0.45,
                            label=s.name,
                            zorder=3,
                        )
                else:
                    ax.scatter(
                        xs,
                        ys,
                        s=42,
                        marker="o",
                        color=palette[s_idx % len(palette)],
                        alpha=0.80,
                        edgecolor="#1e293b",
                        linewidth=0.45,
                        label=s.name,
                        zorder=3,
                    )
            parity_limits = spec.metadata.get("parity_limits")
            if parity_limits is not None and len(parity_limits) == 2:
                lo, hi = float(parity_limits[0]), float(parity_limits[1])
            elif all_x and all_y:
                d_lo = min(min(all_x), min(all_y))
                d_hi = max(max(all_x), max(all_y))
                pad = max((d_hi - d_lo) * 0.05, 1e-6)
                lo, hi = d_lo - pad, d_hi + pad
            else:
                lo, hi = 0.0, 1.0
            ax.plot([lo, hi], [lo, hi], linestyle="--", color=palette[1], linewidth=1.2, label="Identidade (y = x)", zorder=4)
            ax.set_xlim(lo, hi)
            ax.set_ylim(lo, hi)
            ax.set_aspect("equal", adjustable="box")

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
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.5))
        try:
            n = int(res.size)
            if n == 0:
                raise ConfigurationError("OOF residuals diagnostic payload contains no finite 'y_pred'/'residuals' pairs.")

            # Panel 1: Residuals vs. Predicted (hexbin when n > 1000 to mitigate overplotting)
            if n > 1000:
                hb = ax1.hexbin(y_pred, res, gridsize=36, cmap="cividis", mincnt=1, linewidths=0.2, zorder=2)
                cbar = fig.colorbar(hb, ax=ax1, fraction=0.046, pad=0.04)
                cbar.set_label("Contagem", fontsize=8.2)
            else:
                ax1.scatter(
                    y_pred,
                    res,
                    s=28,
                    color=_OKABE_ITO_PALETTE[0],
                    alpha=0.75,
                    edgecolor="#1e293b",
                    linewidth=0.35,
                    zorder=3,
                )
            ax1.axhline(0.0, color=_OKABE_ITO_PALETTE[1], linestyle="--", linewidth=1.1, zorder=4)
            ax1.set_title("Resíduos OOF vs. Predito", fontsize=10.5, fontweight="bold", loc="left")
            ax1.set_xlabel("Valor Predito", fontsize=9)
            ax1.set_ylabel("Resíduo (y - ŷ)", fontsize=9)

            # Panel 2: Normal Q-Q Plot (adaptive alpha + deterministic quantile subsampling when n > 1000)
            sorted_res = np.sort(res)
            probs = (np.arange(1, n + 1, dtype=np.float64) - 0.5) / float(n)
            theo_q = _norm_ppf_approx(probs)
            mu_r = float(np.mean(sorted_res))
            std_r = max(float(np.std(sorted_res, ddof=1)) if n > 1 else 0.0, 1e-12)

            if n > 1000:
                sub_idx = np.linspace(0, n - 1, 1000, dtype=int)
                qq_x = theo_q[sub_idx]
                qq_y = sorted_res[sub_idx]
                qq_alpha = max(0.28, min(0.70, 450.0 / float(n)))
                qq_size = 18
            else:
                qq_x = theo_q
                qq_y = sorted_res
                qq_alpha = 0.75
                qq_size = 28

            tail_mask = np.abs(qq_x) >= 2.0
            body_mask = ~tail_mask
            if np.any(body_mask):
                ax2.scatter(
                    qq_x[body_mask],
                    qq_y[body_mask],
                    s=qq_size,
                    color=_OKABE_ITO_PALETTE[2],
                    alpha=qq_alpha,
                    edgecolor="#1e293b",
                    linewidth=0.3,
                    zorder=3,
                )
            if np.any(tail_mask):
                ax2.scatter(
                    qq_x[tail_mask],
                    qq_y[tail_mask],
                    s=max(qq_size, 24),
                    color="#004D40",
                    alpha=0.85,
                    edgecolor="#0f172a",
                    linewidth=0.45,
                    label="Caudas (|z| ≥ 2)",
                    zorder=4,
                )
            ax2.plot(
                [theo_q[0], theo_q[-1]],
                [mu_r + std_r * theo_q[0], mu_r + std_r * theo_q[-1]],
                color=_OKABE_ITO_PALETTE[1],
                linestyle="--",
                linewidth=1.1,
                label="Referência Normal",
                zorder=5,
            )
            ax2.set_title("Q-Q Plot Normal (Resíduos OOF)", fontsize=10.5, fontweight="bold", loc="left")
            ax2.set_xlabel("Quantis Teóricos N(0, 1)", fontsize=9)
            ax2.set_ylabel("Quantis Amostrais dos Resíduos", fontsize=9)
            ax2.legend(fontsize=8, frameon=True)

            # Sanitize figure title: omit absent/non-finite lilliefors_p or missing preferred_family (FIG-03)
            cfg_lbl = _truncate_label(f"{target_cfg.get('model_id', '')}/{target_cfg.get('scenario_id', '')}", 64)
            title_parts: list[str] = []
            lill_raw = target_cfg.get("lilliefors_p")
            if lill_raw is not None:
                try:
                    lill_val = float(lill_raw)
                except (TypeError, ValueError):
                    lill_val = float("nan")
                if math.isfinite(lill_val):
                    title_parts.append(f"Lilliefors p={lill_val:.4f}")

            pref_raw = target_cfg.get("preferred_family")
            if pref_raw is not None:
                pref_str = str(pref_raw).strip()
                if pref_str and pref_str.upper() not in ("N/A", "NAN", "NONE"):
                    title_parts.append(f"AIC: {pref_str}")

            if title_parts:
                sup = f"Diagnóstico de Resíduos OOF — {cfg_lbl} ({' | '.join(title_parts)})"
            else:
                sup = f"Diagnóstico de Resíduos OOF — {cfg_lbl}"
            fig.suptitle(sup, fontsize=11, fontweight="bold")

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
