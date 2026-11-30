# Marco M14 — Visualização Exploratória Univariada e Relação com o Alvo (`SPEC-EXP-VIS`) Tasks

**Approved**: 2026-11-30 - user: "aprovado"

## Test Coverage Matrix

> Generated from codebase, project guidelines, and spec - confirm before Execute. Guidelines found: `docs/engenharia_software/PROCESSO_DE_ACEITE_DE_MARCOS.md`, `tests/integration/test_mvp_audit_invariants.py`.

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| --- | --- | --- | --- | --- |
| Visualization (`features/visualization.py`) | unit | All branches (numeric, categorical, regression, classification, NaN, constant, cardinality > 15); 1:1 to VIS-01..VIS-07 | `tests/unit/features/test_stage*_visualization.py` | `.venv/bin/pytest tests/unit/features/test_stage1_univariate_visualization.py tests/unit/features/test_stage2_target_relationship_visualization.py -q` |
| CLI (`cli/main.py`, `cli/cmd_data.py`, `cli/cmd_features.py`, `cli/cmd_init.py`) | integration | Happy path, `--no-plots`, `--top-n`, `--columns`, `--all`, error paths (`ConfigurationError` exit code 2), `CLI-10`/`CLI-11` | `tests/integration/**/test_m14_*.py` | `.venv/bin/pytest tests/integration/cli/test_m14_data_profile_visuals.py tests/integration/features/test_m14_features_explore_visuals.py -q` |
| Pipeline (`pipeline.py`) & AST Invariants | integration | `run_experiment` + `quickrun` with `generate_plots=True/False` + `XCUT-02` AST & doc integrity | `tests/integration/test_m14_pipeline_quickrun_visuals.py` | `.venv/bin/pytest tests/integration/test_m14_pipeline_quickrun_visuals.py tests/integration/test_mvp_audit_invariants.py tests/unit/test_documentation_integrity.py -q` |

## Gate Check Commands

> Generated from codebase - confirm before Execute.

| Gate Level | When to Use | Command |
| --- | --- | --- |
| Quick | After tasks with unit tests only | `.venv/bin/pytest tests/unit/features/ -q` |
| Full | After tasks with CLI/integration tests | `.venv/bin/pytest tests/unit/features/ tests/integration/cli/test_m14_data_profile_visuals.py tests/integration/features/test_m14_features_explore_visuals.py tests/integration/test_m14_pipeline_quickrun_visuals.py -q` |
| Build | After phase completion and at the end | `.venv/bin/pytest -q` |

---

## Execution Plan

### Phase 1: Núcleo de Visualização Exploratória
```
T1 → T2
```

### Phase 2: Exposição CLI e Integração `pipeline.py`
```
T1 → T3 → T5
T2 → T4 → T5
```

### Phase 3: Documentação e Invariantes
```
T5 → T6
```

---

## Task Breakdown

### T1: Visualização Univariada da Etapa 1 (`RF1.8`) em `features/visualization.py`

**What**: Implementar seleção de colunas e renderização univariada da Etapa 1 (`select_univariate_columns`, `render_univariate_profile_chart`, `render_stage1_profile_report`, `generate_stage1_profile_visuals`).
**Where**: `src/experimental_ml/features/visualization.py`, `tests/unit/features/test_stage1_univariate_visualization.py`
**Depends on**: None
**Requirement**: `VIS-01`, `VIS-02`, `VIS-03`, `VIS-04`

**Done when**:
- [x] Seleção padrão inclui `target_col` + até `top_n=10` preditores na ordem original; `--columns` e `--all` tratados com `ConfigurationError` para coluna desconhecida ou `top_n <= 0`
- [x] Numéricos/alvo regressão renderizam histograma + boxplot; categóricos/alvo classificação renderizam barras (top 15 + `"Outros"` quando cardinalidade > 15); `NaN` e constantes tratados sem falha
- [x] `reports/dataset_profile.{md,html}` e `figures/profile_*.png` gerados sem alterar `dataset_profile.json`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/features/ -q`

**Tests**: unit
**Gate**: quick

---

### T2: Gráficos de Relação com o Alvo (Grupo 2 — `RF2.1`) em `features/visualization.py`

**What**: Implementar seleção `mean_abs` e renderização de Relação com o Alvo (`select_target_relationship_columns`, `render_target_relationship_chart`, `generate_stage2_target_relationship_visuals`) integrados a `render_exploratory_report`.
**Where**: `src/experimental_ml/features/visualization.py`, `tests/unit/features/test_stage2_target_relationship_visualization.py`
**Depends on**: T1
**Requirement**: `VIS-05`, `VIS-06`, `VIS-07`

**Done when**:
- [x] Seleção padrão usa ranking `mean_abs` até `top_n=10`
- [x] Regressão: scatter para numéricos e boxplot por categoria para categóricos (`<= 15`); Classificação: boxplot por classe para numéricos e barras de proporção para categóricos (`<= 15`)
- [x] Cardinalidade `> 15` em categóricos omitida e registrada no relatório sem conversão numérica nem agrupamento arbitrário
- [x] Aviso metodológico explícito incluído em `exploratory_features.{md,html}`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/features/ -q`

