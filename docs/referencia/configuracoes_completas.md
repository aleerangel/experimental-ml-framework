# Referência Completa de Configurações e Artefatos (`RNF07`)

Este documento detalha a estrutura de diretórios de um experimento do `experimental-ml`, o que abrir primeiro após cada etapa e todos os campos (obrigatórios vs. opcionais e valores válidos) das 13 famílias de configuração em **Python** e **JSON/CLI**.

> **Roteiro prático:** Para executar etapa por etapa em blocos independentes, consulte o [Roteiro Completo: Script Python e CLI](../guia/04_roteiro_completo_python_cli.md).

---

## 1. Estrutura de Diretórios do Experimento e Artefatos por Etapa

Ao executar as etapas em um diretório `exp_dir/`, o framework organiza os arquivos nas seguintes pastas:

| Pasta | Etapa Geradora | O que contém | O que abrir primeiro |
| :--- | :---: | :--- | :--- |
| `data/` | Etapa 1 | `dataset_descriptor.json`, `dataset_profile.json`, `sanitized_view.json` | `reports/dataset_profile.html` (visão visual) e `data/dataset_profile.json` (achados) |
| `configuration/` | Etapas 1, 2 e 3 | `preparation_plan.json`, `scenarios.json`, `models.json` | `configuration/preparation_plan.json`, `scenarios.json` e `models.json` |
| `partitions/` | Etapa 4A | `partition_plan.json`, `splits.csv.gz`, `splits.schema.json` | `partitions/partition_plan.json` (resumo de dobras e regime) |
| `runs/` | Etapa 4B | `execution_state.json`, `cells/*.json`, `oof/oof_*.json` | `runs/execution_state.json` (status `COMPLETED`/`FAILED` por célula) |
| `statistics/` | Etapa 5 | `descriptive_consolidation.json`, `method_suitability.json`, `statistical_comparisons.json`, `pareto_frontier.json`, `structured_conclusion.json`, `ks_drift_report.json` *(opcional)*, `oof_residuals_diagnostics.json` *(opcional)* | `statistics/structured_conclusion.json` (resumo estatístico e líder observado) |
| `reports/` | Etapas 1, 2 e 6 | `dataset_profile.{md,html}`, `exploratory_features.{json,md,html,csv}`, `report.{md,html}`, `tables/*` | `reports/report.html` (relatório final) ou `reports/exploratory_features.html` (Etapa 2) |
| `figures/` | Etapas 1, 2 e 6 | `profile_*.png` (Etapa 1), `exploratory_*.png` e `target_rel_*.png` (Etapa 2) | `figures/profile_*.png` e `figures/target_rel_*.png` (embutidos nos `.html`) |
| `reproducibility/` | Etapa 6 (`export`) | `manifest.json`, `checksums.sha256`, `reproducibility_manifest.json` e cópia auditável dos artefatos | `reproducibility/manifest.json` e `reproducibility/checksums.sha256` |

> [!NOTE]
> Em `run_experiment(...)`, as figuras finais da Etapa 6 também podem ser gravadas sob `reports/figures/`, enquanto `expml data profile` e `expml features explore` gravam em `figures/` na raiz do experimento.

---

## 2. Configurações da Etapa 1 (Ingestão, Perfilamento e Saneamento)

### 2.1 `DatasetSchemaSpec` / `schema.json`
Define o papel de cada coluna e o tipo de tarefa. Em Python (`DatasetSchemaSpec`); na CLI (`schema.json` passado em `--schema`).

