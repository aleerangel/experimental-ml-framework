# Resultados de Aceitação — Marco `M23` (`m23-reporting-figures-overhaul`)

- **Data**: 2026-12-07
- **Branch**: `feat/m23-reporting-figures-overhaul`
- **Commits**: `c8281ff` (`T1`), `46bf600` (`T2`), `35a6a6f` (`T3`), `27b7bd1` (`T4`), `8bb8e7e` (`T5`), `cee7271` (`T6`), `15dec37` (`T7`), `c858d1b` (`T8`), `cabe78e` (`T9`), `88628cd` (`T10`), `758ed03` (guardas M17/M18), `0fa253a` (fechamento dos 5 achados do Verifier)
- **Decisão de Aceite**: **APROVADO**

## 1. Evidências Executadas (`ACCEPTANCE.md`)

1. **Testes E2E e de Estresse (`C1`–`C5`) + Auditoria `XCUT-02`**:
   - `.venv/bin/pytest tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py tests/integration/test_mvp_audit_invariants.py -v`: **8 passed** (todos os 5 critérios `C1`–`C5` + invariantes AST `XCUT-02` sem `scipy`).
2. **Provas Automatizadas e Suíte Completa (`check_proofs.py` — Rodada 2)**:
   - `python3 .agent/skills/tlc-spec-driven/scripts/check_proofs.py m23-reporting-figures-overhaul`: **6 pass, 0 fail** (incluindo `Build: .venv/bin/pytest -q` com **691 passed, 0 failed**).
3. **Verificação Independente (`author != verifier`)**:
   - Verificador independente (`self`) auditou `main..758ed03`, identificou 5 achados (1 bug de fallback em interseção vazia de filtros + 4 endurecimentos de asserções em `C1` e `C3`), todos fechados em `0fa253a` e registrados em `verification.md` (**Verdict: PASS**).
4. **Validação Determinística TLC**:
   - `python3 .agent/skills/tlc-spec-driven/scripts/validate_verification.py m23-reporting-figures-overhaul`: **0 error(s), 0 warning(s)**.

## 2. Cobertura dos Critérios (`C1`–`C5`)

- **`C1`**: Filtros `FULL_LAB`/`CUSTOM` e Família F respeitados (incluindo interseção vazia retornando `None`/`OMITTED_NO_DATA`); `primary_metric` (`"rmse"`) garantido no índice `0` à frente de `"mae"`/`"r2"`; figuras multi-métrica geradas e embutidas em `run_experiment`, `cmd_report` e `build_reproducibility_package`.
- **`C2`**: Zero gráficos *placeholder* (`total_configs`); entradas `OMITTED_NO_DATA` registradas no manifesto de proveniência; zero `nan`/`N/A` nos títulos de `render_residuals_diagnostic_figure`.
- **`C3`**: Estresse com $\ge 56$ configurações ($8 \times 7$), nomes $> 40$ caracteres, baseline extremo ($100\times$ pior) e $p = 40$ ($> 30$) na Etapa 2 renderizados em SVG, PNG (300 DPI) e PDF com legibilidade verificada.
- **`C4`**: *Dumbbell* Treino vs. Validação (`collect_train_metrics=True`) e diagnóstico do líder OOF (regressão $1:1$ com `y_std`/`hexbin` $n > 1.000$ e classificação Matriz de Confusão) gerados e embutidos em modo estritamente somente-leitura (`CA-E6-01`).
- **`C5`**: Tema unificado `mpl.rc_context` (Okabe-Ito, `layout='constrained'`, `plt.close(fig)`), zero legendas redundantes, zero strings técnicas cruas, mitigação de *overplotting* ($n > 1.000$) e `XCUT-02` (zero `scipy`) preservado.
