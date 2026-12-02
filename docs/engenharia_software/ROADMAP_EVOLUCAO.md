# Roadmap de Evolução e Avaliação Arquitetural — Experimental ML Framework

**Data:** 01 de Dezembro de 2026  
**Estado:** `M1`–`M12`, `M14` e `M16` Integrados em `main` (`1474fb8`); `M17` Concluído e Aprovado na branch `docs/m17-researcher-docs-consolidation` (`670 testes`) — Próximos Marcos Onda 1: `M13`, `M15`  
**Documentos correlatos:** [AUDITORIA_TECNICA_DO_MVP.md](./AUDITORIA_TECNICA_DO_MVP.md) | [REGISTRO_DE_VALIDACAO_DO_MVP.md](./REGISTRO_DE_VALIDACAO_DO_MVP.md) | [PLANO_DE_VALIDACAO_DO_MVP.md](./PLANO_DE_VALIDACAO_DO_MVP.md)

---

## 1. Visão Geral e Premissas de Evolução

Com a conclusão dos marcos `M1` a `M11.4` (`651 testes automatizados`), a evolução do `experimental-ml-framework` passa a ser guiada por duas diretrizes:

1. **Rastreabilidade à Validação Empírica:** Nenhuma evolução é implementada de forma ad-hoc. Toda oportunidade de melhoria ou lacuna identificada em [AUDITORIA_TECNICA_DO_MVP.md](./AUDITORIA_TECNICA_DO_MVP.md) e [REGISTRO_DE_VALIDACAO_DO_MVP.md](./REGISTRO_DE_VALIDACAO_DO_MVP.md) é convertida em marco formal sob a metodologia TLC Spec-Driven (`Specify → Design → Tasks → Execute → Verify → Acceptance`).
2. **Preservação do Núcleo Científico e Decisão pelo Desenvolvedor:** O núcleo de particionamento, execução isolada, métricas e inferência estatística (Nadeau-Bengio, Wilcoxon, Holm-Bonferroni, Kuncheva, Pareto) permanece determinístico e livre de vazamento de dados (`XCUT-01`, `XCUT-03`). Revisões arquiteturais (como a evolução do subsistema de visualização científica avaliada na Seção 3) são apresentadas com análise de trade-offs para decisão explícita do desenvolvedor.

---

## 2. Categorização Completa das Evoluções Identificadas (Etapa V)

