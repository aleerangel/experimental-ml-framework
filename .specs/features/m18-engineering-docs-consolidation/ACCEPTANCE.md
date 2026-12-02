# Roteiro de Validação e Aceitação — Marco M18

> **Marco:** `M18` — Enxugamento da Documentação de Engenharia (`docs/engenharia_software/`)  
> **Branch:** `docs/m18-engineering-docs-consolidation`

---

## 1. Pré-requisitos de Ambiente

```bash
source .venv/bin/activate
```

## 2. Validação via Interfaces Públicas e Testes Documentais

```bash
ls -1 docs/engenharia_software/
.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/integration/reporting/test_m11_4_wave1_polish_e2e.py -v
git diff --name-only main..HEAD -- .specs/STATE.md src/
```

**Resultado esperado:**
- `docs/engenharia_software/` contém exatamente `ARQUITETURA_E_CONTRATOS.md`, `ESPECIFICACAO_REQUISITOS.md`, `PROCESSO_DE_ACEITE_DE_MARCOS.md` e `ROADMAP_EVOLUCAO.md`.
- Todos os testes de integridade documental e `test_m11_4_wave1_polish_e2e.py` passam sem links quebrados.
- `.specs/STATE.md` e `src/` permanecem inalterados (`git diff` vazio).
