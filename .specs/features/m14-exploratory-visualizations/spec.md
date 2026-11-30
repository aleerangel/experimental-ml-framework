# Marco M14 — Visualização Exploratória Univariada e Relação com o Alvo (`SPEC-EXP-VIS`) Specification

**Approved**: 2026-11-30 - user: "aprovado"

## Problem Statement

Atualmente, a Etapa 1 (`expml data profile`) emite apenas artefatos JSON (`dataset_descriptor.json`, `dataset_profile.json`), sem visualização gráfica ou relatório legível das distribuições univariadas (`RF1.8`). Na Etapa 2 (`expml features explore`), são gerados apenas os 2 gráficos agregados de associação e redundância, sem gráficos individuais de Relação com o Alvo (`RF2.1` Grupo 2) integrados ao relatório exploratório. O Marco `M14` (`SPEC-EXP-VIS`) resolve ambas as lacunas reutilizando a infraestrutura Matplotlib OO existente (`AD-033`), sem alterar hashes ou contratos JSON e sem criar camada gráfica paralela.

## Goals

- [ ] Entregar visualizações univariadas (`PNG`) e relatórios `.md`/`.html` na Etapa 1 (`RF1.8`) em `expml data profile`, `expml quickrun` e `run_experiment`, preservando `dataset_hash` e `dataset_profile.json`.
- [ ] Entregar visualizações individuais de Relação com o Alvo (`RF2.1` Grupo 2) em `PNG` integradas a `exploratory_features.md`/`.html` em `expml features explore`, `expml quickrun` e `run_experiment`, sem criar `scenarios.json` (`CA-E2-01`).
- [ ] Preservar pureza arquitetural (`XCUT-02`, `AD-033`), startup limpo da CLI (`CLI-10`), supressão de hashes (`CLI-11`) e tratamento seguro de `NaN`, constantes e alta cardinalidade.

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
| --- | --- |
| Camada gráfica paralela fora de `features/visualization.py` | `AD-033` e `test_mvp_audit_invariants.py` restringem `matplotlib` na borda exploratória a `features/visualization.py`. |
| Alteração de `dataset_hash` ou do schema de `dataset_profile.json` | `RF1.8` exige preservação integral do contrato da Etapa 1 (`CA-E1-01`). |
| Criação automática de `configuration/scenarios.json` | `CA-E2-01` proíbe criação automática de cenários na exploração da Etapa 2. |
| Destaque automático de variáveis candidatas a descarte | Alocado para a `Onda 2` conforme `ROADMAP_EVOLUCAO.md` §4.5. |
| Flags CLI de `M11.2` (`--check-ks-drift`, `--analyze-oof-residuals`) | Escopo dedicado do Marco `M13` (`VAL-ENH-008`). |

---

## Assumptions & Open Questions

Every ambiguity is resolved or recorded here - nothing is left silently unclear.

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Ativação na Etapa 1 (`expml data profile`, `quickrun`, `run_experiment`) | Gerar por padrão, com opção `--no-plots` (CLI) / `generate_plots: bool = True` (`run_experiment`) | Alinha Etapa 1 ao comportamento já adotado em `expml features explore`, permitindo desativação explícita quando desejado. | y |
| Limites padrão quando `--columns` e `--all` não são informados | `top_n=10` preditores e limite de `15` categorias em alta cardinalidade | Equilibra legibilidade dos relatórios e custo de renderização em bases largas. | y |
| Inclusão de `target_col` na Etapa 1 (`RF1.8`) | Sempre incluir `target_col` além dos até `top_n` preditores selecionados pela ordem original | Garante que a distribuição do alvo seja sempre inspecionada mesmo em bases com muitas colunas. | y |
| Preditor categórico/booleano com alvo contínuo (Regressão) na Etapa 2 | Boxplot do alvo numérico por categoria, com limite de 15 categorias; sem conversão numérica; se exceder 15 categorias, omitir gráfico e registrar a condição sem agrupar arbitrariamente | Evita gráficos ilegíveis e distorções semânticas de codificação arbitrária ou agrupamento forçado na análise bivariada. | y |
| Preditor categórico/booleano na Etapa 1 (`RF1.8`) acima de 15 categorias | Exibir as top 15 categorias mais frequentes e agrupar o restante em `"Outros"` no gráfico univariado de frequência | Mantém legibilidade do perfil univariado da Etapa 1 conforme `RF1.8` ("limitando categorias exibidas em alta cardinalidade"). | y |
| Localização e nomenclatura dos artefatos da Etapa 1 | `reports/dataset_profile.md`, `reports/dataset_profile.html` e `figures/profile_<col>.png` (respeitando `--output-dir` / `experiment_dir`) | Segue o padrão já consolidado de `reports/` e `figures/` da Etapa 2 (`EXPLR-02..06`). | y |

