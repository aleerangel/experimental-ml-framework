# Roteiro de Validação e Aceitação — Marco M17 (`RNF07`)

> **Marco:** `M17` — Consolidação e Enxugamento da Documentação do Pesquisador (`RNF07`)  
> **Branch:** `docs/m17-researcher-docs-consolidation`

---

## 1. Pré-requisitos de Ambiente

```bash
source .venv/bin/activate
```

## 2. Validação via Interfaces Públicas e Testes Documentais

```bash
ls -1 docs/
.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/integration/test_m1_foundation_integration.py -v
```

**Resultado esperado:**
- `docs/` contém exatamente `README.md`, `guia_pratico_6_etapas.md`, `guia_resultados_estatistica.md`, `referencia_cli_configuracoes.md`, `referencia_api_python.md`, `REFERENCIAS_E_FUNDAMENTACAO.md` e `engenharia_software/`.
- `docs/guia/`, `docs/referencia/` e `docs/guias_praticos/` ausentes da árvore ativa.
- Todos os testes de integridade documental, paridade CLI/Python e blocos Python executáveis passam sem falhas, com zero alterações em `src/`.