| Campo | Obrigatório? | Tipo / Valores Válidos | Padrão | Efeito / Observação |
| :--- | :---: | :--- | :---: | :--- |
| `target_col` | **Sim** | `str` (nome exato da coluna-alvo) | — | Coluna prevista pelos modelos |
| `task_type` | **Sim** | `"REGRESSION"`, `"BINARY_CLASSIFICATION"`, `"MULTICLASS_CLASSIFICATION"` | — | Define métricas, gráficos e partições |
| `group_col` | Não | `str \| None` | `None` | Coluna de agrupamento para `GROUP_KFOLD` |
| `observation_id_col` | Não | `str \| None` | `None` | Identificador único por linha |
| `time_col` | Não | `str \| None` | `None` | Coluna temporal para particionamento `TEMPORAL` |
| `ignore_cols` | Não | `tuple[str, ...]` (Python) / `list[str]` (JSON) | `()` / `[]` | Colunas ignoradas na ingestão |
| `column_semantic_types` | Não | `dict[str, ColumnSemanticType]` (`NUMERIC_CONTINUOUS`, `NUMERIC_DISCRETE`, `CATEGORICAL`, `BOOLEAN`, `TEMPORAL`, `IDENTIFIER`) | `{}` | Sobrescreve inferência automática de tipo |
| `csv_format` *(apenas JSON)* | Não | Objeto JSON conforme `CsvFormatSpec` | `null` | Formatação CSV em `schema.json` |

### 2.2 `CsvFormatSpec` / `csv_format`
Controla leitura de arquivos `.csv`, `.tsv` e `.txt` com segurança (RFC 4180). Flags da CLI (`--delimiter`, `--decimal`, `--encoding`, `--no-header`, `--column-names`, `--quotechar`) têm precedência sobre `schema.json`.

| Campo | Obrigatório? | Tipo / Valores Válidos | Padrão | Efeito / Observação |
| :--- | :---: | :--- | :---: | :--- |
| `delimiter` | Não | `","`, `";"`, `"\t"`, `"\|"`, `"whitespace"` ou `None` | `None` | `None` ativa detecção automática |
| `decimal` | Não | `"."`, `","`, `"auto"` ou `None` | `"."` | `"auto"`/`None` detecta automaticamente |
| `encoding` | Não | `"utf-8-sig"`, `"latin-1"`, `"cp1252"`, `"auto"`, etc. | `"utf-8-sig"` | `"auto"` tenta codificações comuns |
| `has_header` | Não | `bool` | `true` | `false` trata 1ª linha como dados |
| `column_names` | Não | `tuple[str, ...] \| None` | `None` | Nomes explícitos quando `has_header=false` |
| `quotechar` | Não | `str` (1 caractere) | `"\""` | Caractere de aspas |

### 2.3 `ProfileConfig` (Python: `profile_dataset(bundle, config=...)`)
Controla limiares heurísticos de diagnóstico estrutural na Etapa 1.

| Campo | Obrigatório? | Tipo / Valores Válidos | Padrão |
| :--- | :---: | :--- | :---: |
| `near_constant_top_frequency` | Não | `float` em `(0.5, 1.0]` | `0.99` |
| `identifier_unique_ratio` | Não | `float` em `(0.0, 1.0]` | `0.95` |
| `scale_disparity_orders` | Não | `float >= 1.0` | `3.0` |
| `imbalance_ratio` | Não | `float >= 1.0` | `3.0` |
| `rare_class_proportion` | Não | `float` em `(0.0, 0.5]` | `0.05` |
| `small_group_size` | Não | `int >= 1` | `5` |
| `max_categories_reported` | Não | `int >= 1` | `50` |
| `max_listed_ids` | Não | `int >= 1` | `100` |

### 2.4 `PreparationPlan` / `PreparationRule` / `rules.json`
Define regras explícitas pré-partição para resolver achados `CONFIRMED_ISSUE` sem vazamento de dados.

