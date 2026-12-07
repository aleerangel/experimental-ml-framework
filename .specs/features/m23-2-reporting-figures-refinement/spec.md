# Reporting Figures Refinement (M23.2) Specification

**Approved**: 2026-12-07 - user: "aprovado "

## Problem Statement

A validação empírica em projeto real da primeira entrega do Marco `M23` (`d5a66e7`) confirmou forte ganho de legibilidade, mas revelou 3 defeitos críticos (colisão de rótulos truncados no eixo Y nas Famílias D/E, injeção de 7 barras repetidas de `dummy_mean` achatando a escala da Família D enquanto omite o `baseline_config` científico, e tratamento incorreto de métricas de viés centradas em zero como `mbe`) e 4 problemas moderados (saturação cromática monocromática nos heatmaps D, imprecisão `"Δ = 0 (equivalência)"` na Família E, deslizes de texto/caudas em Família F e OOF, e arquivos `figures/fig_*` órfãos sob `force=True`). O Submarco `M23.2` corrige cirurgicamente todos esses pontos mantendo `XCUT-02`, `RNF02`/`AD-012` e `CA-E6-01`.

## Goals

- [ ] Eliminar 100% das colisões de rótulos truncados nas Famílias D e E, dobrando o espaço útil em `AGAINST_BASELINE` ao mover a referência comum para o subtítulo (`REF-01`).
- [ ] Priorizar `baseline_config` científico na Família D, colapsar baselines triviais invariantes e impedir achatamento de escala por outliers extremos (`> 3 * IQR`), preservando resolução visual do Top-N (`REF-02`).
- [ ] Tratar métricas centradas em zero (`compare_by_abs=True`, ex.: `mbe`) com subtítulo próprio, linha `x = 0`, exclusão de baselines triviais do ranking de viés e paleta divergente `TwoSlopeNorm(vcenter=0)` no Heatmap D (`REF-03`).
- [ ] Devolver contraste cromático aos Heatmaps D direcionais via normalização robusta excluindo baselines extremos, corrigir terminologia/direção da Família E, polir Família F/OOF e limpar `figures/fig_*` órfãos sob `force=True` (`REF-04`–`REF-07`).

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
| --- | --- |
| Novos gráficos de diagnóstico da Onda 2 (ROC/PR, calibração OOF, boxplot inter-fold) | Alocado à Onda 2 (`ROADMAP_EVOLUCAO.md §3`, item 10). |
| Alteração de algoritmos estatísticos ou treinamento nas Etapas 1–5 | Violaria `CA-E6-01` (Etapa 6 estritamente somente-leitura). |
| Uso de `scipy`, `seaborn` ou `adjustText` | Violaria `XCUT-02` e `AD-033`. |
| Fixtures acopladas a domínios externos | Violaria `RNF02` e `AD-012` (apenas fixtures sintéticas). |

---

## Assumptions & Open Questions

