# Reporting Figures Overhaul (M23) Specification

**Approved**: 2026-12-07 - user: "aprovado "

## Problem Statement

A camada de visualização da Etapa 6 (`reporting/figures.py`, `reporting/loader.py`, `reporting/packaging.py`, `reporting/report.py`, `pipeline.py`, `cli/cmd_report.py`) e o heatmap de redundância da Etapa 2 (`features/visualization.py`) apresentam bugs de filtragem (`ReportContentSelection` ignorado em `FULL_LAB` e na Família F), títulos corrompidos com `NaN`/`N/A`, gráficos *placeholder* (`total_configs`), omissão de métricas secundárias e perda severa de legibilidade em experimentos de alta cardinalidade ($\ge 56$ configurações, nomes $> 40$ caracteres, baselines extremos e $p > 30$ preditores). O Marco `M23` (`SPEC-REPORTING-FIGURES-OVERHAUL`) corrige esses defeitos, redesenha as famílias visuais para legibilidade em escala real e adiciona diagnósticos visuais essenciais em modo estritamente somente-leitura (`CA-E6-01`, `XCUT-02`).

## Goals

- [ ] Corrigir 100% dos bugs de filtragem (`FULL_LAB`, `ARTICLE_COMPACT`, `CUSTOM`, Família F), ordenação multi-métrica (`primary_metric` no índice `0`), placeholders (`OMITTED_NO_DATA`) e títulos com `NaN`/`N/A` (`FIG-01`–`FIG-03`).
- [ ] Garantir legibilidade sem sobreposição textual em experimentos de alta cardinalidade ($\ge 56$ configurações, nomes $> 40$ caracteres, baseline extremo e $p > 30$ na Etapa 2) nas Famílias D, E, F e Heatmap de Redundância (`FIG-04`–`FIG-06`, `FIG-09`).
- [ ] Adicionar diagnóstico visual *Dumbbell* Treino vs. Validação (`collect_train_metrics=True`) e diagnóstico automático do líder OOF (Predito vs. Observado $1:1$ em regressão; Matriz de Confusão OOF em classificação) em modo somente-leitura (`FIG-07`–`FIG-08`).
- [ ] Padronizar tema científico unificado via `mpl.rc_context` (Okabe-Ito, `layout='constrained'`, `plt.close(fig)`, zero strings técnicas cruas, zero legendas redundantes, mitigação de *overplotting* para $n > 1.000$) mantendo `XCUT-02` (zero `scipy`) e `RNF02`/`AD-012` (`FIG-09`).

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
| --- | --- |
| Curvas ROC/PR e Calibração OOF em classificação | Alocado à Onda 2 (`ROADMAP_EVOLUCAO.md §3`, item 10). |
| Boxplot / Strip Plot inter-fold do Top-N | Alocado à Onda 2 (`ROADMAP_EVOLUCAO.md §3`, item 10). |
| Gráfico separado Desempenho × `fit_time_s` quando Pareto usar duas métricas preditivas | Alocado à Onda 2 (`ROADMAP_EVOLUCAO.md §3`, item 10). |
| Alterações de treinamento, retreinamento de modelos ou escrita nas pastas das Etapas 1–5 | Violaria `CA-E6-01` (Etapa 6 estritamente somente-leitura). |
| Uso de `scipy`, `seaborn` ou `adjustText` | Violaria `XCUT-02` e `AD-033` (100% Python/NumPy + Matplotlib OO). |
| Fixtures ou exemplos acoplados a domínio externo | Violaria `RNF02` e `AD-012` (testes exclusivamente com dados sintéticos). |

---

## Assumptions & Open Questions

