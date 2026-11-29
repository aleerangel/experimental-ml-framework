# Tasks — M12: Consolidação e Reestruturação Documental (`m12-documentation-consolidation`)

## Execution Protocol (MANDATORY -- do not skip)

Implement these tasks with the `tlc-spec-driven` skill: **activate it by name and follow its Execute flow and Critical Rules.** Do not search for skill files by filesystem path. The skill is the source of truth for the full flow (per-task cycle, sub-agent delegation, the walk, check_proofs, the Verifier and the screens sub-agent).

**If the skill cannot be activated, STOP and tell the user - do not proceed without it.**

---

- **Feature**: `m12-documentation-consolidation`
- **Branch**: `docs/m12-consolidation-alignment`
**Design**: none - decisões arquiteturais e contratuais `D1`–`D5` consolidadas diretamente em `spec.md`
**Status**: Done
**Approved**: 2026-11-28 - user: "Aprovado"
**Build**: none - pacote Python puro sem etapa de compilação separada
**Run docs_integrity**: `.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/unit/test_notebooks_execution.py -v`
**Run m12_api**: `.venv/bin/pytest tests/integration/reporting/test_m11_4_wave1_polish_e2e.py -v`

---

## Test Coverage Matrix

> Generated from codebase (`tests/unit/test_documentation_integrity.py`, `tests/unit/test_notebooks_execution.py`, `tests/integration/reporting/test_m11_4_wave1_polish_e2e.py`) and spec.

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| :--- | :--- | :--- | :--- | :--- |
| Public `__all__` exports (`statistics`, `reporting`) | integration | 100% dos símbolos `M11.2` em `__all__` e acessíveis no pacote de topo; codecs internos fora | `tests/integration/reporting/test_m11_4_wave1_polish_e2e.py` | `.venv/bin/pytest tests/integration/reporting/test_m11_4_wave1_polish_e2e.py -q` |
| Docs & Guides (`README.md`, `docs/`) | unit | Links, âncoras, sintaxe AST, imports reais, CLI parser e `< 160` linhas no `README.md` | `tests/unit/test_documentation_integrity.py` | `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q` |
| Interactive Notebooks (`notebooks/01..04.ipynb`) | unit | Execução sequencial limpa de todas as células em kernel limpo | `tests/unit/test_notebooks_execution.py` | `.venv/bin/pytest tests/unit/test_notebooks_execution.py -q` |
| Governance & `.specs/` (`D2`–`D5`) | none | Verificação via `git diff` (`m1`–`m7` vazio) e inspeção + suíte completa | `tests/` | `.venv/bin/pytest tests/ -q` |

## Gate Check Commands

| Gate Level | When to Use | Command |
| :--- | :--- | :--- |
| Quick | Após cada tarefa documental/notebook | `.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/unit/test_notebooks_execution.py -q` |
| Full | Após tarefa de API pública (`T1`) | `.venv/bin/pytest tests/integration/reporting/test_m11_4_wave1_polish_e2e.py tests/integration/test_mvp_audit_invariants.py -q` |
| Build | Ao concluir a fase final (`T6`) | `.venv/bin/pytest tests/ -q` |

---

## Execution Plan

### Phase 1: Exports Públicos e Referência Técnica

```
T1 → T2
```

### Phase 2: Guias, Notebooks e Contratos Centrais

```
T3 → T4
```

### Phase 3: Governança SSOT e Higiene TLC

```
T5 → T6
```

---

## Task Breakdown

### T1: Exportar símbolos públicos `M11.2` em `statistics/__all__` e `reporting/__all__` (`M12-01`)

- [x] Implement & test T1
**What**: Adicionar os 10 símbolos públicos de `M11.2` em `statistics/__all__` (mantendo `*_to_dict` internos) e exportar `render_residuals_diagnostic_figure` em `reporting/__init__.py`, atualizando o teste de integração de símbolos públicos.
**Where**: `src/experimental_ml/statistics/__init__.py`
**Depends on**: none
**Reuses**: `src/experimental_ml/statistics/distributions_diagnostics.py`, `src/experimental_ml/reporting/figures.py`
**Requirement**: M12-01

**Done when**:

- [ ] `statistics.__all__` inclui `KSTestResult`, `ResidualDistributionFit`, `FeatureDriftRecord`, `PartitionDriftReport`, `OofResidualsDiagnosticEntry`, `ks_2samp`, `ks_normal_lilliefors`, `compare_normal_vs_student_t`, `compute_partition_ks_drift`, `analyze_oof_residuals_map`
- [ ] `partition_drift_to_dict` e `oof_residuals_to_dict` permanecem fora de `statistics.__all__`
- [ ] `reporting.__init__` e `reporting.__all__` expõem `render_residuals_diagnostic_figure`
- [ ] Teste `test_m11_4_docs_symbols_synced` em `tests/integration/reporting/test_m11_4_wave1_polish_e2e.py` valida todos os símbolos em `__all__` e ausência de `*_to_dict` em `__all__`
- [ ] Gate check passes: `.venv/bin/pytest tests/integration/reporting/test_m11_4_wave1_polish_e2e.py tests/integration/test_mvp_audit_invariants.py -q`

