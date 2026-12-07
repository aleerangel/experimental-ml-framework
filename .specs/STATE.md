# STATE

## Decisions

### AD-001
- **Decision**: Adotar Hatchling (`hatchling.build`) como build-backend padronizado no `pyproject.toml` e layout `src/experimental_ml/`.
- **Reason**: Backend moderno em conformidade com PEP 517/518/621, suporte nativo ao layout `src/` e empacotamento enxuto sem dependências de compilação C/C++.
- **Trade-off**: Exige ferramentas de empacotamento compatíveis com padrões modernos (PEP 621), sem suporte nativo a extensões C legadas de `setuptools`.
- **Scope**: Todo o framework `experimental-ml-framework`.
- **Date**: 2026-10-31
- **Status**: active

### AD-002
- **Decision**: Adotar o processo de aceite de marcos (*Milestone Acceptance*) baseado em registros por funcionalidade (`spec.md`, `ACCEPTANCE.md`, `RESULTS.md`, acompanhados de `proofs.md` e `verification.md` no fluxo TLC Spec-Driven; os arquivos `SPEC.md` legados de M1 permanecem como registro histórico).
- **Reason**: Diferenciar a aprovação em testes automatizados do aceite formal da entrega, prevendo validação prática por interfaces públicas sob a perspectiva do consumidor e registro explícito de pendências.
- **Trade-off**: Requer a elaboração e manutenção dos documentos de especificação, aceite e verificação por marco, mantendo pendências manuais registradas explicitamente como PENDENTE.
- **Scope**: Todos os marcos do framework (M1 a M7 e Pós-MVP).
- **Date**: 2026-11-02 (emendada em 2026-11-17)
- **Status**: active

### AD-003
- **Decision**: Decomposição modular do Marco M2 em 5 sub-marcos controláveis (M2.1 a M2.5) e catálogo canônico fechado de 15 achados diagnósticos com severidade imutável e ordenação lexicográfica determinística.
- **Reason**: Garantir isolamento conceitual e controle granular de escopo entre triagem/diagnóstico (`m2-1`), saneamento determinístico (`m2-2`), particionamento compartilhado (`m2-3`), CLI modularizada (`m2-4`) e integração transversal (`m2-5`), evitando acoplamento indevido entre camadas.
- **Trade-off**: Requer manutenção de contratos explícitos entre as sub-etapas (ex.: `SanitizedDatasetView` recebida por `validation` sem expor lógica interna de sanitização).
- **Scope**: Marco M2 e módulos `experimental_ml.data` e `experimental_ml.validation`.
- **Date**: 2026-11-06
- **Status**: active

### AD-004
- **Decision**: Hardening de integridade pós-auditoria da etapa M2 com salvaguardas matemáticas contra folds vazios, tipagem estruturada em JSON codecs, APIs públicas de view slicing/reconstrução e exportações dinâmicas via PEP 562 para pureza de runtime na CLI.
- **Reason**: Sanar as divergências identificadas na auditoria transversal do Marco M2 (`REV-M2-01` a `REV-M2-11`), eliminando fragilidades em partições temporais com NaN, preservando fidelidade estrita de tipos primitivos em mapeamentos de rótulos e evitando que a CLI ou consumidores externos dependam de código privado.
- **Trade-off**: Requer manutenção de estruturas tipadas explícitas em codecs JSON (`key`, `key_type`, `value`) e recálculo canônico de hash de subconjuntos no fatiamento de views.
- **Scope**: Módulos `core`, `data`, `validation`, `stages` e `cli`.
- **Date**: 2026-11-09
- **Status**: active

### AD-005
- **Decision**: Saneamento das estratégias supervisionadas de features na Onda 1 e formalização desacoplada do contrato funcional de modelos heterogêneos (`ModelSpec`, `ModelCapabilities`).
- **Reason**: Eliminar aliases não documentados (`MUTUAL_INFO_TOP_K`, `ACH-M3-01`) restringindo a seleção supervisionada da Onda 1 à estratégia formal `TOP_K_RELEVANCE` e `VARIANCE_THRESHOLD`, e padronizar o ciclo de modelos em funções puras (`instantiate_fresh_model`, `fit_model`, `predict_model`, `extract_model_diagnostics`) com suporte a modelos analíticos sem treino (`requires_fit=False`) e retorno padronizado tripartite (`y_pred`, `y_std`, `y_proba`).
- **Trade-off**: Redução de dimensionalidade via PCA e estimadores contínuos avançados de informação mútua são formalmente alocados para a Onda 2.
- **Scope**: Módulos `features` e `models`.
- **Date**: 2026-11-10
- **Status**: active

### AD-006
- **Decision**: Pipeline funcional de pré-processamento em 2 camadas (Camada 1: Cenário/Domínio; Camada 2: Modelo/Tecnologia) com prevenção de duplicação acidental, ajuste estrito intra-fold, escalonadores puros em NumPy e adaptador de kernel pré-computado sem vazamento.
- **Reason**: Atender aos requisitos `RF3.4`, `CA-E3-02`, `CA-E4B-01` e `XCUT-02`, prevenindo vazamento de dados de avaliação no pré-processamento intra-fold, impedindo reescalonamento redundante ou contraditório entre camadas, garantindo estabilidade numérica com variância zero sem dependência de scikit-learn, e fornecendo Gram matrices $(\mathbf{X}_{\text{train}}, \mathbf{X}_{\text{train}})$ no ajuste e $(\mathbf{X}_{\text{eval}}, \mathbf{X}_{\text{train}})$ na inferência.
- **Trade-off**: Requer manutenção de tipos congelados (`TwoLayerPreprocessingSpec`, `TwoLayerPreprocessingState`), implementação própria em NumPy de escalonadores comuns (`StandardScaler`, `MinMaxScaler`, `MaxAbsScaler`, `RobustScaler`, `AngularScaler`) e projeção intermediária explícita $X_{\text{inter}}$ durante o ajuste da Camada 2.
- **Scope**: Módulo `models.preprocessing` e integração com `models`.
- **Date**: 2026-11-11
- **Status**: active

### AD-007
- **Decision**: Subsistema de otimização aninhada de hiperparâmetros (`experimental_ml.tuning`) confinado estritamente ao treino externo (`CA-E4B-01`), com validação cruzada aninhada ($K_{\text{inner}} \ge 2$), desqualificação mandatória de candidatos com `UNDEFINED_NAN` (ADR-005) e pureza de runtime sem frameworks externos de busca (`XCUT-02`).
- **Reason**: Atender aos requisitos `RF3.5`, `ADR-003`, `ADR-005` e `CA-E4B-01`, garantindo que a seleção de hiperparâmetros reflita o desempenho de generalização interno sem vazamento de dados de avaliação ou holdout externo, que falhas numéricas ou métricas degeneradas jamais vençam candidatos válidos ou sejam coagidas para zero, e que Grid e Random Search operem com reproducibilidade exata sob semente.
- **Trade-off**: Requer geradores próprios de produto cartesiano e amostragem aleatória em NumPy puro, particionamento de índices de dobras internas desacoplado de bibliotecas externas e instanciação compulsória de instâncias desacopladas via `instantiate_fresh_model`.
- **Scope**: Pacote `experimental_ml.tuning` e integração transversal com `models` e `metrics`.
- **Date**: 2026-11-11
- **Status**: active

