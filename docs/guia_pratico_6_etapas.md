# Guia Prático das 6 Etapas: Início Rápido, Script Python e CLI (`RNF07`)

Este guia unifica o início rápido em 10 linhas e o roteiro completo para alunos de **Iniciação Científica**. Você pode rodar tudo de uma vez no **Modo Básico** (`run_experiment` / `expml quickrun`) ou executar **7 blocos independentes e retomáveis** (`Etapa 1`, `Etapa 2`, `Etapa 3`, `Etapa 4A`, `Etapa 4B`, `Etapa 5` e `Etapa 6`), parando ao final de qualquer etapa para inspecionar os artefatos e retomando da etapa seguinte no mesmo diretório `exp_dir/`.

> **Referência completa de parâmetros e artefatos:** Consulte [Referência de CLI, Schemas JSON e Configurações](referencia_cli_configuracoes.md).

---

## Parte 1 — Começando do Zero (Modo Básico em 10 Linhas)

### 1. Preparando o Ambiente
- **Google Colab:** `pip install -q git+https://github.com/aleerangel/experimental-ml-framework.git`
- **Local (`Python >= 3.10`):**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
expml --version
```
- **Erros comuns de `.csv` no Brasil:** se o arquivo usar `;` como separador e `,` como decimal (ou *encoding* `latin-1`/`cp1252`), configure `delimiter=";"`, `decimal=","`, `encoding="latin-1"` (ou `"auto"`) em `run_experiment(...)`, em `CsvFormatSpec` ou via flags `--delimiter`, `--decimal`, `--encoding` na CLI.

### 2. Quando Usar Modo Básico vs. Modo Granular

| Situação | Modo Recomendado | Entrada Principal |
| :--- | :---: | :--- |
| Primeiro experimento ou protótipo rápido com dados limpos | **Básico** | `run_experiment(...)` (Python) ou `expml init` + `expml quickrun` (CLI) |
| Controle por etapa, parada/inspeção intermediária, `DEFER_INTRA_FOLD`, cenários `DYNAMIC`, pré-processamento em 2 camadas ou tuning | **Granular** | Blocos independentes das Etapas 1–6 abaixo |

### 3. Primeiro Experimento Completo em 10 Linhas (Python e CLI)

```python
from experimental_ml import run_experiment
from experimental_ml.models import DummyBaselineModel

dados = {
    "x1": [12.0, 14.5, 16.0, 18.2, 20.1, 22.4, 24.0, 26.5, 28.0, 30.2],
    "x2": [10.1, 11.4, 12.0, 13.5, 14.2, 15.8, 16.4, 17.9, 18.5, 19.8],
    "alvo": [0.12, 0.18, 0.23, 0.31, 0.39, 0.48, 0.56, 0.68, 0.77, 0.91],
}

resultado = run_experiment(
    data=dados,
    target="alvo",
    task="regression",
    models={
        "Baseline Média": DummyBaselineModel(strategy="mean"),
        "Baseline Mediana": DummyBaselineModel(strategy="median"),
    },
    output_dir="meu_experimento",
    cv_folds=5,
    metrics=["rmse", "r2"],
)
print(resultado.summary())
```

Alternativa rápida via CLI:
```bash
expml init --output-dir meu_experimento_cli --force
expml quickrun --experiment-dir meu_experimento_cli
```

---

## Parte 2 — Roteiro Completo em Blocos Independentes (Etapas 1 a 6)

### Preparação Inicial e Estrutura do Diretório `exp_dir/`

```python
from pathlib import Path

exp_dir = Path("exp_dir")
exp_dir.mkdir(parents=True, exist_ok=True)

linhas = ["x1,x2,grupo,alvo"]
for i in range(40):
    grupo = "G1" if i < 20 else "G2"
    linhas.append(f"{float(i)},{float(40 - i)},{grupo},{float(2.0 * i + 1.0)}")
