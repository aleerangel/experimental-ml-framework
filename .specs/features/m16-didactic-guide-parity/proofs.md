# m16-didactic-guide-parity proofs

**HEAD**: aea071d
**Tree**: clean
**Shell**: /bin/sh
**Result**: 6 pass, 0 fail

| Check | Proof | Result |
| --- | --- | --- |
| C1 | `run doc_integrity / test_m16_didactic_guide_covers_all_stages_and_dirs PASSED` | pass |
| C2 | `run doc_integrity / test_m16_config_reference_covers_all_required_contracts PASSED` | pass |
| C3 | `run doc_integrity / test_m16_cli_parser_and_docs_parity PASSED` | pass |
| C4 | `run doc_integrity / test_cli_blocks_and_quickstart_smoke_execution PASSED` | pass |
| C5 | `run invariants / test_audit_stage_gates_cli_and_domain_neutrality PASSED` | pass |
| Build | `.venv/bin/pytest -q` | pass |

## Output

`Run doc_integrity` - exit 0

```
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework
configfile: pyproject.toml
collecting ... collected 7 items

tests/unit/test_documentation_integrity.py::test_markdown_links_and_anchors_valid PASSED [ 14%]
tests/unit/test_documentation_integrity.py::test_python_snippets_ast_and_public_imports PASSED [ 28%]
tests/unit/test_documentation_integrity.py::test_cli_blocks_and_quickstart_smoke_execution PASSED [ 42%]
tests/unit/test_documentation_integrity.py::test_readme_lean_structure_and_pointers PASSED [ 57%]
tests/unit/test_documentation_integrity.py::test_m16_didactic_guide_covers_all_stages_and_dirs PASSED [ 71%]
tests/unit/test_documentation_integrity.py::test_m16_config_reference_covers_all_required_contracts PASSED [ 85%]
tests/unit/test_documentation_integrity.py::test_m16_cli_parser_and_docs_parity PASSED [100%]

============================== 7 passed in 0.38s ===============================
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

============================== 3 passed in 0.38s ===============================
```