Every ambiguity is resolved or recorded here - nothing is left silently unclear.

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Comportamento de `build_figure_spec` quando a família não possui dados plotáveis (ex.: A, B, C ou G sem diagnósticos numéricos) | Retornar `None` (em vez de gerar gráfico *placeholder* `total_configs`); `packaging.py` registra entrada com status `OMITTED_NO_DATA` no manifesto de proveniência | Elimina *placeholders* na origem (`FIG-03`) e permite que `pipeline.py`, `cmd_report.py` e `packaging.py` omitam arquivos vazios de forma determinística | y |
| Nomenclatura de arquivos multi-métrica para retrocompatibilidade | Métrica primária mantém `fig_family_d` / `fig_family_e`; métricas secundárias usam `fig_family_d_{metric}` / `fig_family_e_{metric}`; figuras complementares usam `fig_family_d_heatmap_{metric}`, `fig_family_d_train_val_{metric}` e `fig_leader_oof_diagnostic` | Preserva retrocompatibilidade com testes existentes (`test_m10_reporting_e2e.py`) e mantém rastreabilidade clara no relatório e manifesto | y |
| Separação do *Dumbbell* Treino vs. Validação em relação ao Ranking Horizontal da Família D | Ranking Horizontal (`fig_family_d`) exibe apenas validação (com marcador de holdout se existir); quando `collect_train_metrics=True`, gera figura dedicada *Dumbbell* (`fig_family_d_train_val`) e atualiza asserções legadas de `test_m11_1_train_test_e2e.py` e `test_reporting_figures.py` | Evita barras agrupadas poluídas em alta cardinalidade (`FIG-04`, `FIG-07`) | y |
| Carregamento somente-leitura do OOF do líder para `FIG-08` | `load_experiment_artifacts_readonly` carrega opcionalmente `runs/oof/oof_{model_id}__{scenario_id}.json` para o `observed_leader` (quando o arquivo existir em disco), armazenando em `LoadedExperimentData.leader_oof_predictions` | Cumpre `CA-E6-01` sem exigir retreinamento nem carregar OOF de todas as configurações em memória | y |
| Identificação de baseline na Família D (`top_n=15`) | Identificar baselines via `models_catalog` (`is_baseline` / `role == "baseline"` / `estimator_factory` contendo `DUMMY_BASELINE`) ou heurística de prefixo/substring `"dummy"` / `"baseline"` no `model_id`, garantindo inclusão abaixo de linha divisória se fora do Top-N | Garante referência visual de baseline mesmo quando `models_catalog` for omitido em fixtures parciais | y |
| Dimensão: Input validation & bounds | `top_n >= 1` validado com `ConfigurationError`; valores `NaN`/`Inf` filtrados antes de plotar; matriz vazia ou sem pontos finitos retorna `None` / `OMITTED_NO_DATA` | Previne falhas de renderização Matplotlib e mantém `ADR-005` | y |
| Dimensão: Failure / partial-failure states | Ausência de `runs/oof/` ou de `aggregated_train_metrics` ou de `pareto` omite apenas a figura dependente (`OMITTED_NO_DATA`), sem interromper a geração do relatório nem das demais figuras | Garante degradação segura em experimentos parciais | y |
| Dimensão: Idempotency / retry / duplicate handling | Renderização determinística (`svg.hashsalt`, `metadata={"Date": None}`, escrita atômica em `cmd_report.py`/`packaging.py`, ordem determinística de séries e desempate lexicográfico) | Reexecuções sobre os mesmos artefatos produzem bytes reprodutíveis | y |
| Dimensão: Concurrency / ordering | `primary_metric` sempre no índice `0` de `sel.metric_ids`, demais métricas em ordem lexicográfica; `mpl.rc_context` isola estado visual por figura sem mutar estado global | Evita vazamento de estilo entre figuras ou testes paralelos | y |
| Dimensão: Auth boundaries, data lifecycle, external-dependency failure, state-transition integrity | N/A because Stage 6 reporting é processamento local, determinístico, offline e estritamente somente-leitura (`CA-E6-01`), sem rede, autenticação, expiração ou mutação de estado de experimento | Escopo restrito a renderização local offline | y |

**Open questions:** none - all resolved or logged above (required before the spec is confirmed).

---

## User Stories