### AD-008
- **Decision**: Persistência declarativa de catálogo de modelos (`ModelsCatalog`), resolução dinâmica de fábricas de estimadores (`resolve_estimator_factory`), portão de estágio Stage 3 (`verify_models_gate`) e interface de linha de comando `expml models` (`validate` e `verify`) com pureza de runtime (`CLI-10`) e escrita atômica (`STORE-03`, `STORE-05`).
- **Reason**: Atender aos requisitos `MPC-01` a `MPC-07`, `RF3.1`, `RF3.2`, `RF3.6`, `CA-E3-01` e `ARQUITETURA §2.4`, permitindo que configurações de modelos sejam auditadas, versionadas em formato JSON padronizado (`configuration/models.json`), validadas contra pré-requisitos de preparação (Stage 1 READY) e resolvidas dinamicamente sem permitir a execução de caminhos arbitrários ou strings inválidas.
- **Trade-off**: Requer resolução explícita de nomes canônicos para baselines embutidos (`DUMMY_BASELINE_MEAN`, etc.) e validação de importabilidade para caminhos externos no formato `module:qualname`, além de isolamento estrito de imports pesados na CLI.
- **Scope**: Módulos `models.catalog`, `models.storage`, `stages.stage_gates`, `cli.cmd_models`, `cli.main` e testes associados.
- **Date**: 2026-11-11
- **Status**: active

### AD-009
- **Decision**: Consolidação de predições out-of-fold (`ConsolidatedOofPredictions`) com ordenação lexicográfica canônica obrigatória por `observation_id`, estatísticas de comitê ($\hat{\mu}_i, \hat{\sigma}_i$) para observações com avaliações repetidas, separação estrita de escopos de métricas (`POOLED_OOF` sobre vetores concatenados vs `FOLD_AGGREGATION` para resumos estatísticos inter-folds), tolerância a falhas parciais (`MetricStatus.PARTIAL_COVERAGE`) com alerta de observações ausentes, persistência atômica (`write_json_atomic`) sob `{run_dir}/oof/oof_{model_id}__{scenario_id}.json` e portão de estágio Stage 4 (`verify_runs_gate`).
- **Reason**: Atender aos requisitos `ORCH-15` a `ORCH-21`, `RF4.7`, `CA-E4B-01`, `STORE-01`, `STORE-03`, `STORE-05`, `ADR-005` e `ADR-008`, garantindo que predições out-of-fold de desenvolvimento sejam unificadas de forma reprodutível e determinística, permitindo o cálculo rigoroso de métricas globais sem viés de dobra, fornecendo incerteza de comitê em esquemas repetidos, registrando com precisão falhas de cobertura sob políticas tolerantes a falhas e impedindo o avanço para a etapa de consolidação analítica (Stage 5) sem a validação estrutural e integridade física de todos os artefatos de células e OOF em disco.
- **Trade-off**: Requer cálculo em dois passos para observações com múltiplas dobras (média pontual e desvio com ddof=1), serialização dedicada em JSON com suporte a NaN (`MetricStatus.UNDEFINED_NAN`) e verificação cruzada de integridade de hashes de dataset e partições no portão Stage 4.
- **Scope**: Módulos `experimental_ml.orchestration` e `experimental_ml.stages.stage_gates`.
- **Date**: 2026-11-12
- **Status**: active

### AD-010
- **Decision**: Interface de Linha de Comando `expml run` (subcomandos `start`, `resume`, `status`, `verify`) operando como ponto de entrada da Etapa 4B com reconstituição automatizada dos insumos das etapas anteriores (`SanitizedDatasetView`, `PartitionPlan`, `ScenariosCatalog`, `ModelsCatalog`), verificação estrita de portões upstream, supressão de hashes criptográficos na saída padrão (`CLI-11`), padronização de códigos de saída (0 para sucesso, 2 para erros de domínio sem traceback, 1 para falhas sistêmicas inesperadas via `CLI-06`) e isolamento de importações pesadas no nível de módulo (`CLI-10`).
- **Reason**: Atender aos requisitos `ORCH-22` a `ORCH-28`, `ARQUITETURA §2.4`, `CLI-06` a `CLI-11` e `XCUT-02`, permitindo que pesquisadores e pipelines automatizados disparem matrizes de experimentos em larga escala pelo terminal, monitorem o progresso de forma puramente não-destrutiva, recuperem execuções interrompidas via checkpointing incremental e auditem formalmente a integridade física dos artefatos em disco através de `verify_runs_gate`.
- **Trade-off**: Requer inferência inteligente do diretório de experimento em comandos de retomada e validação de precondições upstream antes de qualquer mutação de disco.
- **Scope**: Módulos `experimental_ml.cli.main` e `experimental_ml.cli.cmd_run`.
- **Date**: 2026-11-12
- **Status**: active

### AD-011
- **Decision**: Saneamento pós-auditoria técnica independente do Marco M5 (resolução dos achados P1: ACH-M5-01 com comitês k=1 sem desvio padrão empírico artificialmente zerado, ACH-M5-02 com validação rigorosa de integridade de hashes do dataset e partition_plan na retomada, e ACH-M5-03 distinguindo formalmente execuções completas de execuções parciais tolerantes a falhas no `verify_runs_gate`).
- **Reason**: Garantir a estrita correção científica, prevenir leakage ou mistura de resultados entre configurações incompatíveis na retomada e assegurar que o portão Stage 4 não mascare execuções incompletas ao liberar a passagem para a Etapa 5.
- **Trade-off**: Requer representação explícita de ausência de dispersão (`None`/`UNDEFINED_NAN`), inclusão de `source_dataset_hash` e `partition_plan_id` no estado persistido e checagem de completude total versus parcial no portão de estágio.
- **Scope**: Módulos `experimental_ml.orchestration.oof`, `state`, `engine` e `stages.stage_gates`.
- **Date**: 2026-11-12
- **Status**: active

### AD-012
- **Decision**: Desacoplamento estrito do núcleo (`src/experimental_ml/` e `tests/`) de qualquer repositório externo ou domínio aplicado, mantendo a validação externa `CA02` (`TA-POS.4`) fora do repositório.
- **Reason**: Cumprir o princípio RNF02 (Independência de Domínio), assegurando que o código, a suíte de testes e a arquitetura não possuam referências ou acoplamentos a repositórios externos de aplicações específicas. Tutoriais e notebooks ilustrativos autocontidos (como estudos temáticos em `notebooks/` sem referência a repositórios externos) são permitidos.
- **Trade-off**: Testes automatizados operam exclusivamente com fixtures sintéticas autocontidas em memória ou disco temporário; a validação empírica em bases reais é conduzida externamente pelo usuário consumidor.
- **Scope**: `src/experimental_ml/`, `tests/` e documentos normativos de `docs/engenharia_software/`.
- **Date**: 2026-11-12 (emendada em 2026-11-17)
- **Status**: active

