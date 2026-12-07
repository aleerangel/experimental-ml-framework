# Reporting Figures Overhaul (M23) Tasks

## Execution Protocol (MANDATORY -- do not skip)

Implement these tasks with the `tlc-spec-driven` skill: **activate it by name and follow its Execute flow and Critical Rules.** Do not search for skill files by filesystem path. The skill is the source of truth for the full flow (per-task cycle, sub-agent delegation, the walk, check_proofs, the Verifier and the screens sub-agent).

**If the skill cannot be activated, STOP and tell the user - do not proceed without it.**

---

**Design**: `.specs/features/m23-reporting-figures-overhaul/design.md`
**Status**: Done
**Approved**: 2026-12-07 - user: "um subagente pra cada uma das 3 fases"
**Build**: `.venv/bin/pytest -q`
**Run m23_e2e**: `.venv/bin/pytest tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py tests/integration/test_mvp_audit_invariants.py -v`

---

## Test Coverage Matrix

> Generated from codebase, project guidelines, and spec - confirm before Execute. Guidelines found: `docs/engenharia_software/PROCESSO_DE_ACEITE_DE_MARCOS.md`, `GEMINI.md`, existing `tests/unit/reporting/` and `tests/integration/reporting/`.

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| --- | --- | --- | --- | --- |
| Reporting Types & Loader | unit | All branches; `FULL_LAB` filtering, `primary_metric` ordering, read-only leader OOF loading | `tests/unit/reporting/test_reporting_figures.py` | `.venv/bin/pytest tests/unit/reporting/test_reporting_figures.py -q` |
| Figures Engine (`reporting/figures.py`) | unit | 1:1 to `FIG-01`–`FIG-09` ACs + all edge cases (SVG/PNG/PDF, `top_n`, Pareto repulsion/zoom, Dumbbell, OOF, theme) | `tests/unit/reporting/test_reporting_figures.py` | `.venv/bin/pytest tests/unit/reporting/test_reporting_figures.py -q` |
| Stage 2 Visualization (`features/visualization.py`) | unit | `top_n=30` cap for $p > 30$, `n_rows * n_cols > 120` text suppression, `top_n < 1` error | `tests/unit/features/test_exploratory_visualization.py` | `.venv/bin/pytest tests/unit/features/test_exploratory_visualization.py -q` |
| Packaging, Pipeline & CLI (`packaging.py`, `pipeline.py`, `cmd_report.py`) | integration | Multi-metric generation/embedding, `OMITTED_NO_DATA` manifest, stress test ≥ 56 configs, `XCUT-02` AST | `tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py` | `.venv/bin/pytest tests/integration/reporting/ -q` |

## Gate Check Commands

> Generated from codebase - confirm before Execute.

| Gate Level | When to Use | Command |
| --- | --- | --- |
| Quick | After unit-only tasks | `.venv/bin/pytest tests/unit/reporting/test_reporting_figures.py tests/unit/features/test_exploratory_visualization.py -q` |
| Full | After integration/e2e tasks | `.venv/bin/pytest tests/unit/reporting/ tests/integration/reporting/ tests/integration/test_mvp_audit_invariants.py -q` |
| Build | After phase completion and final validation | `.venv/bin/pytest -q` |

---

## Execution Plan

Phases are ordered and run sequentially - each phase completes before the next begins, and tasks within a phase execute in order.

### Phase 1: Contracts & Read-Only Loader

```
T1 → T2
```

### Phase 2: Scientific Figures Engine & Stage 2 Heatmap

```
T2 → T3 → T4 → T5 → T6
```

### Phase 3: Multi-Metric Integration, Packaging & Stress Validation

```
T6 → T7 → T8 → T9 → T10
```

---

## Task Breakdown

### T1: Estender contratos imutáveis em `reporting/types.py`

