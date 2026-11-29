# M12 — Documentation Consolidation & Contract Alignment Specification

**Approved**: 2026-11-28 - user: "aprovado"

## Problem Statement

A auditoria integral de 369 arquivos documentais do `experimental-ml-framework` (`expml`) revelou contradições normativas (`P0`), ausência de Fonte Única da Verdade (SSOT) com duplicação histórica em 4 arquivos de engenharia, defasagem pós-`M8`–`M11.4` em guias, referências de API/CLI e notebooks pré-M10, além de dívidas de governança TLC em marcos recentes. Este marco consolida, corrige e reorganiza toda a documentação ativa, alinha os exports públicos de `M11.2` (`D1`) e formaliza os adiamentos e contratos aprovados (`D2`–`D5`), preservando integralmente o histórico `M1`–`M7`.

## Goals

- [ ] Eliminar 100% das contradições `P0` e defasagens `P1` em `README.md`, `docs/`, `notebooks/` e marcos ativos (`.specs/features/m8`–`m11.4` e `pos-*`).
- [ ] Estabelecer Fontes Únicas da Verdade (SSOT) sem duplicação histórica entre `ARQUITETURA_E_CONTRATOS.md`, `ETAPA_ATUAL_ENGENHARIA.md` e `PROCESSO_DE_ACEITE_DE_MARCOS.md`.
- [ ] Alinhar `statistics/__all__` e `reporting/__all__` aos símbolos públicos de `M11.2` (`D1`) e validar 100% da suíte automatizada (`pytest tests/`).
- [ ] Formalizar o adiamento das flags CLI de `M11.2` (`D2`) e preservar integralmente `.specs/features/m1`–`m7` (`D5`).

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
| --- | --- |
| Implementação de `--check-ks-drift` e `--analyze-oof-residuals` na CLI (`M11.2`) | Adiada formalmente pela decisão `D2` para subtarefa/marco futuro em `cmd_stats.py` / `cmd_quickrun.py`. |
| Edição ou reescrita de `.specs/features/m1-*` a `m7-*` | Preservados integralmente como registros históricos pela decisão `D5`. |
| Alterações de lógica algorítmica em `src/experimental_ml/` além de `__init__.py` | Restrição explícita de consolidação documental sem mudanças silenciosas de comportamento (`D3`, `D4`). |

---

## Assumptions & Open Questions

Every ambiguity is resolved or recorded here - nothing is left silently unclear.

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| `D1` — Exports públicos `M11.2` | Exportar em `statistics.__all__` (`KSTestResult`, `ResidualDistributionFit`, `FeatureDriftRecord`, `PartitionDriftReport`, `OofResidualsDiagnosticEntry`, `ks_2samp`, `ks_normal_lilliefors`, `compare_normal_vs_student_t`, `compute_partition_ks_drift`, `analyze_oof_residuals_map`) mantendo `partition_drift_to_dict` e `oof_residuals_to_dict` internos; exportar `render_residuals_diagnostic_figure` em `reporting.__all__`. | Aprovação `D1` (Opção A) com verificação prévia para não promover codecs JSON internos. | y |
| `D2` — Flags CLI de `M11.2` | Preservar o requisito CLI em `m11-2/spec.md`, registrar pendência/adiamento em `m11-2/RESULTS.md`, `ACCEPTANCE.md`, `PROCESSO_DE_ACEITE_DE_MARCOS.md`, `REGISTRO_DE_VALIDACAO_DO_MVP.md` e `ROADMAP_EVOLUCAO.md`. | Aprovação `D2` (Opção B — adiamento formal TLC). | y |
| `D3` — Desigualdade em `temporal_split` | Atualizar `ARQUITETURA_E_CONTRATOS.md §3.4` para $\max(t_{\text{train}}) \le \min(t_{\text{val}})$ em empates (`REV-M2-10`), sem alterar código. | Aprovação `D3` (Opção A). | y |
| `D4` — Saneamento de `m8/spec.md` | Atualizar `m8/spec.md:79` para `(float("nan"), MetricStatus.UNDEFINED_NAN)` conforme `design.md`, `verification.md` e `ADR-005`. | Aprovação `D4` (Opção A). | y |
| `D5` — Histórico `M1`–`M7` e bytecode | Preservar integralmente `.specs/features/m1`–`m7`, mantendo `.specs/features/m1-integrity-review/probes/__pycache__/` intocado (não rastreado pelo Git e ignorado por `.gitignore`). | Aprovação `D5` (Opção A) e delegação de decisão sobre bytecode ao agente. | y |
| Usuário GitHub em URLs Colab/GitHub | Manter `aleerangel` em todas as URLs de `README.md`, `docs/README.md` e `RESULTS.md`. | Confirmado pelo usuário (`aleerangel` é o usuário real). | y |
| Branch de trabalho pós-`M11.4` | Executar em branch dedicada `docs/m12-consolidation-alignment` criada a partir de `main` após merge de `M11.4`. | Confirmado pelo usuário e regra `GEMINI.md`. | y |