| Campo de `PreparationRule` | Obrigatório? | Tipo / Valores Válidos | Padrão |
| :--- | :---: | :--- | :---: |
| `finding_code` | **Sim** | Ex.: `"E1_TARGET_MISSING"`, `"E1_FEATURE_MISSING"`, `"E1_CATEGORICAL_UNENCODED"`, `"E1_CONSTANT_COLUMN"` | — |
| `column` | Depende | `str \| None` (obrigatório quando o achado é de coluna) | `None` |
| `kind` | **Sim** | `"DROP_ROWS"`, `"EXCLUDE_COLUMN"`, `"MAP_BINARY_TARGET"`, `"DEFER_INTRA_FOLD"`, `"ACCEPT_AS_IS"` | — |
| `parameters` | Depende | `dict`: para `MAP_BINARY_TARGET` exige `{"positive_label": ...}`; para `DEFER_INTRA_FOLD` exige `{"imputation_strategy": "MEAN"\|"MEDIAN"\|"MODE"}` (`E1_FEATURE_MISSING`) ou `{"encoding_strategy": "ORDINAL"\|"FREQUENCY"}` (`E1_CATEGORICAL_UNENCODED`) | `{}` |

---

## 3. Opções de Gráficos Exploratórios (`M14` — Etapas 1 e 2)

Disponíveis em `expml data profile`, `expml features explore`, `expml quickrun`, `run_experiment` e em `features.visualization`:

| Opção (CLI / Python) | Obrigatório? | Valores Válidos | Padrão | Efeito |
| :--- | :---: | :--- | :---: | :--- |
| `--no-plots` (`no_plots`) / `generate_plots` | Não | Flag CLI / `bool` | Plots ativos (`True`) | Desativa PNGs e relatórios `.md`/`.html` da Etapa 1 e gráficos Grupo 2 da Etapa 2 |
| `--top-n` / `top_n` / `plot_top_n` | Não | `int >= 1` | `10` | Máximo de preditores plotados (ordem original na Etapa 1 + alvo; ranking `mean_abs` na Etapa 2) |
| `--columns` / `columns` | Não | Lista de nomes válidos de colunas | `None` | Seleciona colunas explícitas (incompatível com `--all`) |
| `--all` / `select_all` | Não | Flag CLI / `bool` | `False` | Plota todas as colunas elegíveis (na Etapa 2, categóricos >15 categorias são omitidos e registrados) |

---

## 4. Configurações da Etapa 2 (`FeatureScenario` / `scenarios.json`)

| Campo | Obrigatório? | Tipo / Valores Válidos | Padrão | Efeito / Observação |
| :--- | :---: | :--- | :---: | :--- |
| `scenario_id` | **Sim** | `str` único | — | Identificador do cenário |
| `name` | **Sim** | `str` | — | Nome legível |
| `description` | **Sim** | `str` | — | Descrição do cenário |
| `scientific_justification` | **Sim** | `str` | — | Justificativa científica |
| `mode` | **Sim** | `"FIXED"` ou `"DYNAMIC"` (`ScenarioMode`) | — | Define seleção fixa ou intra-fold |
| `selected_features` | Em `FIXED` | `tuple[str, ...]` (em `DYNAMIC` deve ser `()` / `[]`) | `()` | Colunas do cenário fixo |
| `strategy_name` | Em `DYNAMIC` | `"TOP_K_RELEVANCE"` ou `"VARIANCE_THRESHOLD"` | `None` | Estratégia calculada no treino de cada dobra |
| `strategy_params` | Não | `{"k": int}` (`TOP_K_RELEVANCE`) ou `{"threshold": float}` (`VARIANCE_THRESHOLD`) | `{}` | Parâmetros da seleção dinâmica |

---

## 5. Configurações da Etapa 3 (`models.json`, Pré-processamento e Tuning)

### 5.1 `ModelSpec` / `models.json`