**Tests**: integration
**Gate**: full

---

### T2: Sincronizar referência técnica e guias de usuário (`M12-02`, `M12-04`, `M12-05`, `M12-08`)

- [x] Implement & test T2
**What**: Atualizar `api_python.md` (os 8 novos parâmetros `M11.1`–`M11.4` cobrindo 100% dos 30 parâmetros de `run_experiment`, `table_to_dataframe`, `execution_backend`, `__all__` exato de `M11.2`), `cli_catalogo.md` (`--collect-train-metrics`), `cli_schemas_json.md` (`E1_TARGET_MISSING` + campos opcionais), `08_fluxo_desacoplado_jupyter_relatorios.md` (`ARTICLE_COMPACT` + `XCUT-02` pós-`M10`), `02_tutorial_6_etapas.md` e `docs/README.md`.
**Where**: `docs/referencia/api_python.md`
**Depends on**: T1
**Reuses**: `src/experimental_ml/pipeline.py`, `src/experimental_ml/cli/main.py`
**Requirement**: M12-02

**Done when**:

- [ ] `api_python.md` reflete 100% de `run_experiment` e `__all__` dos 11 subpacotes
- [ ] `cli_catalogo.md` documenta `--collect-train-metrics` em `quickrun` e `run start`
- [ ] `cli_schemas_json.md` usa `"E1_TARGET_MISSING"` e documenta campos opcionais dos 6 JSONs
- [ ] `guias_praticos/08` usa `ReportAudience.ARTICLE_COMPACT` e política `matplotlib`/`pandas` pós-`M10`
- [ ] `02_tutorial_6_etapas.md` e `docs/README.md` atualizados com `M9`–`M11`
- [ ] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q`

**Tests**: unit
**Gate**: quick

---

### T3: Corrigir LS-SVM em `guias_praticos/06` e reexecutar os 4 notebooks (`M12-06`)

- [x] Implement & test T3
**What**: Corrigir `LSSVMVariante` / `LSSVMVarianteRegressor` em `guias_praticos/06` e `Notebook 04` (diferenciar `"solver_quantico"` de `"rbf_classico"`, corrigir escala/capacidades de `lssvm_qkernel`, persistir descritores/catálogos para popular Tabelas A/B/C, remover código morto), padronizar imports `experimental_ml.core` em `03`/`04`, e reexecutar/salvar os 4 notebooks com outputs Matplotlib em `pt-BR`.
**Where**: `notebooks/04_avancado_variantes_lssvm_prognose_florestal.ipynb`
**Depends on**: none
**Reuses**: `docs/guias_praticos/06_variantes_algoritmo_lssvm.md`
**Requirement**: M12-06

**Done when**:

- [ ] `lssvm_qsolver` produz métricas distintas de `lssvm_rbf` no `Notebook 04` e em `guias_praticos/06`
- [ ] Tabelas A, B e C no `report_md` do `Notebook 04` estão populadas
- [ ] Os 4 notebooks (`01`–`04`) possuem outputs salvos pós-`M10` em `pt-BR`
- [ ] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/unit/test_notebooks_execution.py -q`

**Tests**: unit
**Gate**: quick

---

### T4: Alinhar contratos centrais, SRS, fundamentação e `README.md` (`M12-03`, `M12-07`, `M12-12`)

- [x] Implement & test T4
**What**: Atualizar `ARQUITETURA_E_CONTRATOS.md` (16 achados de `profiling.py`, `<=` em `§3.4` per `D3`, contratos `M9`–`M11.4`, remoção da duplicação `§7`), `ESPECIFICACAO_REQUISITOS.md` (`v2.3.0`), `REFERENCIAS_E_FUNDAMENTACAO.md` (`M11.2`/`M11.3` implementados) e `README.md` (`651 testes`, `< 160` linhas).
**Where**: `docs/engenharia_software/ARQUITETURA_E_CONTRATOS.md`
**Depends on**: T3
**Reuses**: `.specs/STATE.md` (`AD-028` a `AD-040`), `src/experimental_ml/data/profiling.py`
**Requirement**: M12-07

**Done when**:

