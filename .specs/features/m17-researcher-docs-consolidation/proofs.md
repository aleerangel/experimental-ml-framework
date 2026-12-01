# m17-researcher-docs-consolidation proofs

**HEAD**: b14e454
**Tree**: clean
**Shell**: /bin/sh
**Result**: 10 pass, 0 fail

| Check | Proof | Result |
| --- | --- | --- |
| C1 | `run doc_integrity / test_m17_consolidated_docs_layout_and_cleanup PASSED` | pass |
| C2 | `run doc_integrity / test_m16_didactic_guide_covers_all_stages_and_dirs PASSED` | pass |
| C3 | `run doc_integrity / test_m16_cli_parser_and_docs_parity PASSED` | pass |
| C4 | `run foundation / test_hard_12_readme_python_blocks_execute_cleanly PASSED` | pass |
| C5 | `run invariants / test_audit_stage_gates_cli_and_domain_neutrality PASSED` | pass |
| C6 | `run doc_integrity / test_m16_config_reference_covers_all_required_contracts PASSED` | pass |
| C7 | `run doc_integrity / test_markdown_links_and_anchors_valid PASSED` | pass |
| C8 | `run invariants / test_audit_xcut02_runtime_purity_ast PASSED` | pass |
| C9 | `run doc_integrity / test_m17_zero_src_changes PASSED` | pass |
| Build | `.venv/bin/pytest -q` | pass |

## Output

`Run doc_integrity` - exit 0

```
rootdir: /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework
configfile: pyproject.toml
collecting ... collected 9 items

tests/unit/test_documentation_integrity.py::test_markdown_links_and_anchors_valid PASSED [ 11%]
tests/unit/test_documentation_integrity.py::test_python_snippets_ast_and_public_imports PASSED [ 22%]
tests/unit/test_documentation_integrity.py::test_cli_blocks_and_quickstart_smoke_execution PASSED [ 33%]
tests/unit/test_documentation_integrity.py::test_readme_lean_structure_and_pointers PASSED [ 44%]
tests/unit/test_documentation_integrity.py::test_m16_didactic_guide_covers_all_stages_and_dirs PASSED [ 55%]
tests/unit/test_documentation_integrity.py::test_m16_config_reference_covers_all_required_contracts PASSED [ 66%]
tests/unit/test_documentation_integrity.py::test_m16_cli_parser_and_docs_parity PASSED [ 77%]
tests/unit/test_documentation_integrity.py::test_m17_consolidated_docs_layout_and_cleanup PASSED [ 88%]
tests/unit/test_documentation_integrity.py::test_m17_zero_src_changes PASSED [100%]

============================== 9 passed in 0.46s ===============================
```

`Run foundation` - exit 0

```
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework
configfile: pyproject.toml
collecting ... collected 4 items

tests/integration/test_m1_foundation_integration.py::test_hard_12_readme_python_blocks_execute_cleanly PASSED [ 25%]
tests/integration/test_m1_foundation_integration.py::test_hard_13_documentation_and_symbol_counts_aligned PASSED [ 50%]
tests/integration/test_m1_foundation_integration.py::test_hard_14_end_to_end_core_data_metrics_and_cross_process_hash PASSED [ 75%]
tests/integration/test_m1_foundation_integration.py::test_hard_15_audit_findings_governance_and_integrity_preservation PASSED [100%]

============================== 4 passed in 10.50s ==============================
```

`Run invariants` - exit 0

```
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework
configfile: pyproject.toml
collecting ... collected 3 items

tests/integration/test_mvp_audit_invariants.py::test_audit_xcut02_runtime_purity_ast PASSED [ 33%]
tests/integration/test_mvp_audit_invariants.py::test_audit_stage_gates_cli_and_domain_neutrality PASSED [ 66%]
tests/integration/test_mvp_audit_invariants.py::test_audit_report_zero_open_p0_p1 PASSED [100%]

============================== 3 passed in 0.51s ===============================
```
