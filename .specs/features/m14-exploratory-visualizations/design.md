# Marco M14 — Design Técnico (`SPEC-EXP-VIS`)

## 1. Arquitetura e Isolamento de Camadas (`XCUT-02`, `AD-033`)

```text
  cli/{cmd_data.py, cmd_features.py, cmd_init.py}
  pipeline.py (run_experiment)
         │
         ▼
  features/visualization.py  ◄── único ponto com matplotlib (backend Agg, lazy import)
         ▲
         │ lê apenas estruturas imutáveis (DatasetBundle / SanitizedDatasetView / ExploratoryFeatureReport)
  data/ (Nível 1: NÃO importa features/ nem matplotlib)
```

- `src/experimental_ml/data/` permanece 100% livre de imports de `features/` e `matplotlib`.
- Toda renderização gráfica de Etapa 1 (`RF1.8`) e Etapa 2 (`RF2.1` Grupo 2) reside em `src/experimental_ml/features/visualization.py`, reutilizando `_fig_to_png_bytes`, `_HTML_CSS`, sanitização determinística de nomes de arquivo e o padrão lazy import `matplotlib.use("Agg")`.

## 2. Componentes e Contratos

### 2.1 Utilitários Compartilhados em `features/visualization.py`
- `_sanitize_col_filename(col_name: str) -> str`: normaliza caracteres não alfanuméricos para `_` (com sufixo determinístico curto apenas se necessário para evitar colisões quando dois nomes diferentes sanitizam para o mesmo slug) para gerar caminhos seguros `figures/profile_<slug>.png` e `figures/target_rel_<slug>.png`.
- `_validate_selection_args(top_n: int, columns: Sequence[str] | None, select_all: bool) -> None`: valida `top_n >= 1` e rejeita `columns` + `select_all=True` simultâneos com `ConfigurationError`.
- `_split_numeric_non_nan(arr: np.ndarray) -> np.ndarray`: extrai valores finitos (`np.isfinite`) com tratamento seguro para arrays `object` ou numéricos contendo `NaN`/`None`.

### 2.2 Etapa 1 — Perfil Univariado (`RF1.8`)
- `select_univariate_columns(bundle_or_view, *, top_n=10, columns=None, select_all=False) -> list[str]`:
  - Se `columns` informado: valida existência no dataset (`ConfigurationError` se desconhecida) e preserva ordem informada (sem duplicatas).
  - Se `select_all=True`: retorna `list(feature_cols) + [target_col]` (quando `target_col` existir e não estiver em `feature_cols`).
  - Padrão (`columns=None, select_all=False`): retorna `[target_col]` (sempre incluído, se presente) + até `top_n` preditores de `feature_cols` na ordem original das colunas.
- `render_univariate_profile_chart(arr, col_name, semantic_type, *, is_target=False, task_type=None, max_categories=15) -> bytes`:
  - **Numérico ou alvo `REGRESSION`:** figura com 2 sub-eixos (`histograma` superior + `boxplot` horizontal inferior). Se vazio após remoção de `NaN` ou constante (`min == max`), renderiza gráfico anotado seguro sem `ValueError`/`ZeroDivisionError`.
  - **Categórico/booleano ou alvo de classificação:** barras horizontais de frequência (ou proporção de classes para `target_col` em classificação), ordenadas por frequência decrescente. Para preditores categóricos/booleanos com `> 15` categorias únicas, exibe as top `15` categorias e agrupa as demais em `"Outros"`.
- `render_stage1_profile_report(profile, *, figure_entries, fmt="markdown") -> str`:
  - Gera `reports/dataset_profile.md` e `reports/dataset_profile.html` em `pt-BR`, exibindo resumo dimensional (sem hashes brutos — `CLI-11`), achados diagnósticos e figuras univariadas embutidas.
