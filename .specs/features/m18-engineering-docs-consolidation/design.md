# Marco M18 — Design do Enxugamento de `docs/engenharia_software/`

## 1. Estrutura Final de `docs/engenharia_software/`

```text
docs/engenharia_software/
├── ESPECIFICACAO_REQUISITOS.md       # SRS v2.3.0 (cabeçalho atualizado)
├── ARQUITETURA_E_CONTRATOS.md        # Arquitetura v1.4.0 (cabeçalho atualizado)
├── PROCESSO_DE_ACEITE_DE_MARCOS.md   # Processo de aceite + Resumo Executivo Atual + Tabela §5 (CA02 -> ROADMAP_EVOLUCAO.md)
└── ROADMAP_EVOLUCAO.md               # Pendências ativas (M13, M15), Onda 2 e Roteiro Essencial CA02
```

Removidos (`git rm`):
- `docs/engenharia_software/ETAPA_ATUAL_ENGENHARIA.md`
- `docs/engenharia_software/AUDITORIA_TECNICA_DO_MVP.md`
- `docs/engenharia_software/PLANO_DE_VALIDACAO_DO_MVP.md`
- `docs/engenharia_software/REGISTRO_DE_VALIDACAO_DO_MVP.md`

## 2. Atualizações de Links Externos

- `README.md`: remover referências aos 4 arquivos removidos (apontar para `PROCESSO_DE_ACEITE_DE_MARCOS.md` e `ROADMAP_EVOLUCAO.md`), mantendo `<= 160` linhas e sem blocos Python.
- `docs/README.md`: atualizar linha de fase atual para apontar para `PROCESSO_DE_ACEITE_DE_MARCOS.md` e `ROADMAP_EVOLUCAO.md`.
- `docs/REFERENCIAS_E_FUNDAMENTACAO.md`: atualizar cabeçalho e referências a `REGISTRO_DE_VALIDACAO_DO_MVP` (`VAL-ENH-006`/`VAL-ENH-007`).

## 3. Restrições Preservadas

- `.specs/STATE.md` e diretórios históricos em `.specs/features/` permanecem **intocados**.
- `src/experimental_ml/` permanece **intocado**.
- `docs/engenharia_software/PROCESSO_DE_ACEITE_DE_MARCOS.md` permanece no caminho exato exigido por `.agent/skills/tlc-spec-driven/scripts/validate_verification.py`.