(exp_dir / "dados.csv").write_text("\n".join(linhas) + "\n", encoding="utf-8")
```

Via CLI:
```bash
expml init --output-dir exp_dir --force
```

**Estrutura de diretórios gerada ao longo das etapas:**
- `data/`: metadados estruturais, perfil diagnóstico e visão saneada (Etapa 1).
- `configuration/`: `preparation_plan.json` (Etapa 1), `scenarios.json` (Etapa 2) e `models.json` (Etapa 3).
- `partitions/`: plano de divisões `partition_plan.json`, `splits.csv.gz` e `splits.schema.json` (Etapa 4A).
- `runs/`: `execution_state.json`, células `cells/` e predições OOF `oof/` (Etapa 4B).
- `statistics/`: consolidação descritiva, testes estatísticos, Pareto e conclusão estruturada (Etapa 5).
- `reports/` e `figures/`: relatórios `.md`/`.html`, tabelas e gráficos `.png` (Etapas 1, 2 e 6).
- `reproducibility/`: pacote hermético com `checksums.sha256` (Etapa 6 `export`).

---

## Etapa 1: Entrada, Triagem Diagnóstica e Saneamento Explícito

**Por que existe:** Garante que os dados brutos sejam lidos com formatação correta e auditados sem mutações silenciosas antes de qualquer divisão ou treinamento.

**Em qual ordem fazer:** (1) Definir `DatasetSchemaSpec`/`schema.json` e `CsvFormatSpec`; (2) carregar e perfilar (`load_dataset` + `profile_dataset` / `expml data profile`); (3) aplicar `create_preparation_plan` + `sanitize_dataset` / `expml data sanitize` (usando `DEFER_INTRA_FOLD` quando houver nulos/categóricas a tratar dentro de cada dobra); (4) validar `verify_preparation_gate`.

### Bloco Independente 1 — Script Python
```python
from pathlib import Path
from experimental_ml.core.enums import TaskType
from experimental_ml.core.storage import write_json_atomic
from experimental_ml.data import (
    CsvFormatSpec,
    DatasetSchemaSpec,
    ProfileConfig,
    create_preparation_plan,
    load_dataset,
    profile_dataset,
    sanitize_dataset,
)
from experimental_ml.data.codecs import (
    dataset_descriptor_to_dict,
    dataset_profile_to_dict,
    preparation_plan_to_dict,
    sanitized_view_descriptor_to_dict,
)
from experimental_ml.data.descriptors import DatasetDescriptor, SanitizedViewDescriptor
from experimental_ml.features.visualization import generate_stage1_profile_visuals
from experimental_ml.stages import verify_preparation_gate

exp_dir = Path("exp_dir")
schema = DatasetSchemaSpec(target_col="alvo", task_type=TaskType.REGRESSION, group_col="grupo")
write_json_atomic(exp_dir / "schema.json", {"target_col": "alvo", "task_type": "REGRESSION", "group_col": "grupo"}, overwrite=True)
csv_fmt = CsvFormatSpec(delimiter=",", decimal=".", encoding="utf-8-sig", has_header=True)
bundle = load_dataset(str(exp_dir / "dados.csv"), schema=schema, csv_format=csv_fmt)

profile = profile_dataset(bundle, config=ProfileConfig())
generate_stage1_profile_visuals(bundle, profile, exp_dir, top_n=10)

plan = create_preparation_plan(profile, rules=[])
view = sanitize_dataset(bundle, profile, plan)

desc = DatasetDescriptor(
    dataset_hash=bundle.dataset_hash,
    raw_source_hash=bundle.raw_source_hash,
    raw_source_path=str(exp_dir / "dados.csv"),
    n_observations=bundle.n_rows,
    n_columns=bundle.n_cols,
    column_names=bundle.column_names,
    column_types={c: str(bundle.columns[c].dtype) for c in bundle.columns},
    target_col="alvo",
    task_type="REGRESSION",
    group_col="grupo",
    schema_path=str(exp_dir / "schema.json"),
    csv_format=csv_fmt,
)
sv_desc = SanitizedViewDescriptor(
    dataset_hash=view.dataset_hash,
    source_dataset_hash=view.source_dataset_hash,
    source_plan_digest=view.source_plan_digest,
    n_observations=len(view.observation_ids),
    candidate_feature_cols=view.candidate_feature_cols,
    dropped_observation_ids=view.dropped_observation_ids,
    target_label_mapping=view.target_label_mapping,
    deferred_rules=view.deferred_rules,
)

