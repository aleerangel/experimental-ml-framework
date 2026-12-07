# Resultados de Aceitação — Submarco `M23.2` (`m23-2-reporting-figures-refinement`)

- **Data**: 2026-12-07
- **Branch**: `fix/m23-2-reporting-figures-refinement`
- **Commits**: `ddff977` (`T1`), `06ddb97` (`T2`), `d5d82e2` (`T3`), `64e0123` (`T4`), `6985a6e` (`T5`), `aed44d6` (fechamento do achado `C3` do Verifier)
- **Validação Automatizada (TLC)**: **APROVADO** (`705 passed, 0 failed`; `verification.md: PASS`)
- **Homologação Visual Externa (Projeto Real)**: **PENDENTE** (aguardando reexecução e inspeção visual pelo pesquisador em dados reais antes do aceite definitivo de `M23` + `M23.2`)

## 1. Evidências Executadas (`ACCEPTANCE.md`)

1. **Testes E2E do `M23.2` (`C1`–`C5`) + Auditoria `XCUT-02`**:
   - `.venv/bin/pytest tests/integration/reporting/test_m23_2_figures_refinement_e2e.py tests/integration/test_mvp_audit_invariants.py -v`: **8 passed**.
2. **Provas Automatizadas e Suíte Completa (`check_proofs.py` — Rodada 2)**:
   - `python3 .agent/skills/tlc-spec-driven/scripts/check_proofs.py m23-2-reporting-figures-refinement`: **6 pass, 0 fail** (incluindo `Build: .venv/bin/pytest -q` com **705 passed, 0 failed**).
3. **Verificação Independente (`author != verifier`)**:
   - Verificador independente (`self`) auditou `main..6985a6e`, aprovou a implementação em todos os probes de borda e apontou 1 achado de asserção em `C3` (`RdBu_r` + `TwoSlopeNorm(vcenter=0)` no `AxesImage`), fechado em `aed44d6` (**Verdict: PASS**).
4. **Validação Determinística TLC**:
   - `python3 .agent/skills/tlc-spec-driven/scripts/validate_verification.py m23-2-reporting-figures-refinement`: **0 error(s), 0 warning(s)**.

## 2. Cobertura dos Critérios (`C1`–`C5`)

- **`C1` (`REF-01`)**: Desambiguação pós-truncamento garantindo rótulos 100% únicos em Famílias D/E; em `AGAINST_BASELINE` (ou `config_b` único), referência movida para subtítulo com eixo Y exclusivo do candidato; `ALL_PAIRWISE` mantém `"A vs B"`.
- **`C2` (`REF-02`)**: `ComparisonSpec.baseline_config` científico priorizado na Família D; `ModelFamily.BASELINE` invariante colapsado em no máximo 1 entrada; outliers extremos (`> 3*IQR`) omitidos da barra e reportados em nota/metadata preservando escala competitiva.
- **`C3` (`REF-03`)**: Métricas centradas em zero (`mbe` / `compare_by_abs=True`) exibem `(mais próximo de 0 é melhor)`, `x = 0`, excluem `dummy_*`, omitem legenda `Baseline` órfã e renderizam Heatmap divergente `RdBu_r` + `TwoSlopeNorm(vcenter=0)` (incluindo matriz toda zero com `(-1e-9, +1e-9)`).
- **`C4` (`REF-04`–`REF-06`)**: Heatmap D direcional ancora `vmin`/`vmax` nas células competitivas e pinta outliers de baseline em `#475569` com texto branco; Família E usa `"Δ = 0 (sem diferença / H0)"`, setas direcionais e `"IC 95% marginal | p_adj (<método>)"`; Família F/OOF corrigem singular/plural, direção nos eixos, títulos de 64 chars e contraste nas caudas Q-Q (`alpha >= 0.70`).
- **`C5` (`REF-07`)**: `build_reproducibility_package(..., force=True)` limpa `figures/fig_*` órfãos preservando arquivos customizados não-`fig_*`, `CA-E6-01` (somente-leitura) e `XCUT-02` (zero `scipy`).