**Tests**: unit
**Gate**: quick

---

### T3: Exposição CLI em `expml data profile`

**What**: Adicionar `--no-plots`, `--top-n`, `--columns` e `--all` em `expml data profile` (`cli/main.py`, `cli/cmd_data.py`), preservando `dataset_hash`, `dataset_profile.json`, `CLI-10` e `CLI-11`.
**Where**: `src/experimental_ml/cli/main.py`, `src/experimental_ml/cli/cmd_data.py`, `tests/integration/cli/test_m14_data_profile_visuals.py`
**Depends on**: T1
**Requirement**: `VIS-01`, `VIS-02`, `VIS-03`, `VIS-04`, `VIS-08`

**Done when**:
- [x] `expml data profile` gera `figures/profile_*.png` e `reports/dataset_profile.{md,html}` por padrão e omite com `--no-plots`
- [x] `--top-n`, `--columns`, `--all` e erros (`--columns` + `--all`, coluna desconhecida, `top_n <= 0`) retornam exit code `2`
- [x] `dataset_hash` e `dataset_profile.json` preservados e nenhum hash no `stdout`
- [x] Gate check passes: `.venv/bin/pytest tests/integration/cli/test_m14_data_profile_visuals.py -q`

**Tests**: integration
**Gate**: full

---

### T4: Exposição CLI em `expml features explore`

**What**: Adicionar `--no-plots`, `--top-n`, `--columns` e `--all` em `expml features explore` (`cli/main.py`, `cli/cmd_features.py`), integrando Grupo 2 em `exploratory_features.{md,html}` sem criar `scenarios.json`.
**Where**: `src/experimental_ml/cli/main.py`, `src/experimental_ml/cli/cmd_features.py`, `tests/integration/features/test_m14_features_explore_visuals.py`
**Depends on**: T2
**Requirement**: `VIS-05`, `VIS-06`, `VIS-07`, `VIS-08`

**Done when**:
- [x] `expml features explore` gera `figures/target_rel_*.png` integrados a `exploratory_features.{md,html}` por padrão e omite Grupo 2 com `--no-plots`
- [x] `configuration/scenarios.json` não é criado automaticamente (`CA-E2-01`)
- [x] Gate check passes: `.venv/bin/pytest tests/integration/features/test_m14_features_explore_visuals.py -q`

**Tests**: integration
**Gate**: full

---

### T5: Integração em `expml quickrun` e `run_experiment`

**What**: Propagar `--no-plots` em `expml quickrun` (`cli/main.py`, `cli/cmd_init.py`) e adicionar `generate_plots: bool = True` e `plot_top_n: int = 10` em `run_experiment` (`pipeline.py`).
**Where**: `src/experimental_ml/cli/main.py`, `src/experimental_ml/cli/cmd_init.py`, `src/experimental_ml/pipeline.py`, `tests/integration/test_m14_pipeline_quickrun_visuals.py`
**Depends on**: T3, T4
**Requirement**: `VIS-01`, `VIS-05`, `VIS-08`

**Done when**:
- [x] `expml quickrun` e `run_experiment` geram visualizações Etapa 1 e Etapa 2 Grupo 2 por padrão e respeitam `--no-plots` / `generate_plots=False`
- [x] Gate check passes: `.venv/bin/pytest tests/integration/test_m14_pipeline_quickrun_visuals.py -q`

**Tests**: integration
**Gate**: full

---

### T6: Documentação de Referência e Invariantes