**Open questions:** none - all resolved or logged above

---

## User Stories

### P1: Visualização e Relatório de Perfil Univariado (Etapa 1 — `RF1.8`) ⭐ MVP

**User Story**: As a researcher, I want `expml data profile`, `expml quickrun`, and `run_experiment` to generate univariate PNG charts and `.md`/`.html` profile reports by default so that I can visually inspect feature and target distributions without mutating data or hashes.

**Why P1**: Entrega o requisito central `RF1.8` na Etapa 1 com paridade entre CLI e API Python.

**Acceptance Criteria** (each line is one EARS pattern):

1. WHEN `expml data profile`, `expml quickrun`, or `run_experiment` executes with plotting enabled THEN the system SHALL generate `reports/dataset_profile.md`, `reports/dataset_profile.html`, and univariate `PNG` charts under `figures/profile_<col>.png` without modifying `dataset_hash` or `dataset_profile.json`.
2. WHERE `--no-plots` is passed to `expml data profile` or `expml quickrun`, or `generate_plots=False` is passed to `run_experiment` THEN the system SHALL skip generating Etapa 1 `PNG` charts and `.md`/`.html` profile reports.
3. WHEN plotting univariate profiles without `--columns` or `--all` THEN the system SHALL always include `target_col` plus up to `top_n` (default `10`) predictors selected in original dataset column order.
4. WHERE `--columns` or `--all` is provided THEN the system SHALL plot the explicitly requested valid columns (or all predictors plus `target_col` for `--all`), and IF an unknown column name is requested THEN the system SHALL raise `ConfigurationError` (exit code `2` on CLI).
5. WHEN plotting a numeric predictor or a `REGRESSION` target THEN the system SHALL render a combined histogram and boxplot figure, and IF the column is constant or contains `NaN` values THEN the system SHALL exclude `NaN` values safely and render a valid annotated figure without crashing.
6. WHEN plotting a categorical/boolean predictor or a classification target THEN the system SHALL render a frequency or class-proportion bar chart, capping categorical predictors at `15` categories plus `"Outros"` when cardinality exceeds `15`.

**Independent Test**: Executar `expml data profile` em CSV misto (numérico, categórico, constante, com `NaN`) e verificar geração de `reports/dataset_profile.{md,html}`, `figures/profile_*.png` e preservação de `dataset_profile.json` e `dataset_hash`.

---

### P1: Gráficos de Relação com o Alvo (Etapa 2 — `RF2.1` Grupo 2) ⭐ MVP

**User Story**: As a researcher, I want `expml features explore`, `expml quickrun`, and `run_experiment` to generate individual predictor-vs-target PNG charts integrated into `exploratory_features.{md,html}` so that I can inspect bivariate relationships while respecting methodological caveats.

**Why P1**: Entrega o requisito `RF2.1` (Grupo 2) e completa o pacote visual exploratório da Onda 1.

**Acceptance Criteria** (each line is one EARS pattern):

1. WHEN `expml features explore`, `expml quickrun`, or `run_experiment` executes exploratory visualization with plotting enabled THEN the system SHALL generate individual `PNG` target-relationship charts under `figures/target_rel_<col>.png` and embed them in `reports/exploratory_features.md` and `reports/exploratory_features.html` without creating `configuration/scenarios.json`.
2. WHEN selecting predictors for Grupo 2 charts without `--columns` or `--all` THEN the system SHALL select up to `top_n` (default `10`) predictors ordered by the `mean_abs` ranking from `ExploratoryFeatureReport`.
3. WHEN task is `REGRESSION` and the predictor is numeric THEN the system SHALL render a scatter plot of predictor versus target, excluding `NaN` pairs safely.
4. WHEN task is `REGRESSION` and the predictor is categorical or boolean THEN the system SHALL render a boxplot of numeric target values per category without converting categories to numbers, and IF category cardinality exceeds `15` THEN the system SHALL omit the chart and record the omission reason in the report without arbitrary grouping.
5. WHEN task is `BINARY_CLASSIFICATION` or `MULTICLASS_CLASSIFICATION` THEN the system SHALL render class-wise boxplots for numeric predictors and class-proportion stacked/grouped bars for categorical/boolean predictors (omitting and recording categorical predictors exceeding `15` categories without numeric conversion or arbitrary grouping).
6. The system SHALL include an explicit methodological notice in `exploratory_features.md` and `exploratory_features.html` stating that visual or conditional association with the target does not equal predictive importance and does not replace multivariate intra-fold evaluation.

