# Referência de CLI, Schemas JSON e Configurações (`RNF07`)

Esta referência unifica o catálogo completo da CLI `expml`, os modelos JSON, todas as **13 famílias de configuração** (obrigatório vs. opcional e valores válidos) e o **mapa de diretórios/artefatos** do experimento.

> **Passo a passo:** Para executar etapa por etapa em blocos independentes, consulte o [Guia Prático das 6 Etapas](guia_pratico_6_etapas.md).

---

## 1. Estrutura de Diretórios do Experimento e Artefatos por Etapa

| Pasta | Etapa Geradora | O que contém | O que abrir primeiro |
| :--- | :---: | :--- | :--- |
| `data/` | Etapa 1 | `dataset_descriptor.json`, `dataset_profile.json`, `sanitized_view.json` | `reports/dataset_profile.html` e `data/dataset_profile.json` |
| `configuration/` | Etapas 1, 2 e 3 | `preparation_plan.json`, `scenarios.json`, `models.json` | `configuration/preparation_plan.json`, `scenarios.json`, `models.json` |
| `partitions/` | Etapa 4A | `partition_plan.json`, `splits.csv.gz`, `splits.schema.json` | `partitions/partition_plan.json` |
| `runs/` | Etapa 4B | `execution_state.json`, `cells/*.json`, `oof/oof_*.json` | `runs/execution_state.json` |
| `statistics/` | Etapa 5 | `descriptive_consolidation.json`, `method_suitability.json`, `statistical_comparisons.json`, `pareto_frontier.json`, `structured_conclusion.json`, `ks_drift_report.json` *(opcional)*, `oof_residuals_diagnostics.json` *(opcional)* | `statistics/structured_conclusion.json` |
| `reports/` | Etapas 1, 2 e 6 | `dataset_profile.{md,html}`, `exploratory_features.{json,md,html,csv}`, `report.{md,html}`, `tables/*` | `reports/report.html` ou `reports/exploratory_features.html` |
| `figures/` | Etapas 1, 2 e 6 | `profile_*.png` (Etapa 1), `exploratory_*.png` e `target_rel_*.png` (Etapa 2) | `figures/profile_*.png` e `figures/target_rel_*.png` |
| `reproducibility/` | Etapa 6 (`export`) | `manifest.json`, `checksums.sha256`, `reproducibility_manifest.json` e cópia auditável | `reproducibility/manifest.json` e `checksums.sha256` |

---

## 2. Catálogo da CLI `expml`

A CLI `expml` implementa *lazy imports* (`CLI-10`), suprime hashes brutos no `stdout` (`CLI-11`) e encapsula **2 comandos diretos** (`init`, `quickrun`), **7 grupos** e **19 subcomandos**.

### Códigos de Saída (*Exit Codes*)
- **`0` (Sucesso):** execução concluída e portões satisfeitos.
- **`1` (Erro inesperado de sistema):** exceção não tratada.
- **`2` (Erro semântico, contrato ou portão):** `ExperimentalMLError`, `ConfigurationError`, `DataIntegrityError`, erro de `argparse` ou reprovação em `verify_*_gate`.

### Comandos Diretos: `expml init` e `expml quickrun`
- `expml init`: `--output-dir DIR` *(sim)*, `--task {regression,binary_classification,multiclass_classification}` *(não, padrão `regression`)*, `--force` *(não)*.
- `expml quickrun`: `--experiment-dir DIR` / `--exp-dir DIR` *(sim)*, `--data CSV`, `--metrics M1 ...`, `--collect-train-metrics`, `--no-plots`, `--delimiter`, `--decimal`, `--encoding`, `--no-header`, `--column-names`, `--quotechar`, `--force` *(default `True`)*.

### Subcomandos por Etapa

