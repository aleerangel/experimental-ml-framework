# Roadmap de Evolução — `experimental-ml-framework`

> **Documento:** Planejamento Evolutivo (Fechamento da Onda 1 & Horizonte Onda 2)  
> **Data:** 07 de Dezembro de 2026  
> **Documentos Relacionados:** [`ESPECIFICACAO_REQUISITOS.md`](./ESPECIFICACAO_REQUISITOS.md) | [`ARQUITETURA_E_CONTRATOS.md`](./ARQUITETURA_E_CONTRATOS.md) | [`PROCESSO_DE_ACEITE_DE_MARCOS.md`](./PROCESSO_DE_ACEITE_DE_MARCOS.md)

---

## 1. Estado do Ciclo Evolutivo

Os marcos **`M1`–`M12`**, **`M14`** e **`M16`–`M18`** estão concluídos, aprovados e integrados em `main`, e o marco **`M23`** (`SPEC-REPORTING-FIGURES-OVERHAUL`) está implementado e integrado em `main` (`d5a66e7`, aguardando validação em projeto real) — histórico completo em [`PROCESSO_DE_ACEITE_DE_MARCOS.md`](./PROCESSO_DE_ACEITE_DE_MARCOS.md#5-situação-atual-dos-marcos); registros históricos de auditoria pré-`M18` preservados no histórico Git.

Restam apenas **2 pendências técnicas originais da Onda 1** (`M13` → `M15`), além da **Validação Externa (`CA02` / `TA-POS.4`)**, antes da entrada na **Segunda Onda (`Onda 2`)**.

---

## 2. Pendências Ativas da Onda 1 (`M13` → `M15`)

### 2.1 Marco `M13` — Exposição CLI dos Diagnósticos KS e Resíduos OOF (`VAL-ENH-008`)

| Campo | Definição |
| :--- | :--- |
| **Identificador** | `M13` (branch sugerida: `feat/m13-m11-2-cli-parity`) |
| **Motivação / Objetivo** | Eliminar a ressalva **`D2`** (`VAL-ENH-008`) do Marco `M11.2`, garantindo paridade entre `run_experiment` e a CLI `expml` para `check_ks_drift` e `analyze_oof_residuals` (opt-in, `False` por padrão — `AD-039`). |
| **Estado Atual** | Núcleo estatístico/visual (`statistics/distributions_diagnostics.py`) e API Python (`pipeline.py`) prontos em `main`; flags ausentes na CLI. |
| **Escopo** | Expor `--check-ks-drift` e `--analyze-oof-residuals` em `expml stats run` e `expml quickrun` (mantendo `expml run` focado na Etapa 4B), reconstruindo `SanitizedDatasetView` em `cmd_stats.py` quando `--check-ks-drift` estiver ativo, com testes de subprocesso e atualização de `docs/referencia_cli_configuracoes.md`. |
| **Fora do Escopo** | Alterações nos algoritmos de `distributions_diagnostics.py`, mudança do padrão opt-in `False` ou novos gráficos além dos já entregues em `M11.2`. |
| **Requisitos / Módulos** | `VAL-ENH-008`, `VAL-ENH-006`, `AD-039`, `CLI-06`, `CLI-10`, `CLI-11` — `cli/{main.py, cmd_stats.py, cmd_init.py}`, `docs/referencia_cli_configuracoes.md`, `tests/`. |
| **Dependências e Riscos** | Tratar erro de integridade ou ausência de `raw_source` ao reconstruir `SanitizedDatasetView` em `cmd_stats.py` com código de saída `2` (`CLI-06`). |
| **Critérios de Aceite** | `expml stats run` e `expml quickrun` com as flags geram `ks_drift_report.json` e `oof_residuals_diagnostics.json` consumíveis por `expml report`; sem flags, o comportamento padrão não muda; `CLI-10` e `CLI-11` preservados; `verification.md: PASS` e `RESULTS.md: APROVADO`. |

### 2.2 Marco `M15` — Controle de Paralelismo em Dois Níveis (`inner_model_threads` — `RF4.4`)

| Campo | Definição |
| :--- | :--- |
| **Identificador** | `M15` (branch sugerida: `feat/m15-inner-model-threads`) |
| **Motivação / Objetivo** | Cumprir `RF4.4`, `VAL-ENH-009` e `ARQUITETURA_E_CONTRATOS.md §3.5` (`ParallelismConfig`), evitando *thread oversubscription* quando `outer_n_jobs > 1` coexiste com estimadores paralelizáveis ou bibliotecas BLAS/OpenMP. |
| **Estado Atual** | Apenas `outer_n_jobs` existe em `orchestration/engine.py` e `cli/cmd_run.py`; `inner_model_threads` não existe em `src/experimental_ml/`. |
| **Escopo** | Propagar `inner_model_threads` de ponta a ponta (`cli` → `pipeline.py` → `orchestration` → `models/execution.py`), aplicando limite `n_jobs` em estimadores compatíveis (com padrão seguro quando `outer_n_jobs > 1` e `inner_model_threads=None`) e limitando variáveis de ambiente BLAS/OpenMP (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`) em workers de `ProcessPoolExecutor`. |
| **Fora do Escopo** | Execução distribuída multi-nó/cluster (pós-MVP). |
| **Requisitos / Módulos** | `RF4.4`, `VAL-ENH-009`, `ARQUITETURA §3.5`, `XCUT-02`, `XCUT-03`, `RNF07` — `orchestration/{types.py, engine.py, execution.py}`, `models/execution.py`, `pipeline.py`, `cli/{main.py, cmd_run.py, cmd_init.py}`, `docs/referencia_cli_configuracoes.md`, `docs/referencia_api_python.md`, `tests/`. |
| **Dependências e Riscos** | Configurar variáveis BLAS/OpenMP apenas no escopo de workers isolados (`ProcessPoolExecutor`) sem mutar globalmente processos externos nem quebrar determinismo (`XCUT-03`). |
| **Critérios de Aceite** | `inner_model_threads` validado (`<= 0` rejeitado) e propagado ponta a ponta; estimadores com `n_jobs` recebem o limite efetivo; variáveis BLAS/OpenMP limitadas em workers de `ProcessPoolExecutor`; reprodutibilidade (`XCUT-03`) e pureza (`XCUT-02`) preservadas; `verification.md: PASS` e `RESULTS.md: APROVADO`. |

### 2.3 Marco `M23` — Correção de Bugs, Legibilidade em Alta Cardinalidade e Diagnósticos Visuais (`SPEC-REPORTING-FIGURES-OVERHAUL`) — *Integrado em `main` (`d5a66e7`), aguardando validação em projeto real*

| Campo | Definição |
| :--- | :--- |
| **Identificador / Branch** | `M23` — `feat/m23-reporting-figures-overhaul` (marco único com decomposição interna em tarefas TLC) |
| **Motivação / Objetivo** | Corrigir bugs de filtragem e títulos com `NaN`/`N/A`, eliminar placeholders, garantir legibilidade em alta cardinalidade (≥ 56 configs / 91 features) e adicionar diagnósticos visuais essenciais (*dumbbell* Treino vs. Validação e líder OOF) em modo somente-leitura (`CA-E6-01`). |
| **Escopo** | • **`REQ-FIG-01`–`REQ-FIG-03`:** Corrigir filtros `ReportContentSelection` sob `FULL_LAB` e Família F; `primary_metric` no índice `0` e geração/embutimento multi-métrica automático; proibir *placeholders* (`OMITTED_NO_DATA` no manifesto) e omitir `lilliefors_p`/`preferred_family` ausentes no título de `render_residuals_diagnostic_figure`.<br/>• **`REQ-FIG-04`–`REQ-FIG-06`:** Família D em Ranking Horizontal `Top-N` (`top_n=15`, baseline incluído, anotações `média ± dp`) + Heatmap `Modelo × Cenário` automático; Família E em Forest Plot horizontal `Top-N` competitivo (`competitive_rank`, `p_adj`); Família F com rótulos apenas na fronteira (`|P| <= 8` repulsão em NumPy / `|P| > 8` numerado + legenda) e `auto_zoom_outliers=True` anotado.<br/>• **`REQ-FIG-07`–`REQ-FIG-09`:** *Dumbbell* Treino vs. Validação (`collect_train_metrics=True`); diagnóstico do líder OOF (Predito vs. Observado $1:1$ simétrico com `y_std`/`hexbin` se $n > 1.000$ em regressão; Matriz de Confusão OOF em classificação); tema unificado Okabe-Ito (`rc_context`, `layout='constrained'`, `plt.close(fig)`), mitigação de *overplotting* ($n > 1.000$) e limite `top_n` no Heatmap de Redundância da Etapa 2 para $p > 30$. |
| **Fora do Escopo** | Curvas ROC/PR e Calibração OOF em classificação, Boxplot/Strip Plot inter-fold do Top-N e gráfico separado Desempenho × `fit_time_s` quando Pareto usar duas métricas preditivas (Onda 2 — Seção 3, item 10). |
| **Requisitos / Módulos** | `RF6.1`, `RF6.2`, `RF6.3`, `RF2.1`, `RNF02`/`AD-012`, `CA-E6-01`, `XCUT-02` (`REQ-FIG-01` a `REQ-FIG-09`, **zero `scipy`**) — `reporting/{loader,figures,report,packaging}.py`, `features/visualization.py`, `pipeline.py`, `cli/cmd_report.py`, `tests/`. |
| **Critérios de Aceite** | `C1` (filtros `FULL_LAB`/`CUSTOM` + multi-métrica com `primary_metric` em índice `0`); `C2` (zero placeholders + zero `nan`/`N/A` nos títulos); `C3` (teste de estresse ≥ 56 configs + nomes longos + baseline extremo + $p > 30$ na Etapa 2); `C4` (*dumbbell* + líder OOF regressão/classificação embutidos em modo somente-leitura); `C5` (Okabe-Ito, zero legendas redundantes, zero strings cruas, zero `scipy`); `verification.md: PASS` e `RESULTS.md: APROVADO`. |

---

## 3. Horizonte `Onda 2` — Segunda Onda do MVP (Pós-Homologação da Onda 1)

| Campo | Definição |
| :--- | :--- |
| **Identificador** | `Onda 2` (Frentes temáticas sob prioridade `P2`, iniciar após fechamento e homologação da Onda 1) |
| **Frentes previstas** | 1. **Estatística Multi-Dataset, *Algorithm Selection* & MLE Avançado:** Teste omnibus de Friedman, post-hoc de Nemenyi, Diagramas de Diferença Crítica (Demšar, 2006), Bootstrap BCa, $g$ de Hedges, $\delta$ de Cliff, estabilidade de Nogueira et al. (2018); agregador *cross-experiment* relacionando `dataset_meta_features` × desempenho de famílias de modelos; e ajuste exploratório multi-distribuição por MLE (Gamma, Weibull, Beta, Log-normal, Student-$t$) com AIC/BIC e Anderson-Darling.<br/>2. **Quantificação de Incerteza:** Predição Conforme (*Split Conformal* e *Cross-Conformal / CV+*) com garantia de cobertura empírica $1 - \alpha$.<br/>3. **QML — Aprendizado de Máquina Quântico e Híbrido:** Adaptadores concretos para Kernels Quânticos (`QSVM`), Circuitos Variacionais (`VQC`) e resolvedores lineares quânticos (`HHL`) consumindo `AngularScaler` e metadados quânticos já preparados na Onda 1.<br/>4. **Etapa 2 — Destaque de Variáveis Candidatas a Descarte:** Sinalização objetiva de variância quase nula, alta taxa de nulos e alta redundância entre preditores com limiares configuráveis.<br/>5. **Documentação Avançada e Notebooks (Cat. 8, item 6):** Reescrita seletiva de guias práticos avançados (ex.: LS-SVM, Pareto, kernels quânticos) e enxugamento/melhoria dos `notebooks/`.<br/>6. ***Refit* e Predição em Novos Dados (`SPEC-REFIT-PREDICT` / `RF4.8`):** Planejado como **Marco `M21`** (Seção 3.1).<br/>7. **API Programática Unificada por Etapa (`SPEC-EXPERIMENT-WORKSPACE` / `RNF07`):** Planejado como **Marco `M22`** (Seção 3.1).<br/>8. **Frequência de Seleção por Feature e *Permutation Importance* OOF (`SPEC-SELECTION-FREQ-PERM-IMPORTANCE` / `RF2.5`, `RF4.6`):** Planejado como **Marco `M20`** (Seção 3.1).<br/>9. **Transformação Reversível Declarativa do Alvo (`SPEC-TARGET-TRANSFORM` / `RF3.7`):** Planejado como **Marco `M19`** (Seção 3.1).<br/>10. **Visualizações Complementares de Diagnóstico (adiadas de `SPEC-REPORTING-FIGURES-OVERHAUL`):** Curvas ROC/PR e Calibração OOF em classificação, Boxplot/Strip Plot inter-fold do Top-N e gráfico separado Desempenho × `fit_time_s` quando Pareto usar duas métricas preditivas. |

### 3.1 Marcos Planejados para as Especificações Aprovadas (`M19` → `M20` → `M21` → `M22`)

#### Marco `M19` — Transformação Reversível Declarativa do Alvo (`SPEC-TARGET-TRANSFORM` / `RF3.7`)

| Campo | Definição |
| :--- | :--- |
| **Identificador / Branch** | `M19` — `feat/m19-target-transform` |
| **Objetivo** | Declarar `target_transform` em `ModelSpec` (`models.json`) exclusivamente para `TaskType.REGRESSION`, com ajuste intra-fold e avaliação sempre na escala original após $T^{-1}$. |
| **Escopo** | Catálogo fechado (`None`, `"log"`, `"log1p"`, `"sqrt"`, `"standard"` intra-fold com tratamento seguro de variância zero); rejeição em classificação e valores fora do catálogo; validação de domínio de `y_train`; aplicação de $T^{-1}$ antes de métricas/OOF/testes em Nested CV, `DEV_CV`, `FINAL_HOLDOUT` e `train_metrics`; não-finitos via `UNDEFINED_NAN` (`ADR-005`); `y_std=None` com motivo explícito sob não lineares e escala exata por $\sigma_{y_{\text{train}}}$ em `"standard"`; exibição em `models.json`, células e Tabela C / relatórios mantendo retrocompatibilidade. *(Fora de escopo: pares customizados).* |
| **Requisitos / Módulos** | `RF3.7`, `ADR-001`, `ADR-005`, `XCUT-02`, `RNF02`/`AD-012` — `models/{types,spec,codecs,execution}.py`, `tuning/engine.py`, `orchestration/{types,execution,codecs}.py`, `reporting/tables.py`, `tests/`. |
| **Critérios de Aceite** | `C1` (validação catálogo/tarefa/domínio); `C2` (zero leakage em `"standard"`); `C3` (avaliação na escala original em todo o ciclo); `C4` (regra de `y_std`); `C5` (retrocompatibilidade e `UNDEFINED_NAN`); `verification.md: PASS` e `RESULTS.md: APROVADO`. |

#### Marco `M20` — Frequência de Seleção e *Permutation Importance* OOF (`SPEC-SELECTION-FREQ-PERM-IMPORTANCE` / `RF2.5`, `RF4.6`)

| Campo | Definição |
| :--- | :--- |
| **Identificador / Branch** | `M20` — `feat/m20-selection-freq-perm-importance` |
| **Objetivo** | Calcular automaticamente frequência de seleção por feature nos $K$ folds na Etapa 5 e adicionar *Permutation Importance* OOF *opt-in* (`False` por padrão) em NumPy puro (`XCUT-02`), com persistência em `statistics/` e apresentação na Etapa 6. |
| **Escopo** | Frequência `count / n_completed_folds` na Etapa 5 (`RF2.5`); *Permutation Importance* opt-in (`n_repeats` e métrica configuráveis, semente determinística, respeitando `MAXIMIZE`/`MINIMIZE`) sobre `(X_val, y_val)` na Etapa 4B (`RF4.6`), pulando com motivo explícito `supports_precomputed_kernel=True` e `UNDEFINED_NAN` sem coerção a zero (`ADR-005`); agregação média ± DP (`ddof=1` para $n \ge 2$, `None` para $n < 2$) separada da estabilidade de seleção; na Etapa 6, tabela completa, gráfico horizontal ordenado (média ± DP, limite configurável) e relato textual, com retrocompatibilidade JSON. |
| **Requisitos / Módulos** | `RF2.5`, `RF4.6`, `AD-033`, `AD-038`, `ADR-005`, `XCUT-02`, `XCUT-03`, `RNF02` — `orchestration/`, `statistics/`, `reporting/`, `pipeline.py`, `cli/`, `tests/`. |
| **Critérios de Aceite** | `C1` (frequência exata); `C2` (opt-in sem overhead + determinismo); `C3` (casos ignorados sem coerção a zero); `C4` (tabela completa + gráfico horizontal + texto); `C5` (retrocompatibilidade JSON); `verification.md: PASS` e `RESULTS.md: APROVADO`. |

#### Marco `M21` — *Refit* e Predição em Novos Dados (`SPEC-REFIT-PREDICT` / `RF4.8`)

| Campo | Definição |
| :--- | :--- |
| **Identificador / Branch** | `M21` — `feat/m21-refit-predict` |
| **Objetivo** | Reajustar `(model_id, scenario_id)` de um experimento validado e prever em memória sobre novos dados não rotulados (`X_new`), preservando integralmente o pipeline metodológico (incluindo `target_transform` de `M19`). |
| **Escopo** | Escopo configurável (`DEV_ONLY` ou `FULL_DATA`, com alerta quando incluir `HOLDOUT`); reaplicação de `PreparationPlan`, `FIXED`/`DYNAMIC`, `TwoLayerPreprocessingSpec`, `target_transform` (`M19`) e `instantiate_fresh_model`; reexecução de `HyperparameterSearchSpec` sob semente determinística com sobrescrita manual opcional; suporte a `requires_fit=False`, `supports_uncertainty=True` e `supports_precomputed_kernel=True`; `X_new` nos formatos de `load_dataset` sem `target_col`, sobrescrita de `CsvFormatSpec`, validação de colunas/tipos e retorno de `y_pred` (`y_std`/`y_proba`) + linhagem em memória. *(Fora de escopo: serialização `pickle`/`joblib` e CLI dedicada).* |
| **Requisitos / Módulos** | `RF4.8`, `RF3.7` (`M19`), `ADR-001`, `ADR-005`, `XCUT-02`, `XCUT-03`, `RNF02` — novo fluxo em `orchestration/`/`inference/`, `__init__.py`/`pipeline.py`, `data/`, `models/`, `tuning/`, `docs/`, `tests/`. |
| **Critérios de Aceite** | `C1` (paridade do pipeline e erro se faltar coluna em `X_new`); `C2` (`DEV_ONLY` vs. `FULL_DATA` + alerta); `C3` (tuning + sobrescrita); `C4` (analíticos, incerteza, classificação, kernel pré-computado); `verification.md: PASS` e `RESULTS.md: APROVADO`. |

#### Marco `M22` — API Programática Unificada por Etapa (`SPEC-EXPERIMENT-WORKSPACE` / `RNF07`)

| Campo | Definição |
| :--- | :--- |
| **Identificador / Branch** | `M22` — `feat/m22-experiment-workspace` |
| **Objetivo** | Fachada `ExperimentWorkspace(exp_dir)` para scripts Python modulares executarem e persistirem automaticamente Etapas 1–6 nos caminhos canônicos de `stage_gates.py`, sem expor caminhos internos ou codecs. |
| **Escopo** | Execução + persistência canônica atômica (`force=False` por padrão) por etapa (Etapas 1–6, com gráficos/relatórios quando ativados), validação de portões upstream, retorno de objetos de domínio em memória, métodos `load_*` e `verify_*_gate` entre processos, interoperabilidade bidirecional 100% com CLI e `reporting`, e delegação pura sem duplicar lógica nem quebrar `run_experiment` / APIs granulares. |
| **Requisitos / Módulos** | `RNF07`, `STORE-03`, `STORE-05`, `CA-GER-01`, `XCUT-02`, `RNF02` — `workspace.py` (ou `pipeline.py`), `__init__.py`, `docs/`, `tests/`. |
| **Critérios de Aceite** | `C1` (Etapas 1–6 em instâncias separadas aprovando todos os `verify_*_gate`); `C2` (interoperabilidade bidirecional CLI ↔ Python); `C3` (`force=False` e bloqueio de portão); `C4` (retrocompatibilidade); `verification.md: PASS` e `RESULTS.md: APROVADO`. |

---

## 4. Roteiro Essencial de Validação Externa (`CA02` / `TA-POS.4`)

A validação empírica em dados reais pelo pesquisador (`CA02`, fora do repositório — `AD-012`) segue 6 verificações exploratórias essenciais:

1. **`EXP-01` — Dataset real do domínio:** Ingestão via `load_dataset` / `expml data profile`, revisão de achados (`CONFIRMED_ISSUE` vs. `HEURISTIC_WARNING`) e inspeção dos gráficos exploratórios (`M14`).
2. **`EXP-02` — Seleção `FIXED` vs. `DYNAMIC`:** Comparação controlada entre cenário completo e `TOP_K_RELEVANCE` / `VARIANCE_THRESHOLD`, verificando estabilidade (Jaccard e Kuncheva).
3. **`EXP-03` — Sensibilidade ao pré-processamento:** Comparação de `StandardScaler`, `RobustScaler` e `AngularScaler` com ajuste estritamente intra-fold (`TwoLayerPreprocessingSpec`).
4. **`EXP-04` — Atributo colinear/ruidoso + diagnósticos:** Verificação de diagnósticos de modelos (`extract_model_diagnostics`), `collect_train_metrics=True` e `analyze_oof_residuals=True`.
5. **`EXP-05` — Retomada e paralelismo:** Interrupção controlada e retomada com `expml run resume` + `outer_n_jobs > 1`, confirmando determinismo de métricas e hashes.
6. **`EXP-06` — Leitura crítica do relatório:** Inspeção de `reports/report.html`, tabelas `A`–`G`, testes pareados (`Nadeau-Bengio`, `Wilcoxon`, $d_z$) e pacote de reprodutibilidade (`checksums.sha256`).

---

## 5. Sequência Recomendada de Execução

```mermaid
flowchart TD
    Onda1Base["M1–M12, M14, M16–M18 + M23 (Integrados em main; M23 em validação real)"]
    M13["Marco M13 (Próximo Prioritário): Paridade CLI M11.2 (VAL-ENH-008 / D2)"]
    M15["Marco M15 (Planejado): inner_model_threads (RF4.4 / VAL-ENH-009)"]
    M19["Marco M19: Target Transform (RF3.7)"]
    M20["Marco M20: Freq. Seleção & Perm. Importance (RF2.5, RF4.6)"]
    M21["Marco M21: Refit & Predict (RF4.8)"]
    M22["Marco M22: ExperimentWorkspace (RNF07)"]
    Onda2["Onda 2 (Demais Frentes P2 — Pós-CA02)"]

    Onda1Base --> M13 --> M15 --> M19 --> M20 --> M21 --> M22 --> Onda2
```