- [ ] `ARQUITETURA_E_CONTRATOS.md §3.1` lista os 16 códigos reais de `profiling.py` e `§3.4` documenta `<=` em empates temporais (`D3`)
- [ ] `ARQUITETURA_E_CONTRATOS.md` e `ESPECIFICACAO_REQUISITOS.md` incorporam `M9`–`M11.4` e `XCUT-02` pós-`M10`
- [ ] `REFERENCIAS_E_FUNDAMENTACAO.md` marca `VAL-ENH-006`/`007` como implementados
- [ ] `README.md` cita `651 testes` mantendo `< 160` linhas
- [ ] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q`

**Tests**: unit
**Gate**: quick

---

### T5: Consolidar governança SSOT e formalizar adiamento `D2` (`M12-09`, `M12-10`, `M12-11`, `M12-13`)

- [x] Implement & test T5
**What**: Consolidar `PROCESSO_DE_ACEITE_DE_MARCOS.md` (SSOT histórica + ressalva CLI `M11.2`), enxugar `ETAPA_ATUAL_ENGENHARIA.md`, rotular `AUDITORIA_TECNICA_DO_MVP.md` como snapshot histórico (24/11/2026), sincronizar as 22 fichas de `REGISTRO_DE_VALIDACAO_DO_MVP.md` + novo registro da pendência CLI `M11.2` (`D2`), corrigir `PLANO_DE_VALIDACAO_DO_MVP.md` (exit code `2` + `M11`) e atualizar `ROADMAP_EVOLUCAO.md`.
**Where**: `docs/engenharia_software/REGISTRO_DE_VALIDACAO_DO_MVP.md`
**Depends on**: none
**Reuses**: `docs/engenharia_software/PROCESSO_DE_ACEITE_DE_MARCOS.md`
**Requirement**: M12-11

**Done when**:

- [ ] `ETAPA_ATUAL_ENGENHARIA.md` enxuto (~60–80 linhas) sem histórico duplicado de `M1`–`M9`
- [ ] `AUDITORIA_TECNICA_DO_MVP.md` explicitamente marcado como snapshot histórico de 2026-11-24
- [ ] Tabela e 22 fichas de `REGISTRO_DE_VALIDACAO_DO_MVP.md` 100% sincronizadas + pendência CLI `M11.2` (`D2`) registrada em `REGISTRO` e `ROADMAP_EVOLUCAO.md`
- [ ] `PLANO_DE_VALIDACAO_DO_MVP.md` usa exit code `2` e cobre `M11`
- [ ] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q`

**Tests**: unit
**Gate**: quick

---

### T6: Higiene TLC em `m8`–`m11.4` e `pos-*`, mantendo `m1`–`m7` intactos (`M12-12`, `M12-13`, `M12-14`, `M12-15`)

- [x] Implement & test T6
**What**: Atualizar `m8/spec.md:79` para `UNDEFINED_NAN` (`D4`), registrar formalmente o adiamento CLI em `m11-2/RESULTS.md` e `ACCEPTANCE.md` (`D2`), corrigir `ACCEPTANCE.md` e `Handoff` em `M9`–`M11.4`, atualizar `pos-1`, `pos-2b`, `pos-3` e `exploratory-features-visualization`, verificar preservação integral de `m1`–`m7` (`D5`), e executar a suíte completa de testes.
**Where**: `.specs/features/m8-mvp-stabilization-contract-alignment/spec.md`
**Depends on**: T5
**Reuses**: `.specs/STATE.md`
**Requirement**: M12-15

**Done when**:

- [x] `m8/spec.md:79` especifica `(float("nan"), MetricStatus.UNDEFINED_NAN)` (`D4`)
- [x] `m11-2/RESULTS.md` e `ACCEPTANCE.md` registram explicitamente a pendência CLI (`D2`)
- [x] `ACCEPTANCE.md` de `M9`–`M11.4` corrigidos e notas de supersessão adicionadas em `pos-2b` e `exploratory-features-visualization`
- [x] `git diff .specs/features/m[1-7]-*` retorna vazio (`D5`)
- [x] Gate check passes: `.venv/bin/pytest tests/ -q` (100% passando)

**Tests**: none
**Gate**: build

---

## Checks

**C1** - `experimental_ml.statistics.__all__` e `experimental_ml.reporting.__all__` expõem os símbolos públicos de `M11.2` mantendo `*_to_dict` internos (`M12-01`, AC 1)
Proof: run m12_api | test_m11_4_docs_symbols_synced PASSED

**C2** - `docs/referencia/`, `docs/guia/`, `docs/guias_praticos/`, `docs/engenharia_software/` e `README.md` (`< 160` linhas) passam integralmente na suíte de integridade documental (`M12-02`–`M12-05`, `M12-07`–`M12-11`)
Proof: run docs_integrity | test_documentation_integrity.py

**C3** - Todos os 4 notebooks (`01`–`04`) executam em sequência sem erros e com saídas pós-`M10` atualizadas (`M12-06`, AC 3)
Proof: run docs_integrity | test_notebooks_execution.py

**C4** - `.specs/features/m1`–`m7` permanecem sem nenhuma modificação ou arquivo novo após toda a execução (`M12-14`, AC 4)
Proof: `test -z "$(git diff .specs/features/m[1-7]-*)" && test -z "$(git status --porcelain .specs/features/m[1-7]-*)"`

**C5** - Suíte completa do framework passa integralmente após todas as alterações (`M12-01`–`M12-15`)
Proof: `.venv/bin/pytest tests/ -q`

---

## Handoff

**Settled mid-build:** D1–D5 aprovadas pelo usuário; `aleerangel` confirmado como usuário GitHub; `M11.4` já integrado em `main`; `__pycache__` em `m1-integrity-review` não rastreado e preservado sob D5.
**Dispatched:** Verifier at 58eeba2 returned (FAIL: 2 findings); closed in 6cbbcb7; Round 2 proofs PASS at 6cbbcb7
**Walked:** none
