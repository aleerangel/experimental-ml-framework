# Registro de Validação e Decisão de Aceite — Marco M16 (`RNF07`)

> **Marco:** `M16` (`m16-didactic-guide-parity`)  
> **Branch:** `docs/m16-didactic-guide-parity`  
> **Commit Verificado:** `aea071d`  
> **Data:** 30 de Novembro de 2026

---

## 1. Ambiente Computacional

- **OS:** Linux
- **Python:** `3.12.16` (`.venv`)
- **Runner:** `pytest 9.2.0`

## 2. Evidências Automatizadas (`proofs.md` e `verification.md`)

- `check_proofs.py m16-didactic-guide-parity` no commit `aea071d`: **6/6 aprovados** (`C1`–`C5` + `Build: .venv/bin/pytest -q`), árvore limpa.
- Suíte completa do projeto: **668 testes aprovados** (`665` base com `M14` + `3` novos testes de paridade documental em `test_documentation_integrity.py`).
- Verificação independente (`verification.md`, `author != verifier`): **`PASS`**, 0 achados abertos (`C1`–`C5` todos `yes`).

## 3. Evidências da Validação de Aceitação (`ACCEPTANCE.md`)

- `pytest tests/unit/test_documentation_integrity.py -v`: **7/7 aprovados** (incluindo execução ponta a ponta dos blocos `# executable-smoke-test` e validação gramatical de todos os comandos `expml` via `build_parser()`).
- `git diff --name-only feat/m14-exploratory-visualizations..HEAD -- src/`: vazio (**0 alterações em `src/`**).
- Leitura pedagógica opcional por aluno/orientador de IC: `PENDENTE` (não impeditivo ao aceite técnico, pois todos os exemplos Python e CLI foram validados executavelmente).

## 4. Decisão Formal de Aceite

- **Decisão:** **`APROVADO`**
- **Justificativa:** Todos os requisitos `GUIDE-01`..`GUIDE-06` (`RNF07` + `ROADMAP_EVOLUCAO.md` Categoria 8 item 3) foram entregues, verificados por agente independente (`PASS`) e validados com paridade estrita contra `src/` (**668/668 testes aprovados**, zero alterações em `src/`).