### AD-013
- **Decision**: Consolidação descritiva e adequação metodológica da Etapa 5 (Sub-marco M6.1) com:
  1. Portão de entrada Stage 4B $\rightarrow$ 5 (`validate_stage5_entry`) que reconhece `CANCELLED` como estado terminal de processo sem resultados utilizáveis (distinguindo-o de execuções ativas `PENDING`/`RUNNING`), exigindo conclusão ou cancelamento para prosseguir.
  2. Rastreamento tripartite de cobertura por configuração (`VALID` com $C=1.0$, `PARTIAL_COVERAGE` com $0 < C < 1.0$, e `NO_COVERAGE` com $C=0.0$) registrando separadamente `completed_fold_ids`, `failed_fold_ids` e `cancelled_fold_ids`.
  3. Estatísticas descritivas amostrais sem coerção artificial para zero: quando $n_{\text{valid}} = 0$, todos os campos numéricos são `None` e o status é `UNDEFINED_NAN`; quando $n_{\text{valid}} = 1$, `std = None` (sem variância amostral artificialmente zerada); e quando $n_{\text{valid}} \ge 2$, calcula desvio padrão amostral com `ddof=1`.
  4. Preservação de estabilidade por Jaccard $J(S_a, S_b)$ onde $S_a = S_b = \emptyset \implies 1.0$, e interseção vazia com pelo menos um não vazio $\implies 0.0$.
  5. Avaliação de adequação metodológica (`evaluate_method_suitability`) distinguindo estritamente $J = \text{len}(\text{folds})$ como número de partições de desenvolvimento (isolando completamente holdout final sob `CV_AND_HOLDOUT`), calculando razão de sobreposição de treino per-fold $r_j = n_{\text{val}, j} / n_{\text{train}, j}$ e média $\bar{r}$, diagnosticando $J < 6$ para Wilcoxon sem prometer poder estatístico para $J \ge 6$, e avaliando elegibilidade pareada sob políticas configuráveis (`REQUIRE_COMPLETE_PAIRS` vs `USE_COMMON_FOLDS`).
- **Reason**: Atender aos requisitos `RF5.1`, `RF5.2`, `RF5.3`, `CA-E5-01`, `CA-E5-02`, `STAT-01` a `STAT-07`, `RNF02` e `XCUT-02`, estabelecendo a base analítica descritiva e diagnóstica rigorosa antes da inferência estatística (M6.2), impedindo que falhas parciais ou cancelamentos corrompam inferências estatísticas e garantindo fidelidade metodológica estrita.
- **Trade-off**: Requer representação explícita de ausência de dispersão (`None`), controle detalhado de folds comuns entre pares de modelos e nulabilidade controlada em `AggregatedMetricStats`.
- **Scope**: Módulos `experimental_ml.statistics.types`, `consolidation`, `suitability` e portões de estágio.
- **Date**: 2026-11-16
- **Status**: active

### AD-014
- **Decision**: Núcleo de inferência estatística pareada, tamanho de efeito e ajuste de multiplicidade da Etapa 5B (Sub-marco M6.2) 100% em Python/NumPy puro (`XCUT-02`, zero `scipy` em runtime):
  1. Distribuição Student-$t$ exata (`_distributions.py`) via função Beta incompleta regularizada $I_x(a, b)$ por fração continuada modificada de Lentz e bisseção de quantis.
  2. Teste $t$ pareado corrigido de Nadeau-Bengio (`paired_nadeau_bengio_test`) com variância corrigida $(1/J + \bar{r}) S^2_d$, $\nu = J-1$, tratamento seguro para $S^2_d = 0$ ($\bar{d}=0$ vs $\bar{d}\ne 0$) e alerta para coeficiente de variação de tamanho dos *folds* $> 20\%$.
  3. Teste de Wilcoxon pareado (`paired_wilcoxon_test`) com suporte a `"wilcox"` e `"pratt"` (média e variância exatas de Pratt 1959), programação dinâmica exata sobre postos dobrados para $n_{\text{eff}} \le 20$ e $J \le 25$, aproximação normal com continuidade e empates para amostras maiores, e alerta para $J < 6$ ou $n_{\text{eff}} < 6$.
  4. Tamanho de efeito $d_z = \bar{d}/s_d$ (`compute_paired_cohens_d`) com intervalo analítico aproximado ($t_{\alpha/2, J-1}\sqrt{1/J + d_z^2/(2J)}$) e ressalva explícita de não-correção por sobreposição de CV.
  5. Ajustes de multiplicidade (`adjust_pvalues_holm`, `adjust_pvalues_bh`) aplicados independentemente aos $p$-valores de Nadeau-Bengio e Wilcoxon por família de hipóteses, e orquestrador `run_statistical_comparisons` com filtragem de `UNDEFINED_NAN` em células `COMPLETED`, bloqueio estrito em `HOLDOUT_ONLY` ($J=1$) e isolamento de `FINAL_HOLDOUT`.
- **Reason**: Atender aos requisitos `RF5.1`–`RF5.4`, `CA-E5-01`, `CA-E5-02`, `ADR-004`, `ADR-005`, `STAT-05`–`STAT-08` e `XCUT-02` sem introduzir dependências pesadas de runtime.
- **Trade-off**: Requer manutenção própria da função Beta incompleta regularizada e da DP combinatória de Wilcoxon.
- **Scope**: Módulos `experimental_ml.statistics._distributions`, `inference`, `multiplicity`, `comparisons`, `types` e `__init__`.
- **Date**: 2026-11-16
- **Status**: active

### AD-015
- **Decision**: Análise multiobjetivo de Pareto, funções de aquisição sequencial e síntese estruturada de conclusões da Etapa 5B/5C (Sub-marco M6.3) em Python/NumPy puro (`XCUT-02`):
  1. `compute_pareto_frontier` aceita exclusivamente configurações com `CoverageStatus.VALID` e objetivos finitos (`MetricStatus.VALID`), registrando configurações parciais ou indefinidas em `excluded_configurations` sem coerção para zero (`CA-E5-02`, `ADR-005`).
  2. `score_candidate_acquisition` implementa `EXPECTED_IMPROVEMENT`, `UCB`, `LCB`, `EXPLOITATION` e `EXPLORATION` com `math.erf` para $\Phi(z)$, tratamento contínuo de $\hat{\sigma}=0$ e desempate determinístico por `candidate_id`.
  3. `synthesize_conclusions` gera `StructuredConclusion` estritamente vinculada aos valores observados de 5A e 5B, preservando todas as ressalvas metodológicas e proibindo declarar equivalência a partir de $p_{\text{adj}} \ge \alpha$.
- **Reason**: Atender aos requisitos `RF5.5`, `RF5.6`, `CA-E5-02`, `ADR-005`, `STAT-09`–`STAT-11` e `XCUT-02`.
- **Trade-off**: Fronteira de Pareto exige cobertura completa (`VALID`) por padrão para impedir dominância espúria por configurações parciais.
- **Scope**: Módulos `experimental_ml.statistics.multiobjective`, `acquisition`, `synthesis`, `types` e `__init__`.
- **Date**: 2026-11-16
- **Status**: active

### AD-016
- **Decision**: Persistência JSON atômica, portão de estágio da Etapa 5 (`verify_statistics_gate`) e CLI `expml stats` (Sub-marco M6.4, encerrando o Marco M6):
  1. Persistência sob `{experiment_dir}/statistics/` (`descriptive_consolidation.json`, `method_suitability.json`, `statistical_comparisons.json`, `structured_conclusion.json`, `statistics_manifest.json` e `pareto_summary.json` opcional) com `write_json_atomic`, proteção `force=False` (`STORE-05`) e codificação explícita de não-finitos (`{"__nonfinite__": "NaN"|"Inf"|"-Inf"}`) em conformidade RFC 8259 (`ADR-005`).
  2. `verify_statistics_gate` valida o portão upstream Stage 4 (`verify_runs_gate`), a integridade estrutural dos artefatos de `statistics/` e o alinhamento estrito de `partition_plan_id` (`CA-GER-01`).
  3. CLI `expml stats` (`run`, `status`, `verify`) em `cli/cmd_stats.py` e `cli/main.py` com isolamento estrito de imports pesados (`CLI-10`), supressão de hashes brutos na saída (`CLI-11`) e códigos de saída padronizados `0`/`2`/`1` (`CLI-06`).