**What**: Adicionar novos valores de `PlotType` (`HORIZONTAL_RANKING`, `FOREST_CI`, `DUMBBELL_TRAIN_VAL`, `CONFUSION_MATRIX`), campos opcionais em `PlotSeries` (`annotations`, `is_baseline`, `x_err`), `PlotSpecification.metadata` e `LoadedExperimentData.leader_oof_predictions`.
**Where**: `src/experimental_ml/reporting/types.py`
**Depends on**: None
**Reuses**: `MappingProxyType` pattern em `LoadedExperimentData`
**Requirement**: `FIG-04`, `FIG-05`, `FIG-07`, `FIG-08`

**Done when**:
- [x] Novos enums e campos opcionais congelados adicionados mantendo 100% retrocompatibilidade
- [x] Testes unitários validando os novos campos adicionados em `tests/unit/reporting/test_reporting_figures.py`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/reporting/test_reporting_figures.py tests/unit/features/test_exploratory_visualization.py -q`

**Tests**: unit
**Gate**: quick

---

### T2: Corrigir filtros `FULL_LAB`, `primary_metric` em índice `0` e leitura OOF do líder em `reporting/loader.py`

**What**: Corrigir `select_report_content` para respeitar filtros sob `FULL_LAB` e posicionar `primary_metric` no índice `0`, e carregar `runs/oof/oof_{model_id}__{scenario_id}.json` do `observed_leader` em modo somente-leitura em `load_experiment_artifacts_readonly`.
**Where**: `src/experimental_ml/reporting/loader.py`
**Depends on**: T1
**Reuses**: `_read_optional_json` em `reporting/loader.py`
**Requirement**: `FIG-01`, `FIG-02`, `FIG-08`

**Done when**:
- [x] `select_report_content` respeita `families`, `model_ids`, `scenario_ids` e `metric_ids` em `FULL_LAB` e coloca `primary_metric` no índice `0`
- [x] `load_experiment_artifacts_readonly` popula `leader_oof_predictions` sem mutar disco
- [x] Testes unitários para `FIG-01`, `FIG-02` e `FIG-08` (loader) adicionados em `tests/unit/reporting/test_reporting_figures.py`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/reporting/test_reporting_figures.py tests/unit/features/test_exploratory_visualization.py -q`

**Tests**: unit
**Gate**: quick

---

### T3: Implementar tema Okabe-Ito, Família D (Ranking Horizontal + Heatmap) e zero placeholders em `reporting/figures.py`

**What**: Implementar tema unificado `mpl.rc_context` (Okabe-Ito, `layout="constrained"`, `plt.close(fig)`, zero strings cruas, zero legendas redundantes), Ranking Horizontal `Top-N` com baseline e `média ± dp` na Família D, `build_family_d_heatmap_spec` (`n_rows * n_cols > 120`), e retorno `None` (zero `total_configs`) para famílias sem dados.
**Where**: `src/experimental_ml/reporting/figures.py`
**Depends on**: T2
**Reuses**: `_ensure_png_300dpi_phys`, `get_metric_spec`
**Requirement**: `FIG-03`, `FIG-04`, `FIG-09`