Every ambiguity is resolved or recorded here - nothing is left silently unclear.

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --- | --- | --- | --- |
| Limite de truncamento e desambiguação de rótulos (`REF-01`) | Aumentar o limite padrão de rótulos do eixo Y nas Famílias D e E para `56` caracteres (e `64` caracteres em supertítulos OOF e fronteira Pareto com `\|P\| <= 3`); se após truncamento houver colisão entre dois ou mais rótulos na mesma figura, substituir pelo menor formato desambiguado preservando o segmento divergente | Elimina rótulos idênticos no eixo Y sem quebrar largura de figura | y |
| Regra de colapso e exclusão de escala para `ModelFamily.BASELINE` na Família D (`REF-02`) | (1) `baseline_config` de `ComparisonSpec` entra sempre como referência (destacado no Top-N ou 1 barra abaixo da linha tracejada); (2) configurações `ModelFamily.BASELINE` (`dummy_*`) com `(mean, std)` idênticos entre cenários são colapsadas em 1 única entrada representativa; (3) se essa entrada for outlier extremo (`> Q3 + 3*IQR` ou `< Q1 - 3*IQR` da distribuição competitiva), ela é omitida das barras e reportada na nota/subtítulo (`Baseline <model>: <média> ± <dp> fora da escala competitiva`) | Evita 7 barras repetidas e preserva a resolução visual das barras competitivas | y |
| Células de baseline outlier no Heatmap D direcional (`REF-04`) | Calcular `vmin`/`vmax` apenas sobre configurações competitivas (excluindo linhas `ModelFamily.BASELINE` fora de `[Q1 - 3*IQR, Q3 + 3*IQR]`) e pintar as células extremas em cinza-escuro neutro (`#475569`) com texto branco | Devolve gradiente cromático legível aos modelos reais mantendo o valor numérico visível | y |
| Dimensão: Input validation & bounds | `TwoSlopeNorm(vcenter=0)` protege contra todos os valores positivos/negativos/zero usando limites simétricos `[-m, +m]` com `m = max(abs_max, 1e-9)`; Tukey IQR protege contra `IQR == 0` | Previne `ValueError` em Matplotlib para matrizes degeneradas | y |
| Dimensão: Failure / partial-failure states | Quando `ComparisonSpec.baseline_config` não existir ou não estiver presente em `consolidation`, a Família D opera normalmente sem erro; se `figures/` não existir antes de `force=True`, nenhuma falha ocorre | Garante retrocompatibilidade com experimentos sem `baseline_config` | y |
| Dimensão: Idempotency / retry / duplicate handling | Limpeza de `figures/fig_*` sob `force=True` remove apenas arquivos `fig_*` (nunca diretórios ou outros artefatos), garantindo saída determinística em reexecuções | Elimina artefatos legados órfãos sem risco destrutivo | y |
| Dimensão: Auth boundaries, concurrency, data lifecycle, external-dependency failure, state-transition integrity | N/A because Stage 6 é renderização local determinística offline e somente-leitura (`CA-E6-01`) | Escopo restrito a visualização e empacotamento local | y |

**Open questions:** none - all resolved or logged above (required before the spec is confirmed).

---

## User Stories

### P1: Desambiguação de Rótulos, Semântica de Baseline e Métricas Centradas em Zero (`REF-01`–`REF-03`) ⭐ MVP

**User Story**: As a researcher analyzing high-cardinality experiments with long scenario names, trivial dummy baselines, a scientific baseline, and signed bias metrics like `mbe`, I want unique unambiguous labels, undistorted competitive scales, and zero-centered bias styling, so that every chart communicates accurate conclusions without visual distortion.

**Why P1**: Corrige os 3 problemas críticos identificados na auditoria visual em projeto real.

**Acceptance Criteria** (each line is one EARS pattern):

1. WHEN `build_figure_spec` builds Family D or Family E with configurations whose truncated labels would collide THEN the system SHALL disambiguate the colliding labels by preserving their diverging substring so that every Y-axis label in the figure is strictly unique (`REF-01`).
2. WHEN Family E compares multiple candidates against a single common reference configuration (`ComparisonScope.AGAINST_BASELINE` or unique `config_b` across displayed comparisons) THEN the system SHALL move the common reference name into the subtitle (`Referência: <model>/<scenario>`) and display only the candidate `<model>/<scenario>` on the Y-axis (`REF-01`).
3. WHEN `ComparisonSpec.baseline_config` is defined and present in the filtered configurations for Family D THEN the system SHALL include that exact `(model_id, scenario_id)` as the primary baseline reference (highlighted in-place if within `top_n`, or appended as 1 bar below the separator if outside `top_n`) (`REF-02`).
4. WHEN `ModelFamily.BASELINE` (`dummy_*`) configurations in Family D share identical `(mean, std)` across scenarios THEN the system SHALL collapse duplicates into at most 1 representative entry, AND IF that entry is an extreme outlier beyond Tukey `3 * IQR` of the competitive distribution THEN the system SHALL omit its bar from the X-axis and report its value in the figure note/subtitle (`REF-02`).
5. WHEN Family D builds a ranking for a zero-centered metric (`compare_by_abs == True`, e.g., `mbe`) THEN the system SHALL display `(mais próximo de 0 é melhor)` in the subtitle, draw a vertical reference line at `x = 0`, exclude `ModelFamily.BASELINE` models from the competitive bias ranking, and omit any orphan `Baseline` legend entry when no baseline bar is drawn (`REF-03`).
6. WHEN `build_family_d_heatmap_spec` renders a zero-centered metric (`compare_by_abs == True`, e.g., `mbe`) THEN the system SHALL render the heatmap with a symmetric zero-centered diverging colormap (`RdBu_r` with `TwoSlopeNorm(vcenter=0)`) instead of a sequential colormap (`REF-03`).