- **Reason**: Atender aos requisitos `STAT-12`–`STAT-14`, `STORE-03`, `STORE-05`, `CA-GER-01`, `CLI-06`–`CLI-11` e `XCUT-02`, entregando a Etapa 5 completa para consumo somente-leitura pela Etapa 6 (M7).
- **Trade-off**: Marcadores JSON explícitos para `NaN`/`Inf` exigem leitura via `load_statistics_artifacts` (ou decodificação consciente) em consumidores externos.
- **Scope**: Módulos `experimental_ml.statistics.storage`, `stages.stage_gates`, `cli.cmd_stats`, `cli.main` e `statistics.__init__`.
- **Date**: 2026-11-16
- **Status**: active

### AD-017
- **Decision**: Contratos de publicação, carregamento somente-leitura e construtores/renderizadores das 7 famílias de tabelas da Etapa 6 (Sub-marco M7.1) em Python/NumPy puro (`XCUT-02`):
  1. `ArtifactProvenance` exige caminhos exclusivamente relativos (`source_relative_paths`) para portabilidade (`CA-E6-02`).
  2. `load_experiment_artifacts_readonly` valida `verify_statistics_gate` e lê exclusivamente JSONs persistidos sem invocar ajuste/predição/tuning de modelos (`CA-E6-01`), enquanto `select_report_content` aplica filtragem determinística para `FULL_LAB` (A–G), `ARTICLE_COMPACT` (D, E, F) e `CUSTOM`.
  3. `build_table_model` cobre as 7 famílias (A–G), armazena valores numéricos exatos de `statistics/*.json` em `TableModel.rows` (sem arredondamento; formatação visual aplicada apenas nos renderizadores de texto), distingue `None` (`"N/A"`), `UNDEFINED_NAN` e `±Inf`, e exclui estruturalmente campos `*_hash`/`*_digest`/`sha256`/`checksum` sem afetar IDs legítimos do usuário.
- **Reason**: Atender aos requisitos `RF6.1`, `RF6.2`, `RF6.3`, `CA-E6-01`, `CA-E6-02`, `REP-01`–`REP-03` e `XCUT-02`.
- **Trade-off**: Formatação visual e precisão numérica integral (CSV) são desacopladas por coluna (`TableColumn.numeric_format`).
- **Scope**: Módulos `experimental_ml.reporting.types`, `loader`, `tables` e `__init__`.
- **Date**: 2026-11-16
- **Status**: active

### AD-018
- **Decision**: Renderização determinística de figuras (SVG, PNG 300 DPI, PDF 1.4) e composição do Relatório Científico Completo (Markdown e HTML autocontido) da Etapa 6 (Sub-marco M7.2) em Python/NumPy puro (`XCUT-02`, `RNF03`):
  1. `build_figure_spec` e `render_figure` (`figures.py`) operam 100% sem `matplotlib`/`pillow`/`scipy`, filtrando pontos não-finitos/`UNDEFINED_NAN` com registro em `notes` e produzindo bytes idênticos bit a bit (chunk PNG `pHYs = 11811` px/m para 300 DPI e PDF 1.4 com tabela `xref` exata).
  2. `render_full_report` (`report.py`) separa explicitamente *1. Declarações do Pesquisador*, *2. Fatos Computacionais Registrados* e *3. Interpretações Derivadas e Condicionadas*, mantendo paridade numérica (`CA-E6-01`), exclusão de campos `*_hash` (`CA-E6-02`), escape HTML seguro e CSS inline sem URLs externas (`RNF03`).
- **Reason**: Atender aos requisitos `RF6.1`, `RF6.2`, `RNF03`, `CA-E6-01`, `CA-E6-02`, `REP-04`, `REP-05` e `XCUT-02`.
- **Trade-off**: Renderização PNG/PDF implementada diretamente em NumPy + `zlib` + PDF 1.4 para eliminar dependências externas de runtime.
- **Scope**: Módulos `experimental_ml.reporting.figures`, `report`, `types` e `__init__`.
- **Date**: 2026-11-16
- **Status**: active

### AD-019
- **Decision**: Empacotamento de reprodutibilidade portátil e portão de integridade Stage 6 (Sub-marco M7.3) com caminhos 100% relativos POSIX e verificação SHA-256 byte-a-byte (`RF6.3`, `RF6.4`, `CA-E6-02`, `STORE-05`):
  1. `build_reproducibility_package` (`packaging.py`) exporta `tables/`, `figures/`, `reports/` e `reproducibility/` (`artifact_provenance.json`, `checksums.sha256`, `environment.json`, `seeds.json`, `REPRODUCE.md`) suportando `FULL_PACKAGE` e `REDUCED_NO_RAW_DATA`, com proteção pré-escrita `force=False` (`ContractViolationError`).
  2. `verify_report_gate` (`stage_gates.py`) valida upstream Stage 5 (`verify_statistics_gate` quando `statistics/` está presente), rejeita caminhos absolutos ou `..` traversal, garante cobertura de 100% em `artifact_provenance.json` e recalcula SHA-256 byte-a-byte, falhando com `DataIntegrityError` em qualquer divergência ou ausência.
- **Reason**: Atender aos requisitos `RF6.3`, `RF6.4`, `CA-E6-02`, `CA-GER-01`, `STORE-05`, `REP-06` e `REP-07`.
- **Trade-off**: `checksums.sha256` exclui a si mesmo da lista de digests e cobre 100% dos artefatos exportados e metadados de reprodutibilidade para compatibilidade direta com `sha256sum -c`.
- **Scope**: Módulos `experimental_ml.reporting.packaging`, `types`, `__init__` e `experimental_ml.stages.stage_gates`.
- **Date**: 2026-11-16
- **Status**: active

### AD-020
- **Decision**: Interface CLI `expml report` (`generate`, `export`, `verify`) e validação ponta a ponta Estágio 1 → Estágio 6 (Sub-marco M7.4):
  1. `cmd_report.py` e `cli/main.py` expõem `expml report generate`, `export` e `verify` com imports lazy (`CLI-10`), saída JSON sem hashes/digests brutos (`CLI-11`), proteção `--force` (`STORE-05`) e códigos de saída padronizados (`0` sucesso, `2` violação/integridade).
  2. Fluxo E2E completo validado desde `data profile` (Estágio 1) até `report verify` após movimentação do diretório do pacote (Estágio 6), mantendo `XCUT-02` (apenas stdlib + `numpy`).
- **Reason**: Atender aos requisitos `REP-08`, `REP-09`, `CLI-10`, `CLI-11`, `CA-E6-01`, `CA-E6-02` e `XCUT-02`.
- **Trade-off**: `partition_plan_id` (64-hex) é omitido do resumo JSON impresso no `stdout` do CLI para cumprimento estrito da regra `CLI-11`, permanecendo registrado nos artefatos persistidos e no retorno Python de `verify_report_gate`.
- **Scope**: Módulos `experimental_ml.cli.cmd_report` e `experimental_ml.cli.main`.
- **Date**: 2026-11-16
- **Status**: active

