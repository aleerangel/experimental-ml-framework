# Marco M16 — Roteiro Didático Completo (Script Python e CLI) e Paridade Documental (`RNF07`) Specification

**Approved**: 2026-11-30 - user: "aprovado"

## Problem Statement

A documentação atual do `experimental-ml-framework` apresenta visões resumidas das 6 etapas ([`02_tutorial_6_etapas.md`](../../docs/guia/02_tutorial_6_etapas.md)) e exemplos parciais de JSON ([`cli_schemas_json.md`](../../docs/referencia/cli_schemas_json.md)), mas ainda não oferece um roteiro didático completo em blocos independentes e retomáveis (permitindo parar, inspecionar artefatos e retomar ao final de qualquer etapa: 1, 2, 3, 4A, 4B, 5 ou 6) tanto em **Script Python** quanto em **CLI (`expml`)** para alunos de Iniciação Científica, nem uma referência exaustiva de configurações (obrigatório vs. opcional, valores válidos) com paridade estrita verificada contra o código-fonte em `src/`.

## Goals

- [ ] Entregar roteiro didático completo em blocos independentes e retomáveis (Etapas 1, 2, 3, 4A, 4B, 5 e 6) para **Script Python** e **CLI (`expml`)**, explicando *o quê*, *em qual ordem* e *por quê* cada etapa e configuração existe.
- [ ] Entregar referência completa de configurações (obrigatório vs. opcional e valores válidos) cobrindo todas as estruturas exigidas em `RNF07` e `ROADMAP_EVOLUCAO.md` Categoria 8 item 3.
- [ ] Explicar a estrutura completa de diretórios do experimento (`data/`, `configuration/`, `partitions/`, `runs/`, `statistics/`, `reports/`, `figures/`, `reproducibility/`) e indicar, etapa por etapa, quais artefatos são gerados e o que abrir primeiro para inspeção.
- [ ] Garantir **paridade estrita** e ausência de contradições entre a nova documentação, os guias/referências existentes e o código real em `src/` (`test_documentation_integrity.py` + exemplos sintéticos `RNF02`/`AD-012`).

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
| --- | --- |
| Alterações na API Python em `src/` (simplificação ergonômica por etapa — Categoria 6 item 3) | Explicitamente fora de escopo neste marco; alocado para marcos futuros. |
| Flags CLI de `M13` (`--check-ks-drift`, `--analyze-oof-residuals`) e `M15` (`inner_model_threads`) | Marcos `M13` e `M15` ainda não implementados; documentação deve refletir estritamente o código atual (com `M14` incluído). |
| Exemplos com datasets externos ou domínios aplicados específicos | Proibido por `RNF02` e `AD-012`; todos os exemplos devem usar dados sintéticos agnósticos a domínio. |

---

## Assumptions & Open Questions

Every ambiguity is resolved or recorded here - nothing is left silently unclear.

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Organização dos novos documentos | Criar `docs/guia/04_roteiro_completo_python_cli.md` e `docs/referencia/configuracoes_completas.md`, auditando e alinhando `docs/guia/00..03`, `docs/referencia/{cli_catalogo,cli_schemas_json,api_python}.md`, `docs/README.md` e `README.md` | Entrega guia completo para IC e referência exaustiva sem gerar ambiguidade ou discordância com documentos existentes. | y |
| Base de código de referência | Branch `docs/m16-didactic-guide-parity` criada a partir de `feat/m14-exploratory-visualizations` (`792f65e`) | Garante paridade com as opções de visualização do `M14` (`top_n`, `columns`, `all`, `no_plots`) sem alterar `main` antes do aceite de `M14`. | y |
| Verificação automatizada de paridade | Ampliar `tests/unit/test_documentation_integrity.py` com smoke tests executáveis Python/CLI por etapa e checagem de flags CLI/assinaturas contra `src/` | Impede regressão documental silenciosa e comprova executabilidade real dos exemplos. | y |

**Open questions:** none - all resolved or logged above

---

## User Stories

### P1: Roteiro Didático em Blocos Independentes (Etapas 1–6, Python e CLI) ⭐ MVP

**User Story**: As an undergraduate researcher (IC) with little prior Data Science experience, I want a step-by-step didactic guide in independent blocks for Stages 1 to 6 in both Python and CLI so that I can stop, inspect generated artifacts, and resume at the end of any stage.

**Why P1**: Atende ao núcleo pedagógico do `RNF07` para alunos de Iniciação Científica.

**Acceptance Criteria** (each line is one EARS pattern):

1. The system SHALL provide `docs/guia/04_roteiro_completo_python_cli.md` organized into independent, resumable blocks for Stages `1`, `2`, `3`, `4A`, `4B`, `5`, and `6`, each containing parallel **Script Python** and **CLI (`expml`)** workflows.
2. WHEN presenting each stage (`1` through `6`) THEN the documentation SHALL explicitly explain **what** to do, **in what order**, and **why** the stage and its methodological rules exist.
3. WHEN a researcher completes any stage block (`1`, `2`, `3`, `4A`, `4B`, `5`, or `6`) THEN the guide SHALL provide concrete instructions to stop, inspect generated artifacts, and resume in the next stage (reloading persisted JSON/artifacts from `experiment_dir` in Python or running the next `expml` subcommand).
4. The guide SHALL use exclusively domain-agnostic synthetic examples (`RNF02`, `AD-012`) with zero external repository or domain-specific references.

**Independent Test**: Executar os blocos `# executable-smoke-test` do guia em `tests/unit/test_documentation_integrity.py` simulando parada e retomada entre etapas em diretório temporário.