### P1: Correção de Filtros, Multi-Métrica, Zero Placeholders e Sanitização (`FIG-01`–`FIG-03`) ⭐ MVP

**User Story**: As a researcher, I want `ReportContentSelection` filters respected across all audiences and families, `primary_metric` ordered first with automatic multi-metric figures, no placeholder charts, and clean diagnostic titles, so that reports accurately reflect my selected subset and all evaluated metrics.

**Why P1**: Corrige bugs funcionais diretos que invalidam filtros do usuário, escondem métricas secundárias e poluem relatórios com gráficos vazios ou `NaN`/`N/A`.

**Acceptance Criteria** (each line is one EARS pattern):

1. WHEN `select_report_content` is called with `audience=ReportAudience.FULL_LAB` and non-empty `families`, `model_ids`, `scenario_ids`, or `metric_ids` THEN the system SHALL filter the returned `ReportContentSelection` to the intersection of requested items and available experiment items instead of ignoring the filters (`FIG-01`).
2. WHEN `build_figure_spec` builds Family F (`ReportFamily.F_STABILITY_COST_PARETO`) with `loaded_data.statistics.pareto` present and a `selection` restricting `model_ids` or `scenario_ids` THEN the system SHALL include only Pareto frontier and dominated points whose `(model_id, scenario_id)` match the resolved selection (`FIG-01`).
3. WHEN `select_report_content` resolves `metric_ids` and `loaded_data.statistics.conclusion.primary_metric` is present among the selected metrics THEN the system SHALL place `primary_metric` at index `0` of `metric_ids` followed by remaining metrics in lexicographical order (`FIG-02`).
4. WHEN `run_experiment`, `expml report generate`, or `build_reproducibility_package` generates figures for an experiment with multiple selected metrics THEN the system SHALL generate and embed figures for every selected metric in Family D (and Family E when pairwise comparisons exist for that metric), starting with `primary_metric` (`FIG-02`).
5. IF a requested figure family or diagnostic has no valid finite data to plot (including Families A, B, C, or G without numeric diagnostics) THEN `build_figure_spec` SHALL return `None` without emitting a `total_configs` placeholder chart and `build_reproducibility_package` SHALL record an entry with status `"OMITTED_NO_DATA"` in the provenance manifest (`FIG-03`).
6. IF `lilliefors_p` is non-finite (`NaN`/`None`) or `preferred_family` is missing (`None`/`""`/`"N/A"`) in `render_residuals_diagnostic_figure` THEN the system SHALL omit the absent statistic from the figure title so that neither `"nan"` nor `"N/A"` appears in the rendered title (`FIG-03`).

**Independent Test**: Executar `select_report_content` com `FULL_LAB` filtrado, gerar figuras multi-métrica em `build_reproducibility_package` e renderizar resíduos sem `lilliefors_p`/`preferred_family`, verificando filtragem exata, índice `0` == `primary_metric`, ausência de `total_configs` com `OMITTED_NO_DATA` no manifesto e ausência de `nan`/`N/A` no título SVG.

---

### P1: Legibilidade em Alta Cardinalidade nas Famílias D, E e F (`FIG-04`–`FIG-06`) ⭐ MVP

**User Story**: As a researcher running benchmarks with 50+ configurations, long names, and extreme baselines, I want horizontal Top-N rankings, a Model × Scenario heatmap, a competitive horizontal Forest Plot, and an uncluttered Pareto frontier with automatic outlier zoom, so that every figure remains readable without overlapping labels.

**Why P1**: Benchmarks reais do framework possuem dezenas de configurações e baselines com erro ordens de grandeza acima dos modelos competitivos, tornando gráficos verticais e anotações indiscriminadas ilegíveis.

**Acceptance Criteria** (each line is one EARS pattern):