### AD-021
- **Decision**: Mega Auditoria Técnica Transversal do MVP (`TA-POS.1` / `pos-1-mega-auditoria-mvp`) concluída com saneamento integral de 6 achados `P0`, 16 `P1` e 6 `P2` (`0` achados `P0`/`P1` em aberto):
  1. Invariantes transversais automatizados em `tests/integration/test_mvp_audit_invariants.py` (pureza AST `XCUT-02` estática/dinâmica, 7 portões de estágio, `CLI-10` e `RNF02`) e regressões dedicadas em `tests/integration/test_mvp_audit_regressions.py`.
  2. Saneamento de isolamento de grupos/temporal em `CV_AND_HOLDOUT`/`HOLDOUT_ONLY`, aplicação de `ModelSpec.parameters` em `instantiate_fresh_model`, exclusão de `UNDEFINED_NAN` em `TOP_K_RELEVANCE`, `requires_probabilities`/`requires_kernel_matrix` em `METRICS_CATALOG`, precedência `ADR-005` + `compare_by_abs` em `mbe`, semente em `RANDOM_SEARCH`, `CLI-11` em `cmd_models.py`, round-trip `Finding` e sincronização integral dos documentos de `engenharia_software/`, `README.md`, `REFERENCIAS_E_FUNDAMENTACAO.md` e `pyproject.toml`.
- **Reason**: Garantir base científica, contratual e documental 100% consistente e congelável antes do Guia Definitivo do Pesquisador (`TA-POS.2`), da entrega de Usabilidade (`TA-POS.3`) e da validação externa `CA02` (`TA-POS.4`).
- **Trade-off**: `README.md` teve apenas divergências factuais corrigidas nesta etapa, reservando seu enxugamento completo (remoção de blocos longos de código e aprofundamentos de engenharia) para `TA-POS.2`.
- **Scope**: Todo o pacote `src/experimental_ml/`, suíte `tests/`, `docs/engenharia_software/*.md`, `README.md`, `docs/REFERENCIAS_E_FUNDAMENTACAO.md` e `pyproject.toml`.
- **Date**: 2026-11-16
- **Status**: active

### AD-022
- **Decision**: Sub-marco `TA-POS.2` (`pos-2-guia-pesquisador-cookbook`) concluído em português com arquitetura modular sob `docs/` (`docs/README.md`, `docs/guia/`, `docs/guias_praticos/`, `docs/referencia/`), enxugamento do `README.md` e suíte de integridade documental (`tests/unit/test_documentation_integrity.py`).
- **Reason**: Alinhar a usabilidade pedagógica e de referência do framework ao MVP congelado e auditado, mantendo o `README.md` limpo e validando automaticamente links, sintaxe AST, imports reais da API pública, comandos CLI `expml` e execução ponta a ponta (smoke test) do Início Rápido.
- **Trade-off**: O teste legado `test_hard_12_readme_python_blocks_execute_cleanly` foi redirecionado para validar os blocos Python executáveis em `docs/`, uma vez que o `README.md` passou a ser estritamente enxuto e livre de blocos de código Python.
- **Scope**: `README.md`, `docs/`, `tests/unit/test_documentation_integrity.py` e `tests/integration/test_m1_foundation_integration.py`.
- **Date**: 2026-11-16
- **Status**: active

### AD-022B
- **Decision**: Sub-marco `pos-2b-notebooks-interativos` concluído e posteriormente reorganizado em `pos-3` para uma trilha de 4 notebooks pré-executados em `notebooks/` (`01_primeiro_experimento_do_zero.ipynb`, `02_classificacao_e_grupos_na_pratica.ipynb`, `03_tour_6_etapas.ipynb`, `04_avancado_variantes_lssvm_prognose_florestal.ipynb`), com validação automatizada em `tests/unit/test_notebooks_execution.py`.
- **Reason**: Oferecer exemplos executáveis no Jupyter/Colab alinhados à jornada progressiva do pesquisador (do básico ao avançado).
- **Trade-off**: Notebooks armazenam saídas pré-executadas para leitura imediata sem necessidade de ambiente local prévio.
- **Scope**: `notebooks/*.ipynb` e `tests/unit/test_notebooks_execution.py`.
- **Date**: 2026-11-16 (reorganizada em 2026-11-17)
- **Status**: active

### AD-023
- **Decision**: Implementação do marco pós-MVP `TA-POS.3` (`pos-3-usabilidade-acessibilidade-pesquisador`, `USAB-01` a `USAB-03`): camada aditiva de usabilidade sem remoção de contratos M1–M7 (`expml init`, `expml quickrun`, `--rules` opcional, `--metrics` em `run start`, `--experiment-dir` unificado em `run {status,verify,resume}`, fachada Python `experimental_ml.run_experiment(...)` via PEP 562 e reorganização documental pelas Jornadas e 4 notebooks).
- **Reason**: Permitir que pesquisadores e alunos de IC sem experiência prévia em CLIs, JSONs ou na arquitetura interna conduzam experimentos científicos completos em 10 linhas de Python ou 2 comandos CLI, mantendo rigor anti-leakage e pureza `XCUT-02`.
- **Trade-off**: `run_experiment` encapsula as Etapas 1–6 com defaults explícitos, mantendo integralmente os módulos puros subjacentes para estudos avançados.
- **Scope**: `src/experimental_ml/__init__.py`, `pipeline.py`, `cli/`, `docs/`, `notebooks/`, `README.md` e `tests/unit/test_usability_cli_and_facade.py`.
- **Date**: 2026-11-17
- **Status**: active

### AD-024
- **Decision**: Implementação da configuração e detecção automática de formatação CSV (`csv-format-configuration`, `CSV-01` a `CSV-06`): `CsvFormatSpec` separado de `DatasetSchemaSpec` (preservando `schema_hash`), suporte a `decimal` (`"."`, `","`, `"auto"`), `quotechar`, `encoding` (`"utf-8-sig"`, `"auto"` com fallback `cp1252`), persistência opcional em `DatasetDescriptor` (`data/codecs.py` / `reconstruct_sanitized_view`), bloco `"csv_format"` em `schema.json`, flags CLI em `data profile` e `quickrun` (flags prevalecem sobre JSON) e parâmetros equivalentes em `run_experiment`.
- **Reason**: Suportar nativamente arquivos regionais (ex.: `;` com vírgula decimal e `latin-1`/`cp1252`) sem pré-conversão manual e sem corromper combinações ambíguas (`decimal=","` + `delimiter=","`).
- **Trade-off**: `CsvFormatSpec` é persistido em `DatasetDescriptor` (e não em `DatasetSchemaSpec`) para garantir retrocompatibilidade integral dos `schema_hash` existentes.
- **Scope**: `src/experimental_ml/data/`, `pipeline.py`, `cli/`, `stages/stage_gates.py`, `docs/` e `tests/unit/{data/test_csv_format.py,cli/test_csv_format_cli.py}`.
- **Date**: 2026-11-19
- **Status**: active

### AD-025
- **Decision**: Implementação da visualização exploratória da Etapa 2 (`exploratory-features-visualization`, `EXPL-01` a `EXPL-06`): método `ExploratoryFeatureReport.summary(top_n=15)`, módulo `features/visualization.py` (`render_exploratory_report` em Markdown e HTML offline autocontido; gráficos `render_exploratory_target_chart` e `render_exploratory_redundancy_heatmap` em SVG/PNG 100% em Python/NumPy puro — `XCUT-02`) e impressão do ranking no `stdout` de `expml features explore` (`CLI-11`, preservando `CA-E2-01` sem auto-gerar `scenarios.json`).
- **Reason**: Permitir que pesquisadores interpretem rapidamente associações Atributo×Alvo e pares redundantes antes de montar `scenarios.json`, sem depender de inspeção manual de JSON bruto nem de bibliotecas externas de plotagem.
- **Trade-off**: Funções de renderização ficam em `features/visualization.py` (Nível 2) para evitar dependência circular com `reporting` (Nível 6).
- **Scope**: `src/experimental_ml/features/{types.py,visualization.py,__init__.py}`, `cli/cmd_features.py`, `docs/` e `tests/unit/{features/test_exploratory_visualization.py,cli/test_exploratory_cli_visuals.py}`.
- **Date**: 2026-11-19
- **Status**: superseded (parcialmente substituída por `AD-026` no ranking agregado e remoção de SVGs na Etapa 2)

