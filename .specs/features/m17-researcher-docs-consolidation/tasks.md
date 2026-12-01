# Marco M17 — Consolidação da Documentação do Pesquisador (`RNF07`) Tasks

**Approved**: 2026-12-01 - user: "aprovado "

## Test Coverage Matrix

> Generated from codebase, project guidelines, and spec - confirm before Execute. Guidelines found: `docs/engenharia_software/PROCESSO_DE_ACEITE_DE_MARCOS.md`, `tests/unit/test_documentation_integrity.py`.

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| --- | --- | --- | --- | --- |
| Documentation & Parity (`docs/`, `README.md`, `tests/unit/test_documentation_integrity.py`) | unit | Links/anchors, AST parse, public imports, CLI parser parity, 5 root docs + `REFERENCIAS_E_FUNDAMENTACAO.md`, removal of old dirs, executable smoke tests | `tests/unit/test_documentation_integrity.py` | `.venv/bin/pytest tests/unit/test_documentation_integrity.py -v` |
| Foundation & Invariants | integration | `test_hard_12_readme_python_blocks_execute_cleanly`, `XCUT-02`, `RNF02`, zero changes in `src/` | `tests/integration/test_m1_foundation_integration.py`, `tests/integration/test_mvp_audit_invariants.py` | `.venv/bin/pytest tests/integration/test_m1_foundation_integration.py tests/integration/test_mvp_audit_invariants.py -v` |

## Gate Check Commands

> Generated from codebase - confirm before Execute.

| Gate Level | When to Use | Command |
| --- | --- | --- |
| Quick | After individual doc creation tasks | `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q` |
| Full | After link/test updates | `.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/integration/test_m1_foundation_integration.py tests/integration/test_mvp_audit_invariants.py -q` |
| Build | At the end of M17 | `.venv/bin/pytest -q` |

---

## Execution Plan

### Phase 1: Consolidação dos Documentos na Raiz de `docs/`
```
T1 → T2 → T3
```

### Phase 2: Remoção de Pastas Legadas, Links e Testes
```
T3 → T4 → T5 → T6
```

---

## Task Breakdown

### T1: Criar `docs/guia_pratico_6_etapas.md`

**What**: Consolidar `00_comecando_do_zero.md`, `01_inicio_rapido.md`, `02_tutorial_6_etapas.md` e `04_roteiro_completo_python_cli.md` em `docs/guia_pratico_6_etapas.md` (início rápido + blocos independentes Etapas 1–6 Python/CLI + `# executable-smoke-test`).
**Where**: `docs/guia_pratico_6_etapas.md`
**Depends on**: None
**Requirement**: `CONS-01`, `CONS-03`

**Done when**:
- [x] Início rápido e blocos independentes Etapas 1–6 (Python e CLI) com parada/inspeção/retomada e `# executable-smoke-test` presentes
- [x] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q`

**Tests**: unit
**Gate**: quick

---

### T2: Criar `docs/guia_resultados_estatistica.md` e `docs/referencia_api_python.md`

**What**: Consolidar `03_interpretando_resultados.md` + essencial prático de `09_inferencia_estatistica_na_pratica.md` em `docs/guia_resultados_estatistica.md`, e migrar/alinhar `docs/referencia/api_python.md` para `docs/referencia_api_python.md`.
**Where**: `docs/guia_resultados_estatistica.md`, `docs/referencia_api_python.md`
**Depends on**: T1
**Requirement**: `CONS-01`, `CONS-03`

**Done when**:
- [x] `guia_resultados_estatistica.md` e `referencia_api_python.md` criados com links válidos e snippets válidos
- [x] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q`

**Tests**: unit
**Gate**: quick

---

### T3: Criar `docs/referencia_cli_configuracoes.md`

**What**: Consolidar `cli_catalogo.md`, `cli_schemas_json.md` e `configuracoes_completas.md` em `docs/referencia_cli_configuracoes.md` (catálogo CLI, schemas JSON, 13 configurações obrigatório vs. opcional e mapa dos 8 diretórios).
**Where**: `docs/referencia_cli_configuracoes.md`
**Depends on**: T2
**Requirement**: `CONS-01`, `CONS-03`

**Done when**:
- [x] Todos os comandos `build_parser()`, schemas JSON, 13 configurações e 8 diretórios documentados sem duplicar o tutorial
- [x] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q`

**Tests**: unit
**Gate**: quick

---

### T4: Atualizar `docs/README.md`, `README.md`, notebook e SRS; remover pastas legadas

**What**: Reescrever `docs/README.md` para os 5 documentos consolidados, atualizar `README.md`, `notebooks/03_tour_6_etapas.ipynb` e `ESPECIFICACAO_REQUISITOS.md` (`RNF07`), e remover `docs/guia/`, `docs/referencia/` e `docs/guias_praticos/`.
**Where**: `docs/README.md`, `README.md`, `notebooks/03_tour_6_etapas.ipynb`, `docs/engenharia_software/ESPECIFICACAO_REQUISITOS.md`
**Depends on**: T3
**Requirement**: `CONS-01`, `CONS-02`, `CONS-04`

**Done when**:
- [x] Exatamente 5 documentos do pesquisador na raiz de `docs/` + `REFERENCIAS_E_FUNDAMENTACAO.md`, e pastas legadas removidas
- [x] `README.md` (`<= 160` linhas, sem ` ```python `) e notebook sem links quebrados
- [x] Gate check passes: `.venv/bin/pytest tests/integration/test_m1_foundation_integration.py -q`