**Done when**:
- [x] Família D gera `HORIZONTAL_RANKING` ordenado por direção da métrica (`top_n=15`, baseline abaixo de divisória se fora do Top-N, `média ± dp`)
- [x] `build_family_d_heatmap_spec` gera heatmap `Modelo × Cenário` e suprime texto se `n_rows * n_cols > 120`
- [x] Famílias A/B/C ou G sem dados retornam `None` sem gerar `total_configs`
- [x] Tema `mpl.rc_context` com Okabe-Ito e zero strings cruas aplicado
- [x] Testes unitários cobrindo `FIG-03`, `FIG-04` e `FIG-09` adicionados em `tests/unit/reporting/test_reporting_figures.py`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/reporting/test_reporting_figures.py tests/unit/features/test_exploratory_visualization.py -q`

**Tests**: unit
**Gate**: quick

---

### T4: Implementar Família E (Forest Plot competitivo) e Família F (Pareto + zoom) em `reporting/figures.py`

**What**: Redesenhar Família E como Forest Plot horizontal `Top-N` ordenado por `competitive_rank` com anotação `p_adj`, e Família F com filtragem por `selection`, rótulos exclusivos na fronteira (`|P| <= 8` repulsão em NumPy / `|P| > 8` numerado + legenda) e `auto_zoom_outliers=True` anotado.
**Where**: `src/experimental_ml/reporting/figures.py`
**Depends on**: T3
**Reuses**: `_SCIENTIFIC_THEME_RC` e helpers de `reporting/figures.py`
**Requirement**: `FIG-01`, `FIG-05`, `FIG-06`

**Done when**:
- [x] Família E renderiza `FOREST_CI` horizontal ordenado por `competitive_rank`, limitado a `top_n` e com `p_adj`
- [x] Família F aplica filtros `model_ids`/`scenario_ids`, rotula somente fronteira (`|P| <= 8` e `|P| > 8`) e aplica `auto_zoom_outliers=True` com nota de outliers fora do zoom
- [x] Testes unitários cobrindo `FIG-01` (Família F), `FIG-05` e `FIG-06` adicionados em `tests/unit/reporting/test_reporting_figures.py`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/reporting/test_reporting_figures.py tests/unit/features/test_exploratory_visualization.py -q`

**Tests**: unit
**Gate**: quick

---

### T5: Implementar Dumbbell, Líder OOF, sanitização de resíduos e `build_all_report_figures` em `reporting/figures.py`

**What**: Implementar `build_train_val_dumbbell_spec` (`FIG-07`), `build_leader_oof_figure_spec` (regressão $1:1$ com `y_std`/`hexbin` $n > 1.000$ e classificação Matriz de Confusão, `FIG-08`), sanitização de título + *overplotting* em `render_residuals_diagnostic_figure` (`FIG-03`, `FIG-09`), e orquestrador `build_all_report_figures` exportado em `reporting/__init__.py`.
**Where**: `src/experimental_ml/reporting/figures.py`
**Depends on**: T4
**Reuses**: `_norm_ppf_approx`, `_SCIENTIFIC_THEME_RC`
**Requirement**: `FIG-02`, `FIG-03`, `FIG-07`, `FIG-08`, `FIG-09`

**Done when**:
- [x] `build_train_val_dumbbell_spec` renderiza Dumbbell horizontal Treino vs. Validação
- [x] `build_leader_oof_figure_spec` renderiza regressão $1:1$ (`y_std` / `hexbin` se $n > 1.000$) e classificação (`CONFUSION_MATRIX`)
- [x] `render_residuals_diagnostic_figure` omite `lilliefors_p` NaN e `preferred_family` ausente e mitiga overplotting se $n > 1.000$
- [x] `build_all_report_figures` retorna figuras multi-métrica + entradas `OMITTED_NO_DATA`
- [x] Testes unitários cobrindo `FIG-03`, `FIG-07`, `FIG-08` e `FIG-09` adicionados em `tests/unit/reporting/test_reporting_figures.py`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/reporting/test_reporting_figures.py tests/unit/features/test_exploratory_visualization.py -q`

**Tests**: unit
**Gate**: quick

---

### T6: Adicionar limite `top_n=30` e supressão condicional ao Heatmap de Redundância da Etapa 2

**What**: Atualizar `render_exploratory_redundancy_heatmap` em `features/visualization.py` com parâmetro `top_n: int = 30` (validação `>= 1`), corte dos `top_n` preditores mais redundantes para $p > 30$, supressão de texto se `n_rows * n_cols > 120` e tema `mpl.rc_context` + `layout="constrained"`.
**Where**: `src/experimental_ml/features/visualization.py`
**Depends on**: T5
**Reuses**: `_prepare_redundancy_heatmap_data`, `_fig_to_png_bytes`
**Requirement**: `FIG-09`

**Done when**:
- [x] `render_exploratory_redundancy_heatmap` limita matrizes $p > 30$ a `top_n=30` com subtítulo indicando truncamento e suprime texto quando `n_rows * n_cols > 120`
- [x] `top_n < 1` levanta `ConfigurationError`
- [x] Testes unitários para $p = 40$ e `top_n < 1` adicionados em `tests/unit/features/test_exploratory_visualization.py`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/reporting/test_reporting_figures.py tests/unit/features/test_exploratory_visualization.py -q`