| Grupo | Subcomandos | Flags Principais |
| :--- | :--- | :--- |
| **`expml data`** | `expml data profile`<br>`expml data sanitize` | `profile`: `--data`, `--schema`, `--output-dir`, `--force`, `--no-plots`, `--top-n` (`10`), `--columns`, `--all`, flags CSV<br>`sanitize`: `--experiment-dir`, `--rules` *(opcional)*, `--force` |
| **`expml features`** | `expml features explore`<br>`expml features scenarios`<br>`expml features verify` | `explore`: `--experiment-dir`, `--force`, `--no-plots`, `--top-n` (`10`), `--columns`, `--all`<br>`scenarios`: `--experiment-dir`, `--scenarios`, `--force`<br>`verify`: `--experiment-dir` |
| **`expml models`** | `expml models validate`<br>`expml models verify` | `validate`: `--experiment-dir`, `--models`, `--force`<br>`verify`: `--experiment-dir` |
| **`expml partition`** | `expml partition build`<br>`expml partition verify` | `build`: `--experiment-dir`, `--config`, `--seed`, `--force`<br>`verify`: `--experiment-dir` |
| **`expml run`** | `expml run start`<br>`expml run resume`<br>`expml run status`<br>`expml run verify` | `start`: `--experiment-dir`, `--run-dir`, `-j`/`--jobs`/`--parallel` (`1`), `--error-policy` (`fault_tolerant`\|`fail_fast`), `--no-oof`, `--metrics`, `--collect-train-metrics`, `--force`<br>`resume`: `--run-dir`/`--experiment-dir` *(condicional)*, `-j`, `--retry-failed`, `--no-oof`<br>`status`/`verify`: `--run-dir`/`--experiment-dir` *(condicional)* |
| **`expml stats`** | `expml stats run`<br>`expml stats status`<br>`expml stats verify` | `run`: `--experiment-dir`, `--config` *(opcional)*, `--force`<br>`status`/`verify`: `--experiment-dir` |
| **`expml report`** | `expml report generate`<br>`expml report export`<br>`expml report verify` | `generate`: `--experiment-dir`/`--exp-dir`, `--output-dir`, `--format` (`markdown`\|`html`\|`both`), `--audience` (`FULL_LAB`\|`ARTICLE_COMPACT`\|`CUSTOM`), `--families` *(obrigatório se `CUSTOM`)*, `--objective`, `--force`<br>`export`: mesmos + `--mode` (`full_package`\|`reduced_no_raw_data`)<br>`verify`: `--experiment-dir`/`--exp-dir` |

---

## 3. Referência Completa de Configurações (Obrigatório vs. Opcional)

### 3.1 Etapa 1 — `DatasetSchemaSpec` / `schema.json` e `CsvFormatSpec` / `csv_format`

| Campo | Obrigatório? | Tipo / Valores Válidos | Padrão |
| :--- | :---: | :--- | :---: |
| `target_col` | **Sim** | `str` (coluna-alvo) | — |
| `task_type` | **Sim** | `"REGRESSION"`, `"BINARY_CLASSIFICATION"`, `"MULTICLASS_CLASSIFICATION"` | — |
| `group_col` / `observation_id_col` / `time_col` | Não | `str \| None` | `None` |
| `ignore_cols` | Não | `tuple[str, ...]` / `list[str]` | `()` / `[]` |
| `column_semantic_types` | Não | `dict[str, ColumnSemanticType]` (`NUMERIC_CONTINUOUS`, `NUMERIC_DISCRETE`, `CATEGORICAL`, `BOOLEAN`, `TEMPORAL`, `IDENTIFIER`) | `{}` |
| `csv_format` (`CsvFormatSpec`) | Não | `delimiter` (`","`, `";"`, `"\t"`, `"\|"`, `"whitespace"`, `None`), `decimal` (`"."`, `","`, `"auto"`, `None`), `encoding` (`"utf-8-sig"`, `"latin-1"`, `"cp1252"`, `"auto"`), `has_header` (`bool`), `column_names` (`list[str] \| None`), `quotechar` (`"\""`) | auto / `"."` / `"utf-8-sig"` / `true` |

```json
{
  "target_col": "alvo",
  "task_type": "REGRESSION",
  "group_col": null,
  "time_col": null,
  "ignore_cols": [],
  "csv_format": {"delimiter": ";", "decimal": ",", "encoding": "latin-1", "has_header": true}
}
```

### 3.2 Etapa 1 — `ProfileConfig` (Python)
Campos opcionais de `ProfileConfig`: `near_constant_top_frequency` (`0.99` em `(0.5, 1.0]`), `identifier_unique_ratio` (`0.95` em `(0.0, 1.0]`), `scale_disparity_orders` (`3.0 >= 1.0`), `imbalance_ratio` (`3.0 >= 1.0`), `rare_class_proportion` (`0.05` em `(0.0, 0.5]`), `small_group_size` (`5`), `max_categories_reported` (`50`), `max_listed_ids` (`100`).