**Tests**: integration
**Gate**: full

---

### T5: Atualizar `tests/unit/test_documentation_integrity.py` para os novos caminhos e paridade `RNF07`

**What**: Atualizar `tests/unit/test_documentation_integrity.py` para validar os 5 documentos na raiz de `docs/`, ausência de `docs/guia/`, `docs/referencia/` e `docs/guias_praticos/`, paridade `build_parser()` com `referencia_cli_configuracoes.md` e cobertura `RNF07`.
**Where**: `tests/unit/test_documentation_integrity.py`
**Depends on**: T4
**Requirement**: `CONS-04`, `CONS-05`

**Done when**:
- [x] Todos os testes de `test_documentation_integrity.py` passam validando os novos caminhos
- [x] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/integration/test_m1_foundation_integration.py tests/integration/test_mvp_audit_invariants.py -q`

**Tests**: unit
**Gate**: full

---

### T6: Verificação final da suíte completa e ausência de alterações em `src/`

**What**: Executar a suíte completa `.venv/bin/pytest -q` e confirmar `git diff --name-only main..HEAD -- src/` vazio.
**Where**: `.specs/features/m17-researcher-docs-consolidation/tasks.md`
**Depends on**: T5
**Requirement**: `CONS-05`

**Done when**:
- [x] Gate check passes: `.venv/bin/pytest -q`
- [x] Zero alterações em `src/experimental_ml/`

**Tests**: integration
**Gate**: build

---

## Checks

**Build**: `.venv/bin/pytest -q`

**Run doc_integrity**: `.venv/bin/pytest tests/unit/test_documentation_integrity.py -v`
**Run foundation**: `.venv/bin/pytest tests/integration/test_m1_foundation_integration.py -v`
**Run invariants**: `.venv/bin/pytest tests/integration/test_mvp_audit_invariants.py -v`

**C1** - Raiz de `docs/` contém exatamente os 5 documentos consolidados do pesquisador + `REFERENCIAS_E_FUNDAMENTACAO.md`, e pastas `docs/guia/`, `docs/referencia/`, `docs/guias_praticos/` removidas (CONS-01, CONS-02)
Proof: run doc_integrity | test_m17_consolidated_docs_layout_and_cleanup PASSED

**C2** - `docs/guia_pratico_6_etapas.md` preserva início rápido, blocos independentes Etapas 1–6 Python/CLI, 8 diretórios e `# executable-smoke-test` (CONS-03)
Proof: run doc_integrity | test_m16_didactic_guide_covers_all_stages_and_dirs PASSED

**C3** - `docs/referencia_cli_configuracoes.md` mantém paridade estrita com `build_parser()` (CONS-04)
Proof: run doc_integrity | test_m16_cli_parser_and_docs_parity PASSED

**C4** - Todos os blocos Python executáveis em `docs/` passam sem erros (CONS-05)
Proof: run foundation | test_hard_12_readme_python_blocks_execute_cleanly PASSED

**C5** - Portões de estágio, `CLI-10` e neutralidade de domínio `RNF02` preservados (CONS-05)
Proof: run invariants | test_audit_stage_gates_cli_and_domain_neutrality PASSED

**C6** - `docs/referencia_cli_configuracoes.md` preserva todas as 13 configurações e os 8 diretórios do experimento (CONS-03)
Proof: run doc_integrity | test_m16_config_reference_covers_all_required_contracts PASSED

**C7** - Todos os links e âncoras Markdown em `README.md` e `docs/` são válidos (CONS-04)
Proof: run doc_integrity | test_markdown_links_and_anchors_valid PASSED

**C8** - Invariante AST `XCUT-02` preservada (CONS-05)
Proof: run invariants | test_audit_xcut02_runtime_purity_ast PASSED

**C9** - Zero alterações em `src/experimental_ml/` no diff `main..HEAD` (CONS-05)
Proof: python3 -c "import subprocess; out = subprocess.check_output(['git', 'diff', '--name-only', 'main..HEAD', '--', 'src/'], text=True).strip(); assert not out, out; print('SRC_CLEAN')" | SRC_CLEAN

---

## Handoff

- **Feature**: `m17-researcher-docs-consolidation` (`M17` / `RNF07`)
- **Phase**: Verify (independent Verifier dispatched)
- **Dispatched**: Verifier (`self`) at `058afe1`
- **Next**: Aguardar retorno do Verifier, registrar `RESULTS.md`, atualizar governança e validar `validate_verification.py m17-researcher-docs-consolidation`.
