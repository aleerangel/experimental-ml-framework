# Reporting Figures Refinement (M23.2) Tasks

## Execution Protocol (MANDATORY -- do not skip)

Implement these tasks with the `tlc-spec-driven` skill: **activate it by name and follow its Execute flow and Critical Rules.** Do not search for skill files by filesystem path. The skill is the source of truth for the full flow (per-task cycle, sub-agent delegation, the walk, check_proofs, the Verifier and the screens sub-agent).

**If the skill cannot be activated, STOP and tell the user - do not proceed without it.**

---

**Design**: `.specs/features/m23-2-reporting-figures-refinement/design.md`
**Status**: Done
**Approved**: 2026-12-07 - user: "aprovado. um subagente pra cada fase"
**Build**: `.venv/bin/pytest -q`
**Run m23_2_e2e**: `.venv/bin/pytest tests/integration/reporting/test_m23_2_figures_refinement_e2e.py tests/integration/test_mvp_audit_invariants.py -v`

---

## Test Coverage Matrix

> Generated from codebase, project guidelines, and spec - confirm before Execute. Guidelines found: `docs/engenharia_software/PROCESSO_DE_ACEITE_DE_MARCOS.md`, `GEMINI.md`, existing `tests/unit/reporting/` and `tests/integration/reporting/`.

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| --- | --- | --- | --- | --- |
| Figures Engine (`reporting/figures.py`) | unit | 1:1 to `REF-01`–`REF-06` + edge cases (collision disambiguation, baseline collapse/outlier, `mbe` zero-centered, heatmap robust norm, Forest Plot terminology, Pareto/OOF polish) | `tests/unit/reporting/test_reporting_figures.py` | `.venv/bin/pytest tests/unit/reporting/test_reporting_figures.py -q` |
| Packaging (`reporting/packaging.py`) | unit | `force=True` cleans stale `figures/fig_*` without touching custom non-`fig_*` files | `tests/unit/reporting/test_reporting_packaging.py` | `.venv/bin/pytest tests/unit/reporting/test_reporting_packaging.py -q` |
| End-to-End Integration | integration | All 5 acceptance checks `C1`–`C5` + `XCUT-02` AST audit | `tests/integration/reporting/test_m23_2_figures_refinement_e2e.py` | `.venv/bin/pytest tests/integration/reporting/test_m23_2_figures_refinement_e2e.py tests/integration/test_mvp_audit_invariants.py -v` |

## Gate Check Commands

> Generated from codebase - confirm before Execute.

| Gate Level | When to Use | Command |
| --- | --- | --- |
| Quick | After unit-only tasks | `.venv/bin/pytest tests/unit/reporting/ -q` |
| Full | After integration/packaging tasks | `.venv/bin/pytest tests/unit/reporting/ tests/integration/reporting/ tests/integration/test_mvp_audit_invariants.py -q` |
| Build | After final task and validation | `.venv/bin/pytest -q` |

---

## Execution Plan

### Phase 1: Core Figure Refinements

```
T1 → T2 → T3
```

### Phase 2: Package Cleanup & E2E Validation

```
T3 → T4 → T5
```

---

## Task Breakdown

### T1: Desambiguação de rótulos, semântica de baseline e métricas centradas em zero na Família D

**What**: Implementar `_disambiguate_labels` (limite 56 chars + preservação de trecho divergente) e refinar a Família D em `reporting/figures.py`: priorizar `ComparisonSpec.baseline_config`, colapsar `ModelFamily.BASELINE` invariante e omitir outlier extremo (`> 3*IQR`) reportando em nota, e tratar `compare_by_abs=True` (`mbe`) com subtítulo `(mais próximo de 0 é melhor)`, `x = 0`, exclusão de `dummy_*` e sem legenda `Baseline` órfã.
**Where**: `src/experimental_ml/reporting/figures.py`
**Depends on**: None
**Reuses**: `_truncate_label`, `_is_baseline_model`, `_resolve_metric_direction`
**Requirement**: `REF-01`, `REF-02`, `REF-03`

