# Roteiro de Validação e Aceitação — Marco M16 (`RNF07`)

> **Marco:** `M16` — Roteiro Didático Completo (Script Python e CLI) e Paridade Documental (`RNF07`)  
> **Branch:** `docs/m16-didactic-guide-parity`

---

## 1. Pré-requisitos de Ambiente

```bash
source .venv/bin/activate
```

## 2. Validação via Interfaces Públicas e Testes Documentais

```bash
.venv/bin/pytest tests/unit/test_documentation_integrity.py -v
```

**Resultado esperado:**
- Todos os testes de links/âncoras, `ast.parse`, imports públicos, paridade CLI (`cli/main.py`), cobertura das 13 configurações / 8 diretórios e blocos `# executable-smoke-test` passam sem falhas.
- `git diff --name-only feat/m14-exploratory-visualizations..HEAD -- src/` retorna vazio (zero alterações em `src/`).

## 3. Classificação dos Testes

- **Unidade (`tests/unit/test_documentation_integrity.py`):** Validação estrutural, AST, paridade de parser CLI e smoke tests executáveis dos guias.
- **Integração (`tests/integration/test_mvp_audit_invariants.py`):** Invariantes `XCUT-02` e `RNF02`.
- **Validação Manual:** Leitura pedagógica opcional por aluno/orientador de IC.
