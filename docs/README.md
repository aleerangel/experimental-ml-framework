# Documentação do Pesquisador — `experimental-ml`

Bem-vindo ao portal oficial do **Experimental ML Framework (`experimental-ml`)**, um framework científico com núcleo em Python puro e NumPy (`XCUT-02`) e camada de apresentação em Matplotlib/Pandas, projetado para democratizar experimentos rigorosos, reprodutíveis e livres de *data leakage* (vazamento de dados).

> **Fase Atual do Projeto:** **Validação Contínua do MVP (Onda 1)** — identificando correções e melhorias em uso real e definindo o escopo da **Segunda Onda do MVP (`Onda 2`)**. Acompanhe em [Estado Atual](engenharia_software/ETAPA_ATUAL_ENGENHARIA.md), [Plano de Validação](engenharia_software/PLANO_DE_VALIDACAO_DO_MVP.md), [Registro de Achados](engenharia_software/REGISTRO_DE_VALIDACAO_DO_MVP.md) e [Roadmap de Evolução](engenharia_software/ROADMAP_EVOLUCAO.md).

---

## Por Onde Começar?

| Seu Objetivo Agora | Nível | Onde Ir |
| :--- | :---: | :--- |
| Tenho um `.csv` e quero rodar modelos em 10 linhas (sem JSON nem terminal complexo) | **Básico** | [Começando do Zero](guia/00_comecando_do_zero.md) ou [Notebook 01](../notebooks/01_primeiro_experimento_do_zero.ipynb) |
| Já rodei o básico e quero entender quando usar o controle granular | **Intermediário** | [Início Rápido: Básico vs. Granular](guia/01_inicio_rapido.md) |
| Quero estruturar um estudo completo (TCC, IC ou artigo) com rigor nas 6 etapas | **Intermediário / Avançado** | [Tutorial das 6 Etapas](guia/02_tutorial_6_etapas.md) e [Interpretando Resultados](guia/03_interpretando_resultados.md) |
| Preciso de casos especiais (`GroupKFold`, LS-SVM/kernels quânticos, Pareto, LaTeX) | **Avançado** | [Guias Práticos (`01..09`)](#jornada-4--recursos-avançados) |

---

## Navegação por Jornadas de Utilização

### Jornada 1 — Primeiro Experimento
- `[Básico]` **[Começando do Zero](guia/00_comecando_do_zero.md)** — Preparação do ambiente (Colab/`venv`), formato de `.csv`, 10 linhas em Python (`run_experiment`) e alternativa CLI em 2 comandos (`expml init` + `expml quickrun`).
- `[Básico]` **[Notebook 01: Primeiro Experimento do Zero](../notebooks/01_primeiro_experimento_do_zero.ipynb)** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/aleerangel/experimental-ml-framework/blob/main/notebooks/01_primeiro_experimento_do_zero.ipynb)
- `[Básico]` **[Notebook 02: Classificação e Grupos na Prática](../notebooks/02_classificacao_e_grupos_na_pratica.ipynb)** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/aleerangel/experimental-ml-framework/blob/main/notebooks/02_classificacao_e_grupos_na_pratica.ipynb)
- `[Intermediário]` **[Início Rápido: Básico vs. Controle Granular](guia/01_inicio_rapido.md)** — Quando sair do modo básico para o modo granular e exemplo completo em Python.