**Done when**:
- [x] `_disambiguate_labels` garante rótulos 100% únicos em colisões de truncamento
- [x] Família D inclui `baseline_config` científico, colapsa `dummy_*` invariante e omite baseline outlier `> 3*IQR` em nota
- [x] Família D com `compare_by_abs=True` (`mbe`) usa `(mais próximo de 0 é melhor)`, traça `x = 0`, exclui `dummy_*` e omite legenda `Baseline` órfã
- [x] Testes unitários adicionados em `tests/unit/reporting/test_reporting_figures.py`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/reporting/ -q`

**Tests**: unit
**Gate**: quick

---

### T2: Heatmap D divergente (`TwoSlopeNorm`) e normalização robusta contra baselines extremos

**What**: Atualizar `build_family_d_heatmap_spec` e seu renderizador em `reporting/figures.py` para usar `RdBu_r` + `TwoSlopeNorm(vcenter=0)` em métricas `compare_by_abs=True`, e ancorar `vmin`/`vmax` apenas nas células competitivas em métricas direcionais (pintando linhas de baseline outlier `> 3*IQR` em `#475569` com texto branco).
**Where**: `src/experimental_ml/reporting/figures.py`
**Depends on**: T1
**Reuses**: `build_family_d_heatmap_spec`, `_is_baseline_model`
**Requirement**: `REF-03`, `REF-04`

**Done when**:
- [x] Heatmap D com `compare_by_abs=True` (`mbe`) usa `RdBu_r` com `TwoSlopeNorm(vcenter=0)` e guarda para matriz toda zero
- [x] Heatmap D direcional com baseline outlier `> 3*IQR` calcula `vmin`/`vmax` sobre células competitivas e pinta células outlier em `#475569` com texto branco
- [x] Testes unitários adicionados em `tests/unit/reporting/test_reporting_figures.py`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/reporting/ -q`

**Tests**: unit
**Gate**: quick

---

### T3: Refinar Família E (`AGAINST_BASELINE`, terminologia e direção) e polir Família F e OOF

**What**: Atualizar Família E em `reporting/figures.py` (mover referência comum para subtítulo, desambiguação no eixo Y, `"Δ = 0 (sem diferença / H0)"`, seta direcional no eixo X e `"IC 95% marginal | p_adj (<método>)"`) e polir Família F (direção nos eixos, `"1 ponto"` singular, até 64 chars para `|P| <= 3`) e OOF (supertítulos até 64 chars e caudas Q-Q em alto contraste `alpha >= 0.70`).
**Where**: `src/experimental_ml/reporting/figures.py`
**Depends on**: T2
**Reuses**: `_disambiguate_labels`, `_SCIENTIFIC_THEME_RC`
**Requirement**: `REF-01`, `REF-05`, `REF-06`

**Done when**:
- [x] Família E move referência comum para subtítulo, usa `"Δ = 0 (sem diferença / H0)"`, seta direcional no eixo X e `"IC 95% marginal | p_adj"`
- [x] Família F exibe direção nos eixos, `"1 ponto"` no singular e até 64 chars na fronteira `|P| <= 3`
- [x] Resíduos OOF e Líder OOF preservam até 64 chars nos títulos e destacam caudas Q-Q (`|z| >= 2.0`) com `alpha >= 0.70`
- [x] Testes unitários adicionados em `tests/unit/reporting/test_reporting_figures.py`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/reporting/ -q`

**Tests**: unit
**Gate**: quick

---

### T4: Limpar `figures/fig_*` órfãos em `build_reproducibility_package(..., force=True)`

**What**: Atualizar `build_reproducibility_package` em `reporting/packaging.py` para remover arquivos antigos `figures/fig_*` antes de gravar novos artefatos quando `force=True`, preservando arquivos não-`fig_*`.
**Where**: `src/experimental_ml/reporting/packaging.py`
**Depends on**: T3
**Reuses**: `build_reproducibility_package`
**Requirement**: `REF-07`

