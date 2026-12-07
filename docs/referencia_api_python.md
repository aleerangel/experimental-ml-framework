# Referência da API Python Pública

Esta referência cataloga a **API pública oficial** do `experimental-ml`, delimitada pelos símbolos, *dataclasses*, enumerações e funções exportadas no pacote raiz (`experimental_ml`) e nos **11 subpacotes públicos** do framework.

> [!NOTE]
> **Fronteira de Estabilidade:** Módulos auxiliares internos (como `orchestration.codecs`, formatadores internos e funções iniciadas por `_`) não compõem a API pública. Para o guia passo a passo de uso, consulte [Guia Prático das 6 Etapas](guia_pratico_6_etapas.md).

---

## 0. `experimental_ml` (Fachada de Alto Nível)

- **Ponto de Entrada Unificado:** `run_experiment(data, models, output_dir, *, target=None, task=None, schema=None, scenarios=None, partition_config=None, cv_folds=5, group_col=None, metrics=None, rules=(), alpha=0.05, master_seed=42, force=True, delimiter=None, decimal=".", encoding="utf-8-sig", has_header=True, column_names=None, quotechar='"', csv_format=None, collect_train_metrics=False, check_ks_drift=False, analyze_oof_residuals=False, extended_stats=False, export_meta_features=False, comparison_scope=ComparisonScope.ALL_PAIRWISE, planned_pairs=(), pareto_objectives=None, generate_plots=True, plot_top_n=10) -> ExperimentRunSummary`
- **Resumo Imutável:** `ExperimentRunSummary` (`experiment_dir`, `dataset_hash`, `partition_plan_id`, `completed_cells`, `failed_cells`, `observed_leader`, `statistical_evidence_status`, `report_md_path`, `report_html_path`, `consolidation`, `conclusion`, `.summary() -> str`).
- **Metadados:** `__version__` (`str`).

---

## 1. `experimental_ml.core` (Nível 0 — Fundamentos e Determinismo)

- **Identificadores:** `ExperimentId`, `ModelId`, `ScenarioId`, `PartitionPlanId`, `CellId`, `ComparisonId`, `ArtifactId`, `ObservationId`.
- **Enumerações:** `TaskType`, `MetricDirection`, `MetricStatus`, `ExecutionStatus`, `ErrorPolicy`, `AggregationScope`, `FindingSeverity`.
- **Exceções:** `ExperimentalMLError`, `ConfigurationError`, `ContractViolationError`, `DataIntegrityError`.
- **Utilitários:** `Finding`, `make_finding`, `make_warning`, `config_hash`, `dataset_hash`, `derive_seeds`, `spawn_child_seeds`, `is_missing_scalar`, `is_nan_scalar`.

---

## 2. `experimental_ml.data` (Etapa 1 — Ingestão, Diagnóstico e Saneamento)

- **Ingestão:** `load_dataset(...) -> DatasetBundle`, `CsvFormatSpec`, `validate_csv_format_spec`, `detect_delimiter`, `detect_decimal`.
- **Esquema e Descritores:** `DatasetSchemaSpec`, `DatasetBundle`, `ColumnDescriptor`, `ColumnSemanticType`, `validate_schema_spec`, `validate_dataset_schema`, `assign_or_validate_observation_ids` *(e `DatasetDescriptor`, `SanitizedViewDescriptor` em `experimental_ml.data.descriptors`)*.
- **Perfilamento e Saneamento:** `profile_dataset(bundle, config=None) -> DatasetProfile`, `DatasetProfile`, `ColumnProfile`, `ProfileConfig`, `create_preparation_plan(profile, rules) -> PreparationPlan`, `sanitize_dataset(bundle, profile, plan) -> SanitizedDatasetView`, `PreparationPlan`, `PreparationRule`, `SanitizedDatasetView`, `UnresolvedFinding`.
- **Fatiamento Seguro:** `get_column_array`, `slice_bundle_by_observation_ids`, `slice_view_by_observation_ids`.

---

## 3. `experimental_ml.metrics` (Nível 1 — Métricas e Agregação)