- `generate_stage1_profile_visuals(bundle, profile, output_dir, *, top_n=10, columns=None, select_all=False) -> Stage1VisualArtifacts`:
  - Orquestra seleção, geração dos `PNG`s em `output_dir/figures/profile_<slug>.png` e gravação de `output_dir/reports/dataset_profile.{md,html}`.

### 2.3 Etapa 2 — Relação com o Alvo (`RF2.1` Grupo 2)
- `select_target_relationship_columns(report, view, *, top_n=10, columns=None, select_all=False) -> list[str]`:
  - Sem `columns`/`select_all`: usa o ranking `mean_abs` de `report.ranked_target_features()` (válidos primeiro, até `top_n` preditores; fallback para `feature_cols[:top_n]` apenas se não houver ranking válido).
  - Com `columns`: valida existência em `view.feature_cols` (`ConfigurationError` se desconhecida).
  - Com `select_all=True`: retorna todas as `view.feature_cols`.
- `render_target_relationship_chart(x_arr, y_arr, feature_name, target_name, *, feature_semantic_type, task_type, max_categories=15) -> tuple[bytes | None, str | None]`:
  - Retorna `(png_bytes, None)` quando plotável, ou `(None, omission_reason)` quando omitido.
  - **Regressão + preditor numérico:** gráfico de dispersão (`scatter`) `x` vs `y` removendo pares com `NaN`/`None`/não-finitos; se vazio após filtragem, retorna `(None, reason)` registrado.
  - **Regressão + preditor categórico/booleano:** `boxplot` do alvo numérico por categoria (sem conversão numérica de categorias). Se cardinalidade única `> 15`, retorna `(None, "Cardinalidade superior a 15 categorias — gráfico omitido para preservar legibilidade sem agrupamento arbitrário.")`.
  - **Classificação + preditor numérico:** `boxplot` do preditor por classe do alvo.
  - **Classificação + preditor categórico/booleano:** barras empilhadas/agrupadas de proporção de classes por categoria. Se cardinalidade única `> 15`, omite e retorna motivo registrado sem conversão numérica nem agrupamento arbitrário.
- `generate_stage2_target_relationship_visuals(view, report, figures_dir, *, top_n=10, columns=None, select_all=False) -> Stage2TargetVisualsResult`:
  - Gera `figures/target_rel_<slug>.png` para colunas plotáveis e retorna lista de `(feature_name, rel_path, chart_kind)` + lista de omissões `(feature_name, reason)`.
- Atualização de `render_exploratory_report(..., target_rel_figures=(), omitted_target_figures=())`:
  - Integra a subseção de **Relação com o Alvo (Grupo 2)** e omissões registradas em `exploratory_features.{md,html}`, com aviso explícito de que associação visual/condicional com o alvo não equivale à importância preditiva nem substitui avaliação multivariada intra-fold.

## 3. Integração CLI e `pipeline.py`

- `expml data profile`: adiciona `--no-plots`, `--top-n` (default `10`), `--columns` (lista separada por vírgula ou múltiplos args) e `--all`. Quando `--no-plots` não estiver ativo, chama `generate_stage1_profile_visuals` após gravar `dataset_descriptor.json` e `dataset_profile.json` (preservando `dataset_hash` e `dataset_profile.json`).
- `expml features explore`: adiciona `--no-plots`, `--top-n` (default `10`), `--columns` e `--all`. Quando `--no-plots` não estiver ativo, gera os gráficos agregados existentes + os gráficos Grupo 2 via `generate_stage2_target_relationship_visuals` e os integra a `exploratory_features.{md,html}`, sem criar `scenarios.json` (`CA-E2-01`).
- `expml quickrun`: adiciona `--no-plots`, propagando para `handle_data_profile` e `handle_features_explore`.
- `run_experiment(..., generate_plots: bool = True, plot_top_n: int = 10)`: gera visualizações da Etapa 1 (sobre `bundle`/`profile`) e da Etapa 2 Grupo 2 (sobre `view`/`exp_report`) quando `generate_plots=True`.