### 3.3 Etapa 1 — `PreparationPlan` / `PreparationRule` / `rules.json`

| Campo | Obrigatório? | Valores Válidos |
| :--- | :---: | :--- |
| `finding_code` | **Sim** | Ex.: `"E1_TARGET_MISSING"`, `"E1_FEATURE_MISSING"`, `"E1_CATEGORICAL_UNENCODED"`, `"E1_CONSTANT_COLUMN"`, `"W1_SCALE_DISPARITY"` |
| `column` | Depende | `str \| None` |
| `kind` | **Sim** | `"DROP_ROWS"`, `"EXCLUDE_COLUMN"`, `"MAP_BINARY_TARGET"`, `"DEFER_INTRA_FOLD"`, `"ACCEPT_AS_IS"` |
| `parameters` | Depende | Para `MAP_BINARY_TARGET`: `{"positive_label": ...}`; para `DEFER_INTRA_FOLD`: `{"imputation_strategy": "MEAN"\|"MEDIAN"\|"MODE"}` (`E1_FEATURE_MISSING`) ou `{"encoding_strategy": "ORDINAL"\|"FREQUENCY"}` (`E1_CATEGORICAL_UNENCODED`) |

```json
[
  {"finding_code": "E1_FEATURE_MISSING", "column": "x1", "kind": "DEFER_INTRA_FOLD", "parameters": {"imputation_strategy": "MEDIAN"}}
]
```

### 3.4 Etapas 1 e 2 — Opções de Gráficos (`M14`)
- `--no-plots` (`no_plots`) / `generate_plots` (`bool`, padrão `True`): desativa gráficos univariados (Etapa 1) e Grupo 2 (Etapa 2).
- `--top-n` / `top_n` / `plot_top_n` (`int >= 1`, padrão `10`): ordem original + alvo na Etapa 1; ranking `mean_abs` na Etapa 2. No heatmap de redundância da Etapa 2 (`render_exploratory_redundancy_heatmap`), aplica-se limite padrão `top_n=30` quando $p > 30$ (e na Etapa 6, figuras sem dados são omitidas com registro `OMITTED_NO_DATA` no manifesto de proveniência).
- `--columns` / `columns` (`list[str] | None`) e `--all` / `select_all` (`bool`, padrão `False`): mutuamente exclusivos. Na Etapa 2, categóricos >15 categorias são omitidos e registrados sem conversão numérica.

### 3.5 Etapa 2 — `FeatureScenario` / `scenarios.json`
- **Obrigatórios:** `scenario_id`, `name`, `description`, `scientific_justification`, `mode` (`"FIXED"` | `"DYNAMIC"`).
- **Condicionais/Opcionais:** `selected_features` (obrigatório em `FIXED`; `[]` em `DYNAMIC`), `strategy_name` (`"TOP_K_RELEVANCE"` | `"VARIANCE_THRESHOLD"` em `DYNAMIC`), `strategy_params` (`{"k": 5}` ou `{"threshold": 0.01}`).

```json
[
  {"scenario_id": "todas_features", "name": "Todas", "description": "Completa", "scientific_justification": "Base", "mode": "FIXED", "selected_features": ["x1", "x2"]}
]
```

### 3.6 Etapa 3 — `ModelSpec` / `models.json`, `TwoLayerPreprocessingSpec` e `HyperparameterSearchSpec`
- **`ModelSpec` obrigatórios:** `model_id`, `display_name`, `family` (`"BASELINE"`, `"CLASSICAL_TABULAR"`, `"NEURAL_NETWORK"`, `"QUANTUM_CIRCUIT"`, `"QUANTUM_KERNEL"`, `"ANALYTICAL_EQUATION"`, `"BIOMETRIC_MODEL"`, `"CUSTOM"`), `estimator_factory` (`"DUMMY_BASELINE_MEAN"`, `"DUMMY_BASELINE_MEDIAN"`, `"DUMMY_BASELINE_MOST_FREQUENT"`, `"DUMMY_BASELINE_UNIFORM"`, `"ANALYTICAL_BIOMETRIC"` ou `"modulo:ClasseOuFabrica"`), `capabilities` (`requires_fit`, `supports_predict_proba`, `supports_uncertainty`, `supports_precomputed_kernel`, `supports_sample_weight`), `description`, `scientific_justification`.
- **`ModelSpec` opcionais:** `parameters` (`{}`), `random_seed_policy` (`"fixed"` | `"fold_derived"`), `preprocessing` (`TwoLayerPreprocessingSpec`: `layer1_steps` e `layer2_steps` com `{"step_id", "transformer_type", "parameters"}`, onde `transformer_type` ∈ `STANDARD`, `MINMAX`, `MAXABS`, `ROBUST`, `ANGULAR`, `NONE`, `IMPUTER`, `ORDINAL_ENCODER`, `FREQUENCY_ENCODER`, `PRECOMPUTED_KERNEL`), `search_spec` (`HyperparameterSearchSpec`: `search_strategy` ∈ `FIXED|GRID_SEARCH|RANDOM_SEARCH|CUSTOM_TUNER`, `param_grid`, `optimization_metric`, `direction` ∈ `MINIMIZE|MAXIMIZE`, `n_iter`, `inner_cv_folds >= 2`, `seed`, `description`).

