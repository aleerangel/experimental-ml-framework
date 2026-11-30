# Schemas JSON da CLI `expml` (Jornada 2)

Ao utilizar os comandos granulares da CLI (`expml data`, `features`, `models`, `partition`, `stats`), você pode gerar todos os arquivos automaticamente com `expml init --output-dir <pasta>` e apenas editá-los. Abaixo está a especificação exata de cada arquivo JSON.

---

## 1. `schema.json` (Usado por `expml data profile`)

```json
{
  "target_col": "alvo",
  "task_type": "REGRESSION",
  "group_col": null,
  "time_col": null,
  "ignore_cols": [],
  "csv_format": {
    "delimiter": ";",
    "decimal": ",",
    "encoding": "latin-1",
    "has_header": true,
    "column_names": null,
    "quotechar": "\""
  }
}
```
- `task_type`: `"REGRESSION"`, `"BINARY_CLASSIFICATION"` ou `"MULTICLASS_CLASSIFICATION"`.
- `csv_format` *(opcional)*: configura delimitador (`","`, `";"`, `"\t"`, `"|"`, `"whitespace"` ou `null` para auto-detecção), separador decimal (`"."`, `","` ou `"auto"`), codificação (`"utf-8-sig"`, `"latin-1"`, `"cp1252"` ou `"auto"`), `has_header`, `column_names` e `quotechar`. Flags passadas diretamente na CLI (`--delimiter`, `--decimal`, etc.) têm precedência sobre este bloco.

---

## 2. `rules.json` (Opcional em `expml data sanitize`)

Se não houver achados críticos no diagnóstico, você pode omitir `--rules` ou passar uma lista vazia `[]`. Quando houver regras:
```json
[
  {
    "finding_code": "E1_TARGET_MISSING",
    "column": "alvo",
    "kind": "DROP_ROWS",
    "parameters": {}
  }
]
```
- `finding_code`: códigos reais de `data/profiling.py` (ex.: `E1_TARGET_MISSING`, `E1_FEATURE_MISSING`, `E1_CATEGORICAL_UNENCODED`, `E1_CONSTANT_COLUMN`, `W1_SCALE_DISPARITY`).
- `kind`: `"DROP_ROWS"`, `"EXCLUDE_COLUMN"`, `"MAP_BINARY_TARGET"`, `"DEFER_INTRA_FOLD"` (com `imputation_strategy` em `MEAN|MEDIAN|MODE` ou `encoding_strategy` em `ORDINAL|FREQUENCY` via `M9`) ou `"ACCEPT_AS_IS"`.

---

## 3. `scenarios.json` (Usado por `expml features scenarios`)

```json
[
  {
    "scenario_id": "todas_features",
    "name": "Todas as Features",
    "description": "Conjunto completo de variáveis preditoras",
    "scientific_justification": "Cenário inicial sem seleção",
    "mode": "FIXED",
    "selected_features": ["x1", "x2"]
  }
]
```
- `mode`: `"FIXED"` (usa `selected_features`) ou `"DYNAMIC"` (usa `strategy_name`, ex.: `"TOP_K_RELEVANCE"` ou `"VARIANCE_THRESHOLD"`, e `strategy_params`, ex.: `{"k": 5}` ou `{"threshold": 0.01}`; `selected_features` deve ser `[]`).

---

## 4. `models.json` (Usado por `expml models validate`)

```json
[
  {
    "model_id": "baseline_media",
    "display_name": "Baseline Média",
    "family": "BASELINE",
    "estimator_factory": "DUMMY_BASELINE_MEAN",
    "parameters": {"strategy": "mean"},
    "capabilities": {"requires_fit": true},
    "description": "Preditor pela média",
    "scientific_justification": "Referência mínima"
  }
]
```
- **`estimator_factory`** aceita:
  - Identificadores embutidos: `"DUMMY_BASELINE_MEAN"`, `"DUMMY_BASELINE_MEDIAN"`, `"DUMMY_BASELINE_MOST_FREQUENT"`, `"DUMMY_BASELINE_UNIFORM"`, `"ANALYTICAL_BIOMETRIC"`.
  - Caminho Python importável no formato `"modulo:ClasseOuFabrica"` (ex.: `"meu_pacote.modelos:MeuRegressor"`).
- **Campos opcionais:** `preprocessing` (`layer1_steps` e `layer2_steps` com `{"step_id", "transformer_type", "parameters"}`, onde `transformer_type` aceita `"STANDARD"`, `"MINMAX"`, `"MAXABS"`, `"ROBUST"`, `"ANGULAR"`, `"NONE"`, `"IMPUTER"`, `"ORDINAL_ENCODER"`, `"FREQUENCY_ENCODER"`, `"PRECOMPUTED_KERNEL"`) e `search_spec` (`search_strategy` em `FIXED|GRID_SEARCH|RANDOM_SEARCH|CUSTOM_TUNER`, `param_grid`, `optimization_metric`, `direction`, `n_iter`, `inner_cv_folds`, `seed`).

---

## 5. `partition.json` (Usado por `expml partition build`)

```json
{
  "strategy": "KFOLD",
  "regime": "CV_ONLY",
  "n_splits": 5,
  "master_seed": 42
}
```
- `strategy`: `"KFOLD"`, `"STRATIFIED_KFOLD"`, `"GROUP_KFOLD"`, `"BOOTSTRAP"`, `"TEMPORAL"`, `"HOLDOUT"`.
- `regime`: `"CV_ONLY"`, `"HOLDOUT_ONLY"`, `"CV_AND_HOLDOUT"`.
- **Campos opcionais:** `holdout_fraction` (ex.: `0.2` em `HOLDOUT_ONLY` ou `CV_AND_HOLDOUT`), `group_col` (para `GROUP_KFOLD`), `time_col` (para `TEMPORAL`).

---

## 6. `stats_config.json` (Opcional em `expml stats run`)

```json
{
  "metrics_of_interest": ["rmse"],
  "metric_directions": {"rmse": "MINIMIZE"},
  "comparison_scope": "ALL_PAIRWISE",
  "alpha": 0.05
}
```
- **Campos opcionais:** `multiplicity_method` (`"HOLM_BONFERRONI"` | `"BENJAMINI_HOCHBERG"` | `"NONE"`), `planned_pairs` (para `comparison_scope="PLANNED_HYPOTHESES"`), `pareto_objectives` (lista de objetos `{"name", "source", "direction", "field_name"}`).
