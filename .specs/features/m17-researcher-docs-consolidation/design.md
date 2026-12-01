# Marco M17 — Design da Consolidação Documental (`RNF07`)

## 1. Estrutura Final de `docs/`

```text
docs/
├── README.md                          # Portal enxuto do pesquisador (links para os 4 docs + referências)
├── guia_pratico_6_etapas.md           # Unifica 00, 01, 02 e 04: início rápido + blocos independentes Etapas 1..6 (Python & CLI) + smoke test
├── guia_resultados_estatistica.md     # Unifica 03 + essencial prático de 09 (métricas, testes pareados, Pareto, diagnósticos)
├── referencia_cli_configuracoes.md    # Unifica cli_catalogo, cli_schemas_json e configuracoes_completas (CLI + 13 configs + 8 pastas)
├── referencia_api_python.md           # api_python.md enxuta e alinhada a src/
├── REFERENCIAS_E_FUNDAMENTACAO.md     # Preservado intacto
└── engenharia_software/               # Fora de escopo de enxugamento (preservado)
```

Removidos da árvore ativa (`git rm -r`):
- `docs/guia/`
- `docs/referencia/`
- `docs/guias_praticos/`

## 2. Regras de Consolidação e Paridade

1. **Zero duplicação:** `guia_pratico_6_etapas.md` ensina o passo a passo em blocos independentes e aponta para `referencia_cli_configuracoes.md` para tabelas exaustivas de campos/valores válidos.
2. **Executabilidade garantida:** Todos os blocos Python não marcados com `# conceptual` em `docs/` são executados sequencialmente por `test_hard_12_readme_python_blocks_execute_cleanly` e validados por `test_documentation_integrity.py`.
3. **Links internos atualizados:** `README.md` (<= 160 linhas, sem blocos Python), `notebooks/03_tour_6_etapas.ipynb` e `docs/engenharia_software/ESPECIFICACAO_REQUISITOS.md` (`RNF07`) atualizados para os novos caminhos na raiz de `docs/`.