**What**: Atualizar `docs/referencia/cli_catalogo.md`, `docs/referencia/api_python.md` e `docs/engenharia_software/ESPECIFICACAO_REQUISITOS.md` e validar invariantes AST e integridade documental.
**Where**: `docs/referencia/cli_catalogo.md`, `docs/referencia/api_python.md`, `docs/engenharia_software/ESPECIFICACAO_REQUISITOS.md`
**Depends on**: T5
**Requirement**: `VIS-08`

**Done when**:
- [ ] Documentação de CLI, API Python e SRS (`RF1.8`, `RF2.1`) atualizada
- [ ] Gate check passes: `.venv/bin/pytest -q`

**Tests**: integration
**Gate**: build

---

## Checks

**Build**: `.venv/bin/pytest -q`

**Run stage1_vis**: `.venv/bin/pytest tests/unit/features/test_stage1_univariate_visualization.py -v`
**Run stage2_vis**: `.venv/bin/pytest tests/unit/features/test_stage2_target_relationship_visualization.py -v`
**Run cli_data**: `.venv/bin/pytest tests/integration/cli/test_m14_data_profile_visuals.py -v`
**Run cli_features**: `.venv/bin/pytest tests/integration/features/test_m14_features_explore_visuals.py -v`
**Run pipeline_e2e**: `.venv/bin/pytest tests/integration/test_m14_pipeline_quickrun_visuals.py -v`
**Run invariants**: `.venv/bin/pytest tests/integration/test_mvp_audit_invariants.py tests/unit/test_documentation_integrity.py -v`

**C1** - Etapa 1 gera `reports/dataset_profile.{md,html}` e `figures/profile_*.png` por padrão preservando `dataset_hash` e `dataset_profile.json` (VIS-01)
Proof: run cli_data | test_data_profile_generates_visuals_and_preserves_hash PASSED

**C2** - `--no-plots` e `generate_plots=False` suprimem geração de gráficos/relatórios visuais na Etapa 1 e `quickrun`/`run_experiment` (VIS-02)
Proof: run pipeline_e2e | test_run_experiment_no_plots_skips_visuals PASSED

**C3** - Seleção padrão da Etapa 1 inclui sempre `target_col` + até `top_n=10` preditores na ordem original; `--columns` e `--all` funcionam e coluna desconhecida gera `ConfigurationError` (VIS-03)
Proof: run stage1_vis | test_select_univariate_columns_default_and_explicit PASSED

**C4** - Gráficos univariados tratam numéricos (hist+boxplot), categóricos (>15 categorias agrupadas em `"Outros"`), `NaN` e constantes sem falhar (VIS-04)
Proof: run stage1_vis | test_render_univariate_handles_nan_constant_and_high_cardinality PASSED

**C5** - Etapa 2 gera `figures/target_rel_*.png` integrados a `exploratory_features.{md,html}` selecionados por `mean_abs` sem criar `scenarios.json` (VIS-05)
Proof: run cli_features | test_features_explore_generates_group2_without_scenarios PASSED

**C6** - Relação com o Alvo plota scatter (regressão numérica), boxplot por categoria (regressão categórica `<= 15`), boxplot por classe e barras de proporção (classificação), omitindo e registrando cardinalidade `> 15` sem conversão numérica nem agrupamento arbitrário (VIS-06)
Proof: run stage2_vis | test_target_relationship_omits_high_cardinality_without_grouping PASSED

**C7** - `exploratory_features.{md,html}` exibe aviso metodológico explícito de que associação visual não equivale a importância preditiva (VIS-07)
Proof: run stage2_vis | test_exploratory_report_includes_methodological_notice PASSED

**C8** - Invariantes AST (`XCUT-02`, `data/` isolado de `features/` e `matplotlib`), `CLI-10`, `CLI-11` e integridade documental preservados (VIS-08)
Proof: run invariants | test_matplotlib_only_in_allowed_border_modules PASSED

---

## Handoff

- **Feature**: `m14-exploratory-visualizations` (`M14` / `SPEC-EXP-VIS`)
- **Phase**: Tasks (aguardando aprovação do usuário para iniciar Execute)
- **Dispatched**: none
- **Next**: Aprovação de `tasks.md` pelo usuário, seguida de `validate_tasks.py m14-exploratory-visualizations --execute` e execução sequencial `T1` → `T6`.