### AD-026
- **Decision**: Redesenho visual e de ranking da Etapa 2 (`exploratory-visual-redesign`, `EXPLR-01` a `EXPLR-06`): agregação única por atributo via `mean(|valor|)` em `ExploratoryFeatureReport.ranked_target_features()` e `.summary(top_n=15)`, geração exclusiva de PNGs rotulados com fonte bitmap em Python/NumPy puro (`XCUT-02`, sem SVGs), exportação CSV dedicada (`render_exploratory_target_csv`, `render_exploratory_redundancy_csv`), Markdown limpo sem matriz gigante inline e HTML offline com CSS `@page`/`@media print` pronto para PDF (preservando `CA-E2-01` sem criar `scenarios.json`).
- **Reason**: Eliminar duplicação de atributos com múltiplas métricas no Top-15, remover matrizes ilegíveis com barra de rolagem horizontal no HTML/Markdown e garantir figuras PNG completas e legíveis com rótulos, valores e legenda.
- **Trade-off**: Gráficos PNG usam fonte bitmap 5×7 em Python/NumPy puro para manter zero dependências externas de plotagem (`XCUT-02`), e matrizes completas são exportadas em CSV para análise tabular.
- **Scope**: `src/experimental_ml/features/{types.py,visualization.py,__init__.py}`, `cli/cmd_features.py`, `docs/` e `tests/unit/{features/test_exploratory_visualization.py,cli/test_exploratory_cli_visuals.py}`.
- **Date**: 2026-11-19
- **Status**: active

### AD-027
- **Decision**: Sumarização imutável de sub-estimadores em `extract_model_diagnostics` (`sklearn-ensemble-diagnostics`, `DIAG-01` a `DIAG-03`): objetos com `fit` e `predict`/`transform` chamáveis ou do namespace `sklearn.*` são convertidos recursivamente (inclusive em listas, tuplas, dicts e `np.ndarray`) para `type(val).__name__`, preservando `ContractViolationError` (`AC-M41-06-03`) para objetos mutáveis arbitrários.
- **Reason**: Permitir a execução de estimadores ensemble do scikit-learn (como `RandomForestRegressor` com `estimators_`) em `expml run start` sem quebrar a garantia de imutabilidade profunda nem enfraquecer a rejeição de objetos complexos não suportados.
- **Trade-off**: Sub-estimadores são resumidos pelo nome da classe em vez de terem seus hiperparâmetros internos duplicados recursivamente, mantendo o snapshot enxuto e determinístico.
- **Scope**: `src/experimental_ml/models/diagnostics.py`, `tests/unit/models/test_model_diagnostics.py`.
- **Date**: 2026-11-23
- **Status**: active

### AD-028
- **Decision**: Decisão D1 (`VAL-BUG-005` / cumprimento estrito do `ADR-003`): quando `ScenarioMode.DYNAMIC` é combinado com tuning (`GRID_SEARCH`/`RANDOM_SEARCH`), a execução da Camada 1 e `select_features_in_fold` devem ocorrer dentro de cada sub-fold interno usando exclusivamente os dados de treinamento daquele sub-fold; após a escolha dos melhores hiperparâmetros, Camada 1 e seleção dinâmica são reajustadas no treinamento completo do fold externo antes da avaliação no fold de teste; e estratificação, agrupamento e temporalidade devem ser propagados para `split_inner_folds`.
- **Reason**: Priorizar a integridade metodológica e a prevenção de vazamento de dados no Nested CV em detrimento da economia computacional.
- **Trade-off**: Maior custo computacional por reexecutar Camada 1 e seleção dinâmica em cada sub-fold interno, com garantia estrita de ausência de data leakage no tuning.
- **Scope**: `src/experimental_ml/orchestration/execution.py`, `src/experimental_ml/tuning/{engine.py,partitioning.py}`, `.specs/features/m8-mvp-stabilization-contract-alignment/`.
- **Date**: 2026-11-24
- **Status**: active

### AD-029
- **Decision**: Decisão D2 (`VAL-BUG-010` / normalização sem retrocompatibilidade): adotar `cell_<m>__<s>__<f>.json` como único padrão canônico de gravação e leitura em `runs/cells/`, sem suporte, migração automática ou fallback no loader para o padrão legado `cell_cell_<m>__<s>__<f>.json`.
- **Reason**: O framework ainda está em desenvolvimento e não há necessidade estabelecida de manter compatibilidade com o formato anterior com prefixo duplicado.
- **Trade-off**: Artefatos antigos gravados com `cell_cell_*.json` não serão aceitos após a mudança em `M8`, simplificando armazenamento, carregamento, documentação e testes.
- **Scope**: `src/experimental_ml/orchestration/{matrix.py,storage.py}`, `src/experimental_ml/reporting/loader.py`, documentação e testes em `M8`.
- **Date**: 2026-11-24
- **Status**: active

### AD-030
- **Decision**: Decisão D1 do Marco `M9` (`VAL-BUG-001` / `VAL-ENH-002`): adotar `ORDINAL_ENCODING` (mapeamento determinístico por ordem lexicográfica em `X_train`, mapeando categorias inéditas em `X_val` para `-1.0`) e `FREQUENCY_ENCODING` (proporção observada em `X_train`, `0.0` para inéditas) como estratégias de codificação categórica intra-fold, mantendo dimensionalidade 1:1 com `feature_names`.
- **Reason**: Preservar correspondência direta entre `feature_names`, seleção de atributos e diagnósticos de coeficientes/importâncias sem expansão dinâmica de colunas entre folds.
- **Trade-off**: `ONE_HOT_ENCODING` intra-fold com expansão dinâmica fica fora do escopo do `M9`.
- **Scope**: `src/experimental_ml/models/preprocessing/`, `src/experimental_ml/orchestration/execution.py`, `src/experimental_ml/tuning/engine.py`.
- **Date**: 2026-11-27
- **Status**: active

### AD-031
- **Decision**: Decisão D2 do Marco `M9`: quando `SanitizedDatasetView.deferred_rules` contém regras `DEFER_INTRA_FOLD` (`E1_FEATURE_MISSING`, `E1_CATEGORICAL_UNENCODED`, `E1_SCALE_DISPARITY`), injetá-las automaticamente na Camada 1 (e `E1_SCALE_DISPARITY` na Camada 2 se o modelo não declarar scaler próprio) nos modelos que não declararem passo equivalente explícito em `ModelSpec.preprocessing`.
- **Reason**: Garantir que o fluxo `data prepare` -> `run execute` funcione de ponta a ponta sem exigir duplicação manual de regras em cada `ModelSpec`.
- **Trade-off**: Modelos que já declararem `IMPUTER` ou encoder explícito mantêm precedência sobre a regra diferida correspondente.
- **Scope**: `src/experimental_ml/orchestration/execution.py`, `src/experimental_ml/models/preprocessing/pipeline.py`.
- **Date**: 2026-11-27
- **Status**: active

### AD-032
- **Decision**: Decisão D3 do Marco `M9` (`VAL-BUG-008` / `VAL-ENH-003`): sob `CV_AND_HOLDOUT`, quando um modelo possui `search_spec`, a célula `FINAL_HOLDOUT` executa `run_nested_tuning` sobre `development_ids` antes de ajustar o modelo final e avaliar em `holdout_ids`.
- **Reason**: Manter rigor metodológico idêntico ao protocolo de desenvolvimento, sem depender de heurística modal entre folds.
- **Trade-off**: Custo computacional adicional de um tuning sobre `development_ids` na célula `FINAL_HOLDOUT`.
- **Scope**: `src/experimental_ml/orchestration/{matrix.py,execution.py}`, `src/experimental_ml/statistics/consolidation.py`.
- **Date**: 2026-11-27
- **Status**: active

