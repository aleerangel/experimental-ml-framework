# Roteiro de Validação e Aceitação — Marco M14 (`SPEC-EXP-VIS`)

> **Marco:** `M14` — Visualização Exploratória Univariada (Etapa 1 — `RF1.8`) e Relação com o Alvo (Etapa 2 — `RF2.1` Grupo 2)  
> **Branch:** `feat/m14-exploratory-visualizations`

---

## 1. Pré-requisitos de Ambiente

```bash
source .venv/bin/activate
expml --help
```

## 2. Validação via Interfaces Públicas

### 2.1 Etapa 1 via CLI (`expml data profile`)

```bash
expml init --output-dir /tmp/expml_m14_demo --force
expml data profile \
  --data /tmp/expml_m14_demo/dados_exemplo.csv \
  --schema /tmp/expml_m14_demo/schema.json \
  --output-dir /tmp/expml_m14_demo \
  --force
```

**Resultado esperado:**
- Criação de `reports/dataset_profile.md`, `reports/dataset_profile.html` e `figures/profile_*.png` (incluindo o alvo e até `top_n=10` preditores).
- `artifacts/dataset_profile.json` e `dataset_hash` preservados; nenhum hash criptográfico impresso no `stdout` (`CLI-11`).
- Com `--no-plots`, nenhum `PNG` ou `.md`/`.html` da Etapa 1 é gerado.

### 2.2 Etapa 2 via CLI (`expml features explore`)

```bash
expml data sanitize --experiment-dir /tmp/expml_m14_demo --rules /tmp/expml_m14_demo/rules.json
expml features explore --experiment-dir /tmp/expml_m14_demo --force
```

**Resultado esperado:**
- Criação de `figures/target_rel_*.png` integrados a `reports/exploratory_features.md` e `reports/exploratory_features.html`.
- Presença do aviso metodológico explícito de que associação visual/condicional com o alvo não equivale à importância preditiva.
- `configuration/scenarios.json` **não** é criado automaticamente (`CA-E2-01`).

### 2.3 Fluxo Integrado (`expml quickrun` e `run_experiment`)

```bash
expml quickrun --experiment-dir /tmp/expml_m14_demo
```

E via API Python:

```python
from experimental_ml import run_experiment

summary = run_experiment(
    data="/tmp/expml_m14_demo/dados_exemplo.csv",
    target="alvo",
    task="regression",
    models={"baseline": "DUMMY_BASELINE_MEAN"},
    output_dir="/tmp/expml_m14_py",
    generate_plots=True,
    plot_top_n=10,
)
```

## 3. Classificação dos Testes

- **Unidade (`tests/unit/features/test_stage1_univariate_visualization.py`, `test_stage2_target_relationship_visualization.py`):** Seleção de colunas, renderização numérica/categórica, `NaN`, constantes, alta cardinalidade (`> 15`), omissão registrada e aviso metodológico.
- **Integração / CLI (`tests/integration/cli/test_m14_data_profile_visuals.py`, `tests/integration/features/test_m14_features_explore_visuals.py`, `tests/integration/test_m14_pipeline_quickrun_visuals.py`):** Execução ponta a ponta na CLI e `run_experiment`, além de `test_mvp_audit_invariants.py` (`XCUT-02`).
- **Validação Manual:** Inspeção visual opcional dos arquivos `PNG` e `.html` gerados no roteiro acima.
