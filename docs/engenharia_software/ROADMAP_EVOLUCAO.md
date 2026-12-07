# Roadmap de Evolução — `experimental-ml-framework`

> **Documento:** Planejamento Evolutivo (Fechamento da Onda 1 & Horizonte Onda 2)  
> **Data:** 02 de Dezembro de 2026  
> **Documentos Relacionados:** [`ESPECIFICACAO_REQUISITOS.md`](./ESPECIFICACAO_REQUISITOS.md) | [`ARQUITETURA_E_CONTRATOS.md`](./ARQUITETURA_E_CONTRATOS.md) | [`PROCESSO_DE_ACEITE_DE_MARCOS.md`](./PROCESSO_DE_ACEITE_DE_MARCOS.md)

---

## 1. Estado do Ciclo Evolutivo

Os marcos **`M1`–`M12`**, **`M14`** e **`M16`–`M18`** estão concluídos, aprovados e integrados em `main` (histórico completo de entregas e aceite em [`PROCESSO_DE_ACEITE_DE_MARCOS.md`](./PROCESSO_DE_ACEITE_DE_MARCOS.md#5-situação-atual-dos-marcos); registros históricos de auditoria pré-`M18` preservados no histórico Git).

Restam apenas **2 pendências técnicas para fechamento da Onda 1** (`M13` → `M15`), além da **Validação Externa (`CA02` / `TA-POS.4`)**, antes da entrada na **Segunda Onda (`Onda 2`)**.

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

---

## 3. Horizonte `Onda 2` — Segunda Onda do MVP (Pós-Homologação da Onda 1)

| Campo | Definição |
| :--- | :--- |
| **Identificador** | `Onda 2` (Frentes temáticas sob prioridade `P2`, iniciar após fechamento e homologação da Onda 1) |
| **Frentes previstas** | 1. **Estatística Multi-Dataset, *Algorithm Selection* & MLE Avançado:** Teste omnibus de Friedman, post-hoc de Nemenyi, Diagramas de Diferença Crítica (Demšar, 2006), Bootstrap BCa, $g$ de Hedges, $\delta$ de Cliff, estabilidade de Nogueira et al. (2018); agregador *cross-experiment* relacionando `dataset_meta_features` × desempenho de famílias de modelos; e ajuste exploratório multi-distribuição por MLE (Gamma, Weibull, Beta, Log-normal, Student-$t$) com AIC/BIC e Anderson-Darling.<br/>2. **Quantificação de Incerteza:** Predição Conforme (*Split Conformal* e *Cross-Conformal / CV+*) com garantia de cobertura empírica $1 - \alpha$.<br/>3. **QML — Aprendizado de Máquina Quântico e Híbrido:** Adaptadores concretos para Kernels Quânticos (`QSVM`), Circuitos Variacionais (`VQC`) e resolvedores lineares quânticos (`HHL`) consumindo `AngularScaler` e metadados quânticos já preparados na Onda 1.<br/>4. **Etapa 2 — Destaque de Variáveis Candidatas a Descarte:** Sinalização objetiva de variância quase nula, alta taxa de nulos e alta redundância entre preditores com limiares configuráveis.<br/>5. **Documentação Avançada e Notebooks (Cat. 8, item 6):** Reescrita seletiva de guias práticos avançados (ex.: LS-SVM, Pareto, kernels quânticos) e enxugamento/melhoria dos `notebooks/`.<br/>6. ***Refit* e Predição em Novos Dados (`SPEC-REFIT-PREDICT` / `RF4.8` — Aprovado em Engenharia de Requisitos, aguardando planejamento):** Fluxo nativo em memória para reajustar `(model_id, scenario_id)` sob escopo configurável (`DEV_ONLY`/`FULL_DATA`), reexecutando tuning com sobrescrita opcional, e prever sobre `X_new` sem `target_col` com rastreabilidade completa (persistência em disco adiada).<br/>7. **API Programática Unificada por Etapa (`SPEC-EXPERIMENT-WORKSPACE` / `RNF07` — Aprovado em Engenharia de Requisitos, aguardando planejamento):** Fachada `ExperimentWorkspace(exp_dir)` para execução, persistência canônica atômica (`force=False` por padrão), leitura e verificação de portões das Etapas 1–6 em scripts Python modulares, com interoperabilidade bidirecional 100% com a CLI e `reporting`.<br/>8. **Frequência de Seleção por Feature e *Permutation Importance* OOF (`SPEC-SELECTION-FREQ-PERM-IMPORTANCE` / `RF2.5`, `RF4.6` — Aprovado em Engenharia de Requisitos, aguardando planejamento):** Frequência automática de seleção por feature nos $K$ folds na Etapa 5 + *Permutation Importance* opt-in (`False` por padrão, `n_repeats`/métrica configuráveis, pulando kernels pré-computados e `UNDEFINED_NAN` com motivo explícito e sem coerção a zero), com tabela completa, gráfico horizontal ordenado (média ± DP) e relatório na Etapa 6 mantendo estabilidade separada de impacto preditivo.<br/>9. **Transformação Reversível Declarativa do Alvo (`SPEC-TARGET-TRANSFORM` / `RF3.7` — Aprovado em Engenharia de Requisitos, aguardando planejamento):** Catálogo fechado em `ModelSpec` (`log`, `log1p`, `sqrt`, `standard` intra-fold, apenas `REGRESSION`), transformação inversa antes de métricas/testes em todo o ciclo (Nested CV, `DEV_CV`, `FINAL_HOLDOUT`, `train_metrics`, `RF4.8`), `y_std=None` com aviso em não lineares e escala exata em `standard` (customizadas adiadas). |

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
    Onda1Base["M1–M12, M14, M16, M17 (Concluídos em main)"]
    M18["Marco M18: Enxugamento de docs/engenharia_software/"]
    M13["Marco M13 (Próximo Prioritário): Paridade CLI M11.2 (VAL-ENH-008 / D2)"]
    M15["Marco M15 (Planejado): inner_model_threads (RF4.4 / VAL-ENH-009)"]
    Onda2["Onda 2 (P2 — Pós-Fechamento e Homologação CA02)"]

    Onda1Base --> M18 --> M13 --> M15 --> Onda2
```
