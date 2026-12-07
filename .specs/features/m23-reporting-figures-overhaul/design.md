# Reporting Figures Overhaul (M23) Design

**Spec**: `.specs/features/m23-reporting-figures-overhaul/spec.md`
**Status**: Approved

---

## Architecture Overview

O redesenho do Marco `M23` preserva integralmente o pipeline somente-leitura da Etapa 6 (`CA-E6-01`) e a pureza de runtime (`XCUT-02` / `AD-033`, 100% Python/NumPy + Matplotlib OO). Todas as regras de filtragem, ordenação (`primary_metric` em índice `0`), seleção `Top-N`, inclusão de baseline, cálculo de `competitive_rank`, repulsão de rótulos e detecção de outliers (Tukey IQR) executam na camada testável de especificações (`reporting/loader.py` e `reporting/figures.py`) antes da renderização em `_draw_matplotlib_figure`. Um único orquestrador (`build_all_report_figures`) substitui os loops duplicados em `pipeline.py`, `cli/cmd_report.py` e `reporting/packaging.py`.

```mermaid
flowchart TD
    DISK["Artefatos Etapas 1–5 (somente-leitura)"] --> LOADER["reporting/loader.py\nload_experiment_artifacts_readonly\n+ leader_oof_predictions"]
    LOADER --> SEL["select_report_content\n(FULL_LAB fix + primary_metric em índice 0)"]
    SEL --> ORCH["reporting/figures.py\nbuild_all_report_figures"]
    ORCH --> SPEC_D["Família D: Horizontal Top-N + Heatmap\n+ Dumbbell Treino vs. Validação"]
    ORCH --> SPEC_E["Família E: Forest Plot Top-N\n(competitive_rank + p_adj)"]
    ORCH --> SPEC_F["Família F: Pareto Fronteira + Zoom"]
    ORCH --> SPEC_OOF["Líder OOF: Regressão 1:1 / Confusão"]
    ORCH --> OMIT["OMITTED_NO_DATA (sem placeholders)"]
    SPEC_D & SPEC_E & SPEC_F & SPEC_OOF --> RENDER["render_figure\n(mpl.rc_context Okabe-Ito, constrained, plt.close)"]
    RENDER & OMIT --> OUT["pipeline.py / cmd_report.py / packaging.py"]
```

---

## Code Reuse Analysis

### Existing Components to Leverage

| Component | Location | How to Use |
| --- | --- | --- |
| `MetricDirection` / `get_metric_spec` | `src/experimental_ml/metrics/registry.py` | Resolver direção de otimização (`MAXIMIZE` vs. `MINIMIZE`) para ordenação de ranking e `competitive_rank`. |
| `load_oof_predictions` / `read_json` | `src/experimental_ml/core/storage.py` | Carregar `runs/oof/oof_{model_id}__{scenario_id}.json` em modo somente-leitura no `loader.py`. |
| `_ensure_png_300dpi_phys` | `src/experimental_ml/reporting/figures.py` | Preservar chunk `pHYs` a 300 DPI em todos os PNGs renderizados. |
| `_norm_ppf_approx` | `src/experimental_ml/reporting/figures.py` | Reutilizar aproximação racional de Acklam no Q-Q Plot de resíduos OOF. |
| `_prepare_redundancy_heatmap_data` | `src/experimental_ml/features/visualization.py` | Estender com ordenação por redundância média e corte `top_n=30`. |

### Integration Points

| System | Integration Method |
| --- | --- |
| `reporting/packaging.py` | Substituir loop por `_FIGURE_FAMILIES` pela chamada a `build_all_report_figures` e gravar entradas `OMITTED_NO_DATA` no manifesto de proveniência. |
| `pipeline.py` (`run_experiment`) | Usar `build_all_report_figures` para gerar PNGs multi-métrica, Dumbbell e líder OOF e embutir em `report.md` / `report.html`. |
| `cli/cmd_report.py` (`handle_report_generate`) | Usar `build_all_report_figures` mantendo paridade com `run_experiment` e `build_reproducibility_package`. |

---

## Components

### 1. Domain Types (`src/experimental_ml/reporting/types.py`)

- **Purpose**: Estender contratos imutáveis para os novos tipos de gráficos e metadados de layout/OOF sem quebrar retrocompatibilidade.
- **Interfaces**:
  - `PlotType`: adicionar `HORIZONTAL_RANKING`, `FOREST_CI`, `DUMBBELL_TRAIN_VAL`, `CONFUSION_MATRIX`.
  - `PlotSeries`: adicionar campos opcionais `annotations: tuple[str, ...] = ()`, `is_baseline: tuple[bool, ...] = ()`, `x_err: tuple[float, ...] | None = None`.
  - `PlotSpecification`: adicionar campo opcional `metadata: Mapping[str, Any] = field(default_factory=dict)` (congelado via `MappingProxyType`).
  - `LoadedExperimentData`: adicionar campo opcional `leader_oof_predictions: Mapping[str, Any] | None = None`.

### 2. Read-Only Loader & Selection (`src/experimental_ml/reporting/loader.py`)