**Tests**: unit
**Gate**: quick

---

### T7: Integrar `build_all_report_figures` e `OMITTED_NO_DATA` em `reporting/packaging.py`

**What**: Atualizar `build_reproducibility_package` para gerar e empacotar todas as figuras multi-métrica/diagnósticas via `build_all_report_figures` e registrar entradas `"OMITTED_NO_DATA"` no manifesto de proveniência sem emitir arquivos *placeholder*.
**Where**: `src/experimental_ml/reporting/packaging.py`
**Depends on**: T6
**Reuses**: `build_all_report_figures`, `render_figure`, `_serialize_provenance`
**Requirement**: `FIG-02`, `FIG-03`, `FIG-07`, `FIG-08`

**Done when**:
- [x] `build_reproducibility_package` exporta SVG/PNG/PDF para todas as métricas selecionadas, Heatmap, Dumbbell e líder OOF
- [x] Famílias sem dados são registradas no manifesto com `status: "OMITTED_NO_DATA"` sem criar arquivos vazios
- [x] Gate check passes: `.venv/bin/pytest tests/unit/reporting/ tests/integration/reporting/ tests/integration/test_mvp_audit_invariants.py -q`

**Tests**: integration
**Gate**: full

---

### T8: Integrar `build_all_report_figures` em `pipeline.py` e atualizar testes `M11.1`

**What**: Substituir o loop de figuras em `run_experiment` (`pipeline.py`) por `build_all_report_figures` para gerar e embutir figuras multi-métrica, Heatmap, Dumbbell e líder OOF em `report.md` e `report.html`, atualizando as asserções legadas de `test_m11_1_train_test_e2e.py`.
**Where**: `src/experimental_ml/pipeline.py`
**Depends on**: T7
**Reuses**: `build_all_report_figures`, `render_figure`, `render_full_report`
**Requirement**: `FIG-02`, `FIG-03`, `FIG-07`, `FIG-08`

**Done when**:
- [x] `run_experiment` gera e embute automaticamente figuras multi-métrica, Heatmap, Dumbbell (`collect_train_metrics=True`) e diagnóstico do líder OOF
- [x] `tests/integration/reporting/test_m11_1_train_test_e2e.py` atualizado para validar o Dumbbell dedicado (`fig_family_d_train_val`)
- [x] Gate check passes: `.venv/bin/pytest tests/unit/reporting/ tests/integration/reporting/ tests/integration/test_mvp_audit_invariants.py -q`

**Tests**: integration
**Gate**: full

---

### T9: Integrar `build_all_report_figures` em `cli/cmd_report.py`

**What**: Substituir o loop de figuras em `handle_report_generate` (`cli/cmd_report.py`) por `build_all_report_figures` garantindo paridade total com `run_experiment` e `build_reproducibility_package` mantendo `CLI-10` (lazy imports).
**Where**: `src/experimental_ml/cli/cmd_report.py`
**Depends on**: T8
**Reuses**: `build_all_report_figures`, `render_figure`
**Requirement**: `FIG-02`, `FIG-03`, `FIG-07`, `FIG-08`

**Done when**:
- [x] `expml report generate` gera e embute figuras multi-métrica, Dumbbell e líder OOF sem placeholders
- [x] Pureza `CLI-10` mantida (imports tardios dentro do handler)
- [x] Gate check passes: `.venv/bin/pytest tests/unit/reporting/ tests/integration/reporting/ tests/integration/test_mvp_audit_invariants.py -q`

**Tests**: integration
**Gate**: full

---

### T10: Criar suíte E2E e de estresse completa do Marco `M23` e validar build total