---

### P1: Referência Completa de Configurações e Mapa de Artefatos ⭐ MVP

**User Story**: As a researcher configuring an experiment, I want a complete reference of every configuration object/JSON (mandatory vs. optional fields, valid values) and the exact directory/artifact layout per stage so that I know what to configure and what to open first.

**Why P1**: Elimina tentativa e erro ao configurar `schema.json`, regras intra-fold, pré-processamento, tuning, partições, execução, estatística e relatórios.

**Acceptance Criteria** (each line is one EARS pattern):

1. The system SHALL provide `docs/referencia/configuracoes_completas.md` documenting mandatory vs. optional fields and valid values for all required configs: `DatasetSchemaSpec`/`schema.json`, `CsvFormatSpec`/`csv_format`, `ProfileConfig`, `PreparationPlan`/`PreparationRule`/`rules.json` (including `DEFER_INTRA_FOLD`), plot options (`top_n`, `columns`, `all`, `no_plots`), `FeatureScenario`/`scenarios.json`, `ModelSpec`/`models.json`, `TwoLayerPreprocessingSpec`, `HyperparameterSearchSpec`, `PartitionConfig`/`partition.json`, `run_experiment_matrix`/`expml run`, `ComparisonSpec`/Pareto/`stats_config.json`, and `reporting`/`expml report`.
2. The documentation SHALL describe the complete experiment directory layout (`data/`, `configuration/`, `partitions/`, `runs/`, `statistics/`, `reports/`, `figures/`, `reproducibility/`) and list, stage by stage, which artifacts are generated and **what to open first** for inspection.

**Independent Test**: Verificar via inspeção e testes de integridade que todas as 13 famílias de configuração e os 8 diretórios de experimento estão documentados com nomes e valores válidos idênticos aos tipos em `src/experimental_ml/`.

---

### P1: Paridade Estrita e Consistência entre Documentos e Código (`src/`) ⭐ MVP

**User Story**: As a maintainer, I want all existing and new documentation to have zero contradictions and strict parity with `src/` so that students never encounter broken flags, outdated symbol names, or conflicting instructions.

**Why P1**: Garante confiabilidade e evita divergências entre `docs/guia/`, `docs/referencia/` e `src/`.

**Acceptance Criteria** (each line is one EARS pattern):

1. WHEN existing guides and references (`docs/guia/00..03`, `docs/referencia/{cli_catalogo,cli_schemas_json,api_python}.md`, `docs/README.md`, `README.md`) are audited THEN the documentation SHALL contain zero contradictions or ambiguities regarding CLI flags, Python signatures, artifact paths, or stage order.
2. The test suite in `tests/unit/test_documentation_integrity.py` SHALL verify AST validity of Python snippets, public import resolution, CLI subcommand/flag parity against `src/experimental_ml/cli/main.py`, Markdown link/anchor integrity, and executable smoke tests for Python and CLI workflows.
3. The system SHALL preserve `src/` runtime behavior unchanged (zero edits to `src/experimental_ml/`).

**Independent Test**: Executar `.venv/bin/pytest tests/unit/test_documentation_integrity.py -v` e `git diff --name-only` confirmando ausência de alterações em `src/`.

---

## Edge Cases

- IF a documentation snippet uses conceptual/incomplete pseudocode THEN it SHALL be marked `# conceptual` only when not meant for execution, while all Stage 1–6 resumable guide snippets remain valid Python (`ast.parse`) and real `expml` commands.
- IF `DEFER_INTRA_FOLD` is configured in `rules.json` / `PreparationRule` THEN the guide SHALL explicitly document the mandatory `parameters` (`imputation_strategy` in `MEAN|MEDIAN|MODE` for `E1_FEATURE_MISSING`, `encoding_strategy` in `ORDINAL|FREQUENCY` for `E1_CATEGORICAL_UNENCODED`).
- IF a researcher stops after Stage 1, 2, 3, 4A, 4B, or 5 THEN the guide SHALL indicate the exact stage gate function (`verify_*_gate`) or CLI `verify` command that validates readiness before the next stage.

---

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| GUIDE-01 | P1: Roteiro Didático Blocos Independentes (Etapas 1–6) | Execute | Verified |
| GUIDE-02 | P1: Roteiro Didático Blocos Independentes (Etapas 1–6) | Execute | Verified |
| GUIDE-03 | P1: Referência Completa de Configurações | Execute | Verified |
| GUIDE-04 | P1: Mapa de Diretórios e Artefatos por Etapa | Execute | Verified |
| GUIDE-05 | P1: Paridade Estrita e Consistência Documental | Execute | Verified |
| GUIDE-06 | P1: Paridade Estrita e Consistência Documental | Execute | Verified |

**Coverage:** 6 total, 6 mapped to tasks, 0 unmapped

---

## Sources

- `docs/engenharia_software/ESPECIFICACAO_REQUISITOS.md` (`RNF07`, `RNF02`, `AD-012`)
- `docs/engenharia_software/ROADMAP_EVOLUCAO.md` (Categoria 8, item 3)
- `tests/unit/test_documentation_integrity.py`

---

## Success Criteria

- [ ] `docs/guia/04_roteiro_completo_python_cli.md` e `docs/referencia/configuracoes_completas.md` publicados, completos e sem contradições com `docs/guia/00..03` e `docs/referencia/*`.
- [ ] Todos os 5 níveis de `tests/unit/test_documentation_integrity.py` + checagem de paridade CLI/Python e smoke tests executáveis aprovados, sem alterações em `src/`.