### AD-033: `matplotlib>=3.7` na camada de renderização gráfica (`M10`)
- **Decision**: Autorizar `matplotlib>=3.7` (backend headless `Agg` via lazy import) exclusivamente na camada de renderização visual (`src/experimental_ml/features/visualization.py` e `src/experimental_ml/reporting/figures.py`), mantendo todo o núcleo científico e estatístico (`core`, `metrics`, `data`, `features/{stats,selection}`, `models`, `tuning`, `validation`, `orchestration`, `statistics`) 100% restrito a Python stdlib + NumPy.
- **Reason**: Substituir rasterizadores bitmap manuais e streams PDF/SVG crus por gráficos de qualidade científica com UTF-8, ticks, legendas e coordenadas 2D reais (`VAL-BUG-006`, `VAL-QUAL-001`, `VAL-ENH-001`).
- **Trade-off**: Revisão controlada da invariante `XCUT-02` e dos testes de auditoria AST (`test_mvp_audit_invariants.py`, `test_m71..m73`, `test_run_e2e.py`) para permitir `matplotlib` apenas nesses módulos de borda.
- **Scope**: `src/experimental_ml/features/visualization.py`, `src/experimental_ml/reporting/figures.py`, testes de invariantes.
- **Date**: 2026-11-27
- **Status**: active

### AD-034: `pandas>=2.0` restrito à preparação tabular de `reporting/tables` (`M10`)
- **Decision**: Manter todas as entidades de domínio e contratos entre camadas centrais (`LoadedExperimentData`, `TableModel`, `PlotSpecification`, `DescriptiveConsolidation`) 100% independentes de `pandas`, permitindo `pandas` exclusivamente dentro de `reporting/tables.py` (via lazy import) para organização, junção, ordenação, agregação de diagnósticos por fold e preparação tabular, além de utilitário opcional `to_dataframe()` na borda.
- **Reason**: Ganhar expressividade e robustez na montagem das Tabelas A–G sem acoplar o núcleo experimental a `DataFrame`.
- **Trade-off**: Nenhum `pd.DataFrame` pode vazar nas assinaturas públicas do domínio.
- **Scope**: `src/experimental_ml/reporting/tables.py`, `src/experimental_ml/pipeline.py` (opcional `to_dataframe()`).
- **Date**: 2026-11-27
- **Status**: active

### AD-035: `matplotlib>=3.7` e `pandas>=2.0` como dependências obrigatórias em `pyproject.toml` (`M10`)
- **Decision**: Adicionar `matplotlib>=3.7.0` e `pandas>=2.0.0` em `project.dependencies` no `pyproject.toml`, mantendo imports tardios (lazy imports) para preservar o tempo de startup da CLI (`CLI-10`).
- **Reason**: Evitar duplicação de código de fallback em NumPy puro e garantir funcionamento out-of-the-box em `expml features explore`, `expml report` e `run_experiment`.
- **Trade-off**: Instalação padrão passa a incluir `matplotlib` e `pandas`.
- **Scope**: `pyproject.toml`, `docs/engenharia_software/ESPECIFICACAO_REQUISITOS.md` (`XCUT-02`).
- **Date**: 2026-11-27
- **Status**: active

### AD-036: Relatório consolidado em `pt-BR` com glossário estatístico e `VAL-ENH-005` adiado (`M10`)
- **Decision**: Padronizar `report.md` e `report.html` em português (`pt-BR`) com figuras embutidas por seção e glossário estatístico completo (`VAL-QUAL-002`); manter `VAL-ENH-005` (erro de treino `train_metrics` e comparação Treino vs. Teste) fora do escopo do `M10` para marco dedicado posterior.
- **Reason**: Alinhar idioma e qualidade documental ao restante do framework e focar `M10` integralmente em visualização científica e relatórios.
- **Trade-off**: Diagnóstico Treino vs. Teste permanece registrado em `VAL-ENH-005` para o próximo marco.
- **Scope**: `src/experimental_ml/reporting/report.py`, `src/experimental_ml/pipeline.py`, `.specs/features/m10-scientific-visualization-reporting-redesign/`.
- **Date**: 2026-11-27
- **Status**: active

### AD-037: Divisão do ciclo diagnóstico em 4 submarcos TLC (`M11.1` a `M11.4`)
- **Decision**: Executar o pacote diagnóstico da Onda 1 em 4 submarcos independentes, cada um com sua própria branch e rodada completa TLC (`Specify → Design → Tasks → Execute → Verify`): `M11.1` (`VAL-ENH-005` Treino vs. Teste), `M11.2` (`VAL-ENH-006` KS/Drift/Resíduos OOF), `M11.3` (`VAL-ENH-007` Caracterização Estatística + `dataset_meta_features`) e `M11.4` (`VAL-ENH-004` Pareto/planned_pairs CLI).
- **Reason**: Garantir entregas atômicas, verificação independente focada por domínio e rastreabilidade clara por submarco.
- **Trade-off**: 4 ciclos TLC sequenciais em vez de um único PR grande.
- **Scope**: `.specs/features/m11-*`, `orchestration/`, `data/`, `features/`, `statistics/`, `reporting/`, `cli/`, `pipeline.py`.
- **Date**: 2026-11-28
- **Status**: active

### AD-038: Coleta explícita (opt-in) de `train_metrics` isolada da inferência `DEV_CV` (`M11.1` / `VAL-ENH-005`)
- **Decision**: Expor `collect_train_metrics: bool = False` (opt-in explícito, documentado como recomendado para diagnóstico de *overfitting*) em `execute_single_cell`, `run_experiment_matrix`, `run_experiment` e CLI (`--collect-train-metrics`). Quando ativado pelo pesquisador, avalia `train_metrics` pós-`fit_model` e consolida em `ConfigurationSummary.aggregated_train_metrics`, estritamente isolado de `aggregated_metrics` e dos testes pareados (`Nadeau-Bengio` / `Wilcoxon`).
- **Reason**: Garantir transparência total sem coletas ou custos computacionais ocultos; toda coleta diagnóstica deve ser escolhida explicitamente pelo pesquisador.
- **Trade-off**: Pesquisador precisa ativar `--collect-train-metrics` / `collect_train_metrics=True` quando desejar comparar Treino vs. Teste.
- **Scope**: `orchestration/{types,execution,engine,storage}.py`, `statistics/{types,consolidation,storage}.py`, `reporting/{tables,figures}.py`, `pipeline.py`, `cli/{cmd_run,cmd_quickrun}.py`.
- **Date**: 2026-11-28
- **Status**: active

### AD-039: Princípio de transparência e opt-in explícito em `M11.2` e `M11.3`
- **Decision**: Em `M11.2` (`VAL-ENH-006`) e `M11.3` (`VAL-ENH-007`), testes KS (`ks_2samp` em `DEV` vs. `HOLDOUT`/`TEMPORAL`), análise de resíduos/Q-Q Plot (Normal vs. Student-$t$ / Lilliefors) e métricas estendidas / `dataset_meta_features` devem ser documentados como disponíveis e recomendados conforme o caso, mas **sempre acionados por escolha explícita do pesquisador** (parâmetros/flags explícitos), sem execuções ocultas.
- **Reason**: Cobrir detecção de *dataset shift*, pressupostos de resíduos e caracterização estrutural completa de datasets.
- **Trade-off**: Escopo definido antecipadamente para `M11.2` e `M11.3`.
- **Scope**: `data/profiling.py`, `features/stats.py`, `validation/`, `statistics/`, `reporting/`.
- **Date**: 2026-11-28
- **Status**: active

