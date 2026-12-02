# Marco M18 — Enxugamento da Documentação de Engenharia Tasks

**Approved**: 2026-12-02 - user: "aprovado "

## Test Coverage Matrix

> Generated from codebase, project guidelines, and spec - confirm before Execute. Guidelines found: `docs/engenharia_software/PROCESSO_DE_ACEITE_DE_MARCOS.md`, `tests/unit/test_documentation_integrity.py`.

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| --- | --- | --- | --- | --- |
| Engineering Docs (`docs/engenharia_software/`, `README.md`, `docs/`) | unit | Exactly 4 files in `docs/engenharia_software/`, zero broken links/anchors, `M13`/`M15`/`Onda 2`/`CA02` in `ROADMAP_EVOLUCAO.md`, zero changes in `.specs/STATE.md` and `src/` | `tests/unit/test_documentation_integrity.py` | `.venv/bin/pytest tests/unit/test_documentation_integrity.py -v` |
| Reporting Docs Sync | integration | `test_m11_4_docs_symbols_synced` passes with updated `ARQUITETURA_E_CONTRATOS.md` | `tests/integration/reporting/test_m11_4_wave1_polish_e2e.py` | `.venv/bin/pytest tests/integration/reporting/test_m11_4_wave1_polish_e2e.py -v` |

## Gate Check Commands

> Generated from codebase - confirm before Execute.

| Gate Level | When to Use | Command |
| --- | --- | --- |
| Quick | After individual doc tasks | `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q` |
| Full | After test additions & link cleanup | `.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/integration/reporting/test_m11_4_wave1_polish_e2e.py -q` |
| Build | At the end of M18 | `.venv/bin/pytest -q` |

---

## Execution Plan

### Phase 1: Consolidação dos Documentos de Engenharia
```
T1 → T2 → T3
```

### Phase 2: Testes e Verificação Final
```
T3 → T4 → T5
```

---

## Task Breakdown

### T1: Consolidar `PROCESSO_DE_ACEITE_DE_MARCOS.md`

**What**: Incorporar o resumo executivo atual em `PROCESSO_DE_ACEITE_DE_MARCOS.md`, atualizar cabeçalho, atualizar regra §3.9 removendo `ETAPA_ATUAL_ENGENHARIA.md` e apontar `CA02` na tabela §5 para `ROADMAP_EVOLUCAO.md`.
**Where**: `docs/engenharia_software/PROCESSO_DE_ACEITE_DE_MARCOS.md`
**Depends on**: None
**Requirement**: `ENG-01`, `ENG-02`

**Done when**:
- [x] Resumo executivo incorporado, §3.9 atualizada e `CA02` em §5 apontando para `ROADMAP_EVOLUCAO.md`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q`

**Tests**: unit
**Gate**: quick

---

### T2: Enxugar `ROADMAP_EVOLUCAO.md`

**What**: Enxugar `docs/engenharia_software/ROADMAP_EVOLUCAO.md` removendo descrições extensas/duplicadas de marcos concluídos e Seção 3 histórica, mantendo apenas pendências ativas (`M13`/`VAL-ENH-008`/D2, `M15`/`RF4.4`), frentes da Onda 2 e roteiro essencial `CA02`.
**Where**: `docs/engenharia_software/ROADMAP_EVOLUCAO.md`
**Depends on**: T1
**Requirement**: `ENG-02`, `ENG-04`

**Done when**:
- [x] `ROADMAP_EVOLUCAO.md` enxuto preservando `M13`/`VAL-ENH-008`/D2, `M15`/`RF4.4`, Onda 2 e `CA02`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q`

**Tests**: unit
**Gate**: quick

---

### T3: Atualizar links internos e remover os 4 arquivos obsoletos de `docs/engenharia_software/`

**What**: Atualizar cabeçalhos de `ESPECIFICACAO_REQUISITOS.md` e `ARQUITETURA_E_CONTRATOS.md`, atualizar referências em `README.md`, `docs/README.md` e `docs/REFERENCIAS_E_FUNDAMENTACAO.md`, e executar `git rm` nos 4 arquivos removidos.
**Where**: `README.md`, `docs/README.md`, `docs/REFERENCIAS_E_FUNDAMENTACAO.md`, `docs/engenharia_software/ESPECIFICACAO_REQUISITOS.md`, `docs/engenharia_software/ARQUITETURA_E_CONTRATOS.md`
**Depends on**: T2
**Requirement**: `ENG-01`, `ENG-03`