### Jornada 2 — Construindo Experimentos
- `[Intermediário]` **[Roteiro Completo em Blocos Independentes (Python e CLI)](guia/04_roteiro_completo_python_cli.md)** — Guia didático para Iniciação Científica (Etapas 1–6) com parada, inspeção e retomada em qualquer etapa.
- `[Intermediário]` **[Tutorial Passo a Passo das 6 Etapas](guia/02_tutorial_6_etapas.md)** — Visão executiva: o mínimo obrigatório vs. opções avançadas em cada uma das 6 etapas.
- `[Intermediário]` **[Notebook 03: Tour Completo pelas 6 Etapas](../notebooks/03_tour_6_etapas.ipynb)** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/aleerangel/experimental-ml-framework/blob/main/notebooks/03_tour_6_etapas.ipynb)
- `[Avançado]` **[Referência Completa de Configurações e Artefatos](referencia/configuracoes_completas.md)** — Obrigatório vs. opcional, valores válidos e mapa de diretórios por etapa.
- `[Avançado]` **[Schemas JSON da CLI `expml`](referencia/cli_schemas_json.md)** — Modelos exatos para uso granular pela linha de comando.
- `[Avançado]` **[Catálogo Completo da CLI `expml`](referencia/cli_catalogo.md)** — Todos os comandos, opções e códigos de saída (`0`, `1`, `2`).
- `[Avançado]` **[Guia Prático 3: Validação Cruzada Agrupada (`GroupKFold`) e Holdout](guias_praticos/03_validacao_cruzada_agrupada_holdout.md)** *(veja também o [Notebook 02](../notebooks/02_classificacao_e_grupos_na_pratica.ipynb))*

### Jornada 3 — Interpretando Resultados Científicos
- `[Básico → Avançado]` **[Interpretando Resultados Científicos](guia/03_interpretando_resultados.md)** — Leitura básica de métricas + guia estatístico completo com citações bibliográficas e diagnósticos opcionais (`collect_train_metrics`, `check_ks_drift`, `analyze_oof_residuals`, `extended_stats` / `dataset_meta_features`).
- `[Avançado]` **[Guia Prático 9: Inferência Estatística na Prática](guias_praticos/09_inferencia_estatistica_na_pratica.md)** *(exemplos visuais de saída no [Notebook 04](../notebooks/04_avancado_variantes_lssvm_prognose_florestal.ipynb))*

### Jornada 4 — Recursos Avançados
- `[Avançado]` **[Referência da API Python Pública](referencia/api_python.md)** — Fachada `run_experiment` e os 11 subpacotes públicos exportados.
- `[Avançado]` **[Guia Prático 1: Modelos Analíticos (`requires_fit=False`) vs. Treinados](guias_praticos/01_modelos_analiticos_vs_treinados.md)**
- `[Avançado]` **[Guia Prático 2: Métricas Quânticas (`KTA`) e Probabilísticas (`ROC-AUC`, `Log-Loss`)](guias_praticos/02_metricas_quanticas_e_probabilisticas.md)**
- `[Avançado]` **[Guia Prático 4: Otimização Multiobjetivo na Fronteira de Pareto](guias_praticos/04_otimizacao_pareto_multiobjetivo.md)**
- `[Avançado]` **[Guia Prático 5: Pacotes Herméticos e Auditoria SHA-256 para Conferências](guias_praticos/05_pacotes_reprodutibilidade_conferencias.md)**
- `[Avançado]` **[Guia Prático 6: Variações do Mesmo Algoritmo — LS-SVM em Prognose Florestal](guias_praticos/06_variantes_algoritmo_lssvm.md)**
- `[Avançado]` **[Guia Prático 7: Cenários de Features Fixos vs. Dinâmicos e Estabilidade](guias_praticos/07_cenarios_features_estabilidade.md)**
- `[Avançado]` **[Guia Prático 8: Fluxo Desacoplado para Jupyter Notebooks e Relatórios sem Retreino](guias_praticos/08_fluxo_desacoplado_jupyter_relatorios.md)**
- `[Avançado]` **[Notebook 04: Vitrine Avançada — Variantes do LS-SVM em Prognose Florestal](../notebooks/04_avancado_variantes_lssvm_prognose_florestal.ipynb)** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/aleerangel/experimental-ml-framework/blob/main/notebooks/04_avancado_variantes_lssvm_prognose_florestal.ipynb)

---

- [Fundamentação Teórica e Referências Bibliográficas](REFERENCIAS_E_FUNDAMENTACAO.md)
- [Página Principal do Repositório](../README.md)
