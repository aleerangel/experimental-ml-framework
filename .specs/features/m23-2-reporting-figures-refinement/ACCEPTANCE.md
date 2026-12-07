# Roteiro de Aceitação — Submarco `M23.2` (`m23-2-reporting-figures-refinement`)

## 1. Pré-requisitos

- Branch `fix/m23-2-reporting-figures-refinement` ativa.
- Ambiente virtual `.venv` com dependências instaladas.

## 2. Validações Automatizadas

1. **Testes unitários de figuras e empacotamento:**
   ```bash
   .venv/bin/pytest tests/unit/reporting/test_reporting_figures.py tests/unit/reporting/test_reporting_packaging.py -v
   ```
2. **Suíte E2E do `M23.2` (`C1`–`C5`) + Auditoria `XCUT-02`:**
   ```bash
   .venv/bin/pytest tests/integration/reporting/test_m23_2_figures_refinement_e2e.py tests/integration/test_mvp_audit_invariants.py -v
   ```
3. **Suíte completa de regressão e validação TLC:**
   ```bash
   .venv/bin/pytest -q
   python3 .agent/skills/tlc-spec-driven/scripts/check_proofs.py m23-2-reporting-figures-refinement
   python3 .agent/skills/tlc-spec-driven/scripts/validate_verification.py m23-2-reporting-figures-refinement
   ```

## 3. Critérios Objetivos de Aprovação

- `C1`–`C5` verdes em `test_m23_2_figures_refinement_e2e.py` e `verification.md: PASS`.
- Validação visual final em projeto real pelo pesquisador (pendente até confirmação externa).