1. WHEN `build_figure_spec` builds Family D (`ReportFamily.D_PREDICTIVE_PERFORMANCE`) THEN the system SHALL produce a horizontal ranking ordered by the metric's optimization direction (`MAXIMIZE` descending, `MINIMIZE` ascending), capped at `top_n=15` (configurable) with long labels truncated cleanly, `média ± dp` annotations, and any baseline configuration outside Top-N appended below a visual separator (`FIG-04`).
2. WHEN Family D has at least 2 distinct models and at least 2 distinct scenarios THEN the system SHALL automatically generate a `Modelo × Cenário` heatmap figure for each selected metric and suppress numeric cell text annotations whenever `n_rows * n_cols > 120` (`FIG-04`).
3. WHEN `build_figure_spec` builds Family E (`ReportFamily.E_STATISTICAL_COMPARISONS`) THEN the system SHALL produce a horizontal Forest Plot ordered by `competitive_rank` (prioritizing comparisons involving top-ranked configurations), capped at `top_n=15` (configurable), displaying the reference line at $\Delta = 0$ and annotating `p_adj` on each comparison (`FIG-05`).
4. WHEN Family F (`ReportFamily.F_STABILITY_COST_PARETO`) is rendered THEN the system SHALL label exclusively points on the Pareto frontier (`|P| <= 8` using pure-NumPy label repulsion offsets; `|P| > 8` using numbered frontier markers with a compact legend) and SHALL NOT annotate dominated points (`FIG-06`).
5. WHERE `auto_zoom_outliers=True` (default) in Family F, WHEN extreme outlier points compress the competitive region beyond an IQR/Tukey fence threshold THEN the system SHALL zoom the axis limits onto the competitive region and annotate the count of clipped/outside outlier configurations in the figure (`FIG-06`).

**Independent Test**: Executar fixture sintética de estresse com $\ge 56$ configurações (8 modelos × 7 cenários), nomes $> 40$ caracteres e 1 baseline extremo ($100\times$ pior), renderizando Famílias D, E e F em SVG/PNG/PDF e verificando `top_n`, inclusão do baseline, heatmap com supressão condicional, Forest Plot horizontal com `p_adj`, rótulos exclusivos na fronteira e zoom anotado.

---

### P1: Diagnósticos Visuais Essenciais — Dumbbell Treino vs. Validação e Líder OOF (`FIG-07`–`FIG-08`) ⭐ MVP

**User Story**: As a researcher, I want a dedicated Train vs. Validation Dumbbell plot when `collect_train_metrics=True` and an automatic OOF diagnostic plot of the observed leader (Predicted vs. Observed in regression; Confusion Matrix in classification) built read-only from persisted artifacts, so that I can diagnose overfitting and error structure without retraining models.

**Why P1**: Fornece os dois diagnósticos científicos essenciais para inspecionar viés/variância e estrutura de erro do líder diretamente no relatório da Etapa 6.

**Acceptance Criteria** (each line is one EARS pattern):

1. WHERE `aggregated_train_metrics` contains valid finite values for a selected metric (`collect_train_metrics=True`), WHEN Stage 6 figures are built THEN the system SHALL generate and embed a dedicated horizontal Dumbbell plot comparing Train vs. Validation (sorted by validation rank, capped at `top_n=15`) showing the generalization gap per configuration (`FIG-07`).
2. WHEN `load_experiment_artifacts_readonly` loads an experiment whose `observed_leader` has a persisted OOF file at `runs/oof/oof_{model_id}__{scenario_id}.json` THEN the system SHALL load it strictly read-only (`CA-E6-01`) into `LoadedExperimentData` without mutating disk or retraining any model (`FIG-08`).
3. WHEN the loaded leader OOF record has `task_type == TaskType.REGRESSION` THEN the system SHALL automatically generate and embed a symmetric $1:1$ Predicted vs. Observed diagnostic figure with identity line $y = x$, plotting `y_std` error bars when available and finite for $n \le 1.000$ and switching to `hexbin` density rendering when $n > 1.000$ (`FIG-08`).
4. WHEN the loaded leader OOF record has `task_type == TaskType.CLASSIFICATION` THEN the system SHALL automatically generate and embed an OOF Confusion Matrix heatmap computed in pure NumPy displaying both counts and row-normalized percentages per true class (`FIG-08`).