**Independent Test**: Executar fixture sintética com cenários longos de prefixo/sufixo comum (`..._top_15_intra_fold` vs `..._top_5_intra_fold`), 7 cópias invariantes de `dummy_mean` (outlier extremo), 1 `baseline_config` científico fora do Top-15 e métrica `mbe`, verificando rótulos 100% únicos, escala competitiva preservada, inclusão do `baseline_config` e paleta divergente centrada em zero.

---

### P1: Contraste em Heatmaps, Terminologia Estatística, Polimento OOF/Pareto e Limpeza `force=True` (`REF-04`–`REF-07`) ⭐ MVP

**User Story**: As a researcher exporting scientific figures and reproducibility packages, I want high-contrast heatmaps unaffected by extreme baselines, statistically accurate Forest Plot labels, clean Pareto/OOF typography, and clean `figures/` directories on overwrite, so that exported reports are publication-ready without manual cleanup.

**Why P1**: Corrige os 4 problemas moderados/estéticos identificados na auditoria visual.

**Acceptance Criteria** (each line is one EARS pattern):

1. WHEN `build_family_d_heatmap_spec` renders a directional metric (`compare_by_abs == False`) containing an extreme `ModelFamily.BASELINE` outlier row (`> 3 * IQR` from competitive cells) THEN the system SHALL compute `vmin`/`vmax` exclusively from the competitive cells and render the outlier baseline cells in neutral dark gray (`#475569`) with contrasting white text (`REF-04`).
2. WHEN Family E renders a Forest Plot THEN the system SHALL label the reference line as `"Δ = 0 (sem diferença / H0)"` (never `"equivalência"`), include the favorable direction on the X-axis label (`← favorece candidato` for `MINIMIZE`, `favorece candidato →` for `MAXIMIZE`), and state `"IC 95% marginal | p_adj"` with the multiplicity method in the subtitle (`REF-05`).
3. WHEN Family F renders a Pareto plot THEN the system SHALL include optimization direction in both axis labels (`(menor é melhor)` / `(maior é melhor)`), use grammatically correct singular/plural (`"1 ponto"` vs `"N pontos"`), and allow up to 64 characters before truncating frontier labels when `|P| <= 3` (`REF-06`).
4. WHEN `render_residuals_diagnostic_figure` or `build_leader_oof_figure_spec` renders OOF diagnostics THEN the system SHALL allow at least 64 characters before truncating the configuration name in the title and SHALL render extreme Q-Q tail points (`|z| >= 2.0`) with high-contrast dark color and `alpha >= 0.70` so tail deviations remain clearly visible (`REF-06`).
5. WHEN `build_reproducibility_package` runs with `force=True` into a destination directory containing stale `figures/fig_*` files THEN the system SHALL remove stale `figures/fig_*` files before writing the new figures so no orphaned legacy figure files remain (`REF-07`).

**Independent Test**: Renderizar Heatmap D com baseline extremo, Família E com `MINIMIZE`/`MAXIMIZE`, Família F com 1 ponto na fronteira, Resíduos OOF com caudas extremas ($n > 1.000$) e executar `build_reproducibility_package(..., force=True)` sobre diretório com arquivos `figures/fig_d_predictive_performance.png` órfãos.

---

## Edge Cases

