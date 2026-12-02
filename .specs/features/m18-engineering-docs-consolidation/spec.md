# Marco M18 — Enxugamento da Documentação de Engenharia (`docs/engenharia_software/`) Specification

**Approved**: 2026-12-02 - user: "aprovado "

## Problem Statement

Atualmente `docs/engenharia_software/` acumula 8 arquivos com sobreposição de estado executivo, históricos de marcos já concluídos e registros extensos de auditoria e validação já resolvidos (`main`: `d4ef82a`). O Marco `M18` consolida `docs/engenharia_software/` em exatamente **4 documentos essenciais e sem sobreposição** (`ESPECIFICACAO_REQUISITOS.md`, `ARQUITETURA_E_CONTRATOS.md`, `PROCESSO_DE_ACEITE_DE_MARCOS.md` e `ROADMAP_EVOLUCAO.md`), preservando o histórico no Git e todas as pendências abertas.

## Goals

- [ ] Manter exclusivamente 4 arquivos em `docs/engenharia_software/` (`ESPECIFICACAO_REQUISITOS.md`, `ARQUITETURA_E_CONTRATOS.md`, `PROCESSO_DE_ACEITE_DE_MARCOS.md`, `ROADMAP_EVOLUCAO.md`).
- [ ] Remover da árvore ativa `ETAPA_ATUAL_ENGENHARIA.md`, `AUDITORIA_TECNICA_DO_MVP.md`, `PLANO_DE_VALIDACAO_DO_MVP.md` e `REGISTRO_DE_VALIDACAO_DO_MVP.md`.
- [ ] Atualizar todos os links internos para os 4 arquivos removidos em `README.md`, `docs/README.md`, `docs/REFERENCIAS_E_FUNDAMENTACAO.md` e nos 4 arquivos mantidos em `docs/engenharia_software/`.
- [ ] Preservar intactos `.specs/STATE.md`, diretórios históricos em `.specs/features/` e `src/experimental_ml/`.

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
| --- | --- |
| Alterações em `.specs/STATE.md` ou `.specs/features/` históricos | Restrição explícita do Marco `M18`; estado TLC histórico deve permanecer intocado. |
| Alterações em `src/experimental_ml/` | Marco estritamente documental. |
| Itens futuros da Onda 2 (Categoria 8, item 6: reescrita de guias práticos e enxugamento de `notebooks/`) | Alocados para a Onda 2 conforme `ROADMAP_EVOLUCAO.md`. |

---

## Assumptions & Open Questions

Every ambiguity is resolved or recorded here - nothing is left silently unclear.

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Destino do resumo executivo de `ETAPA_ATUAL_ENGENHARIA.md` | Consolidar em `PROCESSO_DE_ACEITE_DE_MARCOS.md`, atualizando regra §3.9 e apontando `CA02` na tabela §5 para `ROADMAP_EVOLUCAO.md` | Definido no escopo aprovado do Marco `M18`. | y |
| Conteúdo preservado em `ROADMAP_EVOLUCAO.md` | Remover descrições extensas/duplicadas de marcos concluídos e Seção 3 histórica; manter apenas pendências ativas (`M13`/`VAL-ENH-008`/D2, `M15`/`RF4.4`), frentes da Onda 2 e roteiro essencial de validação externa `CA02` | Definido no escopo aprovado do Marco `M18` (`d4ef82a`). | y |

**Open questions:** none - all resolved or logged above

---

## User Stories

### P1: Consolidação de `docs/engenharia_software/` em 4 Documentos Essenciais ⭐ MVP

**User Story**: As a maintainer, I want `docs/engenharia_software/` reduced to 4 non-overlapping documents while preserving active roadmap items, acceptance governance, and external validation (`CA02`), so that engineering documentation stays maintainable and free of broken links.

**Why P1**: Entrega o escopo integral do Marco `M18` definido em `ROADMAP_EVOLUCAO.md` §4.4b.

**Acceptance Criteria** (each line is one EARS pattern):

