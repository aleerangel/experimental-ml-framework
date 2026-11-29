# Resultados de Homologação — Marco M12: Consolidação e Reestruturação Documental

- **Marco:** `M12` (`m12-documentation-consolidation`)
- **Branch:** `docs/m12-consolidation-alignment`
- **Status:** `VERIFICADO (PASS)` (Aguardando aceite final do consumidor em `ACCEPTANCE.md` e merge em `main`)
- **Suíte de Testes:** `651 passed` (`.venv/bin/pytest tests/ -q`)
- **Verificador Independente:** [`verification.md`](./verification.md) — `C1`–`C5` aprovados (`PASS`)

---

## Resumo das Entregas (`T1`–`T6` + Correções Pós-Verificação)

1. **T1 (`4e1c225`) — `D1`:** Exportados os 10 símbolos públicos de `M11.2` em `statistics/__all__` (mantendo `*_to_dict` internos) e `render_residuals_diagnostic_figure` em `reporting/__all__`.
2. **T2 (`a1f42ab`) — Referência e Guias:** Sincronizados `api_python.md` (30 parâmetros de `run_experiment` e `__all__` dos 11 subpacotes), `cli_catalogo.md` (`--collect-train-metrics`), `cli_schemas_json.md` (`E1_TARGET_MISSING` + campos opcionais), `guias_praticos/08` (`ARTICLE_COMPACT` + `XCUT-02` pós-`M10`), `02_tutorial_6_etapas.md` e `docs/README.md`.
3. **T3 (`d6bbada`) — Notebooks e LS-SVM:** Corrigido `LSSVMVariante` em `guias_praticos/06` e `Notebook 04`, populadas Tabelas A/B/C no `04`, removidos imports internos e reexecutados os 4 notebooks (`01`–`04`).
4. **T4 (`17a5c53`) — Contratos e `README.md` (`D3`):** Alinhados `ARQUITETURA_E_CONTRATOS.md` (16 códigos de `profiling.py`, `<=` em `§3.4`, `M9`–`M11.4`, remoção da duplicação `§7.1`), `ESPECIFICACAO_REQUISITOS.md` (`v2.3.0`), `REFERENCIAS_E_FUNDAMENTACAO.md` e `README.md` (`651` testes, `< 160` linhas).
5. **T5 (`4b65eb9`) — Governança SSOT (`D2`):** Consolidado `PROCESSO_DE_ACEITE_DE_MARCOS.md` (SSOT histórica), enxugado `ETAPA_ATUAL_ENGENHARIA.md`, rotulado `AUDITORIA_TECNICA_DO_MVP.md` como snapshot histórico (`24/11/2026`), sincronizadas as 22 fichas + `VAL-ENH-008` em `REGISTRO_DE_VALIDACAO_DO_MVP.md`, atualizado `PLANO_DE_VALIDACAO_DO_MVP.md` (exit code `2` + `M11`) e `ROADMAP_EVOLUCAO.md`.
6. **T6 (`58eeba2`) — Higiene TLC (`D4`, `D5`):** Atualizado `m8/spec.md:79` (`UNDEFINED_NAN`), registrado adiamento CLI em `m11-2/RESULTS.md` e `ACCEPTANCE.md`, corrigidos roteiros `M9`–`M11.4`, adicionadas notas de supersessão em `pos-2b` e `exploratory-features-visualization`, com `.specs/features/m1`–`m7` 100% preservados (`D5`).
7. **Fechamento Pós-Verificação (`6cbbcb7`):** Diferenciado `lssvm_qsolver` (`s > 0.25`) em `guias_praticos/06` e `Notebook 04`, corrigido `ComparisonScope.PLANNED_HYPOTHESES` em `cli_schemas_json.md` e `m11-4/ACCEPTANCE.md`, com asserções automatizadas dedicadas.