**What**: Criar `tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py` cobrindo os critérios `C1`–`C5` (filtros `FULL_LAB`/Família F, multi-métrica com `primary_metric` em índice `0`, zero placeholders/`OMITTED_NO_DATA`, zero `nan`/`N/A`, estresse ≥ 56 configs + nomes > 40 chars + baseline extremo + $p > 30$ na Etapa 2 + $n > 1.000$ overplotting, Dumbbell + OOF regressão e classificação somente-leitura, tema Okabe-Ito e `XCUT-02`).
**Where**: `tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py`
**Depends on**: T9
**Reuses**: Fixtures sintéticas de `tests/integration/reporting/` (`RNF02`/`AD-012`)
**Requirement**: `FIG-01`, `FIG-02`, `FIG-03`, `FIG-04`, `FIG-05`, `FIG-06`, `FIG-07`, `FIG-08`, `FIG-09`

**Done when**:
- [x] Todos os testes `test_m23_c1_*` a `test_m23_c5_*` passam
- [x] Gate check passes: `.venv/bin/pytest -q`

**Tests**: integration
**Gate**: build

---

## Checks

**C1** - Filtros `FULL_LAB`/`CUSTOM` e Família F respeitados, e geração multi-métrica automática com `primary_metric` no índice `0` (`FIG-01`, `FIG-02`)
Proof: run m23_e2e | test_m23_c1_filters_and_multimetric_primary_first PASSED

**C2** - Zero gráficos *placeholder* (`OMITTED_NO_DATA` no manifesto) e zero `nan`/`N/A` nos títulos de `render_residuals_diagnostic_figure` (`FIG-03`)
Proof: run m23_e2e | test_m23_c2_zero_placeholders_and_sanitized_residuals_title PASSED

**C3** - Teste de estresse ($\ge 56$ configurações, nomes $> 40$ caracteres, baseline extremo e $p > 30$ na Etapa 2) legível em SVG, PNG (300 DPI) e PDF (`FIG-04`, `FIG-05`, `FIG-06`, `FIG-09`)
Proof: run m23_e2e | test_m23_c3_high_cardinality_stress_and_stage2_redundancy PASSED

**C4** - *Dumbbell* Treino vs. Validação (`collect_train_metrics=True`) e diagnóstico do líder OOF (regressão $1:1$ com `y_std`/`hexbin` e classificação Matriz de Confusão) gerados e embutidos em modo somente-leitura (`FIG-07`, `FIG-08`)
Proof: run m23_e2e | test_m23_c4_dumbbell_and_leader_oof_readonly PASSED

**C5** - Tema unificado `mpl.rc_context` (Okabe-Ito, `layout='constrained'`, `plt.close(fig)`), zero legendas redundantes, zero strings técnicas cruas e `XCUT-02` (zero `scipy`) preservado (`FIG-09`)
Proof: run m23_e2e | test_m23_c5_unified_theme_clean_labels_and_xcut02 PASSED

---

## Handoff

- **Feature**: `m23-reporting-figures-overhaul` (`M23`)
- **Phase**: Complete (`T1`–`T10` + Verificação Independente `PASS` após fechamento em `0fa253a` + Aceite `APROVADO`)
- **Settled mid-build**: user: "pode restringir e despachar o verificador independente" (restringir checks `git diff main..HEAD` em `test_m17_zero_src_changes` e `test_m18_constraints_and_state_untouched` às branches `docs/m17-*` e `docs/m18-*`).
- **Dispatched**: Phase 1 (`c8281ff`, `46bf600`), Phase 2 (`35a6a6f`, `27b7bd1`, `8bb8e7e`, `cee7271`), Phase 3 (`15dec37`, `c858d1b`, `cabe78e`, `88628cd`) returned; Verifier (self) at `758ed03` returned (`5 findings`, all closed in `0fa253a`).
- **Closed**: `PASS` — `RESULTS.md`, `PROCESSO_DE_ACEITE_DE_MARCOS.md` (§5) e `STATE.md` atualizados.
- **Next**: Aguardar instrução explícita do desenvolvedor para merge em `main`.