1. The system SHALL contain in `docs/engenharia_software/` exclusively the 4 files `ESPECIFICACAO_REQUISITOS.md`, `ARQUITETURA_E_CONTRATOS.md`, `PROCESSO_DE_ACEITE_DE_MARCOS.md`, and `ROADMAP_EVOLUCAO.md`.
2. The system SHALL remove `ETAPA_ATUAL_ENGENHARIA.md`, `AUDITORIA_TECNICA_DO_MVP.md`, `PLANO_DE_VALIDACAO_DO_MVP.md`, and `REGISTRO_DE_VALIDACAO_DO_MVP.md` from `docs/engenharia_software/`.
3. The system SHALL consolidate the executive summary in `PROCESSO_DE_ACEITE_DE_MARCOS.md`, update rule §3.9 removing `ETAPA_ATUAL_ENGENHARIA.md`, and point `CA02` in §5 to `ROADMAP_EVOLUCAO.md`.
4. The system SHALL streamline `ROADMAP_EVOLUCAO.md` to retain only active pending items (`M13`/`VAL-ENH-008`/D2, `M15`/`RF4.4`), Wave 2 fronts, and the essential `CA02` external validation guide.

**Independent Test**: Verificar `ls -1 docs/engenharia_software/` e o conteúdo de `PROCESSO_DE_ACEITE_DE_MARCOS.md` e `ROADMAP_EVOLUCAO.md`.

---

### P1: Atualização de Links e Preservação de Restrições ⭐ MVP

**User Story**: As a maintainer, I want all references to the removed files updated across active documentation and all tests and TLC scripts passing without touching `.specs/STATE.md` or `src/`, so that zero broken links or regressions are introduced.

**Why P1**: Garante integridade documental (`test_documentation_integrity.py`, `test_m11_4_wave1_polish_e2e.py`) e compatibilidade com `validate_verification.py`.

**Acceptance Criteria** (each line is one EARS pattern):

1. WHEN `pytest tests/unit/test_documentation_integrity.py` and `pytest tests/integration/reporting/test_m11_4_wave1_polish_e2e.py` execute THEN all tests SHALL pass with zero broken Markdown links or anchors across `README.md`, `docs/README.md`, `docs/REFERENCIAS_E_FUNDAMENTACAO.md`, and `docs/engenharia_software/`.
2. The system SHALL preserve `docs/engenharia_software/PROCESSO_DE_ACEITE_DE_MARCOS.md` at the exact path expected by `validate_verification.py`.
3. The system SHALL leave `.specs/STATE.md`, historical `.specs/features/*` directories, and `src/experimental_ml/` unmodified.

**Independent Test**: Executar `.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/integration/reporting/test_m11_4_wave1_polish_e2e.py -v` e `git diff --name-only main..HEAD -- .specs/STATE.md src/`.

---

## Edge Cases

- IF `docs/REFERENCIAS_E_FUNDAMENTACAO.md` contains anchor links to `#val-enh-006` or `#val-enh-007` in `REGISTRO_DE_VALIDACAO_DO_MVP.md` THEN those links SHALL be updated to point to `ROADMAP_EVOLUCAO.md` or removed cleanly so `test_markdown_links_and_anchors_valid` passes.
- IF `README.md` is updated THEN it SHALL remain `<= 160` lines without ` ```python ` blocks (`test_readme_lean_structure_and_pointers`).

---

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| ENG-01 | P1: Consolidação em 4 Documentos Essenciais | Verify | Verified |
| ENG-02 | P1: Consolidação em 4 Documentos Essenciais | Verify | Verified |
| ENG-03 | P1: Atualização de Links e Preservação de Restrições | Verify | Verified |
| ENG-04 | P1: Atualização de Links e Preservação de Restrições | Verify | Verified |

**Coverage:** 4 total, 4 mapped to tasks (T1–T5), 0 unmapped ✅

---

## Sources

- `docs/engenharia_software/ROADMAP_EVOLUCAO.md` (§4.4b item 0 — Marco `M18`, commit `d4ef82a`)
- `tests/unit/test_documentation_integrity.py`
- `tests/integration/reporting/test_m11_4_wave1_polish_e2e.py`

---

## Success Criteria

- [x] `docs/engenharia_software/` contém exatamente os 4 arquivos definidos (`C1`).
- [x] `pytest tests/unit/test_documentation_integrity.py` e `pytest tests/integration/reporting/test_m11_4_wave1_polish_e2e.py` passam 100%, sem links quebrados (`C2`).
- [x] `PROCESSO_DE_ACEITE_DE_MARCOS.md` preservado para `validate_verification.py`; `.specs/STATE.md`, `.specs/features/` históricos e `src/experimental_ml/` inalterados (`C3`).
- [x] Pendências abertas (`VAL-ENH-008`/D2 em `M13`, `M15`/`RF4.4`, Onda 2 e `CA02`) permanecem rastreadas em `ROADMAP_EVOLUCAO.md` (`C4`).