> [!NOTE]
> **Contexto Histórico (Pré-`M8`–`M12`):** As subseções `2.1`–`2.8` e a Seção `3` preservam o levantamento original da auditoria que deu origem aos marcos `M8`–`M12` (já concluídos em `main`). Os únicos itens da Onda 1 ainda pendentes de execução após `M12` estão consolidados na Seção [`4.4b`](#44b-marcos-finais-planejados-para-conclusão-da-onda-1-m13m15-m17) (`M13`, `M15` e `M17`).

Conforme exigido pelo processo de engenharia, as evoluções mapeadas dividem-se em oito categorias distintas:

### 2.1. Categoria 1 — Funcionalidades Originalmente Planejadas e Ainda Pendentes
1. **Imputação (`IMPUTER`) e Codificação Categórica Intra-Fold conectadas a `DEFER_INTRA_FOLD` (`RF1.4`, `RF3.3` — `VAL-BUG-001`, `VAL-ENH-002`):** A Etapa 1 já valida e grava regras `DEFER_INTRA_FOLD` em `SanitizedDatasetView.deferred_rules`, mas a Etapa 3/4B ainda não instancia o transformador `IMPUTER` nem aplica codificação categórica dentro dos folds. *(Concluído no Marco `M9`)*.
2. **Execução e Consolidação de Células `FINAL_HOLDOUT` no Regime `CV_AND_HOLDOUT` (`RF4.1`, `RF4.3` — `VAL-BUG-008`, `VAL-ENH-003`):** A Etapa 4A separa `holdout_ids` disjuntos de `development_ids`, mas a Etapa 4B executa apenas os $K$ folds de desenvolvimento. *(Concluído no Marco `M9`)*.
3. **Controle de `inner_model_threads` no Paralelismo em Dois Níveis (`RF4.4` — `VAL-ENH-009`):** O paralelismo externo (`outer_n_jobs`) está ativo, mas a limitação explícita de threads internas por estimador (`n_jobs` do scikit-learn / variáveis BLAS/OpenMP) ainda não é injetada automaticamente. *(Planejado para o Marco `M15`)*.
4. **Métodos Estatísticos e Quânticos da Onda 2 (`ESPECIFICACAO_REQUISITOS.md` / `REFERENCIAS_E_FUNDAMENTACAO.md`):**
   - Teste global de Friedman + post-hoc de Nemenyi e Diagramas de Diferença Crítica (Demšar, 2006);
   - Intervalos de confiança via Bootstrap BCa, $g$ de Hedges, $\delta$ de Cliff e estimador de estabilidade de Nogueira et al. (2018);
   - Predição Conforme (*Split/Cross-Conformal Prediction*);
   - Adaptadores concretos para circuitos quânticos variacionais (VQC/QNN), kernels quânticos projetados e resolvedores híbridos (HHL).

### 2.2. Categoria 2 — Melhorias de Funcionalidades Já Implementadas
1. **Preenchimento Integral das Tabelas A e G na Etapa 6 (`VAL-BUG-002`, `VAL-BUG-003`):** Conectar `build_table_model` ao sub-dicionário `"summary"` de `dataset_profile.json` (Família A) e aos diagnósticos persistidos em `runs/cells/cell_*.json` (Família G).
2. **Tratamento Pairwise de `None` em Colunas Categóricas na Etapa 2 (`VAL-BUG-004`):** Filtrar valores ausentes em arrays `dtype=object` antes de `np.unique` em `compute_correlation_ratio` e `compute_cramers_v`.
3. **Cálculo de `n_total_candidates_per_config` para o Índice de Kuncheva na CLI e Fachada (`VAL-BUG-009`):** Passar a cardinalidade real do conjunto candidato de atributos de cada cenário para `consolidate_descriptive`, evitando `mean_kuncheva = None` quando a seleção é estável.
4. **Persistência Completa de Artefatos e Propagação de Semente em `run_experiment` (`VAL-BUG-007`):** Gravar `sanitized_view.json`, `splits.csv.gz` e `pareto_summary.json` na fachada Python e injetar `random_state=seed` ao clonar instâncias prontas de estimadores.

### 2.3. Categoria 3 — Refatorações Necessárias
1. **Alinhamento Intra-Fold entre Camada 1, Seleção Dinâmica e Nested CV (`ADR-003` — `VAL-BUG-005`):** Refatorar a fronteira entre `orchestration/execution.py` e `tuning/engine.py` para que a Camada 1 de pré-processamento e `select_features_in_fold` rodem dentro de cada sub-fold interno durante a busca de hiperparâmetros e, ao final, sejam reajustadas no fold externo completo.
2. **Propagação de Estratégia de Particionamento para `split_inner_folds` (`VAL-BUG-005`):** Permitir que os folds internos do Nested CV respeitem agrupamento (`group_col`), estratificação de classes ou ordenação temporal.
3. **Verificação de `scenarios_hash` e `models_hash` no `resume` e Lock em `_ACTIVE_INSTANCES` (`VAL-BUG-010`):** Completar a verificação de integridade de estado na retomada e proteger o conjunto global de isolamento de instâncias com `threading.Lock`.

### 2.4. Categoria 4 — Novas Funcionalidades
1. **Exportação Automática de Tabelas e Figuras no `expml quickrun` e `run_experiment` (`VAL-QUAL-003`):** Opção integrada para exportar `reports/tables/*.{csv,md,tex}` e `reports/figures/*.{png,svg,pdf}` ao final da execução rápida.
2. **Especificação Declarativa de Múltiplos Objetivos de Pareto em `stats_config.json` (`VAL-ENH-004`):** Permitir ao usuário configurar 2 ou mais objetivos (ex.: erro preditivo vs. tempo de treino vs. número de atributos) diretamente na CLI.
3. **Teste Kolmogorov-Smirnov (1 e 2 amostras / Lilliefors), Detecção de *Dataset Shift* e Q-Q Plot (`VAL-ENH-006`):** Implementação em NumPy puro (`XCUT-02`) do teste KS de 2 amostras (Kolmogorov 1933; Smirnov 1948; Quiñonero-Candela et al. 2009) para detectar *covariate/target shift* entre `DEV` e `HOLDOUT`/splits temporais, teste de aderência com correção de Lilliefors (1967) / Stephens (1974) e gráficos de resíduos + Q-Q Plot na Etapa 6 (`M11`).

### 2.5. Categoria 5 — Melhorias de Desempenho
1. **Cache Intra-Célula de Pré-processamento de Camada 1 no Nested CV:** Ao executar `GRID_SEARCH` com dezenas de candidatos de hiperparâmetros do modelo sobre os mesmos folds internos, reutilizar a matriz transformada pela Camada 1 e pela seleção dinâmica em cada sub-fold interno sem recalculá-la para cada ponto da grade de hiperparâmetros do estimador.
2. **Paralelismo Multi-Processo Opcional (`ProcessPoolExecutor`):** Complementar o `ThreadPoolExecutor` atual em `orchestration/engine.py` com suporte opcional a processos para modelos intensivos em Python puro que retenham o GIL.

### 2.6. Categoria 6 — Melhorias de Experiência de Uso (CLI e API)
1. **Template de Classificação com 2 Modelos em `expml init` (`VAL-QUAL-003`):** Incluir um segundo modelo comparativo ao inicializar experimentos de classificação binária ou multiclasse, garantindo que o primeiro `expml quickrun` já demonstre comparações estatísticas pareadas.
2. **Enriquecimento das Tabelas B e C e Glossário Estatístico em Português no Relatório (`VAL-QUAL-002`):** Exibir estratégia, parâmetros e justificativa científica na Tabela B; hiperparâmetros, pré-processamento e tuning na Tabela C; e padronizar `report.md`/`report.html` em português com guia de leitura estatística.
3. **Simplificação Ergonômica da API Python por Etapa *(Backlog — Próximas Etapas)*:** Reduzir o *boilerplate* em scripts Python para uso granular (ex.: atalhos/fachadas de alto nível por etapa que executam, persistem e geram relatórios/gráficos em um diretório de experimento, espelhando a praticidade da CLI).

### 2.7. Categoria 7 — Melhorias de Visualização e Relatórios
1. **Redesenho do Subsistema de Visualização Científica das Etapas 2 e 6 (`VAL-BUG-006`, `VAL-QUAL-001`, `VAL-ENH-001`):** Substituição dos renderizadores manuais de pixels/bytes por uma arquitetura desacoplada com suporte a `matplotlib` (e `pandas` na camada de apresentação tabular), detalhada na Seção 3 abaixo.
2. **Visualização e Comparação de Erro de Treino vs. Teste (`VAL-ENH-005`):** Instrumentação diagnóstica opcional de `train_metrics` pós-`fit_model` em `CellResultRecord` (estritamente isolada da inferência estatística) e gráfico comparativo Treino vs. Teste (gap de generalização / diagnóstico de *overfitting*) na Etapa 6 (`M10`).
3. **Visualização Exploratória: Perfil Univariado (Etapa 1) e Relação com o Alvo (Etapa 2) (`RF1.8`, `RF2.1`):** Geração de gráficos `PNG` e relatórios `.md`/`.html` para perfil univariado na Etapa 1 (ordem original das colunas até `top_n`, ou `columns`/`all`) e gráficos condicionais/dispersão preditor × alvo na Etapa 2 (ranking `mean_abs` até `top_n`, ou `columns`/`all`, com aviso de que associação visual ≠ importância preditiva), reaproveitando a infraestrutura Matplotlib OO existente sem camada paralela. *(Aprovada em Engenharia de Requisitos; pendente de TLC)*.

### 2.8. Categoria 8 — Melhorias de Documentação e Ferramentas de Desenvolvimento
1. **Correção do Caminho de `PROCESSO_DE_ACEITE_DE_MARCOS.md` em `validate_verification.py` (`VAL-BUG-011`):** Ajustar a linha 370 do script TLC em `.agent/` e `.agents/` para incluir o prefixo `docs/`.
2. **Sincronização de Nomenclatura em `ARQUITETURA_E_CONTRATOS.md` e Expansão de `cli_schemas_json.md` (`VAL-QUAL-004`):** Alinhar nomes de códigos de achados (§3.1) e enums (§3.4) com o código implementado após autorização do desenvolvedor.
3. **Roteiro Didático Completo (Script Python e CLI) com Paridade Documental (`RNF07`):** Elaborar roteiro completo em blocos independentes (Etapas 1–6, permitindo parar, inspecionar artefatos e retomar ao final de qualquer etapa) voltado a alunos de Iniciação Científica, ensinando todas as configurações necessárias, explicando a estrutura do experimento e localização dos artefatos por etapa, e garantindo paridade estrita entre documentação de CLI, documentação Python e código implementado. *(Concluído em M16; consolidar no item 4 abaixo)*.
4. **Consolidação e Enxugamento da Documentação do Pesquisador (`RNF07`):** Reduzir a documentação ativa do pesquisador em `docs/` para **5 documentos principais** (`docs/README.md`, `guia_pratico_6_etapas.md`, `guia_resultados_estatistica.md`, `referencia_cli_configuracoes.md` e `referencia_api_python.md`) + `docs/REFERENCIAS_E_FUNDAMENTACAO.md`, preservando integralmente os requisitos `RNF07` e mantendo `test_documentation_integrity.py` aprovado. *(Concluído em M17)*.
5. **Enxugamento da Documentação de Engenharia (`docs/engenharia_software/`):** Reduzir `docs/engenharia_software/` de 8 arquivos para **4 documentos essenciais** (`ESPECIFICACAO_REQUISITOS.md`, `ARQUITETURA_E_CONTRATOS.md`, `PROCESSO_DE_ACEITE_DE_MARCOS.md` e `ROADMAP_EVOLUCAO.md`), removendo da árvore ativa `ETAPA_ATUAL_ENGENHARIA.md`, `AUDITORIA_TECNICA_DO_MVP.md`, `PLANO_DE_VALIDACAO_DO_MVP.md` e `REGISTRO_DE_VALIDACAO_DO_MVP.md` (preservados no Git), atualizando links internos e mantendo `.specs/` (TLC) e `src/` intactos e `test_documentation_integrity.py` / `test_m11_4_wave1_polish_e2e.py` aprovados. *(Aprovada em Engenharia de Requisitos; pronta para planejamento/TLC)*.
6. **Backlog Futuro de Documentação e Notebooks *(Onda 2)*:** (a) replanejar e reescrever os guias práticos e tópicos avançados; e (b) enxugar e melhorar os `notebooks/` para alinhamento com a documentação consolidada.

---

## 3. Avaliação Técnica Aprofundada — Subsistema de Visualização Científica e Relatórios (Etapa V — Seção 7.1)

### 3.1. Diagnóstico das Limitações Atuais (`features/visualization.py` e `reporting/figures.py`)

Atualmente, em razão de uma interpretação restritiva original do requisito transversal `XCUT-02` (*"núcleo implementado exclusivamente com biblioteca padrão do Python e NumPy"*), o framework construiu dois motores gráficos artesanais em Python/NumPy puro que apresentam limitações severas:

1. **Na Etapa 6 (`src/experimental_ml/reporting/figures.py` — `VAL-BUG-006`):**
   - **PNG (`_render_png_300dpi`):** Desenha apenas retângulos preenchidos sobre duas linhas cinzas usando `zlib` e `struct`. **Não possui renderização de texto**: o PNG final de 300 DPI não tem título, não tem nomes de modelos/cenários, não tem rótulos nos eixos X/Y e não tem números de escala.
   - **PDF (`_render_pdf`):** Emite operadores PDF 1.4 crus (`re f`), ignorando `spec.plot_type` e `s.y_err`. Todos os gráficos (inclusive dispersão de Pareto `PARETO_TRADEOFF` e intervalos de diferença pareada `PAIRED_DIFF_CI`) viram gráficos de barras verticais azuis sem barras de erro e sem rótulos.
   - **SVG (`_render_svg`):** Em `PARETO_TRADEOFF` (`L220`), posiciona a coordenada X pelo índice da lista `i` em vez do valor numérico `s.x_values[i]`, colapsando pontos dominados e Pareto-ótimos na mesma abscissa; não possui escala numérica no eixo Y, não desenha a linha de equivalência $\Delta = 0$ na Família E e não possui legenda.
   - **Cobertura de Famílias:** As Famílias A, B, C e G geram apenas um gráfico placeholder de 1 barra (`"total_configs"`), e os tipos `SCATTER_PARITY`, `HEATMAP` e `LINE_LEARNING` (`RF6.2`) não estão implementados.
2. **Na Etapa 2 (`src/experimental_ml/features/visualization.py` — `VAL-QUAL-001`):**
   - Utiliza uma fonte bitmap 5×7 (`_FONT_5X7`) codificada manualmente em dicionário Python.
   - Remove toda a acentuação da língua portuguesa (`_to_ascii_label`: `"Correlação"` → `"Correlacao"`, `"Informação Mútua"` → `"Informacao Mutua"`).
   - Trunca nomes de variáveis longos (`> 25` caracteres) na margem esquerda (`left_margin` travado em `320 px`) e sobrepõe cabeçalhos verticais longos sobre a barra de cores no topo do heatmap (`top_margin` travado em `220 px`).

### 3.2. Análise Comparativa das Alternativas Tecnológicas

| Critério de Avaliação | Alternativa A: Manter/Expandir Rasterizador NumPy + SVG/PDF Manual | Alternativa B (Recomendada): Arquitetura Desacoplada com `Matplotlib` (+ `Pandas` opcional na borda) | Alternativa C: `Plotly` / `Altair` (Baseados em Web/JS) |
| :--- | :--- | :--- | :--- |
| **Qualidade visual e tipográfica (padrão de publicação científica)** | **Baixa.** Fontes bitmap serrilhadas no PNG, ausência de kerning/UTF-8 completo, dificuldade extrema para posicionar legendas, caixas de texto e escalas logarítmicas/científicas. | **Excelente (Padrão Ouro Acadêmico).** Tipografia vetorial TrueType/OpenType com anti-aliasing, suporte nativo a UTF-8/português e notação matemática LaTeX (`$R^2$`, $\Delta$, $\eta$), layout automático (`constrained_layout`). | **Boa para web, ruim para LaTeX/PDF.** Foco em HTML interativo; exportação estática para PDF/PNG 300 DPI exige motor headless Chromium (`kaleido`), pesado e frágil em servidores/CI. |
| **Consistência entre formatos (`PNG 300 DPI`, `SVG`, `PDF`)** | **Muito Baixa.** Exige manter 3 motores de código completamente separados (`_render_svg`, `_render_png_300dpi`, `_render_pdf`), que hoje produzem geometrias incompatíveis entre si. | **Total (100%).** Um único código de construção da figura (`matplotlib.figure.Figure` via interface orientada a objetos `Figure()` + `FigureCanvasAgg`) exporta simultaneamente `.png` (`dpi=300`), `.svg` e `.pdf` vetoriais idênticos. | **Baixa sem navegador headless.** |
| **Impacto nas dependências e no requisito `XCUT-02`** | Zero dependências novas, mas viola o objetivo científico de `RF6.2` e `CA-E6-02` (figuras prontas para artigos). | Adiciona apenas `matplotlib` (que já compartilha a base `numpy`) restrito à camada de visualização, mantendo os pacotes de núcleo (`core`, `metrics`, `data`, `features/stats`, `models`, `tuning`, `validation`, `orchestration`, `statistics`) **100% puros em Python + NumPy**. | Dependências pesadas (`plotly`, `kaleido`/Chromium). |
| **Papel do `pandas` na organização de tabelas e dados visuais** | Formatação manual de listas de strings. | `pandas` pode ser utilizado na camada de apresentação (`reporting/tables.py`, `.to_dataframe()` e preparação de matrizes rotuladas para plotagem/exportação CSV/LaTeX/Markdown), sem substituir os `@dataclass(frozen=True)` imutáveis do domínio. | Geralmente exige `pandas.DataFrame` como entrada obrigatória. |
| **Manutenibilidade e Testabilidade** | **Ruim.** Centenas de linhas de manipulação de slices de pixels `[y0:y1, x0:x1]` e offsets binários PDF difíceis de manter e testar. | **Alta.** Como a preparação dos dados visuais (`FigureSpec` / `VisualDataModel`) fica separada do renderizador (`MatplotlibRenderer`), os testes unitários validam 100% das coordenadas e séries no `FigureSpec` e inspecionam os objetos `Axes` (`ax.get_title()`, `ax.lines`, `ax.collections`) deterministicamente. | Difícil de testar a saída estática sem browser. |

### 3.3. Arquitetura Desacoplada Proposta para o Subsistema de Visualização (`M10`)

Para preservar rigorosamente a pureza metodológica do núcleo (`XCUT-02`) e ao mesmo tempo alcançar qualidade visual de publicação acadêmica, recomenda-se a seguinte arquitetura em três camadas dentro de `reporting/` e `features/`:

```mermaid
flowchart LR
    subgraph Nucleo["Núcleo Científico Puro (Python + NumPy — XCUT-02 Intacto)"]
        A["Artefatos Imutáveis<br/>(DatasetProfile, ExploratoryReport,<br/>CellRecords, StatisticsBundle)"]
        B["Preparação de Dados Visuais<br/>(build_figure_spec / build_table_model)<br/>100% Python + NumPy puro"]
        A --> B
    end

    subgraph Apresentacao["Camada de Apresentação e Renderização (Nível 6 / Visualização)"]
        C["Contratos Visuais Imutáveis<br/>(FigureSpec, DataSeries,<br/>TableModel)"]
        D["Backend Matplotlib OO<br/>(Figure + FigureCanvasAgg)<br/>Sem estado global pyplot"]
        E["Adaptador Tabular Pandas<br/>(to_dataframe / exportadores<br/>CSV, Markdown, LaTeX)"]
        B --> C
        C --> D
        C --> E
    end

    subgraph Saidas["Artefatos Finais de Publicação"]
        F["PNG (300 DPI real)<br/>SVG Vetorial<br/>PDF Vetorial Acadêmico"]
        G["report.md / report.html<br/>Tabelas A–G Completas"]
        D --> F
        E --> G
        F --> G
    end
```

#### Garantias Arquiteturais desta Proposta:
1. **Núcleo Matemático 100% Intacto:** Nenhum módulo de cálculo estatístico (`statistics/`), métrica (`metrics/`), particionamento (`validation/`), seleção de atributos (`features/selection.py`, `features/stats.py`) ou orquestração (`orchestration/`) importa `matplotlib` ou `pandas`.
2. **Uso Determinístico e Headless do `matplotlib`:** O renderizador utiliza exclusivamente a API Orientada a Objetos (`from matplotlib.figure import Figure; from matplotlib.backends.backend_agg import FigureCanvasAgg`) sem `plt.show()` e sem estado global `pyplot`, garantindo thread-safety, determinismo e execução em servidores sem display X11.
3. **Revisão Formal e Controlada do `XCUT-02` (`ADR-008` proposto):** Atualiza-se a redação de `XCUT-02` para distinguir explicitamente:
   - **Núcleo Metodológico e Estatístico (Níveis 0 a 5):** Estritamente Python padrão + `numpy` (e `scikit-learn` isolado nos adaptadores de modelos da Etapa 3);
   - **Camada de Apresentação e Relatórios (Visualização da Etapa 2 e Etapa 6):** Autorizada a utilizar `matplotlib` para renderização gráfica (`PNG 300 DPI`, `SVG`, `PDF`) e `pandas` para interoperabilidade tabular (`to_dataframe()`).

---

## 4. Planejamento Estruturado dos Próximos Marcos (`M8`, `M9`, `M10` e `Onda 2`)

As evoluções priorizadas foram organizadas em quatro marcos coesos e sequenciais.

### 4.1. Marco `M8` — Estabilização do MVP e Alinhamento Contratual

| Campo | Definição |
| :--- | :--- |
| **Identificador** | `M8` (`.specs/features/m8-mvp-stabilization-contract-alignment/`) |
| **Nome** | Estabilização do MVP e Alinhamento Contratual |
| **Problema que resolve** | Corrige os defeitos `P0` e `P1` de integração já identificados na auditoria em funcionalidades da Onda 1: Tabelas A e G vazias (`VAL-BUG-002`, `VAL-BUG-003`), `TypeError` com `None` em variáveis categóricas na Etapa 2 (`VAL-BUG-004`), seleção dinâmica fora do loop interno do Nested CV (`VAL-BUG-005`), artefatos incompletos e semente ignorada em `run_experiment` (`VAL-BUG-007`), `mean_kuncheva = None` e Pareto 1D na CLI (`VAL-BUG-009`, `VAL-ENH-004`), hashes de retomada e lock de instâncias (`VAL-BUG-010`), template de classificação em `expml init` (`VAL-QUAL-003`) e caminho do script TLC (`VAL-BUG-011`). |
| **Objetivo** | Garantir que todo o escopo já implementado no MVP funcione sem falhas silenciosas, sem tabelas vazias e com 100% de interoperabilidade entre API Python e CLI `expml`. |
| **Escopo preliminar** | `reporting/tables.py`, `reporting/loader.py`, `features/stats.py`, `orchestration/execution.py`, `tuning/engine.py`, `tuning/partitioning.py`, `pipeline.py`, `cli/cmd_stats.py`, `cli/cmd_init.py`, `orchestration/state.py`, `models/execution.py` e `validate_verification.py`. |
| **Dependências** | Resposta do desenvolvedor às decisões `D1` (`ADR-003`) e `D2` (prefixo `cell_`) na `spec.md` do `M8`. |
| **Impacto arquitetural** | **Baixo/Alinhamento.** Não introduz novas dependências externas nem altera contratos aprovados; apenas faz o código cumprir integralmente os contratos existentes (`ADR-003`, `CA-E4B-02`, `RF6.1`). |
| **Complexidade estimada** | Média (6 a 8 tarefas atômicas TLC). |
| **Prioridade** | **`P0` (Concluído e Aceito em `main`)**. |
| **Critérios preliminares de aceitação** | `AC-M8-01` a `AC-M8-06` documentados em `.specs/features/m8-mvp-stabilization-contract-alignment/spec.md`. |
| **Marcos relacionados** | Consolida entregas de `M2`, `M3`, `M4`, `M5`, `M6`, `M7` e `TA-POS.3`. |

---

### 4.2. Marco `M9` — Imputação e Codificação Categórica Intra-Fold e Execução de Holdout Final

| Campo | Definição |
| :--- | :--- |
| **Identificador** | `M9` (`.specs/features/m9-intra-fold-imputation-encoding-holdout/`) |
| **Nome** | Imputação e Codificação Categórica Intra-Fold e Execução de Holdout Final |
| **Problema que resolve** | Conecta as regras `DEFER_INTRA_FOLD` da Etapa 1 ao motor de execução da Etapa 4B, implementa o transformador `IMPUTER` (`MEAN`, `MEDIAN`, `MODE`) e codificação categórica intra-fold na Camada 1 (`VAL-BUG-001`, `VAL-ENH-002`), e executa/consolida as células `FINAL_HOLDOUT` no regime `CV_AND_HOLDOUT` (`VAL-BUG-008`, `VAL-ENH-003`). |
| **Objetivo** | Permitir que o pesquisador execute experimentos diretamente sobre datasets reais contendo valores faltantes e variáveis categóricas com tratamento intra-fold à prova de vazamento, além de suportar o protocolo completo `CV_AND_HOLDOUT`. |
| **Escopo preliminar** | `models/preprocessing/imputers.py` (novo), `models/preprocessing/encoders.py` (novo), `models/preprocessing/pipeline.py`, `orchestration/matrix.py`, `orchestration/execution.py`, `statistics/consolidation.py` e `reporting/tables.py`. |
| **Dependências** | Conclusão do Marco `M8` e decisões `AD-030`, `AD-031` e `AD-032` (já deliberadas — marco implementado e verificado em `feat/m9-intra-fold-holdout`, aguardando aceite). |
| **Impacto arquitetural** | **Médio.** Estende a Camada 1 de pré-processamento e adiciona separação explícita entre células `DEVELOPMENT_CV` e `FINAL_HOLDOUT` na consolidação estatística da Etapa 5. |
| **Complexidade estimada** | Média-Alta (6 a 8 tarefas atômicas TLC). |
| **Prioridade** | **`P1` (Concluído e Integrado em `main`)**. |
| **Critérios preliminares de aceitação** | Execução E2E bem-sucedida de dataset com `NaN` e variáveis categóricas via `DEFER_INTRA_FOLD` sem leakage; geração e consolidação separada de células `FINAL_HOLDOUT` sob `CV_AND_HOLDOUT`. |
| **Marcos relacionados** | Completa requisitos residuais de `M2` (`RF1.4`), `M4` (`RF3.3`) e `M5` (`RF4.1`, `RF4.3`). |

---

### 4.3. Marco `M10` — Redesenho do Subsistema de Visualização Científica e Relatórios

| Campo | Definição |
| :--- | :--- |
| **Identificador** | `M10` (`.specs/features/m10-scientific-visualization-reporting-redesign/`) |
| **Nome** | Redesenho do Subsistema de Visualização Científica e Relatórios |
| **Problema que resolve** | Elimina os defeitos visuais e geométricos das figuras da Etapa 6 (`VAL-BUG-006`), supera as limitações da fonte bitmap 5×7 sem acentos da Etapa 2 (`VAL-QUAL-001`) e completa as Tabelas B e C e o relatório consolidado em português com glossário estatístico (`VAL-QUAL-002`, `VAL-ENH-001`). |
| **Objetivo** | Entregar figuras (`PNG 300 DPI`, `SVG`, `PDF`) e relatórios (`report.md`, `report.html`, tabelas LaTeX/CSV/MD) com qualidade de publicação científica. |
| **Escopo preliminar** | `features/visualization.py`, `reporting/figures.py`, `reporting/tables.py`, `reporting/report.py`, `pyproject.toml` e adição de ADR específico sobre a camada de apresentação (`XCUT-02`). |
| **Dependências** | Aprovação de `AD-033`–`AD-036` e conclusão de `M8`/`M9` (já deliberadas — marco implementado e verificado em `feat/m10-visualization-reporting`, aguardando aceite). |
| **Impacto arquitetural** | **Médio-Alto (Camada de Apresentação).** Introduz `matplotlib` na camada de renderização visual (Níveis 2-viz e 6), mantendo os módulos matemáticos e estatísticos 100% puros em Python + NumPy. |
| **Complexidade estimada** | Média-Alta (7 a 9 tarefas atômicas TLC). |
| **Prioridade** | **`P1` (Concluído e Integrado em `main`)**. |
| **Critérios preliminares de aceitação** | Figuras das Etapas 2 e 6 com textos UTF-8 acentuados, escalas numéricas exatas, barras de erro de IC 95%, linha $\Delta = 0$, fronteira de Pareto em coordenadas reais nos 3 formatos (`PNG`, `SVG`, `PDF`) e relatório completo em português. |
| **Marcos relacionados** | Evolui `M3` (`exploratory-visual-redesign`) e `M7` (`m7-1`, `m7-2`, `m7-3`). |

---

### 4.4. Escopo Remanescente da Onda 1 (MVP Clássico — Sob Demanda da Validação)

Não há numeração rígida pré-fixada para os próximos marcos da Onda 1: eventuais correções descobertas durante a validação contínua em dados reais podem gerar marcos dedicados antes ou em paralelo às evoluções diagnósticas planejadas abaixo.

| Campo | Definição |
| :--- | :--- |
| **Identificador** | `Onda 1 — Evoluções Diagnósticas & Correções` (marcos `M11+` criados conforme priorização na validação) |
| **Nome** | Comparação Treino vs. Teste, Diagnóstico de Resíduos/Drift, Caracterização Estatística e Ajustes da Onda 1 |
| **Problema que resolve** | Consolida o diagnóstico empírico de um experimento clássico individual na Onda 1: instrumenta `train_metrics` para diagnóstico de *overfitting* (`VAL-ENH-005`), adiciona testes KS (1 e 2 amostras / Lilliefors), detecção de *dataset shift* (`DEV` vs. `HOLDOUT`/Temporal) e análise de resíduos OOF (Normal vs. Student-$t$, Q-Q Plot) (`VAL-ENH-006`), amplia `profiling.py`/`features/stats.py` com assimetria, curtose, outliers, VIF, *Distance Correlation*, linearidade, dimensionalidade SVD $p/n$ e exportação de `dataset_meta_features` (`VAL-ENH-007`), expõe múltiplos objetivos de Pareto / `planned_pairs` na CLI (`VAL-ENH-004`), além de absorver correções que surgirem na validação contínua. |
| **Escopo modular previsto** | `data/profiling.py`, `features/stats.py`, `orchestration/{types,execution}.py`, `statistics/`, `reporting/{tables,figures,report}.py`, `cli/cmd_stats.py`, `pipeline.py` (sem criar módulos redundantes, 100% NumPy puro no núcleo `XCUT-02`). |
| **Fronteira metodológica** | Toda caracterização global permanece rotulada `EXPLORATORY_FULL_DATA` sem disparar seleção automática pré-split; comparação MLE completa (Gamma/Weibull/Beta iterativos) e *Meta-Learning* multi-dataset ficam explicitamente na **Onda 2**. |
| **Prioridade** | **`P1` (Concluído em `M11.1`–`M11.4`, `651 testes` — pendência CLI `M11.2` registrada em `VAL-ENH-008`)**. |

### 4.4b. Marcos Finais Planejados para Conclusão da Onda 1 (`M13`–`M15`, `M17`)

Os Marcos `M12` (`08f64fa`), `M14` (`7423716`), `M16` (`1474fb8`) e `M17` (`83fdd48`) foram concluídos, aprovados e integrados em `main`. As pendências remanescentes da Onda 1 foram organizadas nos marcos finais independentes abaixo, com **prioridade de execução definida para `M18` → `M13` → `M15`**, a serem formalizados e executados via ciclo TLC:

#### 0. Marco `M18` — Enxugamento da Documentação de Engenharia (`docs/engenharia_software/`) — *Próximo Marco Prioritário*

| Campo | Definição |
| :--- | :--- |
| **Identificador** | `M18` (branch sugerida: `docs/m18-engineering-docs-consolidation`) |
| **Motivação / Objetivo** | Reduzir `docs/engenharia_software/` de 8 arquivos para **4 documentos essenciais e sem sobreposição** (`ESPECIFICACAO_REQUISITOS.md`, `ARQUITETURA_E_CONTRATOS.md`, `PROCESSO_DE_ACEITE_DE_MARCOS.md`, `ROADMAP_EVOLUCAO.md`), mantendo apenas o que é estruturante, ativo ou futuro. |
| **Estado Atual** | `docs/engenharia_software/` acumula 8 arquivos com sobreposição de estado/histórico concluído e registros extensos de auditoria/validação já resolvidos (`main`: `2278d69`). |
| **Escopo** | • Remover da árvore ativa (`git rm`): `ETAPA_ATUAL_ENGENHARIA.md`, `AUDITORIA_TECNICA_DO_MVP.md`, `PLANO_DE_VALIDACAO_DO_MVP.md` e `REGISTRO_DE_VALIDACAO_DO_MVP.md` (preservados no Git).<br/>• Consolidar estado executivo, situação dos marcos e regra §3.9 em `PROCESSO_DE_ACEITE_DE_MARCOS.md`.<br/>• Enxugar `ROADMAP_EVOLUCAO.md` para manter apenas pendências ativas (`M13` / `VAL-ENH-008`/D2, `M15` / `VAL-ENH-009`), Onda 2 e roteiro essencial `CA02`.<br/>• Atualizar links internos nos 4 arquivos mantidos, `docs/README.md`, `docs/REFERENCIAS_E_FUNDAMENTACAO.md` e `README.md`. |
| **Fora do Escopo** | Alterações em `.specs/STATE.md`, `.specs/features/` históricos, `src/experimental_ml/` e itens futuros da Onda 2 (Cat. 8, item 6). |
| **Requisitos / Módulos** | `REQ-ENG-01` a `REQ-ENG-04`, Cat. 8 item 5 — `docs/engenharia_software/`, `docs/README.md`, `docs/REFERENCIAS_E_FUNDAMENTACAO.md`, `README.md`. |
| **Dependências e Riscos** | Sem dependências bloqueantes; validar links relativos/âncoras (`test_documentation_integrity.py`), `test_m11_4_wave1_polish_e2e.py` e caminho de `PROCESSO_DE_ACEITE_DE_MARCOS.md` em `validate_verification.py`. |
| **Critérios de Aceite** | `docs/engenharia_software/` contém exatamente os 4 arquivos definidos; `pytest tests/unit/test_documentation_integrity.py` e `pytest tests/integration/reporting/test_m11_4_wave1_polish_e2e.py` aprovados; `.specs/` histórico e `src/` intactos; `verification.md: PASS` e `RESULTS.md: APROVADO`. |

#### 1. Marco `M17` — Consolidação e Enxugamento da Documentação do Pesquisador (`RNF07`) — *Concluído em `main`*

| Campo | Definição |
| :--- | :--- |
| **Identificador** | `M17` (`docs/m17-researcher-docs-consolidation`) |
| **Motivação / Objetivo** | Eliminar a fragmentação atual (20 arquivos em `docs/` fora de `engenharia_software/`), consolidando a documentação ativa do pesquisador em **5 documentos principais na raiz de `docs/`** + `docs/REFERENCIAS_E_FUNDAMENTACAO.md`, mantendo integralmente os requisitos `RNF07` voltados a alunos de Iniciação Científica. |
| **Estado Atual** | Concluído e aprovado (`PASS` / `APROVADO`) na branch `docs/m17-researcher-docs-consolidation` (`670 testes`). |
| **Escopo** | • Consolidar na raiz de `docs/`: (1) `docs/README.md`, (2) `docs/guia_pratico_6_etapas.md` (unificando `00`, `01`, `02` e `04` em blocos independentes Etapas 1–6 com parada/inspeção/retomada em Python e CLI + smoke test), (3) `docs/guia_resultados_estatistica.md` (`03` + essencial prático de `09`), (4) `docs/referencia_cli_configuracoes.md` (`cli_catalogo`, `cli_schemas_json` e `configuracoes_completas` com todas as configurações obrigatórias/opcionais e mapa de diretórios/artefatos, sem duplicar o passo a passo), (5) `docs/referencia_api_python.md` (`api_python.md` enxuta e alinhada a `src/`).<br/>• Remover da árvore ativa `docs/guia/`, `docs/referencia/` e `docs/guias_praticos/` (preservados no histórico Git).<br/>• Atualizar links em `README.md`, `docs/` e `notebooks/03_tour_6_etapas.ipynb`, além de atualizar `tests/unit/test_documentation_integrity.py` para validar os novos caminhos e todas as regras `RNF07`. |
| **Fora do Escopo** | Enxugamento de `docs/engenharia_software/`, reescrita dos guias práticos/tópicos avançados e enxugamento/melhoria dos `notebooks/` (alocados na Categoria 8, item 5 / Onda 2). |
| **Requisitos / Módulos** | `RNF07`, `ROADMAP_EVOLUCAO.md` (Cat. 8, item 4), `CLI-06`, `CLI-10`, `CLI-11` — `docs/`, `README.md`, `notebooks/03_tour_6_etapas.ipynb`, `tests/unit/test_documentation_integrity.py`. |
| **Dependências e Riscos** | Sem dependências bloqueantes; mitigar risco de perda de detalhes `RNF07` e links quebrados via `test_documentation_integrity.py` e checagem de paridade CLI ↔ Python ↔ `src/`. |
| **Critérios de Aceite** | Exatamente 5 documentos do pesquisador na raiz de `docs/` + `REFERENCIAS_E_FUNDAMENTACAO.md`; paridade estrita CLI ↔ Python ↔ `src/`; `pytest tests/unit/test_documentation_integrity.py` 100% aprovado; `verification.md: PASS` e `RESULTS.md: APROVADO`. |

#### 2. Marco `M13` — Exposição CLI dos Diagnósticos KS e Resíduos OOF (`VAL-ENH-008`)

| Campo | Definição |
| :--- | :--- |
| **Identificador** | `M13` (branch sugerida: `feat/m13-m11-2-cli-parity`) |
| **Motivação / Objetivo** | Eliminar a ressalva `D2` (`VAL-ENH-008`) do Marco `M11.2`, garantindo paridade entre `run_experiment` e a CLI `expml` para `check_ks_drift` e `analyze_oof_residuals` (opt-in, `False` por padrão — `AD-039`). |
| **Estado Atual** | Núcleo estatístico/visual e API Python (`pipeline.py`) prontos em `main`; flags ausentes na CLI. |
| **Escopo** | Expor `--check-ks-drift` e `--analyze-oof-residuals` em `expml stats run` e `expml quickrun` (mantendo `expml run` focado na Etapa 4B), reconstruindo `SanitizedDatasetView` em `cmd_stats.py` quando `--check-ks-drift` estiver ativo, com testes de subprocesso e atualização da referência CLI consolidada (`docs/referencia_cli_configuracoes.md`) e `REGISTRO_DE_VALIDACAO_DO_MVP.md`. |
| **Fora do Escopo** | Alterações nos algoritmos de `distributions_diagnostics.py`, mudança do padrão opt-in `False` ou novos gráficos além dos já entregues em `M11.2`. |
| **Requisitos / Módulos** | `VAL-ENH-008`, `VAL-ENH-006`, `AD-039`, `CLI-06`, `CLI-10`, `CLI-11` — `cli/{main.py, cmd_stats.py, cmd_init.py}`, `docs/referencia_cli_configuracoes.md`, `tests/`. |
| **Dependências e Riscos** | Depende apenas do núcleo `M11.2` em `main`; tratar erro de integridade ou ausência de `raw_source` ao reconstruir `SanitizedDatasetView` em `cmd_stats.py` com código de saída `2` (`CLI-06`). |
| **Critérios de Aceite** | `expml stats run` e `expml quickrun` com as flags geram `ks_drift_report.json` e `oof_residuals_diagnostics.json` consumíveis por `expml report`; sem flags, o comportamento padrão não muda; `CLI-10` e `CLI-11` preservados; `verification.md: PASS` e `RESULTS.md: APROVADO`. |

#### 3. Marco `M14` — Visualização Exploratória Univariada e Relação com o Alvo (`SPEC-EXP-VIS`) — *Concluído em `main`*

| Campo | Definição |
| :--- | :--- |
| **Identificador** | `M14` (`feat/m14-exploratory-visualizations` → integrado em `main` via `7423716`) |
| **Motivação / Objetivo** | Atender aos requisitos `RF1.8` e `RF2.1` (Grupo 2), permitindo inspeção visual de distribuições univariadas na Etapa 1 e de relações preditor × alvo na Etapa 2, reutilizando a infraestrutura Matplotlib OO (`AD-033`). |
| **Estado Atual** | Concluído, aprovado (`PASS` / `APROVADO`) e integrado em `main` (`7423716`, `665 testes`). |
| **Escopo** | • **Etapa 1 (`RF1.8`):** PNGs univariados (histograma + boxplot para numéricos/alvo regressão; barras de frequência com limite em alta cardinalidade; proporção de classes) com seleção por ordem original até `top_n` ou `columns`/`all`, tratamento seguro de `NaN`/constantes e relatório `.md`/`.html`.<br/>• **Etapa 2 (`RF2.1` Grupo 2):** PNGs de Relação com o Alvo (dispersão em regressão; boxplots por classe / barras de proporção em classificação), selecionando até `top_n` pelo ranking `mean_abs` ou `columns`/`all`, integrados a `exploratory_features.{md,html}` com aviso explícito de que associação visual ≠ importância preditiva.<br/>• Exposição na CLI (`expml data profile`, `expml features explore`, `expml quickrun`) e em `run_experiment`. |
| **Fora do Escopo** | Camada gráfica paralela, alteração de `dataset_hash`/`dataset_profile.json` ou criação automática de `scenarios.json` (`CA-E2-01`), e destaque de candidatas a descarte (alocado na Onda 2). |
| **Requisitos / Módulos** | `RF1.8`, `RF2.1`, `AD-033`, `CA-E1-01`, `CA-E2-01`, `XCUT-02`, `CLI-10`, `CLI-11` — `features/visualization.py`, `data/`, `cli/{main.py, cmd_data.py, cmd_features.py, cmd_init.py}`, `pipeline.py`, `docs/`, `tests/`. |
| **Dependências e Riscos** | Evitar dependência circular entre `data` (Nível 1) e `features` (Nível 2) mantendo helpers visuais isolados na borda (`cli`/`pipeline`); limitar alta cardinalidade e tratar colunas constantes/`NaN`. |
| **Critérios de Aceite** | Etapa 1 gera PNGs e `.md`/`.html` preservando `dataset_hash` e `dataset_profile.json`; Etapa 2 gera PNGs de Relação com o Alvo integrados a `exploratory_features.{md,html}` sem criar `scenarios.json`; testes unitários, CLI e AST (`XCUT-02`) aprovados; `verification.md: PASS` e `RESULTS.md: APROVADO`. |

#### 4. Marco `M15` — Controle de Paralelismo em Dois Níveis (`inner_model_threads` — `RF4.4`)

| Campo | Definição |
| :--- | :--- |
| **Identificador** | `M15` (branch sugerida: `feat/m15-inner-model-threads`) |
| **Motivação / Objetivo** | Cumprir `RF4.4` e `ARQUITETURA_E_CONTRATOS.md §3.5` (`ParallelismConfig`), evitando *thread oversubscription* quando `outer_n_jobs > 1` coexiste com estimadores paralelizáveis ou bibliotecas BLAS/OpenMP. |
| **Estado Atual** | Apenas `outer_n_jobs` existe em `orchestration/engine.py` e `cli/cmd_run.py`; `inner_model_threads` não existe em `src/experimental_ml/`. |
| **Escopo** | Propagar `inner_model_threads` de ponta a ponta (`cli` → `pipeline.py` → `orchestration` → `models/execution.py`), aplicando limite `n_jobs` em estimadores compatíveis (com padrão seguro quando `outer_n_jobs > 1` e `inner_model_threads=None`) e limitando variáveis de ambiente BLAS/OpenMP (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`) em workers de `ProcessPoolExecutor`. |
| **Fora do Escopo** | Execução distribuída multi-nó/cluster (pós-MVP). |
| **Requisitos / Módulos** | `RF4.4`, `VAL-ENH-009`, `ARQUITETURA §3.5`, `XCUT-02`, `XCUT-03`, `RNF07` — `orchestration/{types.py, engine.py, execution.py}`, `models/execution.py`, `pipeline.py`, `cli/{main.py, cmd_run.py, cmd_init.py}`, `docs/referencia/`, `tests/`. |
| **Dependências e Riscos** | Depende do motor paralelo (`M11.4`) em `main`; configurar variáveis BLAS/OpenMP apenas no escopo de workers isolados (`ProcessPoolExecutor`) sem mutar globalmente processos externos nem quebrar determinismo (`XCUT-03`). |
| **Critérios de Aceite** | `inner_model_threads` validado (`<= 0` rejeitado) e propagado ponta a ponta; estimadores com `n_jobs` recebem o limite efetivo; variáveis BLAS/OpenMP limitadas em workers de `ProcessPoolExecutor`; reprodutibilidade (`XCUT-03`) e pureza (`XCUT-02`) preservadas; `verification.md: PASS` e `RESULTS.md: APROVADO`. |

---

### 4.5. Horizonte `Onda 2` — Segunda Onda do MVP (Pós-Homologação da Onda 1)

| Campo | Definição |
| :--- | :--- |
| **Identificador** | `Onda 2` (Frentes temáticas sem numeração rígida pré-alocada) |
| **Nome** | Estatística Multi-Dataset, *Algorithm Selection* / MLE Avançado, Predição Conforme e QML |
| **Problema que resolve** | Expande o framework de experimentos individuais para estudos comparativos em múltiplos datasets, quantificação de incerteza e computação quântica conforme `ESPECIFICACAO_REQUISITOS.md` e `REFERENCIAS_E_FUNDAMENTACAO.md`. |
| **Frentes previstas** | 1. **Estatística Multi-Dataset, Meta-Análise & MLE Avançado:** Teste omnibus de Friedman, post-hoc de Nemenyi, Diagramas de Diferença Crítica (CD Diagrams; Demšar, 2006), Bootstrap BCa, $g$ de Hedges, $\delta$ de Cliff, estabilidade de Nogueira et al. (2018); agregador *cross-experiment* relacionando `dataset_meta_features` × desempenho de famílias de modelos (*Algorithm Selection*, Rice 1976; Rivolli et al., 2022); e ajuste exploratório multi-distribuição por MLE (Gamma, Weibull, Beta, Log-normal, Student-$t$) com AIC/BIC e Anderson-Darling para $P(Y)$.<br>2. **Quantificação de Incerteza:** Predição Conforme (*Split Conformal* e *Cross-Conformal / CV+*) com garantia de cobertura empírica $1 - \alpha$.<br>3. **QML — Aprendizado de Máquina Quântico e Híbrido:** Adaptadores concretos para Kernels Quânticos (`QSVM`), Circuitos Variacionais (`VQC`) e resolvedores lineares quânticos (`HHL`) consumindo o `AngularScaler` e os metadados quânticos já preparados na Onda 1.<br>4. **Etapa 2 — Destaque de Variáveis Candidatas a Descarte:** Sinalização objetiva de variáveis candidatas a descarte (variância quase nula, alta taxa de valores ausentes e alta redundância entre preditores com limiares configuráveis), mantendo agrupamento automático e sugestão automática de cenários fora de escopo. |
| **Prioridade** | **`P2` (Iniciar apenas após a homologação completa da Onda 1)**. |

---

## 5. Sequência Recomendada de Execução no Roadmap

```mermaid
flowchart TD
    Auditoria["Auditoria Geral e Base de Validação Contínua<br/>(Concluída em 24/11/2026)"]
    M8["Marcos M8–M10: Estabilização, Intra-Fold e Visualização<br/>(Concluídos em main)"]
    M11["Marcos M11.1–M12: Diagnósticos Onda 1 e Consolidação<br/>(Concluídos em main — 08f64fa)"]
    M14["Marco M14: Visualização Exploratória (RF1.8 / RF2.1)<br/>(Concluído em main — 7423716)"]
    M16["Marco M16: Roteiro Didático e Paridade (RNF07)<br/>(Concluído em main — 1474fb8)"]
    M17["Marco M17: Consolidação Documental Pesquisador (RNF07)<br/>(Concluído em main — 83fdd48)"]
    M18["Marco M18 (Próximo Prioritário): Enxugamento de docs/engenharia_software/"]
    M13["Marco M13 (Planejado): Paridade CLI M11.2 (VAL-ENH-008)"]
    M15["Marco M15 (Planejado): inner_model_threads (RF4.4)"]
    Onda2["Onda 2 (P2 — Pós-Fechamento e Homologação da Onda 1)"]

    Auditoria --> M8 --> M11 --> M14 --> M16 --> M17 --> M18 --> M13 --> M15 --> Onda2
```
