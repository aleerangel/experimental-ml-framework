# Registro de Validação e Decisão de Aceite — Marco M17 (`RNF07`)

> **Marco:** `M17` (`m17-researcher-docs-consolidation`)  
> **Branch:** `docs/m17-researcher-docs-consolidation`  
> **Commit Verificado:** `b14e454`  
> **Data:** 01 de Dezembro de 2026

---

## 1. Ambiente Computacional

- **OS:** Linux
- **Python:** `3.12.16` (`.venv`)
- **Runner:** `pytest 9.2.0`

## 2. Evidências Automatizadas (`proofs.md` e `verification.md`)

- `check_proofs.py m17-researcher-docs-consolidation` no commit `b14e454`: **10/10 aprovados** (`C1`–`C9` + `Build: .venv/bin/pytest -q`), árvore limpa.
- Suíte completa do projeto: **670 testes aprovados** (`668` base + `test_m17_consolidated_docs_layout_and_cleanup` + `test_m17_zero_src_changes`).
- Verificação independente (`verification.md`, `author != verifier`): os 3 achados de granularidade de checks (`C3`–`C5`) foram fechados em `d3be05a` e `b14e454` (`C1`–`C9` todos `yes`).

## 3. Evidências da Validação de Aceitação (`ACCEPTANCE.md`)

- `ls -1 docs/`: exatamente os 5 documentos consolidados do pesquisador (`README.md`, `guia_pratico_6_etapas.md`, `guia_resultados_estatistica.md`, `referencia_cli_configuracoes.md`, `referencia_api_python.md`) + `REFERENCIAS_E_FUNDAMENTACAO.md` + `engenharia_software/`; pastas `docs/guia/`, `docs/referencia/` e `docs/guias_praticos/` ausentes.
- `pytest tests/unit/test_documentation_integrity.py tests/integration/test_m1_foundation_integration.py -v`: **13/13 aprovados** (inclui paridade `build_parser()`, todos os blocos Python executáveis em `docs/` e `test_m17_zero_src_changes`).
- Leitura pedagógica opcional por aluno/orientador de IC: `PENDENTE` (não impeditivo ao aceite técnico).

## 4. Decisão Formal de Aceite

- **Decisão:** **`APROVADO`**
- **Justificativa:** Todos os requisitos `CONS-01`..`CONS-05` (`RNF07` + `ROADMAP_EVOLUCAO.md` §4.4b item 1) foram cumpridos, verificados (`10/10` em `proofs.md`, achados fechados em `d3be05a`/`b14e454`) e validados com **670/670 testes aprovados** e zero alterações em `src/`.
