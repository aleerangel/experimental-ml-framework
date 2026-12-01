# Marco M17 — Consolidação e Enxugamento da Documentação do Pesquisador (`RNF07`) Specification

**Approved**: 2026-12-01 - user: "aprovado "

## Problem Statement

A documentação ativa do pesquisador está fragmentada em 20 arquivos distribuídos entre `docs/guia/`, `docs/guias_praticos/` (`01`–`09`), `docs/referencia/`, `docs/README.md` e `docs/REFERENCIAS_E_FUNDAMENTACAO.md`, gerando duplicação de conteúdo entre guias e referências e acoplamento de `tests/unit/test_documentation_integrity.py` aos caminhos legados. O Marco `M17` consolida a documentação ativa do pesquisador em **5 documentos principais na raiz de `docs/`** (mais `docs/REFERENCIAS_E_FUNDAMENTACAO.md`), removendo `docs/guia/`, `docs/referencia/` e `docs/guias_praticos/` da árvore ativa sem perder nenhum requisito `RNF07` nem quebrar a paridade com `src/`.

## Goals

- [ ] Consolidar a documentação ativa do pesquisador em exatamente 5 arquivos na raiz de `docs/` (`docs/README.md`, `docs/guia_pratico_6_etapas.md`, `docs/guia_resultados_estatistica.md`, `docs/referencia_cli_configuracoes.md`, `docs/referencia_api_python.md`) + `docs/REFERENCIAS_E_FUNDAMENTACAO.md`.
- [ ] Remover da árvore ativa `docs/guia/`, `docs/referencia/` e `docs/guias_praticos/` (preservados no histórico Git).
- [ ] Preservar integralmente todos os requisitos `RNF07` (roteiro em blocos independentes e retomáveis Etapas 1–6 em Python e CLI, todas as 13 configurações obrigatório vs. opcional, mapa dos 8 diretórios e "o que abrir primeiro") com paridade estrita contra `src/`.
- [ ] Atualizar links em `README.md`, `docs/`, `notebooks/03_tour_6_etapas.ipynb` e atualizar `tests/unit/test_documentation_integrity.py` para os novos caminhos.

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
| --- | --- |
| Enxugamento de `docs/engenharia_software/` | Alocado na Categoria 8, item 5 / Onda 2 conforme `ROADMAP_EVOLUCAO.md` §4.4b. |
| Reescrita dos guias práticos avançados (`01`–`08`) | Apenas `09` (essencial prático) entra em `guia_resultados_estatistica.md`; tópicos avançados ficam no histórico Git / backlog futuro. |
| Enxugamento ou melhoria dos `notebooks/` | Fora de escopo do `M17`, exceto atualização do link quebrado em `notebooks/03_tour_6_etapas.ipynb`. |
| Alterações em `src/experimental_ml/` | Marco estritamente documental e de testes documentais. |

---

## Assumptions & Open Questions

Every ambiguity is resolved or recorded here - nothing is left silently unclear.

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Estrutura alvo de `docs/` | Exatamente 5 documentos do pesquisador na raiz de `docs/` + `REFERENCIAS_E_FUNDAMENTACAO.md` (além de `docs/engenharia_software/` intocado) | Definido explicitamente em `ROADMAP_EVOLUCAO.md` §4.4b item 1. | y |
| Comportamento de blocos Python executáveis | Todos os blocos Python em `docs/guia_pratico_6_etapas.md` (não marcados `# conceptual`) executam limpos em `test_hard_12_readme_python_blocks_execute_cleanly` e `test_documentation_integrity.py` | Garante paridade real com `src/` sem quebrar testes de integração existentes. | y |

**Open questions:** none - all resolved or logged above

---

## User Stories

### P1: Consolidação dos 5 Documentos do Pesquisador na Raiz de `docs/` ⭐ MVP

**User Story**: As a researcher or IC student, I want all researcher documentation consolidated into 5 clear documents at `docs/` root so that I can learn the 6-stage workflow, interpret statistics, and check CLI/Python configs without navigating 20 fragmented files.

**Why P1**: Entrega o objetivo central do Marco `M17` definido em `ROADMAP_EVOLUCAO.md` §4.4b item 1.

**Acceptance Criteria** (each line is one EARS pattern):

