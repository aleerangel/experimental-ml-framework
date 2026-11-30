# Roteiro Didático Completo em Blocos Independentes: Python e CLI (`RNF07`)

Este guia foi escrito para alunos de **Iniciação Científica** (mesmo no primeiro contato com Ciência de Dados). Ele divide um experimento completo em **7 blocos independentes e retomáveis** (Etapas **1**, **2**, **3**, **4A**, **4B**, **5** e **6**).

Você pode **parar ao final de qualquer etapa**, abrir os arquivos gerados para inspecionar os dados/resultados e **retomar exatamente da etapa seguinte** usando o mesmo diretório `exp_dir/` — seja por **Script Python** ou pela **CLI (`expml`)**.

> **Referência completa de parâmetros e valores válidos:** Consulte [Configurações Completas e Mapa de Artefatos](../referencia/configuracoes_completas.md).

---

## 0. Preparação Inicial e Estrutura do Diretório `exp_dir/`

Antes de começar, crie uma pasta para o seu experimento (ex.: `exp_dir/`) e um CSV sintético de exemplo (sem vínculo com nenhum domínio específico, conforme `RNF02`/`AD-012`).

### Via Script Python (Preparando base sintética)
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

### Via CLI (`expml`)
```bash
expml init --output-dir exp_dir --force
```

**Estrutura de diretórios gerada ao longo das etapas:**
- `data/`: metadados estruturais, perfil diagnóstico, plano de preparação e visão saneada (Etapa 1).
- `configuration/`: catálogos validados `scenarios.json` (Etapa 2) e `models.json` (Etapa 3).
- `partitions/`: plano de divisões `partition_plan.json` e índices `splits.csv.gz` (Etapa 4A).
- `runs/`: estado de execução `execution_state.json`, células `cells/` e predições OOF `oof/` (Etapa 4B).
- `statistics/`: consolidação descritiva, testes estatísticos, Pareto e conclusão estruturada (Etapa 5).
- `reports/` e `figures/`: relatórios `.md`/`.html`, tabelas e gráficos `.png` (Etapas 1, 2 e 6).
- `reproducibility/`: pacote hermético com `checksums.sha256` (Etapa 6 `export`).

---

## Etapa 1: Entrada, Triagem Diagnóstica e Saneamento Explícito

**Por que existe:** Garante que o arquivo de dados seja lido com a formatação correta (delimitador, decimal, codificação), sem alterar os dados brutos, e que problemas estruturais (valores ausentes, colunas categóricas, constantes) sejam diagnosticados antes de qualquer divisão ou treinamento.

**Em qual ordem fazer:**
1. Definir o esquema (`DatasetSchemaSpec` / `schema.json`) e, se necessário, a formatação CSV (`CsvFormatSpec` / `csv_format`).
2. Carregar e perfilar os dados (`load_dataset` + `profile_dataset` / `expml data profile`).
3. Criar o plano explícito de preparação (`create_preparation_plan` + `sanitize_dataset` / `expml data sanitize`), usando `DEFER_INTRA_FOLD` quando houver valores ausentes ou categorias que precisam de tratamento dentro de cada dobra.
4. Validar o portão da Etapa 1 (`verify_preparation_gate`).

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
from experimental_ml.data.descriptors import DatasetDescriptor, SanitizedViewDescriptor
from experimental_ml.data.codecs import (
    dataset_descriptor_to_dict,
    dataset_profile_to_dict,
    preparation_plan_to_dict,
    sanitized_view_descriptor_to_dict,
)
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
*(Opções úteis de gráfico em `data profile`: `--top-n 10`, `--columns x1,x2`, `--all` ou `--no-plots`.)*

**Parar e inspecionar após a Etapa 1:**
- **O que foi gerado:** `data/dataset_profile.json`, `configuration/preparation_plan.json`, `data/sanitized_view.json`, `reports/dataset_profile.{md,html}` e `figures/profile_*.png`.
- **O que abrir primeiro:** Abra `reports/dataset_profile.html` no navegador para inspecionar as distribuições e os achados diagnósticos; em seguida confira `data/dataset_profile.json`.

---

## Etapa 2: Análise Exploratória e Cenários de Features

