# m12-documentation-consolidation proofs

**HEAD**: 6cbbcb7
**Tree**: clean
**Shell**: /bin/sh
**Result**: 5 pass, 0 fail

| Check | Proof | Result |
| --- | --- | --- |
| C1 | `run m12_api / test_m11_4_docs_symbols_synced PASSED` | pass |
| C2 | `run docs_integrity / test_documentation_integrity.py` | pass |
| C3 | `run docs_integrity / test_notebooks_execution.py` | pass |
| C4 | `test -z "$(git diff .specs/features/m[1-7]-*)" && test -z "$(git status --porcelain .specs/features/m[1-7]-*)"` | pass |
| C5 | `.venv/bin/pytest tests/ -q` | pass |

## Output

`Run m12_api` - exit 0

```
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework
configfile: pyproject.toml
collecting ... collected 2 items

tests/integration/reporting/test_m11_4_wave1_polish_e2e.py::test_m11_4_run_experiment_planned_pairs_and_pareto PASSED [ 50%]
tests/integration/reporting/test_m11_4_wave1_polish_e2e.py::test_m11_4_docs_symbols_synced PASSED [100%]

============================== 2 passed in 1.98s ===============================
```

`Run docs_integrity` - exit 0

```
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/alexandrerangel/Projetos/iniciacao_cientifica/experimental-ml-framework
configfile: pyproject.toml
collecting ... collected 5 items

tests/unit/test_documentation_integrity.py::test_markdown_links_and_anchors_valid PASSED [ 20%]
tests/unit/test_documentation_integrity.py::test_python_snippets_ast_and_public_imports PASSED [ 40%]
tests/unit/test_documentation_integrity.py::test_cli_blocks_and_quickstart_smoke_execution PASSED [ 60%]
tests/unit/test_documentation_integrity.py::test_readme_lean_structure_and_pointers PASSED [ 80%]
tests/unit/test_notebooks_execution.py::test_all_notebooks_valid_and_executable PASSED [100%]

============================== 5 passed in 5.45s ===============================
```

`test -z "$(git diff .specs/features/m[1-7]-*)" && test -z "$(git status --porcelain .specs/features/m[1-7]-*)"` - exit 0

```
(no output)
```

`.venv/bin/pytest tests/ -q` - exit 0

```
........................................................................ [ 11%]
........................................................................ [ 22%]
........................................................................ [ 33%]
........................................................................ [ 44%]
........................................................................ [ 55%]
........................................................................ [ 66%]
........................................................................ [ 77%]
........................................................................ [ 88%]
........................................................................ [ 99%]
...                                                                      [100%]
651 passed in 85.48s (0:01:25)
```