1. The system SHALL contain in `docs/` root (excluding `docs/engenharia_software/`) exactly the 5 researcher documents (`docs/README.md`, `docs/guia_pratico_6_etapas.md`, `docs/guia_resultados_estatistica.md`, `docs/referencia_cli_configuracoes.md`, `docs/referencia_api_python.md`) plus `docs/REFERENCIAS_E_FUNDAMENTACAO.md`.
2. The system SHALL remove `docs/guia/`, `docs/referencia/`, and `docs/guias_praticos/` from the active working tree.
3. The system SHALL preserve in `docs/guia_pratico_6_etapas.md` the quickstart overview plus independent, resumable blocks for Stages `1`, `2`, `3`, `4A`, `4B`, `5`, and `6` in both **Script Python** and **CLI (`expml`)** with stop-and-inspect instructions and `# executable-smoke-test`.
4. The system SHALL consolidate in `docs/guia_resultados_estatistica.md` the result interpretation guide (`03`) and practical statistical inference summary (`09`).
5. The system SHALL consolidate in `docs/referencia_cli_configuracoes.md` the CLI catalog (`build_parser()`), JSON schemas, all 13 configuration families (mandatory vs. optional, valid values), and the 8-directory experiment artifact map without duplicating the step-by-step tutorial.
6. The system SHALL maintain `docs/referencia_api_python.md` lean and aligned with `experimental_ml` public exports in `src/`.

**Independent Test**: Verificar estrutura de `docs/` e executar `pytest tests/unit/test_documentation_integrity.py -v`.

---

### P1: Atualização de Links, Notebooks e Testes de Integridade/Paridade ⭐ MVP

**User Story**: As a maintainer, I want all links in `README.md`, `docs/`, and `notebooks/03_tour_6_etapas.ipynb` plus `tests/unit/test_documentation_integrity.py` updated to the consolidated paths so that zero broken links or outdated path assertions remain.

**Why P1**: Evita links quebrados e garante paridade contínua CLI ↔ Python ↔ `src/`.

**Acceptance Criteria** (each line is one EARS pattern):

1. WHEN `tests/unit/test_documentation_integrity.py` runs THEN all relative Markdown links/anchors, Python AST/imports, CLI `build_parser()` parity, `# executable-smoke-test`, and `RNF07` structural checks SHALL pass against the 5 consolidated documents.
2. The system SHALL update `README.md`, `notebooks/03_tour_6_etapas.ipynb`, and `docs/engenharia_software/ESPECIFICACAO_REQUISITOS.md` (`RNF07`) to point exclusively to the consolidated `docs/` root paths (zero links to removed `docs/guia/`, `docs/referencia/`, or `docs/guias_praticos/`).
3. The system SHALL preserve `src/experimental_ml/` unchanged (`0` diffs in `src/`).

**Independent Test**: Executar `.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/integration/test_m1_foundation_integration.py tests/integration/test_mvp_audit_invariants.py -v`.

---

## Edge Cases

- IF a Python snippet in `docs/guia_resultados_estatistica.md` or `docs/referencia_api_python.md` is illustrative/partial THEN it SHALL be tagged `# conceptual` on its first line so `test_hard_12_readme_python_blocks_execute_cleanly` does not fail on incomplete snippets, while all Stage 1–6 blocks in `docs/guia_pratico_6_etapas.md` remain executable.
- IF `README.md` exceeds 160 lines or contains ` ```python ` blocks THEN `test_readme_lean_structure_and_pointers` SHALL fail; therefore `README.md` MUST remain `<= 160` lines without Python code blocks.

---

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| CONS-01 | P1: Consolidação dos 5 Documentos na Raiz de `docs/` | Execute | Verified |
| CONS-02 | P1: Consolidação dos 5 Documentos na Raiz de `docs/` | Execute | Verified |
| CONS-03 | P1: Consolidação dos 5 Documentos na Raiz de `docs/` | Execute | Verified |
| CONS-04 | P1: Atualização de Links, Notebooks e Testes | Execute | Verified |
| CONS-05 | P1: Atualização de Links, Notebooks e Testes | Execute | Verified |

**Coverage:** 5 total, 5 mapped to tasks, 0 unmapped

---

## Sources

- `docs/engenharia_software/ROADMAP_EVOLUCAO.md` (§4.4b item 1 — Marco `M17`)
- `docs/engenharia_software/ESPECIFICACAO_REQUISITOS.md` (`RNF07`, `RNF02`)
- `tests/unit/test_documentation_integrity.py`

---

## Success Criteria

- [ ] Exatamente 5 documentos do pesquisador na raiz de `docs/` + `REFERENCIAS_E_FUNDAMENTACAO.md`, com `docs/guia/`, `docs/referencia/` e `docs/guias_praticos/` removidos.
- [ ] Paridade estrita CLI ↔ Python ↔ `src/` preservada, `pytest tests/unit/test_documentation_integrity.py` e suíte completa aprovados, sem alterações em `src/`.
