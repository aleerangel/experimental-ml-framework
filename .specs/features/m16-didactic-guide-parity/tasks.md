# Marco M16 — Roteiro Didático Completo e Paridade Documental (`RNF07`) Tasks

**Approved**: 2026-11-30 - user: "aprovado"

## Test Coverage Matrix

> Generated from codebase, project guidelines, and spec - confirm before Execute. Guidelines found: `docs/engenharia_software/PROCESSO_DE_ACEITE_DE_MARCOS.md`, `tests/unit/test_documentation_integrity.py`.

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| --- | --- | --- | --- | --- |
| Documentation & Parity (`docs/`, `tests/unit/test_documentation_integrity.py`) | unit | Links/anchors, AST parse, public imports, CLI parser parity, executable smoke tests (Python + CLI Stage 1–6), zero changes in `src/` | `tests/unit/test_documentation_integrity.py` | `.venv/bin/pytest tests/unit/test_documentation_integrity.py -v` |
| Invariants (`XCUT-02`, `RNF02`) | integration | Domain neutrality and runtime purity untouched | `tests/integration/test_mvp_audit_invariants.py` | `.venv/bin/pytest tests/integration/test_mvp_audit_invariants.py -v` |

## Gate Check Commands

> Generated from codebase - confirm before Execute.

| Gate Level | When to Use | Command |
| --- | --- | --- |
| Quick | After tasks updating docs or doc tests | `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q` |
| Full | After parity test additions | `.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/integration/test_mvp_audit_invariants.py -q` |
| Build | At the end of M16 | `.venv/bin/pytest -q` |

---

## Execution Plan

### Phase 1: Auditoria e Referência de Configurações
```
T1 → T2
```

### Phase 2: Roteiro Didático Completo (Etapas 1–6, Python e CLI)
```
T2 → T3 → T4
```

### Phase 3: Paridade Automatizada e Navegação
```
T4 → T5 → T6
```

---

## Task Breakdown

### T1: Auditar e alinhar documentação existente contra `src/`

**What**: Auditar `docs/guia/00..03` e `docs/referencia/{cli_catalogo,cli_schemas_json,api_python}.md` contra `src/` e corrigir eventuais ambiguidades ou divergências de flags/assinaturas.
**Where**: `docs/guia/02_tutorial_6_etapas.md`, `docs/referencia/cli_schemas_json.md`, `docs/referencia/api_python.md`
**Depends on**: None
**Requirement**: `GUIDE-05`

**Done when**:
- [x] Documentos existentes alinhados com `src/` (incluindo `M14` e `cli_schemas_json.md` sem contradições com `models.json`/`stats_config.json`/`partition.json`)
- [x] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q`

**Tests**: unit
**Gate**: quick

---

### T2: Criar `docs/referencia/configuracoes_completas.md` (13 configurações + Mapa de Diretórios)

**What**: Documentar todas as 13 famílias de configuração (obrigatório vs. opcional, tipos e valores válidos) e o mapa completo de diretórios (`data/`, `configuration/`, `partitions/`, `runs/`, `statistics/`, `reports/`, `figures/`, `reproducibility/`) com artefatos e "o que abrir primeiro" por etapa.
**Where**: `docs/referencia/configuracoes_completas.md`
**Depends on**: T1
**Requirement**: `GUIDE-03`, `GUIDE-04`

**Done when**:
- [x] Todas as 13 configurações exigidas e os 8 diretórios de experimento documentados com paridade exata contra `src/`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q`

**Tests**: unit
**Gate**: quick

---

### T3: Criar `docs/guia/04_roteiro_completo_python_cli.md` — Parte 1 (Etapas 1, 2 e 3)

**What**: Escrever introdução para IC, preparação de CSV sintético (`RNF02`/`AD-012`) e blocos independentes/retomáveis das Etapas 1, 2 e 3 em Script Python e CLI (`expml`), com parada, inspeção e portões.
**Where**: `docs/guia/04_roteiro_completo_python_cli.md`
**Depends on**: T2
**Requirement**: `GUIDE-01`, `GUIDE-02`

