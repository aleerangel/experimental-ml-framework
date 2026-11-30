# Marco M16 — Design Documental e de Paridade (`RNF07`)

## 1. Arquitetura Documental (Zero Contradições)

```text
docs/README.md (Portal)
  ├── docs/guia/00_comecando_do_zero.md          (10 linhas / primeiro contato)
  ├── docs/guia/01_inicio_rapido.md               (Básico vs. Granular)
  ├── docs/guia/02_tutorial_6_etapas.md           (Visão executiva das 6 etapas)
  ├── docs/guia/03_interpretando_resultados.md    (Leitura estatística & diagnósticos)
  ├── docs/guia/04_roteiro_completo_python_cli.md [NOVO] Roteiro IC em blocos independentes e retomáveis (1, 2, 3, 4A, 4B, 5, 6) Python + CLI
  └── docs/referencia/
        ├── api_python.md                         (Índice da API pública)
        ├── cli_catalogo.md                       (Catálogo de comandos e flags expml)
        ├── cli_schemas_json.md                   (Exemplos rápidos JSON)
        └── configuracoes_completas.md            [NOVO] Obrigatório vs. Opcional, valores válidos e Mapa de Diretórios/Artefatos
```

## 2. Estrutura de `docs/guia/04_roteiro_completo_python_cli.md`

Para cada etapa (`1`, `2`, `3`, `4A`, `4B`, `5`, `6`):
1. **Por que esta etapa existe** (explicação didática para alunos de IC).
2. **O que fazer e em qual ordem** (pré-condições e portão de entrada).
3. **Bloco Independente — Via Script Python** (código autocontido que lê os artefatos persistidos da etapa anterior no `experiment_dir` e persiste os da etapa atual).
4. **Bloco Independente — Via CLI (`expml`)** (subcomandos reais com flags exatas).
5. **Parar e Inspecionar** (quais arquivos foram gerados em `experiment_dir`, o que abrir primeiro e como validar com `verify_*_gate` / `expml ... verify` antes de retomar na etapa seguinte).

## 3. Estrutura de `docs/referencia/configuracoes_completas.md`

- **Parte A — Mapa do Diretório do Experimento:** `data/`, `configuration/`, `partitions/`, `runs/`, `statistics/`, `reports/`, `figures/`, `reproducibility/` (propósito, etapa geradora, arquivos e o que abrir primeiro).
- **Parte B — Referência Exaustiva das 13 Configurações:** tabelas *Campo | Obrigatório? | Tipo / Valores Válidos | Padrão | Efeito* para:
  1. `DatasetSchemaSpec` / `schema.json`
  2. `CsvFormatSpec` / `csv_format`
  3. `ProfileConfig`
  4. `PreparationPlan` / `PreparationRule` / `rules.json` (incluindo `DEFER_INTRA_FOLD`)
  5. Opções de gráficos (`top_n`, `columns`, `all`, `no_plots` / `generate_plots`, `plot_top_n`)
  6. `FeatureScenario` / `scenarios.json`
  7. `ModelSpec` / `models.json`
  8. `TwoLayerPreprocessingSpec`
  9. `HyperparameterSearchSpec`
  10. `PartitionConfig` / `partition.json`
  11. `run_experiment_matrix` / `expml run`
  12. `ComparisonSpec` / Pareto / `stats_config.json`
  13. `reporting` (`ReportContentSelection`, `ReportAudience`, `ReportFamily`) / `expml report`

## 4. Verificação Automatizada de Paridade (`test_documentation_integrity.py`)

- Manter os 5 níveis existentes (links/âncoras, `ast.parse`, imports públicos, comandos `expml`, `# executable-smoke-test`).
- Adicionar:
  - Checagem de paridade entre `VALID_EXPML_COMMANDS` + flags documentadas e os subparsers reais de `experimental_ml.cli.main.build_parser()`.
  - Checagem de presença das 13 configurações e 8 diretórios em `docs/referencia/configuracoes_completas.md` e das 7 etapas (`1`, `2`, `3`, `4A`, `4B`, `5`, `6`) em `docs/guia/04_roteiro_completo_python_cli.md`.
  - Smoke test executável em Python e CLI percorrendo parada e retomada entre etapas com dados sintéticos (`RNF02`/`AD-012`).