- **Catálogo:** `METRICS_CATALOG`, `MetricSpec`, `MetricValue`, `MetricEvaluationScope`, `compute_metric`, `get_metric_spec`, `list_metrics`.
- **Agregação:** `AggregatedMetricValue`, `RankedCandidate`, `aggregate_fold_metrics`, `is_better`, `rank_configurations`.
- **Classificação:** `accuracy`, `balanced_accuracy`, `precision`, `recall`, `f1`, `roc_auc`, `log_loss`.
- **Regressão e Kernel:** `mae`, `rmse`, `rmse_rel_pct`, `r2`, `mape`, `mbe`, `pearson`, `kta`.

---

## 4. `experimental_ml.features` (Etapa 2 — Exploração e Cenários)

- **Exploração e Visualização:** `explore_features`, `ExploratoryFeatureReport`, `RedundancyPair`, `AssociationMeasure`, `SCOPE_EXPLORATORY_FULL_DATA`, `METHODOLOGICAL_WARNINGS`, `compute_pearson`, `compute_spearman`, `compute_correlation_ratio`, `compute_cramers_v`, `render_exploratory_report`, `render_exploratory_target_chart`, `render_exploratory_redundancy_heatmap`, `render_exploratory_target_csv`, `render_exploratory_redundancy_csv` *(submódulos: `build_dataset_meta_features` em `features.exploration`; `compute_vif`, `compute_distance_correlation`, `compute_linearity_score` em `features.stats`; `generate_stage1_profile_visuals`, `generate_stage2_target_relationship_visuals`, `render_univariate_profile_chart`, `render_stage1_profile_report`, `render_target_relationship_chart` em `features.visualization`)*.
- **Cenários e Estabilidade:** `FeatureScenario`, `ScenarioMode` (`FIXED`, `DYNAMIC`), `ScenariosCatalog`, `validate_scenarios`, `save_scenarios`, `load_scenarios`, `select_features_in_fold`, `apply_feature_selection`, `SelectionResult`, `compute_selection_stability`, `SelectionStabilityReport`.

---

## 5. `experimental_ml.models` (Etapa 3A — Modelos e Pré-processamento)

- **Catálogo:** `ModelSpec`, `ModelCapabilities`, `ModelFamily`, `ModelsCatalog`, `validate_model_spec`, `validate_models_catalog`, `save_models_catalog`, `load_models_catalog`, `callable_to_reference`, `resolve_estimator_factory`, `model_spec_to_dict`, `model_spec_from_dict`, `models_catalog_to_dict`, `models_catalog_from_dict`.
- **Execução:** `instantiate_fresh_model`, `fit_model`, `predict_model`, `extract_model_diagnostics`, `ModelDiagnostics`, `reset_active_instances`.
- **Pré-processamento em 2 Camadas (`experimental_ml.models.preprocessing`):** `TwoLayerPreprocessingSpec`, `TwoLayerPreprocessingState`, `PreprocessingStepSpec`, `ScalerType`, `StandardScaler`, `MinMaxScaler`, `RobustScaler`, `MaxAbsScaler`, `AngularScaler`, `PrecomputedKernelAdapter`, `validate_two_layer_preprocessing`, `fit_two_layer_preprocessing`, `apply_two_layer_preprocessing`.
- **Baselines:** `DummyBaselineModel`, `AnalyticalBiometricModel`.

---

## 6. `experimental_ml.tuning` (Etapa 3B — Busca Aninhada / Nested CV)

- `HyperparameterSearchSpec`, `SearchStrategy` (`FIXED`, `GRID_SEARCH`, `RANDOM_SEARCH`, `CUSTOM_TUNER`), `validate_search_spec`, `run_nested_tuning`, `split_inner_folds`, `generate_candidates`, `TuningResult`, `TuningTrialRecord`, `TuningOptimizationError`.

---

## 7. `experimental_ml.validation` (Etapa 4A — Particionamento Compartilhado)

- `PartitionConfig`, `PartitionPlan`, `FoldPartition`, `PartitionStrategy` (`KFOLD`, `STRATIFIED_KFOLD`, `GROUP_KFOLD`, `BOOTSTRAP`, `TEMPORAL`, `HOLDOUT`), `EvaluationRegime` (`CV_ONLY`, `HOLDOUT_ONLY`, `CV_AND_HOLDOUT`), `build_partition_plan`, `validate_partition_plan`.