### AD-040: Escopo de ativação e definição operacional em `M11.3` (`VAL-ENH-007`)
- **Decision**: (1) Métricas leves (`skewness`, excesso de `kurtosis` de Fisher, `outlier_rate_iqr`) são calculadas no perfil básico de `NumericDistributionStats` em `data/profiling.py`; (2) Métricas estruturais pesadas (`VIF`, *Distance Correlation*, `intrinsic_dim_ratio_95` via SVD em matriz padronizada >=95% variância / $p_{\text{num}}$, `linearity_score` via OLS $R^2$ em regressão e separabilidade linear Ridge/LDA NumPy em classificação, `samples_to_features_ratio` e `target_entropy_norm`) e a exportação de `dataset_meta_features.json` são estritamente **opt-in (`False` por padrão)** via `extended_stats: bool = False` e `export_meta_features: bool = False`; (3) Quando `export_meta_features=True`, gravar `dataset_meta_features.json` e exibir tabela resumida em `report.md`/`report.html`.
- **Reason**: Preservar desempenho e transparência sem cálculos pesados ocultos, mantendo o núcleo 100% NumPy puro (`XCUT-02`) e sem *data leakage* (`EXPLORATORY_FULL_DATA`).
- **Trade-off**: Pesquisador ativa `extended_stats=True` / `export_meta_features=True` quando desejar caracterização estrutural completa.
- **Scope**: `data/profiling.py`, `features/stats.py`, `features/exploration.py`, `reporting/`, `pipeline.py`, `docs/`.
- **Date**: 2026-11-28
- **Status**: active

### AD-041: Visualização Exploratória Univariada e Relação com o Alvo (`M14` / `SPEC-EXP-VIS`)
- **Decision**: (1) Gerar gráficos univariados (`RF1.8`: `figures/profile_*.png` + `reports/dataset_profile.{md,html}`) e gráficos de Relação com o Alvo (`RF2.1` Grupo 2: `figures/target_rel_*.png` integrados a `reports/exploratory_features.{md,html}`) por padrão em `expml data profile`, `expml features explore`, `expml quickrun` e `run_experiment`, com desativação explícita via `--no-plots` / `generate_plots=False`; (2) Adotar `top_n=10` por padrão (ordem original + `target_col` sempre incluído na Etapa 1; ranking `mean_abs` na Etapa 2); (3) Limitar cardinalidade em `15` categorias: na Etapa 1 agrupar excedentes em `"Outros"`; na Etapa 2 (Grupo 2) nunca converter categorias para números e omitir + registrar gráficos que excedam `15` categorias sem agrupamento arbitrário; (4) Manter toda a renderização em `features/visualization.py` (`AD-033`) sem dependência de `data/` para `features/` ou `matplotlib`.
- **Reason**: Atender `RF1.8` e `RF2.1` Grupo 2 preservando `XCUT-02`, `CA-E1-01` (`dataset_hash` e `dataset_profile.json` inalterados) e `CA-E2-01` (sem criar `scenarios.json`).
- **Trade-off**: Bases com alta cardinalidade (>15) têm gráficos bivariados omitidos e registrados no relatório em vez de agrupados.
- **Scope**: `features/visualization.py`, `cli/{main,cmd_data,cmd_features,cmd_init}.py`, `pipeline.py`, `docs/`.
- **Date**: 2026-11-30
- **Status**: active

### AD-042: Roteiro Didático em Blocos Independentes e Paridade Documental (`M16` / `RNF07`)
- **Decision**: Publicar `docs/guia/04_roteiro_completo_python_cli.md` (blocos independentes e retomáveis para Etapas `1`, `2`, `3`, `4A`, `4B`, `5`, `6` em Script Python e CLI `expml`, com dados sintéticos `RNF02`/`AD-012`) e `docs/referencia/configuracoes_completas.md` (todas as 13 configurações obrigatório vs. opcional e mapa dos 8 diretórios com "o que abrir primeiro"), alinhando `cli_schemas_json.md` e `02_tutorial_6_etapas.md` e impondo checagem automatizada de paridade em `tests/unit/test_documentation_integrity.py` sem alterar `src/`.
- **Reason**: Atender `RNF07` e `ROADMAP_EVOLUCAO.md` Categoria 8 item 3 para alunos de Iniciação Científica antes dos marcos `M13` e `M15`.
- **Trade-off**: Quando `M13` e `M15` forem implementados, suas novas flags CLI/API deverão ser adicionadas ao guia e à referência.
- **Scope**: `docs/guia/`, `docs/referencia/`, `docs/README.md`, `README.md`, `tests/unit/test_documentation_integrity.py`.
- **Date**: 2026-11-30
- **Status**: superseded by AD-043

### AD-043: Consolidação e Enxugamento da Documentação do Pesquisador (`M17` / `RNF07`)
- **Decision**: Consolidar toda a documentação ativa do pesquisador em exatamente 5 documentos na raiz de `docs/` (`docs/README.md`, `docs/guia_pratico_6_etapas.md`, `docs/guia_resultados_estatistica.md`, `docs/referencia_cli_configuracoes.md`, `docs/referencia_api_python.md`) + `docs/REFERENCIAS_E_FUNDAMENTACAO.md`, removendo `docs/guia/`, `docs/referencia/` e `docs/guias_praticos/` da árvore ativa (preservados no histórico Git) e atualizando `README.md`, `notebooks/03_tour_6_etapas.ipynb`, `ESPECIFICACAO_REQUISITOS.md` (`RNF07`), `test_documentation_integrity.py` e `test_m11_4_wave1_polish_e2e.py`.
- **Reason**: Eliminar a fragmentação em 20 arquivos preservando integralmente `RNF07` e a paridade estrita CLI ↔ Python ↔ `src/` antes de `M13` e `M15`.
- **Trade-off**: Guias temáticos avançados (`01`–`08`) ficam preservados no histórico Git até eventual retomada futura.
- **Scope**: `docs/`, `README.md`, `notebooks/03_tour_6_etapas.ipynb`, `tests/unit/test_documentation_integrity.py`, `tests/integration/reporting/test_m11_4_wave1_polish_e2e.py`.
- **Date**: 2026-12-01
- **Status**: active

## Handoff

- **Feature**: Marco `M23` (`m23-reporting-figures-overhaul`) Concluído, Verificado (`PASS`) e Aprovado
- **Phase / Task**: `M23` concluído (`T1`–`T10` + `0fa253a`, `691 passed`, `verification.md: PASS` após fechamento dos 5 achados do Verifier em `0fa253a`, `RESULTS.md: APROVADO`). Pronto para merge em `main`.
- **Completed**:
  - `M1`–`M12`, `M14`, `M16`–`M18` integrados em `main`.
  - `M23` (`feat/m23-reporting-figures-overhaul`) concluído, verificado e aprovado (`691 passed`, `XCUT-02` e `CA-E6-01` preservados).
- **In-progress**: Merge da branch `feat/m23-reporting-figures-overhaul` em `main` pelo desenvolvedor.
- **Next step**: Iniciar Marco `M13` (`VAL-ENH-008` / paridade CLI `M11.2`) após autorização.
- **Blockers**: none
- **Branch**: feat/m23-reporting-figures-overhaul