| Campo | Obrigatório? | Tipo / Valores Válidos | Padrão |
| :--- | :---: | :--- | :---: |
| `model_id` | **Sim** | `str` único | — |
| `display_name` | **Sim** | `str` | — |
| `family` | **Sim** | `"BASELINE"`, `"CLASSICAL_TABULAR"`, `"NEURAL_NETWORK"`, `"QUANTUM_CIRCUIT"`, `"QUANTUM_KERNEL"`, `"ANALYTICAL_EQUATION"`, `"BIOMETRIC_MODEL"`, `"CUSTOM"` | — |
| `estimator_factory` | **Sim** | `"DUMMY_BASELINE_MEAN"`, `"DUMMY_BASELINE_MEDIAN"`, `"DUMMY_BASELINE_MOST_FREQUENT"`, `"DUMMY_BASELINE_UNIFORM"`, `"ANALYTICAL_BIOMETRIC"` ou `"modulo:ClasseOuFabrica"` | — |
| `capabilities` | **Sim** | `{"requires_fit": bool, "supports_predict_proba": bool, "supports_uncertainty": bool, "supports_precomputed_kernel": bool, "supports_sample_weight": bool}` | — |
| `description` | **Sim** | `str` | — |
| `scientific_justification` | **Sim** | `str` | — |
| `parameters` | Não | `dict[str, Any]` | `{}` |
| `random_seed_policy` | Não | `str` (`"fixed"` \| `"fold_derived"`) | `"fixed"` |
| `preprocessing` | Não | `TwoLayerPreprocessingSpec` (ver 5.2) | `None` |
| `search_spec` | Não | `HyperparameterSearchSpec` (ver 5.3) | `None` |

### 5.2 `TwoLayerPreprocessingSpec` (`layer1_steps` e `layer2_steps`)
Cada passo (`PreprocessingStepSpec`) exige `step_id` (`str`), `transformer_type` (`"STANDARD"`, `"MINMAX"`, `"MAXABS"`, `"ROBUST"`, `"ANGULAR"`, `"NONE"`, `"IMPUTER"`, `"ORDINAL_ENCODER"`, `"FREQUENCY_ENCODER"`, `"PRECOMPUTED_KERNEL"`) e `parameters` (`dict` opcional, ex.: `{"strategy": "MEAN"}` para `IMPUTER`). Todos os passos são ajustados estritamente dentro do treino de cada dobra.

### 5.3 `HyperparameterSearchSpec`

| Campo | Obrigatório? | Tipo / Valores Válidos | Padrão |
| :--- | :---: | :--- | :---: |
| `search_strategy` | **Sim** | `"FIXED"`, `"GRID_SEARCH"`, `"RANDOM_SEARCH"`, `"CUSTOM_TUNER"` | — |
| `param_grid` | **Sim** | `dict[str, list\|tuple]` (espaço de hiperparâmetros) | — |
| `optimization_metric` | **Sim** | `str` (ex.: `"rmse"`, `"roc_auc"`, `"f1"`) | — |
| `direction` | **Sim** | `"MINIMIZE"` ou `"MAXIMIZE"` (`MetricDirection`) | — |
| `n_iter` | Em `RANDOM_SEARCH` | `int >= 1` | `None` |
| `inner_cv_folds` | Não | `int >= 2` | `3` |
| `seed` | Não | `int \| None` | `None` |
| `description` | Não | `str` | `""` |

---

## 6. Configurações da Etapa 4 (4A Particionamento e 4B Execução)

### 6.1 `PartitionConfig` / `partition.json`

| Campo | Obrigatório? | Tipo / Valores Válidos | Padrão |
| :--- | :---: | :--- | :---: |
| `strategy` | **Sim** | `"KFOLD"`, `"STRATIFIED_KFOLD"`, `"GROUP_KFOLD"`, `"BOOTSTRAP"`, `"TEMPORAL"`, `"HOLDOUT"` | — |
| `regime` | Não | `"CV_ONLY"`, `"HOLDOUT_ONLY"`, `"CV_AND_HOLDOUT"` | `"CV_ONLY"` |
| `n_splits` | Não | `int >= 2` (para CV) | `5` |
| `holdout_fraction` | Em `HOLDOUT*` | `float` em `(0.0, 1.0)` | `None` |
| `n_bootstraps` | Em `BOOTSTRAP` | `int >= 1` | `None` |
| `group_col` | Em `GROUP_KFOLD` | `str \| None` | `None` |
| `time_col` | Em `TEMPORAL` | `str \| None` | `None` |
| `stratify` | Não | `bool` | `False` |
| `shuffle` | Não | `bool` | `True` |
| `master_seed` | Não | `int` | `42` |