- **Purpose**: Carregar OOF do líder em modo somente-leitura e corrigir seleção de conteúdo e ordenação de métricas.
- **Interfaces**:
  - `load_experiment_artifacts_readonly(experiment_dir) -> LoadedExperimentData`
  - `select_report_content(loaded_data, selection) -> ReportContentSelection` (respeita filtros em `FULL_LAB`; garante `primary_metric` no índice `0`).

### 3. Scientific Figures Engine (`src/experimental_ml/reporting/figures.py`)

- **Purpose**: Construir especificações legíveis em alta cardinalidade e renderizá-las sob tema unificado Okabe-Ito.
- **Interfaces**:
  - `build_figure_spec(family, loaded_data, selection=None, metric_name=None, *, top_n=15, auto_zoom_outliers=True) -> PlotSpecification | None`
  - `build_family_d_heatmap_spec(loaded_data, selection=None, metric_name=None) -> PlotSpecification | None`
  - `build_train_val_dumbbell_spec(loaded_data, selection=None, metric_name=None, *, top_n=15) -> PlotSpecification | None`
  - `build_leader_oof_figure_spec(loaded_data, selection=None) -> PlotSpecification | None`
  - `build_all_report_figures(loaded_data, selection=None, *, top_n=15, auto_zoom_outliers=True) -> tuple[tuple[PlotSpecification, ...], tuple[dict[str, Any], ...]]`
  - `render_figure(plot_spec, fmt="svg") -> bytes`
  - `render_residuals_diagnostic_figure(oof_diagnostics, fmt="png") -> bytes`

### 4. Stage 2 Redundancy Heatmap (`src/experimental_ml/features/visualization.py`)

- **Purpose**: Garantir legibilidade da matriz de redundância para $p > 30$ preditores.
- **Interfaces**:
  - `render_exploratory_redundancy_heatmap(report, fmt="png", *, top_n=30) -> bytes`

---

## Error Handling Strategy

| Error Scenario | Handling | User Impact |
| --- | --- | --- |
| `top_n < 1` | Levantar `ConfigurationError` | Mensagem clara antes de qualquer alocação gráfica |
| Família/métrica sem dados finitos | `build_*_spec` retorna `None`; orquestrador registra `OMITTED_NO_DATA` | Nenhum gráfico *placeholder* emitido; omissão documentada no manifesto |
| OOF do líder ausente em disco | `leader_oof_predictions = None`; figura omitida com `OMITTED_NO_DATA` | Relatório completo gerado sem falha |
| `lilliefors_p` NaN ou `preferred_family` ausente | Omitir o segmento ausente do título | Título limpo sem `nan` ou `N/A` |

---

## Risks & Concerns

| Concern | Location (file:line) | Impact | Mitigation |
| --- | --- | --- | --- |
| `test_m11_1_train_test_e2e.py` e `test_reporting_figures.py` verificam série `(Treino)` dentro de `fig_family_d` | `tests/integration/reporting/test_m11_1_train_test_e2e.py:78` | Quebra de asserção legada ao separar o Dumbbell (`FIG-07`) | Atualizar esses dois testes em `T8` para validar `build_train_val_dumbbell_spec` e `fig_family_d_train_val` |
| `test_m10_reporting_e2e.py` exige `fig_family_d.png` | `tests/integration/reporting/test_m10_reporting_e2e.py:63` | Quebra se o arquivo da métrica primária mudar de nome | Manter `fig_family_d` / `fig_family_e` para a métrica primária (`index 0`) e usar sufixo `_{metric}` para métricas secundárias |
| `layout="constrained"` + `bbox_inches="tight"` no Matplotlib com figuras grandes | `src/experimental_ml/reporting/figures.py:414` | Warnings de layout ou figuras muito altas | Dimensionar `figsize` proporcionalmente a `n_items` com teto controlado e usar `mpl.rc_context` |
| Importação acidental de `scipy` | `src/experimental_ml/` | Violação de `XCUT-02` | Implementação 100% NumPy (Tukey IQR, repulsão de rótulos, matriz de confusão, hexbin Matplotlib) verificada por `test_mvp_audit_invariants.py` |

---

## Tech Decisions

| Decision | Choice | Rationale |
| --- | --- | --- |
| Repulsão de rótulos na Fronteira de Pareto (`\|P\| <= 8`) | Algoritmo iterativo determinístico em NumPy puro no espaço normalizado `[0, 1]^2` | Zero dependência externa (`adjustText`/`scipy`), determinístico e suficiente para até 8 rótulos |
| Regra de `auto_zoom_outliers=True` | Cercas de Tukey (`Q1 - 3*IQR`, `Q3 + 3*IQR`) com guarda para `IQR == 0` | Robusto a 1 ou mais baselines extremos ($100\times$ piores) sem recortar conjuntos bem distribuídos |
| Supressão de texto em heatmaps | `n_rows * n_cols > 120` | Unifica o critério da Família D e da Etapa 2 (`p > 30` cortado para `top_n=30`) |