**Done when**:
- [x] Etapas 1, 2 e 3 documentadas em blocos independentes Python + CLI explicando o quê, ordem, por quê e o que inspecionar
- [x] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q`

**Tests**: unit
**Gate**: quick

---

### T4: Completar `docs/guia/04_roteiro_completo_python_cli.md` — Parte 2 (Etapas 4A, 4B, 5 e 6)

**What**: Adicionar blocos independentes/retomáveis das Etapas 4A, 4B, 5 e 6 em Script Python e CLI (`expml`), incluindo retomada via artefatos persistidos e bloco `# executable-smoke-test`.
**Where**: `docs/guia/04_roteiro_completo_python_cli.md`
**Depends on**: T3
**Requirement**: `GUIDE-01`, `GUIDE-02`

**Done when**:
- [x] Etapas 4A, 4B, 5 e 6 documentadas com parada/inspeção/retomada em Python e CLI
- [x] Bloco `# executable-smoke-test` válido incluído no guia
- [x] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py -q`

**Tests**: unit
**Gate**: quick

---

### T5: Ampliar `tests/unit/test_documentation_integrity.py` com paridade CLI/Python e smoke test por etapas

**What**: Adicionar testes automatizados de paridade contra `cli/main.py`, presença dos contratos/diretórios em `configuracoes_completas.md` e `04_roteiro_completo_python_cli.md`, e smoke test executável Python + CLI.
**Where**: `tests/unit/test_documentation_integrity.py`
**Depends on**: T4
**Requirement**: `GUIDE-05`, `GUIDE-06`

**Done when**:
- [x] Testes de paridade CLI/Python e smoke tests executáveis passam em `test_documentation_integrity.py`
- [x] Gate check passes: `.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/integration/test_mvp_audit_invariants.py -q`

**Tests**: unit
**Gate**: full

---

### T6: Atualizar navegação (`docs/README.md`, `README.md`, `ESPECIFICACAO_REQUISITOS.md`) e rodar suíte completa

**What**: Atualizar links em `docs/README.md`, `README.md` e status de `RNF07` em `ESPECIFICACAO_REQUISITOS.md`, e executar a suíte completa confirmando zero alterações em `src/`.
**Where**: `docs/README.md`, `README.md`, `docs/engenharia_software/ESPECIFICACAO_REQUISITOS.md`
**Depends on**: T5
**Requirement**: `GUIDE-05`, `GUIDE-06`

**Done when**:
- [ ] Links e status `RNF07` atualizados sem quebrar integridade documental
- [ ] Gate check passes: `.venv/bin/pytest -q`

**Tests**: integration
**Gate**: build

---

## Checks

**Build**: `.venv/bin/pytest -q`

**Run doc_integrity**: `.venv/bin/pytest tests/unit/test_documentation_integrity.py -v`
**Run invariants**: `.venv/bin/pytest tests/integration/test_mvp_audit_invariants.py -v`

**C1** - Roteiro completo `04_roteiro_completo_python_cli.md` cobre Etapas 1, 2, 3, 4A, 4B, 5 e 6 em blocos independentes Python + CLI e exemplos sintéticos (GUIDE-01, GUIDE-02)
Proof: run doc_integrity | test_m16_didactic_guide_covers_all_stages_and_dirs PASSED

**C2** - Referência `configuracoes_completas.md` cobre todas as 13 configurações (obrigatório vs. opcional, valores válidos) e os 8 diretórios do experimento (GUIDE-03, GUIDE-04)
Proof: run doc_integrity | test_m16_config_reference_covers_all_required_contracts PASSED

**C3** - Paridade estrita entre CLI (`cli/main.py`), documentação (`cli_catalogo.md`, `04_roteiro_completo_python_cli.md`) e API Python validada por AST e parser real (GUIDE-05)
Proof: run doc_integrity | test_m16_cli_parser_and_docs_parity PASSED

**C4** - Blocos `# executable-smoke-test` (incluindo fluxo Python/CLI por etapas) executam ponta a ponta sem erros e sem alterar `src/` (GUIDE-06)
Proof: run doc_integrity | test_cli_blocks_and_quickstart_smoke_execution PASSED

**C5** - Integridade de links/âncoras Markdown e invariantes `XCUT-02` / `RNF02` preservados (GUIDE-05, GUIDE-06)
Proof: run invariants | test_audit_stage_gates_cli_and_domain_neutrality PASSED

---

## Handoff

- **Feature**: `m16-didactic-guide-parity` (`M16` / `RNF07`)
- **Phase**: Tasks (aguardando aprovação do usuário para iniciar Execute)
- **Dispatched**: none
- **Next**: Aprovação de `tasks.md` pelo usuário, seguida de `validate_tasks.py m16-didactic-guide-parity --execute` e execução sequencial `T1` → `T6`.
