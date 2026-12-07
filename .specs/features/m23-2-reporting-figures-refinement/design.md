# Reporting Figures Refinement (M23.2) Design

**Spec**: `.specs/features/m23-2-reporting-figures-refinement/spec.md`
**Status**: Approved

---

## Architecture Overview

O Submarco `M23.2` realiza refinamentos cirúrgicos em apenas dois módulos de produção (`src/experimental_ml/reporting/figures.py` e `src/experimental_ml/reporting/packaging.py`), mantendo integralmente os contratos públicos do `M23`, `CA-E6-01`, `XCUT-02` e `RNF02`/`AD-012`.

```mermaid
flowchart TD
    D["Família D (figures.py)\n- _disambiguate_labels (max 56)\n- baseline_config prioritário\n- colapso dummy + outlier > 3*IQR em nota\n- compare_by_abs: x=0, sem dummy, sem legenda órfã"]
    HM["Heatmap D (figures.py)\n- compare_by_abs: RdBu_r + TwoSlopeNorm(0)\n- direcional: vmin/vmax competitivos + outlier #475569"]
    E["Família E (figures.py)\n- AGAINST_BASELINE: referência no subtítulo\n- Δ = 0 (sem diferença / H0)\n- seta direcional eixo X + IC 95% marginal | p_adj"]
    FOOF["Família F & OOF (figures.py)\n- direção nos eixos + 1 ponto singular\n- títulos/fronteira até 64 chars\n- caudas Q-Q alto contraste (alpha >= 0.70)"]
    PKG["packaging.py\n- force=True limpa figures/fig_* órfãos"]
```

---

## Code Reuse Analysis

| Component | Location | How to Use |
| --- | --- | --- |
| `_truncate_label`, `_is_baseline_model`, `_resolve_metric_direction` | `src/experimental_ml/reporting/figures.py` | Base para `_disambiguate_labels`, detecção de `ModelFamily.BASELINE` e `compare_by_abs`. |
| `ComparisonSpec.baseline_config` & `comparison_scope` & `multiplicity_method` | `loaded_data.statistics.comparisons.comparison_spec` | Identificar baseline científico na Família D e modo `AGAINST_BASELINE` / método de ajuste na Família E. |
| `matplotlib.colors.TwoSlopeNorm` | `matplotlib.colors` (lazy import) | Normalização divergente centrada em zero no Heatmap D de `mbe` (`compare_by_abs=True`). |

---

## Components

### 1. Label Disambiguation & Family D/E/F/OOF Refinement (`src/experimental_ml/reporting/figures.py`)
- **`_disambiguate_labels(raw_labels: Sequence[str], max_len: int = 56) -> list[str]`**:
  - Aplica `_truncate_label(lbl, max_len)` a todos os itens.
  - Para cada grupo de índices que colidiram no mesmo rótulo truncado, calcula o prefixo comum e o sufixo comum do grupo e mantém a janela divergente (`…<diverging>…` ou full string se couber), garantindo `len(set(result)) == len(raw_labels)`.
- **Família D Ranking**:
  - Lê `sci_baseline = getattr(getattr(loaded_data.statistics.comparisons, "comparison_spec", None), "baseline_config", None)`.
  - Quando `compare_by_abs=True`: filtra `ModelFamily.BASELINE` do ranking competitivo (registrando em nota), define subtítulo `"(mais próximo de 0 é melhor)"`, `reference_y=0.0` (renderizado como linha vertical `ax.axvline(0.0)` em `HORIZONTAL_RANKING`), e só inclui `Baseline` na legenda se existir ao menos uma barra `is_baseline=True` efetivamente plotada.
  - Quando `compare_by_abs=False`: separa configurações competitivas (incluindo `sci_baseline` marcado como baseline se presente) vs. `ModelFamily.BASELINE` (`dummy_*`). Colapsa `dummy_*` com `(round(mean, 9), round(std, 9))` idênticos em 1 entrada representativa (`<model_id> (todos os cenários)`). Calcula `[Q1 - 3*IQR, Q3 + 3*IQR]` sobre as médias competitivas; se o `dummy_*` colapsado estiver fora dessa cerca (e houver competitivos), omite-o das barras e anexa nota `"Baseline <model>: <média> ± <dp> fora da escala competitiva"`.
- **Heatmap D**:
  - `compare_by_abs=True`: `metadata["diverging_zero"] = True`; renderer usa `RdBu_r` + `TwoSlopeNorm(vmin=-lim, vcenter=0.0, vmax=lim)` com `lim = max(max_abs, 1e-9)`.
  - `compare_by_abs=False`: identifica linhas `ModelFamily.BASELINE` cujos valores estão fora de `[Q1 - 3*IQR, Q3 + 3*IQR]` das células competitivas; armazena `metadata["outlier_mask"]` e `metadata["competitive_vmin"]`/`["competitive_vmax"]`; renderer usa `vmin`/`vmax` competitivos e sobrepõe retângulos `#475569` com texto branco nas células marcadas em `outlier_mask`.
- **Família E**:
  - Se todas as comparações exibidas compartilham um único `config_b` (ou `comparison_scope == AGAINST_BASELINE`), move `Referência: <model_b>/<scenario_b>` para o subtítulo e usa apenas `<model_a>/<scenario_a>` no eixo Y (com `_disambiguate_labels(..., max_len=56)`).
  - `reference_label = "Δ = 0 (sem diferença / H0)"`.
  - Eixo X: `f"Δ ({metric})  [← favorece candidato]"` para `MINIMIZE`, `f"Δ ({metric})  [favorece candidato →]"` para `MAXIMIZE`.
  - Subtítulo inclui `IC 95% marginal | p_adj ({method_label})`.
- **Família F & OOF**:
  - Família F: eixos com direção (`(menor é melhor)` / `(maior é melhor)`), singular `"1 ponto"` vs plural `"{n} pontos"`, limite `64` chars quando `|P| <= 3`.
  - Resíduos OOF & Líder OOF: limite `64` chars nos títulos; no Q-Q Plot, pontos com `|theo_q| >= 2.0` plotados em camada destacada escura (`#004D40` / `#0072B2`, `alpha=0.85`, `s=24`).

### 2. Stale Figures Cleanup (`src/experimental_ml/reporting/packaging.py`)
- Quando `force=True` e `(out_root / "figures").is_dir()`, remover arquivos `p` que satisfaçam `p.is_file() and p.name.startswith("fig_")` antes de gravar `staged_files`.

---

## Risks & Concerns

| Concern | Location | Impact | Mitigation |
| --- | --- | --- | --- |
| Testes existentes de `M23` podem esperar `len(fig_d)` incluindo todas as 7 barras de baseline | `tests/unit/reporting/test_reporting_figures.py` | Falha se o teste anterior assumia 7 barras `dummy` repetidas | Rodar suíte completa em cada tarefa e verificar que fixtures de 1 baseline continuam passando |
| `TwoSlopeNorm` levanta `ValueError` se `vmin == vcenter` ou `vmax == vcenter` | `src/experimental_ml/reporting/figures.py` | Crash em matriz toda zero | Usar `lim = max(float(np.nanmax(np.abs(mat))), 1e-9)` com `vmin=-lim, vcenter=0.0, vmax=lim` |
