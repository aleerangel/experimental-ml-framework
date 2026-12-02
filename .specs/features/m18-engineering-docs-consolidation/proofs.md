# m18-engineering-docs-consolidation proofs

**HEAD**: ac696d7
**Tree**: clean
**Shell**: /bin/sh
**Result**: 6 pass, 0 fail

| Check | Proof | Result |
| --- | --- | --- |
| C1 | `run doc_integrity / test_m18_engineering_docs_layout_and_cleanup PASSED` | pass |
| C2 | `run doc_integrity / test_markdown_links_and_anchors_valid PASSED` | pass |
| C3 | `run m11_4_docs / test_m11_4_docs_symbols_synced PASSED` | pass |
| C4 | `run doc_integrity / test_m18_constraints_and_state_untouched PASSED` | pass |
| C5 | `run doc_integrity / test_m18_roadmap_preserves_open_items_and_ca02 PASSED` | pass |
| Build | `.venv/bin/pytest -q` | pass |

## Output

`Run doc_integrity` - exit 0

```

tests/unit/test_documentation_integrity.py::test_markdown_links_and_anchors_valid PASSED [  8%]
tests/unit/test_documentation_integrity.py::test_python_snippets_ast_and_public_imports PASSED [ 16%]
tests/unit/test_documentation_integrity.py::test_cli_blocks_and_quickstart_smoke_execution PASSED [ 25%]
tests/unit/test_documentation_integrity.py::test_readme_lean_structure_and_pointers PASSED [ 33%]
tests/unit/test_documentation_integrity.py::test_m16_didactic_guide_covers_all_stages_and_dirs PASSED [ 41%]
tests/unit/test_documentation_integrity.py::test_m16_config_reference_covers_all_required_contracts PASSED [ 50%]
tests/unit/test_documentation_integrity.py::test_m16_cli_parser_and_docs_parity PASSED [ 58%]
tests/unit/test_documentation_integrity.py::test_m17_consolidated_docs_layout_and_cleanup PASSED [ 66%]
tests/unit/test_documentation_integrity.py::test_m17_zero_src_changes PASSED [ 75%]
tests/unit/test_documentation_integrity.py::test_m18_engineering_docs_layout_and_cleanup PASSED [ 83%]
tests/unit/test_documentation_integrity.py::test_m18_constraints_and_state_untouched PASSED [ 91%]
tests/unit/test_documentation_integrity.py::test_m18_roadmap_preserves_open_items_and_ca02 PASSED [100%]

============================== 12 passed in 0.39s ==============================
```

`Run m11_4_docs` - exit 0

```
configfile: pyproject.toml
collecting ... collected 2 items

tests/integration/reporting/test_m11_4_wave1_polish_e2e.py::test_m11_4_run_experiment_planned_pairs_and_pareto PASSED [ 50%]
tests/integration/reporting/test_m11_4_wave1_polish_e2e.py::test_m11_4_docs_symbols_synced PASSED [100%]

=============================== warnings summary ===============================
tests/integration/reporting/test_m11_4_wave1_polish_e2e.py::test_m11_4_run_experiment_planned_pairs_and_pareto
tests/integration/reporting/test_m11_4_wave1_polish_e2e.py::test_m11_4_run_experiment_planned_pairs_and_pareto
tests/integration/reporting/test_m11_4_wave1_polish_e2e.py::test_m11_4_run_experiment_planned_pairs_and_pareto
  /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework/src/experimental_ml/features/visualization.py:921: MatplotlibDeprecationWarning: vert: bool was deprecated in Matplotlib 3.11 and will be removed in 3.13. Use orientation: {'vertical', 'horizontal'} instead.
    ax_box.boxplot(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================== 2 passed, 3 warnings in 2.34s =========================
```
