# Acceptance Walkthrough — M12: Consolidação e Reestruturação Documental

**Status do Marco:** Aprovado (`2026-11-28 - user: "aprovado. vou fazer o merge na main"`)
**Branch:** `docs/m12-consolidation-alignment`

---

## 1. Pré-requisitos

```bash
.venv/bin/python -c "import experimental_ml as eml; print(eml.__version__)"
```

---

## 2. Validação pelas Interfaces Públicas

### Passo 1 — Exports Públicos de `M11.2` (`D1`)

```python
import experimental_ml.statistics as stats
import experimental_ml.reporting as rep

expected_stats = [
    "KSTestResult",
    "ResidualDistributionFit",
    "FeatureDriftRecord",
    "PartitionDriftReport",
    "OofResidualsDiagnosticEntry",
    "ks_2samp",
    "ks_normal_lilliefors",
    "compare_normal_vs_student_t",
    "compute_partition_ks_drift",
    "analyze_oof_residuals_map",
]
for sym in expected_stats:
    assert sym in stats.__all__, f"Ausente em statistics.__all__: {sym}"
    assert hasattr(stats, sym)

assert "partition_drift_to_dict" not in stats.__all__
assert "oof_residuals_to_dict" not in stats.__all__
assert "render_residuals_diagnostic_figure" in rep.__all__
assert hasattr(rep, "render_residuals_diagnostic_figure")
```

### Passo 2 — Integridade Documental, Notebooks e Preservação Histórica (`D5`)

```bash
.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/unit/test_notebooks_execution.py -v
test -z "$(git diff .specs/features/m[1-7]*)"
.venv/bin/pytest tests/ -q
```

---

## 3. Critérios de Aprovação

- [x] Passo 1 aprovado sem exceções (`D1`).
- [x] `test_documentation_integrity.py` e `test_notebooks_execution.py` 100% aprovados.
- [x] `git diff .specs/features/m[1-7]*` vazio (`D5`).
- [x] Suíte completa `.venv/bin/pytest tests/ -q` 100% aprovada.