write_json_atomic(exp_dir / "data" / "dataset_descriptor.json", dataset_descriptor_to_dict(desc), overwrite=True)
write_json_atomic(exp_dir / "data" / "dataset_profile.json", dataset_profile_to_dict(profile), overwrite=True)
write_json_atomic(exp_dir / "configuration" / "preparation_plan.json", preparation_plan_to_dict(plan), overwrite=True)
write_json_atomic(exp_dir / "data" / "sanitized_view.json", sanitized_view_descriptor_to_dict(sv_desc), overwrite=True)
verify_preparation_gate(exp_dir)
```

### Bloco Independente 1 — CLI (`expml`)
```bash
expml data profile --data exp_dir/dados_exemplo.csv --schema exp_dir/schema.json --output-dir exp_dir --force
expml data sanitize --experiment-dir exp_dir --rules exp_dir/rules.json --force
```
*(Opções de gráficos em `data profile`: `--top-n 10`, `--columns x1,x2`, `--all` ou `--no-plots`.)*

**Parar e inspecionar após a Etapa 1:**
- **O que foi gerado:** `data/dataset_profile.json`, `configuration/preparation_plan.json`, `data/sanitized_view.json`, `reports/dataset_profile.{md,html}` e `figures/profile_*.png`.
- **O que abrir primeiro:** Abra `reports/dataset_profile.html` no navegador e depois confira `data/dataset_profile.json`.

---

## Etapa 2: Análise Exploratória e Cenários de Features

**Por que existe:** Permite inspecionar relações com o alvo (`EXPLORATORY_FULL_DATA`) sem vazar decisões para a avaliação, definindo cenários fixos (`FIXED`) ou dinâmicos calculados intra-fold (`DYNAMIC`).

**Em qual ordem fazer:** (1) Reconstruir `SanitizedDatasetView`; (2) rodar `explore_features` + gráficos Grupo 2 (`expml features explore`); (3) validar e salvar `scenarios.json`; (4) validar `verify_scenarios_gate`.

### Bloco Independente 2 — Script Python (retomando da Etapa 1)
```python
from pathlib import Path
from experimental_ml.core.storage import write_json_atomic
from experimental_ml.features import (
    FeatureScenario,
    ScenarioMode,
    explore_features,
    save_scenarios,
    validate_scenarios,
)
from experimental_ml.features.visualization import (
    generate_stage2_target_relationship_visuals,
    render_exploratory_redundancy_heatmap,
    render_exploratory_report,
    render_exploratory_target_chart,
)
from experimental_ml.stages import reconstruct_sanitized_view, verify_scenarios_gate

exp_dir = Path("exp_dir")
view = reconstruct_sanitized_view(exp_dir)
exp_report = explore_features(view)
write_json_atomic(exp_dir / "reports" / "exploratory_features.json", exp_report.to_dict(), overwrite=True)

g2 = generate_stage2_target_relationship_visuals(view, exp_report, exp_dir / "figures", top_n=10)
(exp_dir / "figures" / "exploratory_target_associations.png").write_bytes(render_exploratory_target_chart(exp_report))
(exp_dir / "figures" / "exploratory_redundancy_heatmap.png").write_bytes(render_exploratory_redundancy_heatmap(exp_report))
(exp_dir / "reports" / "exploratory_features.html").write_text(
    render_exploratory_report(
        exp_report,
        fmt="html",
        figure_paths=("../figures/exploratory_target_associations.png", "../figures/exploratory_redundancy_heatmap.png"),
        target_rel_figures=[(f, f"../figures/{p.name}", k) for f, p, k in g2.generated],
        omitted_target_figures=g2.omitted,
    ),
    encoding="utf-8",
)

