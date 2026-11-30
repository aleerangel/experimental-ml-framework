"""Unit tests for Stage 2 target-relationship (Grupo 2) visualization (M14 / RF2.1)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from experimental_ml.core.enums import FindingSeverity, TaskType
from experimental_ml.core.findings import ConfigurationError
from experimental_ml.data.loader import load_dataset
from experimental_ml.data.preparation import PreparationRule, create_preparation_plan, sanitize_dataset
from experimental_ml.data.profiling import profile_dataset
from experimental_ml.data.schema import ColumnSemanticType, DatasetSchemaSpec
from experimental_ml.features.exploration import explore_features
from experimental_ml.features.visualization import (
    generate_stage2_target_relationship_visuals,
    render_exploratory_report,
    render_target_relationship_chart,
    select_target_relationship_columns,
)


def _make_sanitized_view(tmp_path: Path, *, task_type: TaskType, name: str = "ds.csv"):
    csv_path = tmp_path / name
    rows = ["num_strong,num_weak,cat_ok,cat_hi,alvo"]
    for i in range(40):
        num_strong = float(i)
        num_weak = float((i * 7) % 11)
        cat_ok = ["A", "B", "C"][i % 3]
        cat_hi = f"G_{i % 18}"  # 18 > 15 categories
        if task_type == TaskType.REGRESSION:
            alvo = f"{2.0 * num_strong + (1.0 if cat_ok == 'A' else 0.0)}"
        else:
            alvo = "1" if (num_strong >= 20 or cat_ok == "A") else "0"
        if i == 0:
            rows.append(f",1.0,{cat_ok},{cat_hi},{alvo}")
        else:
            rows.append(f"{num_strong},{num_weak},{cat_ok},{cat_hi},{alvo}")
    csv_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    schema = DatasetSchemaSpec(target_col="alvo", task_type=task_type)
    bundle = load_dataset(str(csv_path), schema=schema)
    profile = profile_dataset(bundle)
    rules = []
    for f in profile.findings:
        if f.severity != FindingSeverity.CONFIRMED_ISSUE:
            continue
        col = (f.context or {}).get("column")
        params = {}
        if f.code == "E1_FEATURE_MISSING":
            params = {"imputation_strategy": "MEAN"}
        elif f.code == "E1_CATEGORICAL_UNENCODED":
            params = {"encoding_strategy": "ORDINAL"}
        rules.append(
            PreparationRule(
                finding_code=f.code,
                column=col,
                kind="DEFER_INTRA_FOLD",
                parameters=params,
            )
        )
    plan = create_preparation_plan(profile, rules)
    view = sanitize_dataset(bundle, profile, plan)
    report = explore_features(view)
    return view, report


def test_select_target_relationship_columns_uses_mean_abs_and_validates(tmp_path: Path) -> None:
    view, report = _make_sanitized_view(tmp_path, task_type=TaskType.REGRESSION)

    selected = select_target_relationship_columns(report, view, top_n=2)
    valid_ranked, _ = report.ranked_target_features()
    expected_top2 = [f for f, _, _ in valid_ranked[:2]]
    assert selected == expected_top2

    assert select_target_relationship_columns(report, view, columns=["cat_ok", "num_weak"]) == [
        "cat_ok",
        "num_weak",
    ]
    assert set(select_target_relationship_columns(report, view, select_all=True)) == set(
        view.candidate_feature_cols
    )

    with pytest.raises(ConfigurationError):
        select_target_relationship_columns(report, view, columns=["missing_col"])
    with pytest.raises(ConfigurationError):
        select_target_relationship_columns(report, view, top_n=0)
    with pytest.raises(ConfigurationError):
        select_target_relationship_columns(report, view, columns=["num_strong"], select_all=True)


def test_target_relationship_omits_high_cardinality_without_grouping() -> None:
    # Regression + categorical > 15 -> omitted with explicit reason, no numeric conversion or grouping
    x_hi = np.array([f"cat_{i % 18}" for i in range(36)], dtype=object)
    y_reg = np.arange(36, dtype=np.float64)
    png_reg, reason_reg = render_target_relationship_chart(
        x_hi,
        y_reg,
        "cat_hi",
        "alvo",
        feature_semantic_type=ColumnSemanticType.CATEGORICAL,
        task_type=TaskType.REGRESSION,
        max_categories=15,
    )
    assert png_reg is None
    assert reason_reg is not None and "15" in reason_reg

    # Classification + categorical > 15 -> omitted with explicit reason
    y_cls = np.array([i % 2 for i in range(36)], dtype=np.int64)
    png_cls, reason_cls = render_target_relationship_chart(
        x_hi,
        y_cls,
        "cat_hi",
        "alvo",
        feature_semantic_type=ColumnSemanticType.CATEGORICAL,
        task_type=TaskType.BINARY_CLASSIFICATION,
        max_categories=15,
    )
    assert png_cls is None
    assert reason_cls is not None and "15" in reason_cls


def test_render_target_relationship_regression_and_classification() -> None:
    # Regression + numeric -> scatter
    x_num = np.array([1.0, 2.0, np.nan, 4.0, 5.0], dtype=np.float64)
    y_reg = np.array([2.0, 4.0, 6.0, 8.0, 10.0], dtype=np.float64)
    png_scatter, err = render_target_relationship_chart(
        x_num,
        y_reg,
        "num_strong",
        "alvo",
        feature_semantic_type=ColumnSemanticType.NUMERIC_CONTINUOUS,
        task_type=TaskType.REGRESSION,
    )
    assert err is None and png_scatter is not None
    assert png_scatter.startswith(b"\x89PNG\r\n\x1a\n")

    # Regression + categorical <= 15 -> boxplot
    x_cat = np.array(["A", "B", "A", "C", "B", "C"], dtype=object)
    y_reg2 = np.array([1.0, 2.0, 1.5, 3.0, 2.5, 3.5], dtype=np.float64)
    png_cat_reg, err2 = render_target_relationship_chart(
        x_cat,
        y_reg2,
        "cat_ok",
        "alvo",
        feature_semantic_type=ColumnSemanticType.CATEGORICAL,
        task_type=TaskType.REGRESSION,
    )
    assert err2 is None and png_cat_reg is not None
    assert png_cat_reg.startswith(b"\x89PNG\r\n\x1a\n")

    # Classification + numeric -> boxplot by class
    y_cls = np.array([0, 1, 0, 1, 1], dtype=np.int64)
    png_cls_num, err3 = render_target_relationship_chart(
        x_num,
        y_cls,
        "num_strong",
        "alvo",
        feature_semantic_type=ColumnSemanticType.NUMERIC_CONTINUOUS,
        task_type=TaskType.BINARY_CLASSIFICATION,
    )
    assert err3 is None and png_cls_num is not None
    assert png_cls_num.startswith(b"\x89PNG\r\n\x1a\n")

    # Classification + categorical <= 15 -> proportion bars
    y_cls2 = np.array([0, 1, 0, 1, 1, 0], dtype=np.int64)
    png_cls_cat, err4 = render_target_relationship_chart(
        x_cat,
        y_cls2,
        "cat_ok",
        "alvo",
        feature_semantic_type=ColumnSemanticType.CATEGORICAL,
        task_type=TaskType.BINARY_CLASSIFICATION,
    )
    assert err4 is None and png_cls_cat is not None
    assert png_cls_cat.startswith(b"\x89PNG\r\n\x1a\n")


def test_exploratory_report_includes_methodological_notice(tmp_path: Path) -> None:
    view, report = _make_sanitized_view(tmp_path, task_type=TaskType.REGRESSION, name="ds2.csv")
    fig_dir = tmp_path / "figures"
    res = generate_stage2_target_relationship_visuals(view, report, fig_dir, select_all=True)

    assert any(p.name == "target_rel_num_strong.png" and p.exists() for _, p, _ in res.generated)
    assert any(col == "cat_hi" for col, _ in res.omitted)

    rel_group2 = [(col, f"../figures/{p.name}", kind) for col, p, kind in res.generated]
    md = render_exploratory_report(
        report,
        fmt="markdown",
        target_rel_figures=rel_group2,
        omitted_target_figures=res.omitted,
    )
    html_out = render_exploratory_report(
        report,
        fmt="html",
        target_rel_figures=rel_group2,
        omitted_target_figures=res.omitted,
    )

    assert "importância preditiva" in md.lower()
    assert "intra-fold" in md.lower()
    assert "cat_hi" in md
    assert "target_rel_num_strong.png" in md
    assert "importância preditiva" in html_out.lower()
    assert "cat_hi" in html_out
    assert "target_rel_num_strong.png" in html_out