**Por que existe:** Permite investigar associações com o alvo e redundância entre preditores na base completa (rotulada explicitamente como `EXPLORATORY_FULL_DATA`) **sem vazar** escolhas para a avaliação. Os cenários (`FeatureScenario`) definem conjuntos fixos (`FIXED`) ou seleções dinâmicas calculadas estritamente dentro de cada dobra (`DYNAMIC`).

**Em qual ordem fazer:**
1. Reconstruir a visão saneada da Etapa 1 (`reconstruct_sanitized_view`).
2. Rodar a análise exploratória (`explore_features` + gráficos Grupo 2 / `expml features explore`).
3. Definir e validar os cenários de atributos (`validate_scenarios` + `save_scenarios` / `expml features scenarios`).
4. Validar o portão da Etapa 2 (`verify_scenarios_gate` / `expml features verify`).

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

**Por que existe:** Garante que cada execução receba uma instância limpa do modelo (sem contaminação de pesos entre dobras), que o pré-processamento seja ajustado exclusivamente no treino da dobra (`TwoLayerPreprocessingSpec`) e que a busca de hiperparâmetros (`HyperparameterSearchSpec`) ocorra em validação cruzada aninhada (*Nested CV*), sem consultar dados de teste.

**Em qual ordem fazer:**
1. Definir cada `ModelSpec` (com `ModelCapabilities`, opcionalmente `TwoLayerPreprocessingSpec` e `HyperparameterSearchSpec`) ou editar `models.json`.
2. Validar e persistir o catálogo (`ModelsCatalog`, `save_models_catalog` / `expml models validate`).
3. Validar o portão da Etapa 3 (`verify_models_gate` / `expml models verify`).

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
- **O que abrir primeiro:** `configuration/models.json` para conferir `model_id`, `estimator_factory`, `preprocessing` e `search_spec`.

---

## Etapa 4A: Particionamento Compartilhado (`PartitionPlan`)

**Por que existe:** Todos os modelos e cenários precisam ser avaliados exatamente nas mesmas divisões de treino/validação (e holdout final, se configurado), evitando vazamento entre observações do mesmo grupo (`GROUP_KFOLD`) ou do futuro (`TEMPORAL`).

**Em qual ordem fazer:**
1. Definir `PartitionConfig` (ou `partition.json`).
2. Gerar e persistir `PartitionPlan`, `splits.csv.gz` e `splits_schema.json` (`build_partition_plan` / `expml partition build`).
3. Validar o portão da Etapa 4A (`verify_partition_gate` / `expml partition verify`).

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

part_cfg = PartitionConfig(
    strategy=PartitionStrategy.KFOLD,
    regime=EvaluationRegime.CV_ONLY,
    n_splits=5,
    master_seed=42,
)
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
- **O que abrir primeiro:** `partitions/partition_plan.json` para conferir o número de dobras (`n_splits`), o regime e os tamanhos de treino/validação.

---

## Etapa 4B: Execução Matricial com Checkpointing (`runs/`)

**Por que existe:** Executa cada combinação `(modelo, cenário, dobra)` de forma isolada, gravando checkpoints em disco para permitir retomada em caso de interrupção (`resume`) e isolando falhas (`FAULT_TOLERANT`) sem mascarar erros como zero.

**Em qual ordem fazer:**
1. Recarregar os artefatos validados das Etapas 1–4A (`SanitizedDatasetView`, `ScenariosCatalog`, `ModelsCatalog`, `PartitionPlan`).
2. Executar a matriz (`run_experiment_matrix` / `expml run start`).
3. Conferir o status e validar o portão da Etapa 4B (`verify_runs_gate` / `expml run verify`).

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
*(Se uma execução for interrompida, retome com `expml run resume --experiment-dir exp_dir`.)*

**Parar e inspecionar após a Etapa 4B:**
- **O que foi gerado:** `runs/execution_state.json`, `runs/cells/*.json` e `runs/oof/oof_*.json`.
- **O que abrir primeiro:** `runs/execution_state.json` (verifique se todas as células estão `COMPLETED` e quantas falharam).

---

## Etapa 5: Consolidação e Inferência Estatística (`statistics/`)

**Por que existe:** Comparar modelos apenas pela média entre dobras ignora a dependência entre conjuntos de treino sobrepostos e o risco de falsos positivos em múltiplas comparações. Esta etapa consolida métricas, verifica adequação metodológica, aplica Nadeau-Bengio, Wilcoxon, tamanho de efeito ($d_z$), ajuste de multiplicidade e Fronteira de Pareto.

