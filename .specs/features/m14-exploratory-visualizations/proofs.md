# m14-exploratory-visualizations proofs

**HEAD**: 5519fde
**Tree**: clean
**Shell**: /bin/sh
**Result**: 9 pass, 0 fail

| Check | Proof | Result |
| --- | --- | --- |
| C1 | `run cli_data / test_data_profile_generates_visuals_and_preserves_hash PASSED` | pass |
| C2 | `run pipeline_e2e / test_run_experiment_no_plots_skips_visuals PASSED` | pass |
| C3 | `run stage1_vis / test_select_univariate_columns_default_and_explicit PASSED` | pass |
| C4 | `run stage1_vis / test_render_univariate_handles_nan_constant_and_high_cardinality PASSED` | pass |
| C5 | `run cli_features / test_features_explore_generates_group2_without_scenarios PASSED` | pass |
| C6 | `run stage2_vis / test_target_relationship_omits_high_cardinality_without_grouping PASSED` | pass |
| C7 | `run stage2_vis / test_exploratory_report_includes_methodological_notice PASSED` | pass |
| C8 | `run invariants / test_audit_xcut02_runtime_purity_ast PASSED` | pass |
| Build | `.venv/bin/pytest -q` | pass |

## Output

`Run cli_data` - exit 0

```
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework
configfile: pyproject.toml
collecting ... collected 2 items

tests/integration/cli/test_m14_data_profile_visuals.py::test_data_profile_generates_visuals_and_preserves_hash PASSED [ 50%]
tests/integration/cli/test_m14_data_profile_visuals.py::test_data_profile_selection_flags_and_errors PASSED [100%]

============================== 2 passed in 2.60s ===============================
```

`Run pipeline_e2e` - exit 0

```
collecting ... collected 3 items

tests/integration/test_m14_pipeline_quickrun_visuals.py::test_run_experiment_generates_and_skips_visuals PASSED [ 33%]
tests/integration/test_m14_pipeline_quickrun_visuals.py::test_run_experiment_no_plots_skips_visuals PASSED [ 66%]
tests/integration/test_m14_pipeline_quickrun_visuals.py::test_quickrun_default_and_no_plots PASSED [100%]

=============================== warnings summary ===============================
tests/integration/test_m14_pipeline_quickrun_visuals.py::test_run_experiment_generates_and_skips_visuals
tests/integration/test_m14_pipeline_quickrun_visuals.py::test_run_experiment_generates_and_skips_visuals
tests/integration/test_m14_pipeline_quickrun_visuals.py::test_run_experiment_generates_and_skips_visuals
  /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework/src/experimental_ml/features/visualization.py:921: MatplotlibDeprecationWarning: vert: bool was deprecated in Matplotlib 3.11 and will be removed in 3.13. Use orientation: {'vertical', 'horizontal'} instead.
    ax_box.boxplot(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================== 3 passed, 3 warnings in 6.06s =========================
```

`Run stage1_vis` - exit 0

```
collecting ... collected 3 items

tests/unit/features/test_stage1_univariate_visualization.py::test_select_univariate_columns_default_and_explicit PASSED [ 33%]
tests/unit/features/test_stage1_univariate_visualization.py::test_render_univariate_handles_nan_constant_and_high_cardinality PASSED [ 66%]
tests/unit/features/test_stage1_univariate_visualization.py::test_generate_stage1_profile_visuals_and_report PASSED [100%]

=============================== warnings summary ===============================
tests/unit/features/test_stage1_univariate_visualization.py::test_generate_stage1_profile_visuals_and_report
tests/unit/features/test_stage1_univariate_visualization.py::test_generate_stage1_profile_visuals_and_report
tests/unit/features/test_stage1_univariate_visualization.py::test_generate_stage1_profile_visuals_and_report
  /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework/src/experimental_ml/features/visualization.py:921: MatplotlibDeprecationWarning: vert: bool was deprecated in Matplotlib 3.11 and will be removed in 3.13. Use orientation: {'vertical', 'horizontal'} instead.
    ax_box.boxplot(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================== 3 passed, 3 warnings in 1.28s =========================
```

`Run cli_features` - exit 0

```
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework
configfile: pyproject.toml
collecting ... collected 2 items

tests/integration/features/test_m14_features_explore_visuals.py::test_features_explore_generates_group2_without_scenarios PASSED [ 50%]
tests/integration/features/test_m14_features_explore_visuals.py::test_features_explore_no_plots_and_selection_errors PASSED [100%]

============================== 2 passed in 4.94s ===============================
```

`Run stage2_vis` - exit 0

```
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework
configfile: pyproject.toml
collecting ... collected 4 items

tests/unit/features/test_stage2_target_relationship_visualization.py::test_select_target_relationship_columns_uses_mean_abs_and_validates PASSED [ 25%]
tests/unit/features/test_stage2_target_relationship_visualization.py::test_target_relationship_omits_high_cardinality_without_grouping PASSED [ 50%]
tests/unit/features/test_stage2_target_relationship_visualization.py::test_render_target_relationship_regression_and_classification PASSED [ 75%]
tests/unit/features/test_stage2_target_relationship_visualization.py::test_exploratory_report_includes_methodological_notice PASSED [100%]

============================== 4 passed in 1.24s ===============================
```

`Run invariants` - exit 0

```
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework
configfile: pyproject.toml
collecting ... collected 7 items

tests/integration/test_mvp_audit_invariants.py::test_audit_xcut02_runtime_purity_ast PASSED [ 14%]
tests/integration/test_mvp_audit_invariants.py::test_audit_stage_gates_cli_and_domain_neutrality PASSED [ 28%]
tests/integration/test_mvp_audit_invariants.py::test_audit_report_zero_open_p0_p1 PASSED [ 42%]
tests/unit/test_documentation_integrity.py::test_markdown_links_and_anchors_valid PASSED [ 57%]
tests/unit/test_documentation_integrity.py::test_python_snippets_ast_and_public_imports PASSED [ 71%]
tests/unit/test_documentation_integrity.py::test_cli_blocks_and_quickstart_smoke_execution PASSED [ 85%]
tests/unit/test_documentation_integrity.py::test_readme_lean_structure_and_pointers PASSED [100%]

============================== 7 passed in 0.50s ===============================
```