```json
[
  {
    "model_id": "baseline_media",
    "display_name": "Baseline Média",
    "family": "BASELINE",
    "estimator_factory": "DUMMY_BASELINE_MEAN",
    "capabilities": {"requires_fit": true},
    "description": "Preditor pela média",
    "scientific_justification": "Referência mínima"
  }
]
```

### 3.7 Etapa 4 — `PartitionConfig` / `partition.json` e `run_experiment_matrix` / `expml run`
- **`PartitionConfig`:** `strategy` *(obrigatório: `"KFOLD"`, `"STRATIFIED_KFOLD"`, `"GROUP_KFOLD"`, `"BOOTSTRAP"`, `"TEMPORAL"`, `"HOLDOUT"`)*; opcionais: `regime` (`"CV_ONLY"`, `"HOLDOUT_ONLY"`, `"CV_AND_HOLDOUT"`), `n_splits` (`5`), `holdout_fraction`, `n_bootstraps`, `group_col`, `time_col`, `stratify` (`False`), `shuffle` (`True`), `master_seed` (`42`).
- **`run_experiment_matrix` / `expml run`:** `metrics`, `outer_n_jobs`/`-j` (`1`), `execution_backend` (`"thread"` | `"process"`), `error_policy` (`"fault_tolerant"` | `"fail_fast"`), `collect_train_metrics` (`False`), `master_seed` (`42`).

```json
{"strategy": "KFOLD", "regime": "CV_ONLY", "n_splits": 5, "master_seed": 42}
```

### 3.8 Etapa 5 — `ComparisonSpec`, Pareto e `stats_config.json`
- **`ComparisonSpec`:** `metrics_of_interest`, `metric_directions` (`MINIMIZE` | `MAXIMIZE`), `comparison_scope` (`"MODELS_WITHIN_SCENARIO"`, `"SCENARIOS_WITHIN_MODEL"`, `"FULL_CONFIGURATIONS"`, `"AGAINST_BASELINE"`, `"ALL_PAIRWISE"`, `"PLANNED_HYPOTHESES"`), `baseline_config`, `planned_pairs`, `alpha` (`0.05`), `multiplicity_method` (`"HOLM_BONFERRONI"` | `"BENJAMINI_HOCHBERG"` | `"NONE"`), `pareto_objectives` (`ObjectiveSpec` com `name`, `source` ∈ `METRIC|EXECUTION_TIME|MEMORY`, `direction`, `field_name`).

```json
{"metrics_of_interest": ["rmse"], "metric_directions": {"rmse": "MINIMIZE"}, "comparison_scope": "ALL_PAIRWISE", "alpha": 0.05}
```

### 3.9 Etapa 6 — `ReportContentSelection` / `expml report`
- `audience` / `--audience`: `"FULL_LAB"`, `"ARTICLE_COMPACT"`, `"CUSTOM"` (padrão `"FULL_LAB"`).
- `families` / `--families`: obrigatório se `CUSTOM` (`DESCRIPTIVE_SUMMARY`, `STATISTICAL_COMPARISONS`, `PARETO_FRONTIER`, `FEATURE_STABILITY`, `TRAIN_TEST_GAP`, `DISTRIBUTION_DIAGNOSTICS`, `METHODOLOGICAL_NOTES`).
- `fmt` / `--format`: `"markdown"`, `"html"`, `"both"`.
- `mode` / `--mode`: `"full_package"`, `"reduced_no_raw_data"`.