scenarios = [
    FeatureScenario(
        scenario_id="todas_features",
        name="Todas as Features",
        description="Conjunto completo de preditores",
        scientific_justification="Linha de base sem seleção",
        mode=ScenarioMode.FIXED,
        selected_features=tuple(view.candidate_feature_cols),
    )
]
catalog = validate_scenarios(scenarios, view)
save_scenarios(catalog, exp_dir / "configuration" / "scenarios.json", overwrite=True)
verify_scenarios_gate(exp_dir)
```

### Bloco Independente 2 — CLI (`expml`)
```bash
expml features explore --experiment-dir exp_dir --force
expml features scenarios --experiment-dir exp_dir --scenarios exp_dir/scenarios.json --force
expml features verify --experiment-dir exp_dir
```

**Parar e inspecionar após a Etapa 2:**
- **O que foi gerado:** `reports/exploratory_features.{json,md,html,csv}`, `figures/exploratory_*.png`, `figures/target_rel_*.png` e `configuration/scenarios.json`.
- **O que abrir primeiro:** Abra `reports/exploratory_features.html` (atenção ao aviso de que associação visual não equivale à importância preditiva).

---

## Etapa 3: Catálogo de Modelos, Pré-processamento em 2 Camadas e Nested Tuning

**Por que existe:** Garante instâncias limpas por dobra, ajuste de pré-processamento restrito ao treino (`TwoLayerPreprocessingSpec`) e busca de hiperparâmetros em validação aninhada (*Nested CV*).

**Em qual ordem fazer:** (1) Declarar cada `ModelSpec` (ou editar `models.json`); (2) validar e salvar `configuration/models.json`; (3) validar `verify_models_gate`.

### Bloco Independente 3 — Script Python (retomando da Etapa 2)
```python
from pathlib import Path
from experimental_ml.core.enums import MetricDirection
from experimental_ml.models import (
    ModelCapabilities,
    ModelFamily,
    ModelSpec,
    ModelsCatalog,
    TwoLayerPreprocessingSpec,
    resolve_estimator_factory,
    save_models_catalog,
)
from experimental_ml.models.preprocessing import PreprocessingStepSpec
from experimental_ml.stages import verify_models_gate
from experimental_ml.tuning import HyperparameterSearchSpec, SearchStrategy

exp_dir = Path("exp_dir")
spec_base = ModelSpec(
    model_id="baseline_media",
    display_name="Baseline Média",
    family=ModelFamily.BASELINE,
    estimator_factory=resolve_estimator_factory("DUMMY_BASELINE_MEAN"),
    capabilities=ModelCapabilities(requires_fit=True),
    description="Preditor constante pela média do treino",
    scientific_justification="Referência mínima de comparação",
    preprocessing=TwoLayerPreprocessingSpec(
        layer2_steps=(PreprocessingStepSpec(step_id="padrao", transformer_type="STANDARD"),)
    ),
    search_spec=HyperparameterSearchSpec(
        search_strategy=SearchStrategy.FIXED,
        param_grid={"strategy": ["mean"]},
        optimization_metric="rmse",
        direction=MetricDirection.MINIMIZE,
        inner_cv_folds=3,
    ),
)
save_models_catalog(ModelsCatalog(models=(spec_base,)), exp_dir / "configuration" / "models.json", overwrite=True)
verify_models_gate(exp_dir)
```

### Bloco Independente 3 — CLI (`expml`)
```bash
expml models validate --experiment-dir exp_dir --models exp_dir/models.json --force
expml models verify --experiment-dir exp_dir
```

**Parar e inspecionar após a Etapa 3:**
- **O que foi gerado:** `configuration/models.json`.
- **O que abrir primeiro:** `configuration/models.json`.

---

## Etapa 4A: Particionamento Compartilhado (`PartitionPlan`)

**Por que existe:** Garante que todos os modelos sejam avaliados exatamente nas mesmas divisões de treino/validação, respeitando grupos (`GROUP_KFOLD`), estratificação (`STRATIFIED_KFOLD`) ou tempo (`TEMPORAL`).

**Em qual ordem fazer:** (1) Definir `PartitionConfig` / `partition.json`; (2) gerar e salvar `partition_plan.json`, `splits.csv.gz`, `splits.schema.json`; (3) validar `verify_partition_gate`.

### Bloco Independente 4A — Script Python (retomando da Etapa 3)
```python
from pathlib import Path
from experimental_ml.core.storage import write_json_atomic
from experimental_ml.stages import reconstruct_sanitized_view, verify_partition_gate
from experimental_ml.validation import EvaluationRegime, PartitionConfig, PartitionStrategy, build_partition_plan
from experimental_ml.validation.codecs import partition_plan_to_dict
from experimental_ml.validation.storage import write_splits_csv_gz, write_splits_schema