**Independent Test**: Executar experimentos sintéticos E2E (regressão com `collect_train_metrics=True`, regressão com $n > 1.000$ e classificação multiclasse), verificando a geração e embutimento do *Dumbbell* e do diagnóstico do líder OOF em `report.md`, `report.html` e pacote de reprodutibilidade sem qualquer escrita em `runs/` ou `statistics/`.

---

### P1: Tema Científico Unificado, Overplotting e Heatmap da Etapa 2 (`FIG-09`) ⭐ MVP

**User Story**: As a researcher, I want all Stage 6 figures and Stage 2 redundancy heatmaps to share a colorblind-safe Okabe-Ito theme with constrained layout, clean Portuguese labels without raw internal tokens, no redundant legends, overplotting mitigation for large $n$, and `top_n` capping for $p > 30$ features, so that every exported figure is publication-ready.

**Why P1**: Uniformiza acessibilidade, clareza tipográfica e desempenho visual em todas as figuras da Etapa 6 e no heatmap de redundância da Etapa 2.

**Acceptance Criteria** (each line is one EARS pattern):

1. The system SHALL apply a unified Matplotlib theme via `mpl.rc_context` using the Okabe-Ito colorblind-safe palette, `layout="constrained"`, and guaranteed `plt.close(fig)` cleanup in every Stage 6 renderer without mutating global `plt.rcParams` (`FIG-09`).
2. The system SHALL format all titles, subtitles, axis labels, and legends in clean Portuguese without exposing raw internal enum/token strings (`DEV_CV`, `FINAL_HOLDOUT`, `A_DATA_CHARACTERIZATION`, `total_configs`) and SHALL omit redundant single-series legends when the title/axis already identifies the series (`FIG-09`).
3. WHEN a scatter-based diagnostic plot (including `render_residuals_diagnostic_figure` and regression OOF parity) has $n > 1.000$ finite points THEN the system SHALL mitigate overplotting automatically using `hexbin` (or adaptive alpha + deterministic subsampling in Q-Q plots) in pure NumPy + Matplotlib (`FIG-09`).
4. WHEN `render_exploratory_redundancy_heatmap` in `features/visualization.py` receives a redundancy matrix with $p > 30$ predictors (default `top_n=30`, configurable) THEN the system SHALL cap the plotted matrix to the `top_n` most redundant/relevant predictors, suppress per-cell text when `n_rows * n_cols > 120`, and indicate the truncation (`Top N de P preditores`) in the subtitle (`FIG-09`).
5. The system SHALL preserve `XCUT-02` (zero `scipy` imports anywhere in `src/experimental_ml/`) and `RNF02`/`AD-012` (100% domain-agnostic synthetic test fixtures) (`FIG-09`).

**Independent Test**: Inspecionar SVG/PNG gerados quanto a paleta Okabe-Ito, ausência de strings cruas e legendas redundantes, testar `render_residuals_diagnostic_figure` com $n = 1.500$, testar `render_exploratory_redundancy_heatmap` com $p = 40$, e rodar auditoria AST `test_mvp_audit_invariants.py`.

---

## Edge Cases