**Done when**:
- [x] Apenas 4 arquivos em `docs/engenharia_software/` e zero links quebrados em `README.md` e `docs/`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/integration/reporting/test_m11_4_wave1_polish_e2e.py -q`

**Tests**: integration
**Gate**: full

---

### T4: Adicionar verificações automatizadas do `M18` em `tests/unit/test_documentation_integrity.py`

**What**: Adicionar testes em `tests/unit/test_documentation_integrity.py` validando os 4 arquivos em `docs/engenharia_software/` (`C1`), integridade de `PROCESSO_DE_ACEITE_DE_MARCOS.md` + zero alterações em `.specs/STATE.md` e `src/` (`C3`), e rastreamento de `M13`/`M15`/`Onda 2`/`CA02` em `ROADMAP_EVOLUCAO.md` (`C4`).
**Where**: `tests/unit/test_documentation_integrity.py`
**Depends on**: T3
**Requirement**: `ENG-01`, `ENG-03`, `ENG-04`

**Done when**:
- [x] Novos testes `test_m18_*` passam em `test_documentation_integrity.py`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/integration/reporting/test_m11_4_wave1_polish_e2e.py -q`

**Tests**: unit
**Gate**: full

---

### T5: Atualização de contagem de testes no `README.md` e validação final

**What**: Atualizar contagem de testes em `README.md` se alterada e confirmar suíte completa `.venv/bin/pytest -q` verde.
**Where**: `README.md`
**Depends on**: T4
**Requirement**: `ENG-03`

**Done when**:
- [x] Gate check passes: `.venv/bin/pytest -q`

**Tests**: integration
**Gate**: build

---

## Checks

**Build**: `.venv/bin/pytest -q`

**Run doc_integrity**: `.venv/bin/pytest tests/unit/test_documentation_integrity.py -v`
**Run m11_4_docs**: `.venv/bin/pytest tests/integration/reporting/test_m11_4_wave1_polish_e2e.py -v`

**C1** - `docs/engenharia_software/` contém exatamente os 4 arquivos definidos (`ESPECIFICACAO_REQUISITOS.md`, `ARQUITETURA_E_CONTRATOS.md`, `PROCESSO_DE_ACEITE_DE_MARCOS.md`, `ROADMAP_EVOLUCAO.md`) (ENG-01, ENG-02)
Proof: run doc_integrity | test_m18_engineering_docs_layout_and_cleanup PASSED

**C2** - `test_documentation_integrity.py` e `test_m11_4_wave1_polish_e2e.py` passam sem links quebrados (ENG-03)
Proof: run doc_integrity | test_markdown_links_and_anchors_valid PASSED

**C3** - Sincronização documental em `test_m11_4_wave1_polish_e2e.py` passa (ENG-03)
Proof: run m11_4_docs | test_m11_4_docs_symbols_synced PASSED

**C4** - `PROCESSO_DE_ACEITE_DE_MARCOS.md` preservado no caminho esperado por `validate_verification.py`; `.specs/STATE.md` e `src/` inalterados (ENG-03)
Proof: run doc_integrity | test_m18_constraints_and_state_untouched PASSED

**C5** - Pendências abertas (`VAL-ENH-008`/D2 em `M13`, `M15`/`RF4.4`, Onda 2 e `CA02`) permanecem rastreadas em `ROADMAP_EVOLUCAO.md` (ENG-04)
Proof: run doc_integrity | test_m18_roadmap_preserves_open_items_and_ca02 PASSED

---

## Handoff

- **Feature**: `m18-engineering-docs-consolidation` (`M18`)
- **Phase**: Complete (`T1`–`T5` + Verificação Independente `PASS` + Aceite `APROVADO`)
- **Dispatched**: Verifier (self) at e4f890a
- **Closed**: `PASS` (0 findings) — `RESULTS.md` e `PROCESSO_DE_ACEITE_DE_MARCOS.md` (§5) atualizados.
- **Next**: Aguardar instrução explícita do desenvolvedor para merge em `main`.