### 6.2 `run_experiment_matrix` / `expml run`

| Parâmetro / Flag CLI | Obrigatório? | Valores Válidos | Padrão |
| :--- | :---: | :--- | :---: |
| `metrics` / `--metrics` | Não | Lista de métricas válidas para a tarefa (`rmse`, `mae`, `r2`, `accuracy`, `f1`, `roc_auc`, etc.) | Padrão da tarefa |
| `outer_n_jobs` / `-j` (`--parallel`) | Não | `int >= 1` | `1` |
| `execution_backend` | Não | `"thread"` \| `"process"` (Python `run_experiment_matrix`) | `"thread"` |
| `error_policy` / `--error-policy` | Não | `"fault_tolerant"` \| `"fail_fast"` | `"fault_tolerant"` |
| `collect_train_metrics` / `--collect-train-metrics` | Não | `bool` / Flag CLI (opt-in para diagnóstico Treino vs. Teste) | `False` |
| `master_seed` | Não | `int` | `42` |

---

## 7. Configurações da Etapa 5 (`ComparisonSpec`, Pareto e `stats_config.json`)

| Campo | Obrigatório? | Tipo / Valores Válidos | Padrão |
| :--- | :---: | :--- | :---: |
| `metrics_of_interest` | **Sim** (Python) | `tuple[str, ...]` / `list[str]` | Todas as métricas disponíveis (CLI) |
| `metric_directions` | **Sim** (Python) | `dict[str, "MINIMIZE"\|"MAXIMIZE"]` | Direções do catálogo |
| `comparison_scope` | **Sim** | `"MODELS_WITHIN_SCENARIO"`, `"SCENARIOS_WITHIN_MODEL"`, `"FULL_CONFIGURATIONS"`, `"AGAINST_BASELINE"`, `"ALL_PAIRWISE"`, `"PLANNED_HYPOTHESES"` | `"ALL_PAIRWISE"` (CLI) |
| `baseline_config` | Em `AGAINST_BASELINE` | `(model_id, scenario_id)` | `None` |
| `planned_pairs` | Em `PLANNED_HYPOTHESES` | Lista de pares `((m1, s1), (m2, s2))` | `()` |
| `alpha` | Não | `float` em `(0.0, 1.0)` | `0.05` |
| `multiplicity_method` | Não | `"HOLM_BONFERRONI"`, `"BENJAMINI_HOCHBERG"`, `"NONE"` | `"HOLM_BONFERRONI"` |
| `pareto_objectives` | Não | Lista de `ObjectiveSpec` (`name`, `source`: `"METRIC"`\|`"EXECUTION_TIME"`\|`"MEMORY"`, `direction`: `"MINIMIZE"`\|`"MAXIMIZE"`, `field_name`) | `None` |

---

## 8. Configurações da Etapa 6 (`reporting` / `ReportContentSelection` / `expml report`)

| Parâmetro / Flag CLI | Obrigatório? | Valores Válidos | Padrão |
| :--- | :---: | :--- | :---: |
| `audience` / `--audience` | Não | `"FULL_LAB"`, `"ARTICLE_COMPACT"`, `"CUSTOM"` | `"FULL_LAB"` |
| `families` | Em `CUSTOM` | Lista de `ReportFamily` (`"DESCRIPTIVE_SUMMARY"`, `"STATISTICAL_COMPARISONS"`, `"PARETO_FRONTIER"`, `"FEATURE_STABILITY"`, `"TRAIN_TEST_GAP"`, `"DISTRIBUTION_DIAGNOSTICS"`, `"METHODOLOGICAL_NOTES"`) | Todas |
| `fmt` / `--format` | Não | `"markdown"`, `"html"`, `"both"` (CLI) | `"both"` |
| `mode` / `--mode` (`report export`) | Não | `"full_package"`, `"reduced_no_raw_data"` | `"reduced_no_raw_data"` |
