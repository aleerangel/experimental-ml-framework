"""Unit tests for Stage 1 univariate profile visualization (M14 / RF1.8)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from experimental_ml.core.enums import TaskType
from experimental_ml.core.findings import ConfigurationError
from experimental_ml.data.loader import load_dataset
from experimental_ml.data.profiling import profile_dataset
from experimental_ml.data.schema import ColumnSemanticType, DatasetSchemaSpec
from experimental_ml.features.visualization import (
    generate_stage1_profile_visuals,
    render_stage1_profile_report,
    render_univariate_profile_chart,
    select_univariate_columns,
)


def _make_regression_bundle(tmp_path: Path, n_features: int = 12):
    csv_path = tmp_path / "reg.csv"
    cols = [f"f_{i:02d}" for i in range(n_features)] + ["cat_hi", "const_col", "alvo"]
    header = ",".join(cols)
    rows = [header]
    for r in range(30):
        vals = [f"{r * 0.5 + i}" for i in range(n_features)]
        cat = f"cat_{r % 20}"  # 20 > 15 categories
        const = "7.0"
        alvo = f"{r * 1.2 + 3.0}"
        if r == 0:
            vals[0] = ""  # NaN
        rows.append(",".join(vals + [cat, const, alvo]))
    csv_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    schema = DatasetSchemaSpec(target_col="alvo", task_type=TaskType.REGRESSION)
    bundle = load_dataset(str(csv_path), schema=schema)
    profile = profile_dataset(bundle)
    return bundle, profile


def test_select_univariate_columns_default_and_explicit(tmp_path: Path) -> None:
    bundle, _ = _make_regression_bundle(tmp_path, n_features=12)

    # Default: target_col always included + up to top_n=10 predictors in original order
    selected_default = select_univariate_columns(bundle, top_n=10)
    assert selected_default[0] == "alvo"
    assert len(selected_default) == 11
    assert selected_default[1:] == [f"f_{i:02d}" for i in range(10)]

    # Explicit columns
    selected_explicit = select_univariate_columns(bundle, columns=["cat_hi", "f_01"])
    assert selected_explicit == ["cat_hi", "f_01"]

    # select_all=True includes all predictors + target_col
    selected_all = select_univariate_columns(bundle, select_all=True)
    assert set(selected_all) == set(bundle.feature_cols) | {"alvo"}

    # Error cases: unknown column, top_n <= 0, both columns and select_all
    with pytest.raises(ConfigurationError):
        select_univariate_columns(bundle, columns=["nonexistent"])
    with pytest.raises(ConfigurationError):
        select_univariate_columns(bundle, top_n=0)
    with pytest.raises(ConfigurationError):
        select_univariate_columns(bundle, columns=["f_00"], select_all=True)


def test_render_univariate_handles_nan_constant_and_high_cardinality() -> None:
    # All NaN numeric
    png_all_nan = render_univariate_profile_chart(
        np.array([np.nan, np.nan, np.nan], dtype=np.float64),
        "all_nan",
        ColumnSemanticType.NUMERIC_CONTINUOUS,
    )
    assert png_all_nan.startswith(b"\x89PNG\r\n\x1a\n")

    # Constant numeric with NaN
    png_const = render_univariate_profile_chart(
        np.array([5.0, 5.0, np.nan, 5.0], dtype=np.float64),
        "const_col",
        ColumnSemanticType.NUMERIC_CONTINUOUS,
    )
    assert png_const.startswith(b"\x89PNG\r\n\x1a\n")

    # High cardinality (>15) categorical predictor
    cats = np.array([f"c_{i % 20}" for i in range(40)], dtype=object)
    png_cat = render_univariate_profile_chart(
        cats,
        "cat_hi",
        ColumnSemanticType.CATEGORICAL,
        max_categories=15,
    )
    assert png_cat.startswith(b"\x89PNG\r\n\x1a\n")

    # Classification target proportion bars
    cls_target = np.array([0, 1, 0, 0, 1, 1], dtype=np.int64)
    png_cls = render_univariate_profile_chart(
        cls_target,
        "alvo",
        ColumnSemanticType.NUMERIC_DISCRETE,
        is_target=True,
        task_type=TaskType.BINARY_CLASSIFICATION,
    )
    assert png_cls.startswith(b"\x89PNG\r\n\x1a\n")


def test_generate_stage1_profile_visuals_and_report(tmp_path: Path) -> None:
    bundle, profile = _make_regression_bundle(tmp_path, n_features=3)
    out_dir = tmp_path / "exp_out"

    artifacts = generate_stage1_profile_visuals(bundle, profile, out_dir, top_n=2)
    assert artifacts.markdown_path.exists()
    assert artifacts.html_path.exists()
    assert len(artifacts.figure_paths) == 3  # alvo + 2 predictors
    for p in artifacts.figure_paths:
        assert p.exists()
        assert p.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")

    md_text = artifacts.markdown_path.read_text(encoding="utf-8")
    html_text = artifacts.html_path.read_text(encoding="utf-8")
    assert "alvo" in md_text
    assert bundle.dataset_hash not in md_text  # CLI-11: no raw hash
    assert "<html" in html_text and "alvo" in html_text

    # Direct render_stage1_profile_report validation
    with pytest.raises(ConfigurationError):
        render_stage1_profile_report(profile, figure_entries=(), fmt="pdf")