- IF all values in a `compare_by_abs=True` heatmap are strictly zero (`0.0`) THEN `TwoSlopeNorm(vcenter=0)` SHALL use symmetric fallback bounds `(-1e-9, +1e-9)` without raising `ValueError`.
- IF two labels in Family D or E remain identical even after full untruncated display (impossible for distinct `(model_id, scenario_id)` tuples) OR differ only in the middle of a 70+ char string THEN `_disambiguate_labels` SHALL guarantee `len(set(labels)) == len(labels)`.
- IF all configurations in Family D are `ModelFamily.BASELINE` (no competitive models exist) THEN the outlier-omission rule SHALL NOT omit them (so the chart still renders them cleanly).
- IF `ComparisonSpec.comparison_scope` is `ALL_PAIRS` (multiple distinct `config_b`) THEN Family E SHALL keep `"A vs B"` format on the Y-axis with disambiguated labels instead of moving a reference to the subtitle.
- IF `build_reproducibility_package(..., force=True)` runs on a directory where `figures/` contains a non-`fig_*` custom user file THEN only stale `fig_*` files SHALL be removed.

---

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| REF-01 | P1: Desambiguação de Rótulos, Semântica de Baseline e Métricas Centradas em Zero | Execute (T1, T3, T5) | Verified |
| REF-02 | P1: Desambiguação de Rótulos, Semântica de Baseline e Métricas Centradas em Zero | Execute (T1, T5) | Verified |
| REF-03 | P1: Desambiguação de Rótulos, Semântica de Baseline e Métricas Centradas em Zero | Execute (T1, T2, T5) | Verified |
| REF-04 | P1: Contraste em Heatmaps, Terminologia Estatística, Polimento OOF/Pareto e Limpeza `force=True` | Execute (T2, T5) | Verified |
| REF-05 | P1: Contraste em Heatmaps, Terminologia Estatística, Polimento OOF/Pareto e Limpeza `force=True` | Execute (T3, T5) | Verified |
| REF-06 | P1: Contraste em Heatmaps, Terminologia Estatística, Polimento OOF/Pareto e Limpeza `force=True` | Execute (T3, T5) | Verified |
| REF-07 | P1: Contraste em Heatmaps, Terminologia Estatística, Polimento OOF/Pareto e Limpeza `force=True` | Execute (T4, T5) | Verified |

**Coverage:** 7 total, 7 mapped to tasks (T1–T5), 0 unmapped ✅

---

## Sources

- Auditoria visual empírica pós-`M23` (7 dez 2026, 3 problemas críticos + 4 moderados — Bloco 2 e Bloco 3)
- `.specs/features/m23-reporting-figures-overhaul/spec.md` (`FIG-01`–`FIG-09`)
- `docs/engenharia_software/ESPECIFICACAO_REQUISITOS.md` (`RF6.2`, `RNF02`, `CA-E6-01`, `XCUT-02`)

---

## Success Criteria

- [ ] `C1`: Rótulos 100% únicos (zero colisões) nas Famílias D e E, com referência comum movida para o subtítulo em `AGAINST_BASELINE` (`REF-01`).
- [ ] `C2`: `baseline_config` científico incluído na Família D, `ModelFamily.BASELINE` invariante colapsado e outliers extremos (`> 3*IQR`) reportados em nota sem achatar a escala (`REF-02`).
- [ ] `C3`: Métricas centradas em zero (`mbe` / `compare_by_abs=True`) exibem `(mais próximo de 0 é melhor)`, `x = 0`, sem `dummy_*` no ranking e Heatmap divergente `RdBu_r` com `TwoSlopeNorm(vcenter=0)` (`REF-03`).
- [ ] `C4`: Heatmap D direcional ancora `vmin`/`vmax` nas células competitivas (outliers em cinza neutro), Família E usa `"Δ = 0 (sem diferença / H0)"` + seta direcional + `"IC 95% marginal | p_adj"`, e Família F/OOF têm singular/plural, direção nos eixos, caudas Q-Q legíveis e títulos >= 64 chars (`REF-04`–`REF-06`).
- [ ] `C5`: `build_reproducibility_package(..., force=True)` limpa `figures/fig_*` órfãos antes de gravar novos artefatos, mantendo `XCUT-02` (zero `scipy`), `RNF02`/`AD-012` e `CA-E6-01` (`REF-07`).
