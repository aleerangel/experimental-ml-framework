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
from experimental_ml.data.codecs import (
    dataset_profile_to_dict,
    preparation_plan_to_dict,
    sanitized_view_descriptor_to_dict,
)
from experimental_ml.features.visualization import generate_stage1_profile_visuals
from experimental_ml.stages import verify_preparation_gate

exp_dir = Path("exp_dir")
schema = DatasetSchemaSpec(target_col="alvo", task_type=TaskType.REGRESSION, group_col="grupo")
csv_fmt = CsvFormatSpec(delimiter=",", decimal=".", encoding="utf-8-sig", has_header=True)
bundle = load_dataset(str(exp_dir / "dados.csv"), schema=schema, csv_format=csv_fmt)

profile = profile_dataset(bundle, config=ProfileConfig())
generate_stage1_profile_visuals(bundle, profile, exp_dir, top_n=10)

plan = create_preparation_plan(profile, rules=[])
view = sanitize_dataset(bundle, profile, plan)

write_json_atomic(exp_dir / "data" / "dataset_profile.json", dataset_profile_to_dict(profile), overwrite=True)
write_json_atomic(exp_dir / "data" / "preparation_plan.json", preparation_plan_to_dict(plan), overwrite=True)
write_json_atomic(exp_dir / "data" / "sanitized_view.json", sanitized_view_descriptor_to_dict(view), overwrite=True)
```

### Bloco Independente 1 — CLI (`expml`)
```bash
expml data profile --data exp_dir/dados_exemplo.csv --schema exp_dir/schema.json --output-dir exp_dir --force
expml data sanitize --experiment-dir exp_dir --rules exp_dir/rules.json --force
```
*(Opções úteis de gráfico em `data profile`: `--top-n 10`, `--columns x1,x2`, `--all` ou `--no-plots`.)*

**Parar e inspecionar após a Etapa 1:**
- **O que foi gerado:** `data/dataset_profile.json`, `data/preparation_plan.json`, `data/sanitized_view.json`, `reports/dataset_profile.{md,html}` e `figures/profile_*.png`.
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