**Independent Test**: Executar `expml features explore` em datasets de regressão e classificação (incluindo preditor categórico com >15 categorias) e verificar `figures/target_rel_*.png`, registro da omissão e aviso metodológico em `exploratory_features.{md,html}`.

---

### P2: Pureza Arquitetural e Contratos de CLI (`XCUT-02`, `CLI-10`, `CLI-11`)

**User Story**: As a framework maintainer, I want all Stage 1 and Stage 2 visual rendering to reuse `features/visualization.py` with lazy Matplotlib imports and zero circular dependencies so that `XCUT-02`, `CLI-10`, and `CLI-11` remain unbroken.

**Why P2**: Garante conformidade com a arquitetura em camadas e os testes de invariantes AST do repositório.

**Acceptance Criteria** (each line is one EARS pattern):

1. The system SHALL keep `matplotlib` imports restricted exclusively to `src/experimental_ml/features/visualization.py` and `src/experimental_ml/reporting/figures.py` (`AD-033`, `XCUT-02`), with `data/` never importing `features/` or `matplotlib`.
2. The system SHALL preserve `CLI-10` (no heavy runtime imports at CLI startup) and `CLI-11` (no raw cryptographic hashes printed to `stdout`) across `expml data profile`, `expml features explore`, and `expml quickrun`.

**Independent Test**: Executar a suíte de invariantes AST (`test_mvp_audit_invariants.py`) e testes de CLI verificando ausência de hashes no `stdout` e de imports pesados no startup.

---

## Edge Cases

- IF all values in a numeric column are `NaN` or constant (`min == max`) THEN the system SHALL render an annotated placeholder/constant plot without `ValueError` or `ZeroDivisionError`.
- IF a column name contains characters unsafe for filenames (e.g., `/`, spaces, `:`) THEN the system SHALL sanitize the filename deterministically so `figures/profile_<safe_col>.png` and `figures/target_rel_<safe_col>.png` are valid paths without collisions on standard names.
- IF `--top-n <= 0` is passed to CLI or `top_n <= 0` to Python API THEN the system SHALL raise `ConfigurationError` (exit code `2` on CLI).
- IF both `--columns` and `--all` are passed simultaneously THEN the system SHALL raise `ConfigurationError` (exit code `2` on CLI) to avoid ambiguous selection.

---

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| VIS-01 | P1: Visualização Univariada (Etapa 1 — `RF1.8`) | Execute | Verified |
| VIS-02 | P1: Visualização Univariada (Etapa 1 — `RF1.8`) | Execute | Verified |
| VIS-03 | P1: Visualização Univariada (Etapa 1 — `RF1.8`) | Execute | Verified |
| VIS-04 | P1: Visualização Univariada (Etapa 1 — `RF1.8`) | Execute | Verified |
| VIS-05 | P1: Relação com o Alvo (Etapa 2 — `RF2.1` Grupo 2) | Execute | Verified |
| VIS-06 | P1: Relação com o Alvo (Etapa 2 — `RF2.1` Grupo 2) | Execute | Verified |
| VIS-07 | P1: Relação com o Alvo (Etapa 2 — `RF2.1` Grupo 2) | Execute | Verified |
| VIS-08 | P2: Pureza Arquitetural e CLI (`XCUT-02`, `CLI-10`, `CLI-11`) | Execute | Verified |

**Coverage:** 8 total, 8 mapped to tasks, 0 unmapped

---

## Sources

- `docs/engenharia_software/ESPECIFICACAO_REQUISITOS.md` (`RF1.8`, `RF2.1` Grupo 2, `CA-E1-01`, `CA-E2-01`, `XCUT-02`, `CLI-10`, `CLI-11`)
- `docs/engenharia_software/ROADMAP_EVOLUCAO.md` (§4.4b item 2 — Marco `M14` / `SPEC-EXP-VIS`)
- `.specs/STATE.md` (`AD-033` — Matplotlib OO em `features/visualization.py`)

---

## Success Criteria

- [ ] `expml data profile`, `expml quickrun` e `run_experiment` geram gráficos univariados `PNG` e `reports/dataset_profile.{md,html}` por padrão, com `--no-plots` / `generate_plots=False` funcional e `dataset_hash`/`dataset_profile.json` inalterados.
- [ ] `expml features explore`, `expml quickrun` e `run_experiment` geram gráficos `PNG` de Relação com o Alvo integrados a `reports/exploratory_features.{md,html}` com aviso metodológico explícito e omissão registrada quando cardinalidade > 15.
- [ ] Todos os testes unitários, de integração/CLI e invariantes AST (`test_mvp_audit_invariants.py`) passam integralmente.