exp_dir = Path("exp_dir")
view = reconstruct_sanitized_view(exp_dir)
part_cfg = PartitionConfig(strategy=PartitionStrategy.KFOLD, regime=EvaluationRegime.CV_ONLY, n_splits=5, master_seed=42)
part_plan = build_partition_plan(view, part_cfg)

write_json_atomic(exp_dir / "partitions" / "partition_plan.json", partition_plan_to_dict(part_plan), overwrite=True)
write_splits_csv_gz(exp_dir / "partitions" / "splits.csv.gz", part_plan, overwrite=True)
write_splits_schema(exp_dir / "partitions" / "splits.schema.json", part_plan, overwrite=True)
verify_partition_gate(exp_dir)
```

### Bloco Independente 4A — CLI (`expml`)
```bash
expml partition build --experiment-dir exp_dir --config exp_dir/partition.json --seed 42 --force
expml partition verify --experiment-dir exp_dir
```

**Parar e inspecionar após a Etapa 4A:**
- **O que foi gerado:** `partitions/partition_plan.json`, `partitions/splits.csv.gz` e `partitions/splits.schema.json`.
- **O que abrir primeiro:** `partitions/partition_plan.json`.

---

## Etapa 4B: Execução Matricial com Checkpointing (`runs/`)

**Por que existe:** Executa cada célula `(modelo, cenário, dobra)` isoladamente com checkpoints em disco para retomada segura (`resume`) e isolamento de falhas (`FAULT_TOLERANT`).

**Em qual ordem fazer:** (1) Recarregar `view`, `scenarios`, `models` e `part_plan`; (2) executar `run_experiment_matrix` / `expml run start`; (3) validar `verify_runs_gate`.

### Bloco Independente 4B — Script Python (retomando da Etapa 4A)
```python
from pathlib import Path
from experimental_ml.core.enums import ErrorPolicy
from experimental_ml.core.storage import read_json
from experimental_ml.features import load_scenarios
from experimental_ml.models import load_models_catalog
from experimental_ml.orchestration import run_experiment_matrix
from experimental_ml.stages import reconstruct_sanitized_view, verify_runs_gate
from experimental_ml.validation.codecs import partition_plan_from_dict

exp_dir = Path("exp_dir")
view = reconstruct_sanitized_view(exp_dir)
scenarios = load_scenarios(exp_dir / "configuration" / "scenarios.json").scenarios
models = load_models_catalog(exp_dir / "configuration" / "models.json").models
part_plan = partition_plan_from_dict(read_json(exp_dir / "partitions" / "partition_plan.json"))