- IF `top_n < 1` is passed to any figure builder or `render_exploratory_redundancy_heatmap` THEN the system SHALL raise `ConfigurationError`.
- IF all configurations for a metric have `MetricStatus.UNDEFINED_NAN` or non-finite values THEN `build_figure_spec` SHALL return `None` and the package manifest SHALL record `OMITTED_NO_DATA`.
- IF `loaded_data.statistics.comparisons.comparisons` has no finite entries for a metric THEN Family E SHALL return `None` and be recorded as `OMITTED_NO_DATA`.
- IF `observed_leader` is `None` or its `runs/oof/oof_*.json` file does not exist THEN the leader OOF diagnostic figure SHALL be omitted cleanly (`OMITTED_NO_DATA` in manifest) without raising an error.
- IF a baseline configuration is already inside `top_n` in Family D THEN the system SHALL highlight it in-place without duplicating it below the separator.
- IF all points in Family F lie on a single value (zero IQR) or have no extreme outliers THEN `auto_zoom_outliers=True` SHALL keep normal padded bounds without clipping any point or emitting a false outlier note.
- IF `n_rows * n_cols <= 120` in Family D heatmap THEN cell values SHALL be annotated with contrast-aware text color; IF `n_rows * n_cols > 120` THEN cell text annotations SHALL be suppressed.

---

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| FIG-01 | P1: Correção de Filtros, Multi-Métrica, Zero Placeholders e Sanitização | Execute | Verified |
| FIG-02 | P1: Correção de Filtros, Multi-Métrica, Zero Placeholders e Sanitização | Execute | Verified |
| FIG-03 | P1: Correção de Filtros, Multi-Métrica, Zero Placeholders e Sanitização | Execute | Verified |
| FIG-04 | P1: Legibilidade em Alta Cardinalidade nas Famílias D, E e F | Execute | Verified |
| FIG-05 | P1: Legibilidade em Alta Cardinalidade nas Famílias D, E e F | Execute | Verified |
| FIG-06 | P1: Legibilidade em Alta Cardinalidade nas Famílias D, E e F | Execute | Verified |
| FIG-07 | P1: Diagnósticos Visuais Essenciais — Dumbbell Treino vs. Validação e Líder OOF | Execute | Verified |
| FIG-08 | P1: Diagnósticos Visuais Essenciais — Dumbbell Treino vs. Validação e Líder OOF | Execute | Verified |
| FIG-09 | P1: Tema Científico Unificado, Overplotting e Heatmap da Etapa 2 | Execute | Verified |

**Coverage:** 9 total, 9 mapped to tasks (T1–T10), 0 unmapped ✅

---

## Sources

- `docs/engenharia_software/ROADMAP_EVOLUCAO.md` (§2.3 — Marco `M23` / `SPEC-REPORTING-FIGURES-OVERHAUL`, commit `342f598`)
- `docs/engenharia_software/ESPECIFICACAO_REQUISITOS.md` (`RF6.1`, `RF6.2`, `RF6.3`, `RF2.1`, `RNF02`, `CA-E6-01`, `XCUT-02`)
- `docs/engenharia_software/ARQUITETURA_E_CONTRATOS.md` (`reporting/`, `features/visualization.py`)
- `.specs/STATE.md` (`AD-012`, `AD-033`, `AD-036`, `AD-038`, `AD-041`)

---

## Success Criteria

- [ ] `C1`: Filtros `FULL_LAB`/`ARTICLE_COMPACT`/`CUSTOM` e Família F respeitados 100%, e geração multi-métrica automática com `primary_metric` em índice `0`.
- [ ] `C2`: Zero gráficos *placeholder* (`OMITTED_NO_DATA` registrado no manifesto) e zero `nan`/`N/A` nos títulos de `render_residuals_diagnostic_figure`.
- [ ] `C3`: Teste de estresse ($\ge 56$ configurações, nomes $> 40$ chars, baseline extremo e $p > 30$ na Etapa 2) aprovado em SVG, PNG (300 DPI) e PDF com legibilidade verificada.
- [ ] `C4`: *Dumbbell* Treino vs. Validação (`collect_train_metrics=True`) e diagnóstico do líder OOF (regressão $1:1$ com `y_std`/`hexbin` e classificação Matriz de Confusão) gerados e embutidos em modo somente-leitura (`CA-E6-01`).
- [ ] `C5`: Tema unificado `mpl.rc_context` (Okabe-Ito, `layout='constrained'`, `plt.close(fig)`), zero legendas redundantes, zero strings técnicas cruas e `XCUT-02` (zero `scipy`) preservado.
