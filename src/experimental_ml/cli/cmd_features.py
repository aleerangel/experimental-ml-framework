"""Command handlers for 'expml features' subcommands.

Complies with CLI-06, CLI-07, CLI-08, CLI-09, CLI-10, CLI-11, and ARQUITETURA §2.4.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from experimental_ml.core.findings import ConfigurationError
from experimental_ml.core.storage import read_json, write_json_atomic
from experimental_ml.features.exploration import explore_features
from experimental_ml.features.scenarios import (
    FeatureScenario,
    save_scenarios,
    validate_scenarios,
)
from experimental_ml.features.visualization import (
    generate_stage2_target_relationship_visuals,
    render_exploratory_redundancy_csv,
    render_exploratory_redundancy_heatmap,
    render_exploratory_report,
    render_exploratory_target_chart,
    render_exploratory_target_csv,
    select_target_relationship_columns,
)
from experimental_ml.stages.stage_gates import (
    EXPLORATORY_FEATURES_REL_PATH,
    SCENARIOS_CATALOG_REL_PATH,
    reconstruct_sanitized_view,
    verify_scenarios_gate,
)


def handle_features_explore(args: argparse.Namespace) -> int:
    """Execute exploratory feature analysis and save reports/exploratory_features.json.

    Args:
        args: Parsed CLI arguments containing experiment_dir and optional force flag.

    Returns:
        0 on success, non-zero on failure.
    """
    experiment_dir = Path(args.experiment_dir).resolve()
    if not experiment_dir.exists():
        raise ConfigurationError(f"Experiment directory not found at '{experiment_dir}'")

    report_path = experiment_dir / EXPLORATORY_FEATURES_REL_PATH
    if report_path.exists() and not getattr(args, "force", False):
        raise ConfigurationError(
            f"Exploratory features report already exists at '{report_path}'. "
            "Use --force to overwrite."
        )

    # Reconstruct sanitized view from experiment layout
    view = reconstruct_sanitized_view(experiment_dir)

    # Execute exploratory feature analysis
    report = explore_features(view)

    no_plots = bool(getattr(args, "no_plots", False))
    top_n = int(getattr(args, "top_n", 10))
    raw_cols = getattr(args, "columns", None)
    columns: list[str] | None = None
    if raw_cols is not None:
        parsed: list[str] = []
        for entry in ([raw_cols] if isinstance(raw_cols, str) else raw_cols):
            for part in str(entry).split(","):
                s = part.strip()
                if s:
                    parsed.append(s)
        columns = parsed or None
    select_all = bool(getattr(args, "select_all", False))

    if not no_plots:
        select_target_relationship_columns(report, view, top_n=top_n, columns=columns, select_all=select_all)

    # Persist report atomically
    report_dict = report.to_dict()
    write_json_atomic(report_path, report_dict, overwrite=True)

    # Persist visual reports, CSV tables, and labeled PNG figures (EXPLR-02..EXPLR-06)
    figures_dir = experiment_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)
    reports_dir = report_path.parent
    reports_dir.mkdir(parents=True, exist_ok=True)

    bar_png_path = figures_dir / "exploratory_target_associations.png"
    hm_png_path = figures_dir / "exploratory_redundancy_heatmap.png"

    bar_png_path.write_bytes(render_exploratory_target_chart(report, fmt="png"))
    hm_png_path.write_bytes(render_exploratory_redundancy_heatmap(report, fmt="png"))

    target_rel_figures: list[tuple[str, str, str]] = []
    omitted_target_figures: tuple[tuple[str, str], ...] = ()
    if not no_plots:
        g2_res = generate_stage2_target_relationship_visuals(
            view,
            report,
            figures_dir,
            top_n=top_n,
            columns=columns,
            select_all=select_all,
        )
        target_rel_figures = [
            (feat, f"../figures/{png_path.name}", kind)
            for feat, png_path, kind in g2_res.generated
        ]
        omitted_target_figures = g2_res.omitted

    target_csv_path = reports_dir / "exploratory_target_associations.csv"
    matrix_csv_path = reports_dir / "exploratory_redundancy_matrix.csv"
    target_csv_path.write_text(render_exploratory_target_csv(report), encoding="utf-8")
    matrix_csv_path.write_text(render_exploratory_redundancy_csv(report), encoding="utf-8")

    rel_figs = (
        "../figures/exploratory_target_associations.png",
        "../figures/exploratory_redundancy_heatmap.png",
    )
    md_path = reports_dir / "exploratory_features.md"
    html_path = reports_dir / "exploratory_features.html"
    md_path.write_text(
        render_exploratory_report(
            report,
            fmt="markdown",
            figure_paths=rel_figs,
            target_rel_figures=target_rel_figures,
            omitted_target_figures=omitted_target_figures,
        ),
        encoding="utf-8",
    )
    html_path.write_text(
        render_exploratory_report(
            report,
            fmt="html",
            figure_paths=rel_figs,
            target_rel_figures=target_rel_figures,
            omitted_target_figures=omitted_target_figures,
        ),
        encoding="utf-8",
    )

    # Print backward-compatible header + readable ranked summary and artifact paths (CLI-11)
    target_info = view.schema.target_col
    n_assocs = len(report.target_associations)
    n_redundant = len(report.high_redundancy_pairs)
    sys.stdout.write(
        f"Exploratory feature analysis completed successfully:\n"
        f"  - Target column: {target_info}\n"
        f"  - Features analyzed: {n_assocs}\n"
        f"  - Redundant pairs flagged: {n_redundant}\n"
        f"  - Report: {report_path.relative_to(experiment_dir)}\n"
        f"  - Markdown: {md_path.relative_to(experiment_dir)}\n"
        f"  - HTML: {html_path.relative_to(experiment_dir)}\n"
        f"  - CSVs: {target_csv_path.relative_to(experiment_dir)}, {matrix_csv_path.relative_to(experiment_dir)}\n"
        f"  - Figuras: {bar_png_path.relative_to(experiment_dir)}, {hm_png_path.relative_to(experiment_dir)}\n\n"
        + report.summary()
        + "\n"
    )

    return 0


def handle_features_scenarios(args: argparse.Namespace) -> int:
    """Validate feature scenarios against sanitized view and save configuration/scenarios.json.

    Args:
        args: Parsed CLI arguments containing experiment_dir, scenarios, and optional force.

    Returns:
        0 on success, non-zero on error.
    """
    experiment_dir = Path(args.experiment_dir).resolve()
    if not experiment_dir.exists():
        raise ConfigurationError(f"Experiment directory not found at '{experiment_dir}'")

    scenarios_path = Path(args.scenarios).resolve()
    if not scenarios_path.exists():
        raise ConfigurationError(f"Scenarios file not found at '{scenarios_path}'")

    scenarios_data = read_json(scenarios_path)
    if isinstance(scenarios_data, list):
        raw_scenarios = scenarios_data
    elif isinstance(scenarios_data, dict) and "scenarios" in scenarios_data:
        raw_scenarios = scenarios_data["scenarios"]
    else:
        raise ConfigurationError(
            "Scenarios file must contain a JSON list of scenario objects or a dictionary with 'scenarios' key"
        )

    scenarios = [FeatureScenario.from_dict(item) for item in raw_scenarios]

    view = reconstruct_sanitized_view(experiment_dir)
    catalog = validate_scenarios(scenarios, view)

    dest_path = experiment_dir / SCENARIOS_CATALOG_REL_PATH
    save_scenarios(catalog, dest_path, overwrite=getattr(args, "force", False))

    sys.stdout.write(
        f"Feature scenarios validated and saved successfully:\n"
        f"  - Scenarios validated: {len(catalog.scenarios)}\n"
        f"  - Catalog: {dest_path.relative_to(experiment_dir)}\n"
    )
    return 0


def handle_features_verify(args: argparse.Namespace) -> int:
    """Verify feature scenarios stage gate.

    Args:
        args: Parsed CLI arguments containing experiment_dir.

    Returns:
        0 on success, non-zero on error.
    """
    experiment_dir = Path(args.experiment_dir).resolve()
    if not experiment_dir.exists():
        raise ConfigurationError(f"Experiment directory not found at '{experiment_dir}'")

    catalog = verify_scenarios_gate(experiment_dir)

    sys.stdout.write(
        f"Feature scenarios gate verified successfully:\n"
        f"  - Scenarios count: {len(catalog.scenarios)}\n"
        f"  - Catalog: {SCENARIOS_CATALOG_REL_PATH}\n"
    )
    return 0