run_experiment_matrix(
    models,
    scenarios,
    part_plan,
    view,
    exp_dir / "runs",
    metrics=("rmse", "mae", "r2"),
    master_seed=42,
    outer_n_jobs=1,
    error_policy=ErrorPolicy.FAULT_TOLERANT,
    collect_train_metrics=True,
    overwrite=True,
)
verify_runs_gate(exp_dir)
```

### Bloco Independente 4B — CLI (`expml`)
```bash
expml run start --experiment-dir exp_dir -j 1 --error-policy fault_tolerant --metrics rmse mae r2 --collect-train-metrics --force
expml run status --experiment-dir exp_dir
expml run verify --experiment-dir exp_dir
```

**Parar e inspecionar após a Etapa 4B:**
- **O que foi gerado:** `runs/execution_state.json`, `runs/cells/*.json` e `runs/oof/oof_*.json`.
- **O que abrir primeiro:** `runs/execution_state.json`.

---

## Etapa 5: Consolidação e Inferência Estatística (`statistics/`)

**Por que existe:** Aplica consolidação descritiva sem coerção de falhas, adequação metodológica, testes pareados corrigidos (`Nadeau-Bengio`, `Wilcoxon`), tamanho de efeito ($d_z$), ajuste de multiplicidade (`Holm`/`BH`) e Fronteira de Pareto.

**Em qual ordem fazer:** (1) Carregar `part_plan`, `exec_state` e `cells`; (2) `consolidate_descriptive` → `evaluate_method_suitability` → `run_statistical_comparisons` → `synthesize_conclusions`; (3) salvar e validar `verify_statistics_gate`.

### Bloco Independente 5 — Script Python (retomando da Etapa 4B)
```python
from pathlib import Path
from experimental_ml.core.enums import MetricDirection
from experimental_ml.core.storage import read_json
from experimental_ml.orchestration import load_cell_artifacts, load_execution_state
from experimental_ml.stages import verify_statistics_gate
from experimental_ml.statistics import (
    ComparisonScope,
    ComparisonSpec,
    MultiplicityMethod,
    consolidate_descriptive,
    evaluate_method_suitability,
    run_statistical_comparisons,
    save_statistics_artifacts,
    synthesize_conclusions,
)
from experimental_ml.validation.codecs import partition_plan_from_dict

exp_dir = Path("exp_dir")
run_dir = exp_dir / "runs"
part_plan = partition_plan_from_dict(read_json(exp_dir / "partitions" / "partition_plan.json"))
exec_state = load_execution_state(run_dir)
cells = [load_cell_artifacts(cid, run_dir)[0] for cid in sorted(exec_state.cell_statuses.keys())]

cons = consolidate_descriptive(
    cells,
    total_folds_per_config=len(part_plan.folds),
    experiment_id=exec_state.experiment_id,
    partition_plan_id=part_plan.plan_id,
)
suit = evaluate_method_suitability(part_plan, cons)
comp_spec = ComparisonSpec(
    metrics_of_interest=("rmse",),
    metric_directions={"rmse": MetricDirection.MINIMIZE},
    comparison_scope=ComparisonScope.ALL_PAIRWISE,
    alpha=0.05,
    multiplicity_method=MultiplicityMethod.HOLM_BONFERRONI,
)
comp = run_statistical_comparisons(cons, part_plan, comp_spec, suit)
conc = synthesize_conclusions(cons, suit, comp, primary_metric="rmse", primary_direction=MetricDirection.MINIMIZE)

save_statistics_artifacts(exp_dir / "statistics", cons, suit, comp, conc, force=True)
verify_statistics_gate(exp_dir)
```

### Bloco Independente 5 — CLI (`expml`)
```bash
expml stats run --experiment-dir exp_dir --config exp_dir/stats_config.json --force
expml stats status --experiment-dir exp_dir
expml stats verify --experiment-dir exp_dir
```

**Parar e inspecionar após a Etapa 5:**
- **O que foi gerado:** `statistics/descriptive_consolidation.json`, `statistics/method_suitability.json`, `statistics/statistical_comparisons.json` e `statistics/structured_conclusion.json`.
- **O que abrir primeiro:** `statistics/structured_conclusion.json`.

---

## Etapa 6: Relatórios Científicos, Figuras e Reprodutibilidade (`reports/`, `reproducibility/`)

**Por que existe:** Desacopla a apresentação da execução pesada, permitindo gerar relatórios, tabelas e pacotes auditáveis com `checksums.sha256` sem retreinar modelos.

**Em qual ordem fazer:** (1) Carregar artefatos em modo somente leitura; (2) gerar `report.{md,html}`; (3) exportar e verificar pacote de reprodutibilidade.

### Bloco Independente 6 — Script Python (retomando da Etapa 5)
```python
from pathlib import Path
from experimental_ml.reporting import (
    PackageMode,
    ReportAudience,
    ReportContentSelection,
    build_reproducibility_package,
    load_experiment_artifacts_readonly,
    render_full_report,
    select_report_content,
)
from experimental_ml.stages import verify_report_gate

exp_dir = Path("exp_dir")
loaded = load_experiment_artifacts_readonly(exp_dir)
selection = select_report_content(loaded, ReportContentSelection(audience=ReportAudience.FULL_LAB))

reports_dir = exp_dir / "reports"
reports_dir.mkdir(parents=True, exist_ok=True)
(reports_dir / "report.md").write_text(
    render_full_report(loaded, fmt="markdown", selection=selection), encoding="utf-8"
)
(reports_dir / "report.html").write_text(
    render_full_report(loaded, fmt="html", selection=selection), encoding="utf-8"
)
build_reproducibility_package(
    loaded,
    exp_dir / "reproducibility_pkg",
    mode=PackageMode.REDUCED_NO_RAW_DATA,
    selection=selection,
    source_experiment_dir=exp_dir,
    force=True,
)
verify_report_gate(exp_dir / "reproducibility_pkg")
```

### Bloco Independente 6 — CLI (`expml`)
```bash
expml report generate --experiment-dir exp_dir --format both --audience FULL_LAB --force
expml report export --experiment-dir exp_dir --mode reduced_no_raw_data --output-dir exp_dir/pacote_submissao --force
expml report verify --experiment-dir exp_dir/pacote_submissao
```

**Parar e inspecionar após a Etapa 6:**
- **O que foi gerado:** `reports/report.md`, `reports/report.html` e `reproducibility_pkg/` (ou `pacote_submissao/`).
- **O que abrir primeiro:** `reports/report.html` no navegador.

---

## Verificação Executável Automatizada (Fluxo Python por Etapas)

```python
# executable-smoke-test
from pathlib import Path
import tempfile

from experimental_ml.core.enums import ErrorPolicy, MetricDirection, TaskType
from experimental_ml.core.storage import write_json_atomic
from experimental_ml.data import CsvFormatSpec, DatasetSchemaSpec, create_preparation_plan, load_dataset, profile_dataset, sanitize_dataset
from experimental_ml.data.codecs import dataset_descriptor_to_dict, dataset_profile_to_dict, preparation_plan_to_dict, sanitized_view_descriptor_to_dict
from experimental_ml.data.descriptors import DatasetDescriptor, SanitizedViewDescriptor
from experimental_ml.features import FeatureScenario, ScenarioMode, explore_features, save_scenarios, validate_scenarios
from experimental_ml.models import ModelCapabilities, ModelFamily, ModelSpec, ModelsCatalog, resolve_estimator_factory, save_models_catalog
from experimental_ml.orchestration import load_cell_artifacts, load_execution_state, run_experiment_matrix
from experimental_ml.reporting import ReportAudience, ReportContentSelection, load_experiment_artifacts_readonly, render_full_report, select_report_content
from experimental_ml.stages import reconstruct_sanitized_view
from experimental_ml.statistics import ComparisonScope, ComparisonSpec, consolidate_descriptive, evaluate_method_suitability, run_statistical_comparisons, save_statistics_artifacts, synthesize_conclusions
from experimental_ml.validation import EvaluationRegime, PartitionConfig, PartitionStrategy, build_partition_plan
from experimental_ml.validation.codecs import partition_plan_to_dict

with tempfile.TemporaryDirectory() as tmp:
    exp_dir = Path(tmp)
    csv_path = exp_dir / "dados.csv"
    rows = ["x1,x2,alvo"] + [f"{float(i)},{float(30 - i)},{float(2 * i + 1)}" for i in range(25)]
    csv_path.write_text("\n".join(rows) + "\n", encoding="utf-8")

    schema = DatasetSchemaSpec(target_col="alvo", task_type=TaskType.REGRESSION)
    bundle = load_dataset(str(csv_path), schema=schema, csv_format=CsvFormatSpec())
    profile = profile_dataset(bundle)
    plan = create_preparation_plan(profile, [])
    view = sanitize_dataset(bundle, profile, plan)
    write_json_atomic(exp_dir / "schema.json", {"target_col": "alvo", "task_type": "REGRESSION"}, overwrite=True)
    desc = DatasetDescriptor(
        dataset_hash=bundle.dataset_hash,
        raw_source_hash=bundle.raw_source_hash,
        raw_source_path=str(csv_path),
        n_observations=bundle.n_rows,
        n_columns=bundle.n_cols,
        column_names=bundle.column_names,
        column_types={c: str(bundle.columns[c].dtype) for c in bundle.columns},
        target_col="alvo",
        task_type="REGRESSION",
        schema_path=str(exp_dir / "schema.json"),
        csv_format=CsvFormatSpec(),
    )
    sv_desc = SanitizedViewDescriptor(
        dataset_hash=view.dataset_hash,
        source_dataset_hash=view.source_dataset_hash,
        source_plan_digest=view.source_plan_digest,
        n_observations=len(view.observation_ids),
        candidate_feature_cols=view.candidate_feature_cols,
        dropped_observation_ids=view.dropped_observation_ids,
        target_label_mapping=view.target_label_mapping,
        deferred_rules=view.deferred_rules,
    )
    write_json_atomic(exp_dir / "data" / "dataset_descriptor.json", dataset_descriptor_to_dict(desc), overwrite=True)
    write_json_atomic(exp_dir / "data" / "dataset_profile.json", dataset_profile_to_dict(profile), overwrite=True)
    write_json_atomic(exp_dir / "configuration" / "preparation_plan.json", preparation_plan_to_dict(plan), overwrite=True)
    write_json_atomic(exp_dir / "data" / "sanitized_view.json", sanitized_view_descriptor_to_dict(sv_desc), overwrite=True)

    view2 = reconstruct_sanitized_view(exp_dir)
    _ = explore_features(view2)
    sc = [FeatureScenario("todas", "Todas", "Todas as features", "Baseline", ScenarioMode.FIXED, tuple(view2.candidate_feature_cols))]
    save_scenarios(validate_scenarios(sc, view2), exp_dir / "configuration" / "scenarios.json", overwrite=True)

    ms = [ModelSpec("m1", "M1", ModelFamily.BASELINE, resolve_estimator_factory("DUMMY_BASELINE_MEAN"), ModelCapabilities(requires_fit=True), "Base", "Ref")]
    save_models_catalog(ModelsCatalog(models=tuple(ms)), exp_dir / "configuration" / "models.json", overwrite=True)
    pp = build_partition_plan(view2, PartitionConfig(strategy=PartitionStrategy.KFOLD, regime=EvaluationRegime.CV_ONLY, n_splits=3, master_seed=42))
    write_json_atomic(exp_dir / "partitions" / "partition_plan.json", partition_plan_to_dict(pp), overwrite=True)
    run_experiment_matrix(ms, sc, pp, view2, exp_dir / "runs", metrics=("rmse",), master_seed=42, error_policy=ErrorPolicy.FAULT_TOLERANT, overwrite=True)

    st = load_execution_state(exp_dir / "runs")
    cells = [load_cell_artifacts(cid, exp_dir / "runs")[0] for cid in sorted(st.cell_statuses.keys())]
    cons = consolidate_descriptive(cells, total_folds_per_config=len(pp.folds), experiment_id=st.experiment_id, partition_plan_id=pp.plan_id)
    suit = evaluate_method_suitability(pp, cons)
    comp = run_statistical_comparisons(cons, pp, ComparisonSpec(("rmse",), {"rmse": MetricDirection.MINIMIZE}, ComparisonScope.ALL_PAIRWISE), suit)
    conc = synthesize_conclusions(cons, suit, comp, primary_metric="rmse", primary_direction=MetricDirection.MINIMIZE)
    save_statistics_artifacts(exp_dir / "statistics", cons, suit, comp, conc, force=True)

    loaded = load_experiment_artifacts_readonly(exp_dir)
    sel = select_report_content(loaded, ReportContentSelection(audience=ReportAudience.FULL_LAB))
    md = render_full_report(loaded, fmt="markdown", selection=sel)
    assert "M1" in md
```