**Open questions:** none - all resolved or logged above (required before the spec is confirmed).

---

## User Stories

### P1: Exports Públicos `M11.2` e Referência Técnica Fiel ⭐ MVP

**User Story:** As a researcher using `experimental-ml`, I want the public Python API, CLI catalog, and JSON schemas to match the actual implementation so that imports, function calls, and configuration files work without `ImportError`, `AttributeError`, or schema errors.

**Why P1:** Eliminates `P0`/`P1` contract breakages between documentation and runtime (`D1`, `D2`).

**Acceptance Criteria:**

1. WHEN `experimental_ml.statistics` and `experimental_ml.reporting` are imported THEN the system SHALL expose in `__all__` the 10 public `M11.2` symbols (`KSTestResult`, `ResidualDistributionFit`, `FeatureDriftRecord`, `PartitionDriftReport`, `OofResidualsDiagnosticEntry`, `ks_2samp`, `ks_normal_lilliefors`, `compare_normal_vs_student_t`, `compute_partition_ks_drift`, `analyze_oof_residuals_map`) and `render_residuals_diagnostic_figure`, while keeping `partition_drift_to_dict` and `oof_residuals_to_dict` internal.
2. The system SHALL document in `docs/referencia/api_python.md` 100% of `run_experiment` parameters, `table_to_dataframe`, `execution_backend`, and the exact `__all__` symbols of all 11 subpackages with zero unlisted or nonexistent symbols.
3. The system SHALL document in `docs/referencia/cli_catalogo.md` `--collect-train-metrics` on `expml quickrun` and `expml run start` and match `build_parser()` options and exit codes (`0`, `1`, `2`).
4. The system SHALL replace `"MISSING_TARGET"` with `"E1_TARGET_MISSING"` in `docs/referencia/cli_schemas_json.md` and document all optional fields for the 6 CLI JSON schemas.

**Independent Test:** Run programmatic check verifying `api_python.md` against `__all__` and `inspect.signature(run_experiment)`, `cli_catalogo.md` against `build_parser()`, and `pytest tests/unit/test_documentation_integrity.py`.

---

### P1: Correção de Contradições Normativas, Guias e Notebooks ⭐ MVP

**User Story:** As a researcher following guides and notebooks, I want guides, engineering contracts, and interactive notebooks to reflect post-`M10`/`M11` behavior accurately so that examples execute cleanly and produce valid scientific outputs.

**Why P1:** Fixes broken Python examples (`ReportAudience.SCIENTIFIC_PAPER`), `XCUT-02` contradictions, and the `lssvm_qsolver` scientific bug in Notebook 04 and Practical Guide 06.

**Acceptance Criteria:**

1. WHEN `docs/guias_praticos/08_fluxo_desacoplado_jupyter_relatorios.md` is inspected THEN the system SHALL use `ReportAudience.ARTICLE_COMPACT` and describe the post-`M10` `XCUT-02` boundary (`matplotlib`/`pandas` in presentation layer).
2. WHEN `docs/guias_praticos/06_variantes_algoritmo_lssvm.md` and `notebooks/04_avancado_variantes_lssvm_prognose_florestal.ipynb` are executed THEN the system SHALL differentiate `"solver_quantico"` from `"rbf_classico"`, fix `lssvm_qkernel` scaling/capabilities, persist stage descriptors so Tables A/B/C are populated, and remove dead code (`render_table_markdown`, `[:380]`).
3. WHEN `notebooks/01` through `04` are executed sequentially THEN the system SHALL store updated post-`M10` Matplotlib SVG outputs in `pt-BR` and pass `pytest tests/unit/test_notebooks_execution.py` with exit code `0`.
4. The system SHALL align `ARQUITETURA_E_CONTRATOS.md §3.1` to the 16 finding codes of `data/profiling.py`, update `§3.4` for `<=` timestamp ties (`D3`), incorporate `M9`–`M11.4` contracts in `ARQUITETURA_E_CONTRATOS.md`, `ESPECIFICACAO_REQUISITOS.md`, `REFERENCIAS_E_FUNDAMENTACAO.md`, `docs/guia/02_tutorial_6_etapas.md`, and `README.md` (`651` tests).

**Independent Test:** Run `pytest tests/unit/test_documentation_integrity.py tests/unit/test_notebooks_execution.py` and verify Notebook 04 distinct metrics per variant.

---

### P1: Governança SSOT, Registro de Adiamentos (`D2`) e Preservação Histórica (`D5`) ⭐ MVP

**User Story:** As a project maintainer, I want a single source of truth for milestone history, synchronized validation records, and formal TLC tracking of deferred CLI requirements so that project state is unambiguous.

