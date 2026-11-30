"""Integration tests for M14 visuals in 'expml quickrun' and 'run_experiment'."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

from experimental_ml.models.catalog import resolve_estimator_factory
from experimental_ml.pipeline import run_experiment


def _write_csv(tmp_path: Path) -> Path:
    csv_path = tmp_path / "reg.csv"
    rows = ["x1,x2,alvo"]
    for i in range(30):
        rows.append(f"{float(i)},{float(30 - i)},{float(2 * i + 1)}")
    csv_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return csv_path


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "experimental_ml.cli.main", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_run_experiment_generates_and_skips_visuals(tmp_path: Path) -> None:
    csv_path = _write_csv(tmp_path)
    out_yes = tmp_path / "run_yes"
    run_experiment(
        data=str(csv_path),
        target="alvo",
        task="regression",
        models={"baseline": resolve_estimator_factory("DUMMY_BASELINE_MEAN")},
        output_dir=out_yes,
        cv_folds=3,
        generate_plots=True,
        plot_top_n=2,
    )
    assert (out_yes / "reports" / "dataset_profile.md").exists()
    assert (out_yes / "reports" / "dataset_profile.html").exists()
    assert (out_yes / "figures" / "profile_alvo.png").exists()
    assert (out_yes / "figures" / "target_rel_x1.png").exists()
    exp_md = (out_yes / "reports" / "exploratory_features.md").read_text(encoding="utf-8")
    assert "target_rel_x1.png" in exp_md
    assert "importância preditiva" in exp_md.lower()


def test_run_experiment_no_plots_skips_visuals(tmp_path: Path) -> None:
    csv_path = _write_csv(tmp_path)
    out_no = tmp_path / "run_no"
    run_experiment(
        data=str(csv_path),
        target="alvo",
        task="regression",
        models={"baseline": resolve_estimator_factory("DUMMY_BASELINE_MEAN")},
        output_dir=out_no,
        cv_folds=3,
        generate_plots=False,
    )
    assert not (out_no / "reports" / "dataset_profile.md").exists()
    assert not (out_no / "reports" / "dataset_profile.html").exists()
    assert not list((out_no / "figures").glob("profile_*.png")) if (out_no / "figures").exists() else True
    assert not list((out_no / "figures").glob("target_rel_*.png")) if (out_no / "figures").exists() else True


def test_quickrun_default_and_no_plots(tmp_path: Path) -> None:
    exp_yes = tmp_path / "qr_yes"
    assert _run_cli("init", "--output-dir", str(exp_yes)).returncode == 0
    res_yes = _run_cli("quickrun", "--experiment-dir", str(exp_yes))
    assert res_yes.returncode == 0, res_yes.stderr
    assert (exp_yes / "reports" / "dataset_profile.md").exists()
    assert list((exp_yes / "figures").glob("profile_*.png"))
    assert list((exp_yes / "figures").glob("target_rel_*.png"))

    exp_no = tmp_path / "qr_no"
    assert _run_cli("init", "--output-dir", str(exp_no)).returncode == 0
    res_no = _run_cli("quickrun", "--experiment-dir", str(exp_no), "--no-plots")
    assert res_no.returncode == 0, res_no.stderr
    assert not (exp_no / "reports" / "dataset_profile.md").exists()
    assert not list((exp_no / "figures").glob("profile_*.png"))
    assert not list((exp_no / "figures").glob("target_rel_*.png"))
