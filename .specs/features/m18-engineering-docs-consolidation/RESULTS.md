# Resultados de Aceitação — Marco `M18` (`m18-engineering-docs-consolidation`)

- **Data**: 2026-12-02
- **Branch**: `docs/m18-engineering-docs-consolidation`
- **HEAD auditado pelo Verifier**: `e4f890a`
- **Decisão de Aceite**: **APROVADO**

## 1. Evidências Executadas (`ACCEPTANCE.md`)

1. **Layout exclusivo em `docs/engenharia_software/` (`C1`)**:
   ```text
   $ ls -1 docs/engenharia_software/
   ARQUITETURA_E_CONTRATOS.md
   ESPECIFICACAO_REQUISITOS.md
   PROCESSO_DE_ACEITE_DE_MARCOS.md
   ROADMAP_EVOLUCAO.md
   ```
2. **Integridade documental, links, símbolos e restrições (`C1`–`C5`)**:
   - `.venv/bin/pytest tests/unit/test_documentation_integrity.py tests/integration/reporting/test_m11_4_wave1_polish_e2e.py -v`: **14 passed in 2.28s**.
   - `.venv/bin/pytest -q`: **673 passed in 110.79s**.
3. **Preservação de `.specs/STATE.md`, `.specs/features/` históricos e `src/` (`C4`)**:
   - `git diff --name-only main..HEAD -- .specs/STATE.md src/`: saída vazia (zero alterações).
4. **Provas automatizadas e Verificação Independente (`TLC`)**:
   - `python3 .agent/skills/tlc-spec-driven/scripts/check_proofs.py m18-engineering-docs-consolidation`: **6 pass, 0 fail** (`HEAD: e4f890a`, `Tree: clean`).
   - Verificador independente (`self`, `author != verifier`) em `verification.md`: **Verdict: PASS** (0 findings).

## 2. Rastreabilidade de Pendências (`C5`)

- `M13` (`VAL-ENH-008` / `D2` CLI): preservado em `ROADMAP_EVOLUCAO.md` §2.1.
- `M15` (`RF4.4` validação externa / notebooks / estatística avançada): preservado em `ROADMAP_EVOLUCAO.md` §2.2.
- `Onda 2` (Categoria 8, item 6): preservado em `ROADMAP_EVOLUCAO.md` §3.
- `CA02` (`EXP-01`–`EXP-06`): roteiro essencial preservado em `ROADMAP_EVOLUCAO.md` §4.