**Why P1:** Eliminates conflicting test counts (`581`/`611`/`632`/`651`), syncs `REGISTRO_DE_VALIDACAO_DO_MVP.md`, and enforces `D2`, `D4`, `D5`.

**Acceptance Criteria:**

1. The system SHALL consolidate milestone history exclusively in `docs/engenharia_software/PROCESSO_DE_ACEITE_DE_MARCOS.md §5`, slim `ETAPA_ATUAL_ENGENHARIA.md` to an executive snapshot (~60–80 lines), remove redundant `§7` milestone prose from `ARQUITETURA_E_CONTRATOS.md`, and label `AUDITORIA_TECNICA_DO_MVP.md` as a historical snapshot (2026-11-24).
2. WHEN `REGISTRO_DE_VALIDACAO_DO_MVP.md`, `PLANO_DE_VALIDACAO_DO_MVP.md`, and `ROADMAP_EVOLUCAO.md` are inspected THEN the system SHALL match summary table statuses with all 22 detailed cards, use exit code `2` (never `4`), mark `M8`–`M11` as completed in Wave 1, and register the `M11.2` CLI flags deferral (`D2`) as an open future task.
3. WHEN `.specs/features/m8`–`m11-4` and `pos-*` are inspected THEN the system SHALL update `m8/spec.md:79` to `UNDEFINED_NAN` (`D4`), record the `M11.2` CLI deferral in `m11-2/RESULTS.md` and `ACCEPTANCE.md` (`D2`), fix API/CLI errors in `M9`–`M11.4` `ACCEPTANCE.md` and `tasks.md` handoffs, and record supersession notes in `pos-2b` and `exploratory-features-visualization`.
4. The system SHALL preserve `.specs/features/m1-*` through `m7-*` with zero modifications (`git diff .specs/features/m[1-7]*` empty) (`D5`).

**Independent Test:** Run `git diff .specs/features/m[1-7]*` (empty), `pytest tests/ -q` (all passing), and inspect `REGISTRO_DE_VALIDACAO_DO_MVP.md` + `m11-2/RESULTS.md`.

---

## Edge Cases

- IF a test in `tests/` asserts `XCUT-02` AST purity or specific symbols in `__all__` THEN the system SHALL preserve AST purity (`test_mvp_audit_invariants.py`) and pass the full `pytest tests/` suite.
- IF `notebooks/03` or `04` imports from `experimental_ml.core.enums` THEN the system SHALL update those imports to the top-level `experimental_ml.core` public API.
- IF `README.md` is updated with `651` tests and `M11` THEN the system SHALL keep `README.md` under `160` lines as enforced by `tests/unit/test_documentation_integrity.py`.

---

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| M12-01 | P1: Exports Públicos M11.2 e Referência Técnica Fiel (`DOC-API-01`) | Execute | Done |
| M12-02 | P1: Exports Públicos M11.2 e Referência Técnica Fiel (`DOC-IMP-01`) | Specify | Pending |
| M12-03 | P1: Correção de Contradições Normativas, Guias e Notebooks (`DOC-INC-01`) | Specify | Pending |
| M12-04 | P1: Correção de Contradições Normativas, Guias e Notebooks (`DOC-INC-02`) | Specify | Pending |
| M12-05 | P1: Correção de Contradições Normativas, Guias e Notebooks (`DOC-INC-03`) | Specify | Pending |
| M12-06 | P1: Correção de Contradições Normativas, Guias e Notebooks (`DOC-IMP-02`) | Specify | Pending |
| M12-07 | P1: Correção de Contradições Normativas, Guias e Notebooks (`DOC-IMP-03`) | Specify | Pending |
| M12-08 | P1: Correção de Contradições Normativas, Guias e Notebooks (`DOC-MAN-01`) | Specify | Pending |
| M12-09 | P1: Governança SSOT, Registro de Adiamentos e Preservação Histórica (`DOC-ORG-01`) | Specify | Pending |
| M12-10 | P1: Governança SSOT, Registro de Adiamentos e Preservação Histórica (`DOC-ORG-02`) | Specify | Pending |
| M12-11 | P1: Governança SSOT, Registro de Adiamentos e Preservação Histórica (`DOC-INC-04`) | Specify | Pending |
| M12-12 | P1: Governança SSOT, Registro de Adiamentos e Preservação Histórica (`DOC-INC-05`) | Specify | Pending |
| M12-13 | P1: Governança SSOT, Registro de Adiamentos e Preservação Histórica (`DOC-PEN-01`) | Specify | Pending |
| M12-14 | P1: Governança SSOT, Registro de Adiamentos e Preservação Histórica (`DOC-HIS-01`) | Specify | Pending |
| M12-15 | P1: Governança SSOT, Registro de Adiamentos e Preservação Histórica (`DOC-HIS-02`) | Specify | Pending |
