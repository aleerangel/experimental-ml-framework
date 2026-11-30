# Registro de Validação e Decisão de Aceite — Marco M14 (`SPEC-EXP-VIS`)

> **Marco:** `M14` (`m14-exploratory-visualizations`)  
> **Branch:** `feat/m14-exploratory-visualizations`  
> **Commit de Implementação Verificado:** `5519fde`  
> **Data:** 30 de Novembro de 2026

---

## 1. Ambiente Computacional

- **OS:** Linux
- **Python:** `3.12.16` (`.venv`)
- **Runner:** `pytest 9.2.0`
- **Dependências visuais:** `matplotlib>=3.7.0` (backend `Agg`, lazy import em `features/visualization.py`)

## 2. Evidências Automatizadas (`proofs.md` e `verification.md`)

- `check_proofs.py m14-exploratory-visualizations` no commit `5519fde`: **9/9 aprovados** (`C1`–`C8` + `Build: .venv/bin/pytest -q`), árvore limpa.
- Suíte completa do projeto: **665 testes coletados e aprovados** (`651` base + `14` novos testes do `M14`).
- Verificação independente (`verification.md`, `author != verifier`): **`PASS`**, 0 achados abertos (`C1`–`C8` todos `yes`).

## 3. Evidências da Validação de Aceitação (`ACCEPTANCE.md`)

Executado o roteiro público com `expml init`, `expml data profile`, `expml data sanitize` e `expml features explore` em `/tmp/expml_m14_accept` (removido após validação):
- `expml data profile`: saída `Dataset profiled: 30 rows x 3 columns` e `Profile visuals: 3 PNG(s), reports/dataset_profile.md, reports/dataset_profile.html` (sem hashes no `stdout`).
- `expml features explore`: gerou `figures/target_rel_x1.png`, `figures/target_rel_x2.png` e integrou ao relatório `reports/exploratory_features.{md,html}` sem criar `configuration/scenarios.json`.
- Inspeção visual humana direta das imagens PNG/HTML em navegador/visualizador: opcional (`PENDENTE` caso o pesquisador deseje inspeção estética manual adicional; contratos de geração, formato PNG válido e conteúdo textual verificados automaticamente).

## 4. Decisão Formal de Aceite

- **Decisão:** **`APROVADO`**
- **Justificativa:** Todos os requisitos `RF1.8` (`VIS-01`..`VIS-04`), `RF2.1` Grupo 2 (`VIS-05`..`VIS-07`) e invariantes (`VIS-08`: `XCUT-02`, `CLI-10`, `CLI-11`) foram implementados, verificados por agente independente (`PASS`) e validados via interfaces públicas (`665/665` testes aprovados).
