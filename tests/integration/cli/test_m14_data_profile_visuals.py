"""Integration tests for 'expml data profile' Stage 1 visuals (M14 / RF1.8)."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys


def _write_sample_csv_and_schema(tmp_path: Path) -> tuple[Path, Path]:
    csv_path = tmp_path / "data.csv"
    rows = ["f1,f2,cat1,alvo"]
    for i in range(25):
        rows.append(f"{i * 1.1},{25 - i},{'A' if i % 2 == 0 else 'B'},{i * 2.5}")
    csv_path.write_text("\n".join(rows) + "\n", encoding="utf-8")

    schema_path = tmp_path / "schema.json"
    schema_path.write_text(
        json.dumps({"target_col": "alvo", "task_type": "REGRESSION"}),
        encoding="utf-8",
    )
    return csv_path, schema_path


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "experimental_ml.cli.main", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_data_profile_generates_visuals_and_preserves_hash(tmp_path: Path) -> None:
    csv_path, schema_path = _write_sample_csv_and_schema(tmp_path)
    out_with_plots = tmp_path / "exp_plots"
    out_no_plots = tmp_path / "exp_no_plots"

    res1 = _run_cli(
        "data", "profile",
        "--data", str(csv_path),
        "--schema", str(schema_path),
        "--output-dir", str(out_with_plots),
    )
    assert res1.returncode == 0, res1.stderr

    res2 = _run_cli(
        "data", "profile",
        "--data", str(csv_path),
        "--schema", str(schema_path),
        "--output-dir", str(out_no_plots),
        "--no-plots",
    )
    assert res2.returncode == 0, res2.stderr

    # dataset_hash and dataset_profile.json must be identical
    prof1 = json.loads((out_with_plots / "data" / "dataset_profile.json").read_text(encoding="utf-8"))
    prof2 = json.loads((out_no_plots / "data" / "dataset_profile.json").read_text(encoding="utf-8"))
    assert prof1 == prof2

    desc1 = json.loads((out_with_plots / "data" / "dataset_descriptor.json").read_text(encoding="utf-8"))
    desc2 = json.loads((out_no_plots / "data" / "dataset_descriptor.json").read_text(encoding="utf-8"))
    assert desc1["dataset_hash"] == desc2["dataset_hash"]

    # CLI-11: no raw hash in stdout
    assert desc1["dataset_hash"] not in res1.stdout

    # Visuals generated when enabled, skipped when --no-plots
    assert (out_with_plots / "reports" / "dataset_profile.md").exists()
    assert (out_with_plots / "reports" / "dataset_profile.html").exists()
    assert (out_with_plots / "figures" / "profile_alvo.png").exists()
    assert (out_with_plots / "figures" / "profile_f1.png").exists()

    assert not (out_no_plots / "reports" / "dataset_profile.md").exists()
    assert not (out_no_plots / "figures").exists()


def test_data_profile_selection_flags_and_errors(tmp_path: Path) -> None:
    csv_path, schema_path = _write_sample_csv_and_schema(tmp_path)
    out_cols = tmp_path / "exp_cols"

    res_cols = _run_cli(
        "data", "profile",
        "--data", str(csv_path),
        "--schema", str(schema_path),
        "--output-dir", str(out_cols),
        "--columns", "f1,cat1",
    )
    assert res_cols.returncode == 0, res_cols.stderr
    assert (out_cols / "figures" / "profile_f1.png").exists()
    assert (out_cols / "figures" / "profile_cat1.png").exists()
    assert not (out_cols / "figures" / "profile_f2.png").exists()

    # Error exit code 2: --columns + --all
    res_ambig = _run_cli(
        "data", "profile",
        "--data", str(csv_path),
        "--schema", str(schema_path),
        "--output-dir", str(tmp_path / "exp_err1"),
        "--columns", "f1",
        "--all",
    )
    assert res_ambig.returncode == 2

    # Error exit code 2: unknown column
    res_unknown = _run_cli(
        "data", "profile",
        "--data", str(csv_path),
        "--schema", str(schema_path),
        "--output-dir", str(tmp_path / "exp_err2"),
        "--columns", "does_not_exist",
    )
    assert res_unknown.returncode == 2

    # Error exit code 2: --top-n <= 0
    res_bad_n = _run_cli(
        "data", "profile",
        "--data", str(csv_path),
        "--schema", str(schema_path),
        "--output-dir", str(tmp_path / "exp_err3"),
        "--top-n", "0",
    )
    assert res_bad_n.returncode == 2
