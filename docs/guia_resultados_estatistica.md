# Guia de Interpretação de Resultados e Estatística Científica

Este guia reúne a leitura prática de métricas, cobertura, testes pareados (`Nadeau-Bengio`, `Wilcoxon`), controle de multiplicidade, tamanho de efeito, Fronteira de Pareto e diagnósticos opcionais (`collect_train_metrics`, `check_ks_drift`, `analyze_oof_residuals`, `extended_stats`).

---

## Parte 1 — Leitura Básica do Primeiro Resultado

### 1. Direção das Métricas

| Tarefa | Métrica | Direção Melhor | Observação Prática |
| :--- | :--- | :---: | :--- |
| **Regressão** | `rmse`, `mae`, `rmse_rel_pct` | **Menor** | Quanto mais próximo de `0`, menor o erro de predição. |
| **Regressão** | `mbe` *(Mean Bias Error)* | **Mais próximo de `0` (em módulo)** | Mede viés sistemático; o framework compara `abs(mbe)`. |
| **Regressão** | `r2` | **Maior** (até `1.0`) | Valores negativos indicam desempenho pior que prever a média. |
| **Classificação** | `accuracy`, `balanced_accuracy`, `f1`, `roc_auc` | **Maior** (até `1.0`) | Em classes desbalanceadas, prefira `balanced_accuracy` ou `f1`. |
| **Classificação** | `log_loss` | **Menor** | Penaliza previsões probabilísticas erradas com alta confiança. |

### 2. Média, Desvio-Padrão e Cobertura

Suponha uma saída em validação cruzada de 5 dobras (`CV_ONLY`):
- **Modelo A:** `rmse = 0.39 ± 0.15`, `Coverage = 100% (VALID)`
- **Modelo B:** `rmse = 0.42 ± 0.03`, `Coverage = 100% (VALID)`

Embora o **Modelo A** tenha média menor, seu desvio-padrão (`0.15`) é cinco vezes maior que o do **Modelo B** (`0.03`), indicando maior instabilidade entre dobras. O status **`VALID`** confirma que todas as dobras rodaram sem falha (`PARTIAL_COVERAGE` indica dobra falha; `UNDEFINED_NAN` indica métrica matematicamente indefinida, nunca convertida para `0.0`).

---

## Parte 2 — Rigor Estatístico por Pergunta Científica

### 1. Por que não usar o teste *t* comum na validação cruzada?
Em *K*-fold CV, os conjuntos de treino se sobrepõem, violando a independência do teste *t* clássico e inflando falsos positivos (**Dietterich, 1998**).
- **Teste *t* corrigido de Nadeau-Bengio (2003):** ajusta a variância pela razão de sobreposição `1/K + n_test/n_train`. Recomendado quando as diferenças entre dobras são aproximadamente simétricas.
- **Teste pareado de Wilcoxon (Demšar, 2006):** alternativa não-paramétrica robusta a assimetrias e *outliers*. Se `J < 6` dobras válidas, a menor probabilidade bicaudal possível a α = 0,05 não atinge significância (`2 × (1/2)⁵ = 0,0625 > 0,05`); use `K ≥ 6` (ex.: 10-fold CV) para inferência com Wilcoxon.

### 2. Como interpretar múltiplas comparações e `p ≥ α`?
- Use sempre o ***p*-valor ajustado** (`adjusted_p_value`): **`Holm-Bonferroni`** controla FWER (poucas comparações críticas) e **`Benjamini-Hochberg`** controla FDR (muitos pares exploratórios).
- Um **`p ≥ α` nunca prova equivalência** entre modelos — indica apenas ausência de evidência para rejeitar $H_0$. Reporte sempre o **tamanho de efeito** ($d_z$ de Cohen) junto ao valor-$p$.

### 3. Aplicação Direta em Python (`experimental_ml.statistics`)