**Done when**:
- [x] Reexecução com `force=True` remove arquivos `figures/fig_*` legados/órfãos antes de gravar as novas figuras
- [x] Arquivos customizados em `figures/` que não iniciem por `fig_` permanecem intactos
- [x] Teste unitário adicionado em `tests/unit/reporting/test_reporting_packaging.py`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/reporting/ tests/integration/reporting/ tests/integration/test_mvp_audit_invariants.py -q`

**Tests**: unit
**Gate**: full

---

### T5: Criar suíte E2E do Submarco `M23.2` (`C1`–`C5`) e validar build total

**What**: Criar `tests/integration/reporting/test_m23_2_figures_refinement_e2e.py` cobrindo `C1`–`C5` (`REF-01`–`REF-07`, 100% sintético `RNF02`/`AD-012`, `CA-E6-01`, `XCUT-02`), atualizar rastreabilidade em `spec.md` e confirmar suíte completa `.venv/bin/pytest -q` verde.
**Where**: `tests/integration/reporting/test_m23_2_figures_refinement_e2e.py`
**Depends on**: T4
**Reuses**: Helpers sintéticos de `tests/integration/reporting/test_m23_reporting_figures_overhaul_e2e.py`
**Requirement**: `REF-01`, `REF-02`, `REF-03`, `REF-04`, `REF-05`, `REF-06`, `REF-07`

**Done when**:
- [x] Todos os testes `test_m23_2_c1_*` a `test_m23_2_c5_*` passam
- [x] Gate check passes: `.venv/bin/pytest -q`

**Tests**: integration
**Gate**: build

---

## Checks

**C1** - Zero colisões de rótulos truncados nas Famílias D e E, com referência comum no subtítulo em `AGAINST_BASELINE` (`REF-01`)
Proof: run m23_2_e2e | test_m23_2_c1_label_disambiguation_and_against_baseline_subtitle PASSED

**C2** - `baseline_config` científico priorizado na Família D, `ModelFamily.BASELINE` invariante colapsado e outliers extremos (`> 3*IQR`) reportados em nota sem achatar a escala (`REF-02`)
Proof: run m23_2_e2e | test_m23_2_c2_baseline_semantics_collapse_and_scale_preservation PASSED

**C3** - Métricas centradas em zero (`mbe` / `compare_by_abs=True`) com subtítulo próprio, `x = 0`, sem `dummy_*` no ranking e Heatmap divergente `RdBu_r` + `TwoSlopeNorm(vcenter=0)` (`REF-03`)
Proof: run m23_2_e2e | test_m23_2_c3_zero_centered_bias_ranking_and_diverging_heatmap PASSED

**C4** - Heatmap D direcional com normalização robusta (outliers em `#475569`), Família E com `"Δ = 0 (sem diferença / H0)"` + direção + `"IC 95% marginal | p_adj"`, e Família F/OOF polidos (`REF-04`–`REF-06`)
Proof: run m23_2_e2e | test_m23_2_c4_heatmap_robust_norm_forest_terminology_and_pareto_oof_polish PASSED

**C5** - `build_reproducibility_package(..., force=True)` limpa `figures/fig_*` órfãos preservando arquivos não-`fig_*`, `XCUT-02` e `CA-E6-01` (`REF-07`)
Proof: run m23_2_e2e | test_m23_2_c5_package_force_cleans_stale_figures_and_invariants PASSED

---

## Handoff

- **Feature**: `m23-2-reporting-figures-refinement` (`M23.2`)
- **Phase**: Complete (`T1`–`T5` + Verificação Independente `PASS` após fechamento em `aed44d6`; homologação visual externa pendente)
- **Dispatched**: Phase 1 (`ddff977`, `06ddb97`, `d5d82e2`) & Phase 2 (`64e0123`, `6985a6e`) returned; Verifier (self) at `6985a6e` returned (`1 finding`, closed in `aed44d6`).
- **Closed**: `PASS` — `RESULTS.md` atualizado (automação APROVADA; homologação visual externa PENDENTE).
- **Next**: Aguardar validação visual externa e instrução explícita do desenvolvedor para merge em `main`.
