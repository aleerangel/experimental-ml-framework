# m12-documentation-consolidation verification

**Verdict**: PASS
**Proofs**: `proofs.md` at 6cbbcb7
**Verifier**: independent sub-agent (author != verifier)

## Checks

| Check | Test | Holds |
| --- | --- | --- |
| C1 | `tests/integration/reporting/test_m11_4_wave1_polish_e2e.py` `test_m11_4_docs_symbols_synced` | yes |
| C2 | `tests/unit/test_documentation_integrity.py` (`test_markdown_links_and_anchors_valid`, `test_python_snippets_ast_and_public_imports`, `test_cli_blocks_and_quickstart_smoke_execution`, `test_readme_lean_structure_and_pointers`) | yes |
| C3 | `tests/unit/test_notebooks_execution.py` `test_all_notebooks_valid_and_executable` | yes |
| C4 | `test -z "$(git diff .specs/features/m[1-7]-*)" && test -z "$(git status --porcelain .specs/features/m[1-7]-*)"` | yes |
| C5 | `.venv/bin/pytest tests/ -q` (`651 passed`) | yes |

## Findings

| Finding | Evidence | Fix | Closed |
| --- | --- | --- | --- |
| `lssvm_qsolver` produz métricas idênticas a `lssvm_rbf` no Notebook 04 e em `guias_praticos/06` | `notebooks/04_avancado_variantes_lssvm_prognose_florestal.ipynb` (célula 4 e saída da célula 8) e `docs/guias_praticos/06_variantes_algoritmo_lssvm.md:76-80`: com `reg=10.0`, todos os valores singulares de `A_mat` excedem `1e-2` | Limiar ajustado para `s > 0.25`, Notebook 04 reexecutado (`lssvm_qsolver` `rmse=0.0717` vs `lssvm_rbf` `rmse=0.0657`) e asserção adicionada em `tests/unit/test_notebooks_execution.py` | 6cbbcb7 |
| Uso de `ComparisonScope.PLANNED_PAIRS` inexistente em `m11-4/ACCEPTANCE.md` e `cli_schemas_json.md` | `src/experimental_ml/statistics/types.py:238` define `ComparisonScope.PLANNED_HYPOTHESES` | Corrigido para `PLANNED_HYPOTHESES` em `.specs/features/m11-4-wave1-polish/ACCEPTANCE.md:14` e `docs/referencia/cli_schemas_json.md:116`, com asserção em `test_m11_4_docs_symbols_synced` | 6cbbcb7 |