```python
from experimental_ml.statistics import (
    adjust_pvalues_bh,
    adjust_pvalues_holm,
    compute_paired_cohens_d,
    paired_nadeau_bengio_test,
    paired_wilcoxon_test,
)

scores_a = [0.84, 0.86, 0.83, 0.85, 0.87, 0.82, 0.85, 0.86, 0.84, 0.85]
scores_b = [0.80, 0.82, 0.79, 0.81, 0.83, 0.79, 0.81, 0.82, 0.80, 0.81]
scores_c = [0.83, 0.85, 0.84, 0.84, 0.86, 0.83, 0.85, 0.85, 0.84, 0.84]

nb_ab = paired_nadeau_bengio_test(scores_a, scores_b, train_val_ratios=1.0 / 9.0, alpha=0.05)
nb_ac = paired_nadeau_bengio_test(scores_a, scores_c, train_val_ratios=1.0 / 9.0, alpha=0.05)
wilcox_ab = paired_wilcoxon_test(scores_a, scores_b, alpha=0.05)
efeito_ab = compute_paired_cohens_d(scores_a, scores_b, alpha=0.05)

p_holm = adjust_pvalues_holm([nb_ab.p_value, nb_ac.p_value])
p_bh = adjust_pvalues_bh([nb_ab.p_value, nb_ac.p_value])

assert len(p_holm) == 2 and len(p_bh) == 2
assert efeito_ab.cohens_d > 0.0 and wilcox_ab.p_value >= 0.0
```

---

## Parte 3 — Diagnósticos Opcionais (`opt-in`) e Pareto

Por transparência metodológica, diagnósticos computacionalmente custosos ou adicionais são ativados explicitamente pelo pesquisador:

- **Treino vs. Teste (`collect_train_metrics=True` / `--collect-train-metrics`):** avalia erro *in-sample* por dobra para diagnosticar *overfitting* (incluindo o gráfico *Dumbbell* Treino vs. Validação na Etapa 6), mantendo os testes pareados estritamente isolados sobre `DEV_CV`. Além disso, a Etapa 6 gera o diagnóstico visual do líder OOF (Predito vs. Observado $1:1$ em regressão ou Matriz de Confusão OOF em classificação).
- **Dataset Shift KS (`check_ks_drift=True`):** aplica o teste Kolmogorov-Smirnov de 2 amostras entre `DEV` e `FINAL_HOLDOUT` (ou partições temporais), gravando `statistics/ks_drift_report.json`.
- **Resíduos OOF (`analyze_oof_residuals=True`):** aplica Lilliefors e compara Normal vs. Student-$t$ (AIC) em regressão, gerando `figures/fig_oof_residuals_qq.png`.
- **Caracterização Ampliada (`extended_stats=True`, `export_meta_features=True`):** calcula razão $n/p$, dimensionalidade intrínseca SVD ($\ge 95\%$ variância), VIF, *Distance Correlation* e grava `dataset_meta_features.json`.
- **Fronteira de Pareto (`MultiObjectiveSpec`):** identifica configurações não dominadas entre erro e custo computacional (latência/memória).

---

## Parte 4 — Referências Principais

Consulte todas as deduções e bibliografia completa em [REFERENCIAS_E_FUNDAMENTACAO.md](REFERENCIAS_E_FUNDAMENTACAO.md):

| Recurso | Referência Principal |
| :--- | :--- |
| Teste *t* corrigido em CV | **Nadeau & Bengio (2003)**; **Dietterich (1998)** |
| Wilcoxon e limite `J < 6` | **Demšar (2006)** |
| FWER e FDR | **Holm (1979)**; **Benjamini & Hochberg (1995)** |
| Alinhamento de Kernel (`kta`) | **Cristianini et al. (2001)** |
| Estabilidade de seleção (`Kuncheva`) | **Kuncheva (2007)** |
| Exemplo visual completo | [Notebook 04](../notebooks/04_avancado_variantes_lssvm_prognose_florestal.ipynb) |
