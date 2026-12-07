# Roteiro de Aceitação — Marco `M23` (`m23-reporting-figures-overhaul`)

## 1. Pré-requisitos

- Branch `feat/m23-reporting-figures-overhaul` ativa.
- Ambiente virtual `.venv` com dependências instaladas (`numpy`, `matplotlib`, `pandas`, `pytest`).

## 2. Validações Automatizadas (Interfaces Públicas)

1. **Testes unitários de figuras da Etapa 6 e Etapa 2:**
   ```bash
   .venv/bin/pytest tests/unit/reporting/test_reporting_figures.py tests/unit/features/test_exploratory_visualization.py -v
   ```
2. **Suíte E2E e de estresse do `M23` (`C1`–`C5`) + auditoria AST `XCUT-02`:**
   ```bash
   .venv/bin/pytest tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py tests/integration/test_mvp_audit_invariants.py -v
   ```
3. **Suíte completa de regressão do framework:**
   ```bash
   .venv/bin/pytest -q
   ```
4. **Provas e validação TLC:**
   ```bash
   python3 .agent/skills/tlc-spec-driven/scripts/check_proofs.py m23-reporting-figures-overhaul
   python3 .agent/skills/tlc-spec-driven/scripts/validate_verification.py m23-reporting-figures-overhaul
   ```

## 3. Critérios Objetivos de Aprovação

- `C1`: Filtros `FULL_LAB`/`CUSTOM`/Família F aplicados corretamente; `primary_metric` em índice `0`; figuras multi-métrica geradas e embutidas.
- `C2`: Nenhum arquivo *placeholder* `total_configs`; entradas `OMITTED_NO_DATA` presentes no manifesto; zero `nan`/`N/A` no título de resíduos.
- `C3`: Estresse com $\ge 56$ configurações, nomes $> 40$ chars, baseline extremo e $p > 30$ na Etapa 2 renderiza SVG, PNG (300 DPI) e PDF sem erros.
- `C4`: *Dumbbell* Treino vs. Validação e diagnóstico do líder OOF (regressão e classificação) gerados em modo somente-leitura (`CA-E6-01`).
- `C5`: Tema Okabe-Ito via `mpl.rc_context`, zero legendas redundantes, zero strings técnicas cruas e zero `scipy` (`XCUT-02`).