**Em qual ordem fazer:**
1. Carregar `PartitionPlan`, `ExecutionState` e resultados das células (`load_cell_artifacts`).
2. Consolidar estatísticas descritivas (`consolidate_descriptive`) e adequação metodológica (`evaluate_method_suitability`).
3. Executar comparações pareadas (`run_statistical_comparisons`), Pareto opcional (`compute_pareto_frontier`) e síntese (`synthesize_conclusions`), persistindo com `save_statistics_artifacts`.
4. Validar o portão da Etapa 5 (`verify_statistics_gate` / `expml stats verify`).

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
- **O que foi gerado:** `statistics/descriptive_consolidation.json`, `statistics/method_suitability.json`, `statistics/statistical_comparisons.json`, `statistics/structured_conclusion.json` (e `pareto_frontier.json` quando configurado).
- **O que abrir primeiro:** `statistics/structured_conclusion.json` para ver o líder observado, o status de evidência estatística e eventuais alertas metodológicos.

---

## Etapa 6: Relatórios Científicos, Figuras e Reprodutibilidade (`reports/`, `reproducibility/`)

**Por que existe:** Desacopla a apresentação da execução pesada. Você pode gerar relatórios em Markdown/HTML, tabelas CSV/LaTeX, figuras e pacotes herméticos com `checksums.sha256` quantas vezes quiser sem retreinar nenhum modelo.

**Em qual ordem fazer:**
1. Carregar os artefatos em modo somente leitura (`load_experiment_artifacts_readonly`).
2. Selecionar público/famílias (`select_report_content`) e gerar relatório (`render_full_report` / `expml report generate`).
3. Opcionalmente exportar pacote de reprodutibilidade (`build_reproducibility_package` / `expml report export`) e verificar sua integridade (`expml report verify`).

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
- **O que foi gerado:** `reports/report.md`, `reports/report.html` e `pacote_submissao/checksums.sha256` (ou `reproducibility/`).
- **O que abrir primeiro:** `reports/report.html` no navegador para leitura completa das tabelas, figuras e conclusões estatísticas.

---

## Verificação Executável Automatizada (Fluxo Python por Etapas)

O bloco abaixo é executado automaticamente pela suíte de integridade documental para garantir que a sequência de retomada entre etapas funciona com dados sintéticos:

```python
# executable-smoke-test
from pathlib import Path
import tempfile

from experimental_ml.core.enums import ErrorPolicy, MetricDirection, TaskType
from experimental_ml.core.storage import write_json_atomic
from experimental_ml.data import CsvFormatSpec, DatasetSchemaSpec, create_preparation_plan, load_dataset, profile_dataset, sanitize_dataset
from experimental_ml.data.descriptors import DatasetDescriptor, SanitizedViewDescriptor
from experimental_ml.data.codecs import dataset_descriptor_to_dict, dataset_profile_to_dict, preparation_plan_to_dict, sanitized_view_descriptor_to_dict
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

    # Retomada na Etapa 2
    view2 = reconstruct_sanitized_view(exp_dir)
    _ = explore_features(view2)
    sc = [FeatureScenario("todas", "Todas", "Todas as features", "Baseline", ScenarioMode.FIXED, tuple(view2.candidate_feature_cols))]
    save_scenarios(validate_scenarios(sc, view2), exp_dir / "configuration" / "scenarios.json", overwrite=True)

    # Retomada na Etapa 3 e 4A/4B
    ms = [ModelSpec("m1", "M1", ModelFamily.BASELINE, resolve_estimator_factory("DUMMY_BASELINE_MEAN"), ModelCapabilities(requires_fit=True), "Base", "Ref")]
    save_models_catalog(ModelsCatalog(models=tuple(ms)), exp_dir / "configuration" / "models.json", overwrite=True)
    pp = build_partition_plan(view2, PartitionConfig(strategy=PartitionStrategy.KFOLD, regime=EvaluationRegime.CV_ONLY, n_splits=3, master_seed=42))
    write_json_atomic(exp_dir / "partitions" / "partition_plan.json", partition_plan_to_dict(pp), overwrite=True)
    run_experiment_matrix(ms, sc, pp, view2, exp_dir / "runs", metrics=("rmse",), master_seed=42, error_policy=ErrorPolicy.FAULT_TOLERANT, overwrite=True)

    # Retomada na Etapa 5 e 6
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

