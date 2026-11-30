"""Integration tests for 'expml features explore' Stage 2 Grupo 2 visuals (M14 / RF2.1)."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "experimental_ml.cli.main", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _prepare_experiment_dir(tmp_path: Path, name: str = "exp") -> Path:
    exp_dir = tmp_path / name
    csv_path = tmp_path / f"{name}.csv"
    rows = ["num_a,num_b,cat_hi,alvo"]
    for i in range(24):
        rows.append(f"{float(i)},{float(24 - i)},cat_{i % 18},{float(i * 3)}")
    csv_path.write_text("\n".join(rows) + "\n", encoding="utf-8")

    schema_path = tmp_path / f"{name}_schema.json"
    schema_path.write_text(
        json.dumps({"target_col": "alvo", "task_type": "REGRESSION"}),
        encoding="utf-8",
    )
    rules_path = tmp_path / f"{name}_rules.json"
    rules_path.write_text(
        json.dumps([
            {
                "finding_code": "E1_CATEGORICAL_UNENCODED",
                "column": "cat_hi",
                "kind": "DEFER_INTRA_FOLD",
                "parameters": {"encoding_strategy": "ORDINAL"},
            }
        ]),
        encoding="utf-8",
    )

    assert _run_cli(
        "data", "profile",
        "--data", str(csv_path),
        "--schema", str(schema_path),
        "--output-dir", str(exp_dir),
    ).returncode == 0
    assert _run_cli(
        "data", "sanitize",
        "--experiment-dir", str(exp_dir),
        "--rules", str(rules_path),
    ).returncode == 0
    return exp_dir


def test_features_explore_generates_group2_without_scenarios(tmp_path: Path) -> None:
    exp_dir = _prepare_experiment_dir(tmp_path, "exp_g2")

    res = _run_cli("features", "explore", "--experiment-dir", str(exp_dir))
    assert res.returncode == 0, res.stderr

    assert not (exp_dir / "configuration" / "scenarios.json").exists()
    assert (exp_dir / "figures" / "target_rel_num_a.png").exists()
    assert (exp_dir / "figures" / "target_rel_num_b.png").exists()
    assert not (exp_dir / "figures" / "target_rel_cat_hi.png").exists()

    md_text = (exp_dir / "reports" / "exploratory_features.md").read_text(encoding="utf-8")
    html_text = (exp_dir / "reports" / "exploratory_features.html").read_text(encoding="utf-8")
    assert "target_rel_num_a.png" in md_text
    assert "cat_hi" in md_text
    assert "importância preditiva" in md_text.lower()
    assert "target_rel_num_a.png" in html_text
    assert "cat_hi" in html_text


def test_features_explore_no_plots_and_selection_errors(tmp_path: Path) -> None:
    exp_dir = _prepare_experiment_dir(tmp_path, "exp_np")

    res_np = _run_cli(
        "features", "explore",
        "--experiment-dir", str(exp_dir),
        "--no-plots",
    )
    assert res_np.returncode == 0, res_np.stderr
    assert not list((exp_dir / "figures").glob("target_rel_*.png"))

    res_err = _run_cli(
        "features", "explore",
        "--experiment-dir", str(exp_dir),
        "--force",
        "--columns", "nonexistent_col",
    )
    assert res_err.returncode == 2