---

## 8. `experimental_ml.orchestration` (Etapa 4B — Execução Matricial)

- `run_experiment_matrix`, `resume_experiment_matrix`, `execute_single_cell`, `build_cell_matrix`, `derive_cell_seed`, `MatrixExecutionState`, `CellDescriptor`, `CellPhase`, `CellResultRecord`, `TimingBreakdown`, `PredictionRecord`, `ConsolidatedOofPredictions`, `consolidate_matrix_oof`, `consolidate_oof_predictions`, `save_cell_artifacts`, `load_cell_artifacts`, `save_execution_state`, `load_execution_state`, `save_oof_predictions`, `load_oof_predictions`, `MatrixProgressCallback`, `NullProgressCallback`.

---

## 9. `experimental_ml.statistics` (Etapa 5 — Consolidação e Estatística)

- **Consolidação e Adequação:** `validate_stage5_entry`, `consolidate_descriptive`, `DescriptiveConsolidation`, `ConfigurationSummary`, `CoverageStatus`, `AggregatedMetricStats`, `AggregatedTimingStats`, `evaluate_method_suitability`, `check_pairwise_comparison_eligibility`, `MethodSuitabilityReport`, `ApplicableMethod`, `ApplicabilityStatus`.
- **Inferência e Multiplicidade:** `IncompleteComparisonPolicy`, `ComparisonScope`, `MultiplicityMethod`, `EffectSizeMagnitude`, `PracticalRelevanceStatus`, `paired_nadeau_bengio_test`, `NadeauBengioResult`, `paired_wilcoxon_test`, `WilcoxonResult`, `compute_paired_cohens_d`, `EffectSizeResult`, `adjust_pvalues_holm`, `adjust_pvalues_bh`, `run_statistical_comparisons`, `ComparisonSpec`, `PairwiseComparisonResult`, `SkippedComparison`, `StatisticalComparisonBundle`.
- **Pareto, Síntese e Diagnósticos (`M11.2`):** `compute_pareto_frontier`, `MultiObjectiveSpec`, `ObjectiveSpec`, `ObjectiveSource`, `ParetoConfigurationPoint`, `ExcludedParetoConfiguration`, `MultiObjectiveSummary`, `AcquisitionCriterion`, `CandidatePrediction`, `AcquisitionScoreRecord`, `score_candidate_acquisition`, `synthesize_conclusions`, `StructuredConclusion`, `LoadedStatisticsArtifacts`, `save_statistics_artifacts`, `load_statistics_artifacts`, `KSTestResult`, `ResidualDistributionFit`, `FeatureDriftRecord`, `PartitionDriftReport`, `OofResidualsDiagnosticEntry`, `ks_2samp`, `ks_normal_lilliefors`, `compare_normal_vs_student_t`, `compute_partition_ks_drift`, `analyze_oof_residuals_map`.

---

## 10. `experimental_ml.reporting` (Etapa 6 — Relatórios e Reprodutibilidade)

- `load_experiment_artifacts_readonly`, `select_report_content`, `LoadedExperimentData`, `ReportContentSelection`, `ReportAudience`, `ReportFamily`, `ResearcherDeclarations`, `build_table_model`, `render_table_csv`, `render_table_markdown`, `render_table_latex`, `TableModel`, `build_figure_spec`, `build_family_d_heatmap_spec`, `build_train_val_dumbbell_spec`, `build_leader_oof_figure_spec`, `build_all_report_figures`, `render_figure`, `render_residuals_diagnostic_figure`, `PlotSpecification`, `PlotType`, `render_full_report`, `build_reproducibility_package`, `PackageMode`, `ReproducibilityPackageManifest`, `ArtifactProvenance`.

---

## 11. `experimental_ml.stages` (Portões de Estágio)

- `verify_preparation_gate`, `verify_scenarios_gate`, `verify_models_gate`, `verify_partition_gate`, `verify_runs_gate`, `verify_statistics_gate`, `verify_report_gate`, `reconstruct_sanitized_view` e constantes `*_REL_PATH`.
