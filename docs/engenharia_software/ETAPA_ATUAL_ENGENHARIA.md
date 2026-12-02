# Engenharia de Software — `experimental-ml-framework`

> **Documento de Registro Executivo do Estado Atual**<br/>
> **Data:** 02 de Dezembro de 2026<br/>
> **Repositório:** `experimental-ml-framework`<br/>
> **Fase Atual:** **Fechamento Planejado da Onda 1 (`M18`, `M13`, `M15`) & Validação Contínua do MVP**<br/>
> **Estado Técnico:** Marcos `M1`–`M12`, `M14`, `M16` e `M17` integrados em `main` (`83fdd48`, **670 testes automatizados**; ressalva CLI `M11.2` encaminhada para `M13`)<br/>
> **Fontes Únicas da Verdade (SSOT):**
> - **Histórico de Marcos e Aceite:** [`PROCESSO_DE_ACEITE_DE_MARCOS.md`](./PROCESSO_DE_ACEITE_DE_MARCOS.md#5-situação-atual-dos-marcos)
> - **Arquitetura, Contratos e Layout `src/`:** [`ARQUITETURA_E_CONTRATOS.md`](./ARQUITETURA_E_CONTRATOS.md)
> - **Requisitos (SRS v2.3.0):** [`ESPECIFICACAO_REQUISITOS.md`](./ESPECIFICACAO_REQUISITOS.md)
> - **Auditoria, Validação e Evolução:** [`AUDITORIA_TECNICA_DO_MVP.md`](./AUDITORIA_TECNICA_DO_MVP.md) | [`PLANO_DE_VALIDACAO_DO_MVP.md`](./PLANO_DE_VALIDACAO_DO_MVP.md) | [`REGISTRO_DE_VALIDACAO_DO_MVP.md`](./REGISTRO_DE_VALIDACAO_DO_MVP.md) | [`ROADMAP_EVOLUCAO.md`](./ROADMAP_EVOLUCAO.md)

---

## 1. Etapa Atual no Ciclo de Vida da Engenharia

O projeto concluiu os marcos `M1`–`M12`, `M14`, `M16` e `M17` em `main` (`83fdd48`) e encontra-se na **Fase 5: Fechamento da Onda 1 (`M18`, `M13` e `M15` planejados)** e **Validação Contínua do MVP**, antes da entrada na **Segunda Onda (`Onda 2`)** após a homologação científica externa (`TA-POS.4` / `CA02`).

```mermaid
flowchart LR
    Fase1["Fase 1: Auditoria Técnica<br/>(Concluída)"] --> Fase2["Fase 2: Requisitos das 6 Etapas<br/>(Concluída — SRS v2.3.0)"]
    Fase2 --> Fase3["Fase 3: Arquitetura & Contratos<br/>(Concluída — v1.4.0)"]
    Fase3 --> Fase4["Fase 4: MVP M1–M12<br/>(Integrado em main — 651 testes)"]
    Fase4 --> Fase5["Fase 5: Fechamento Onda 1 (M14 ✅, M16 ✅, M17 ✅; M18, M13, M15)<br/>& Validação Contínua CA02"]
    
    style Fase1 fill:#d4edda,stroke:#28a745
    style Fase2 fill:#d4edda,stroke:#28a745
    style Fase3 fill:#d4edda,stroke:#28a745
    style Fase4 fill:#d4edda,stroke:#28a745
    style Fase5 fill:#fff3cd,stroke:#ffc107,stroke-width:2px
```

---

## 2. Síntese das Entregas Ativas

- **Núcleo Científico (`XCUT-02`):** `core`, `metrics`, `data`, `features` (estatística/seleção), `models`, `tuning`, `validation`, `stages`, `orchestration` e `statistics` operam 100% em Python stdlib + NumPy, com `matplotlib>=3.7.0` restrito à renderização visual (`features/visualization.py`, `reporting/figures.py` — `AD-033`) e `pandas>=2.0.0` restrito à preparação tabular (`reporting/tables.py` — `AD-034`).
- **Evoluções `M8`–`M12` integradas:** estabilização de contratos e Nested CV `ADR-003` (`M8`), imputação/codificação intra-fold e `FINAL_HOLDOUT` (`M9`), visualização científica Matplotlib e relatórios `pt-BR` (`M10`), `train_metrics` opt-in (`M11.1`), KS drift e resíduos OOF via API Python (`M11.2`), caracterização estrutural ampliada / `dataset_meta_features` (`M11.3`), `PLANNED_PAIRS`/Pareto + `inner_fold_cache` + `ProcessPoolExecutor` (`M11.4`), e consolidação documental + exports públicos (`M12`).
- **Marcos finais planejados para fechamento da Onda 1 (ordem priorizada: `M18` → `M13` → `M15`, em [`ROADMAP_EVOLUCAO.md`](./ROADMAP_EVOLUCAO.md#44b-marcos-finais-planejados-para-conclusão-da-onda-1-m13m15-m17)):**
  1. **`M14` (`SPEC-EXP-VIS` — `RF1.8`, `RF2.1` Grupo 2) — Concluído, Aprovado e Integrado em `main` (`7423716`):** Visualização exploratória univariada (Etapa 1) e gráficos individuais de relação com o alvo (Etapa 2).
  2. **`M16` (`m16-didactic-guide-parity` — `RNF07`) — Concluído, Aprovado e Integrado em `main` (`1474fb8`):** Roteiro didático completo Python/CLI e referência completa de configurações.
  3. **`M17` (`RNF07`) — Concluído, Aprovado e Integrado em `main` (`83fdd48`):** Consolidação e enxugamento da documentação do pesquisador em 5 arquivos principais na raiz de `docs/` (`docs/README.md`, `guia_pratico_6_etapas.md`, `guia_resultados_estatistica.md`, `referencia_cli_configuracoes.md`, `referencia_api_python.md`) + `REFERENCIAS_E_FUNDAMENTACAO.md`, removendo duplicatas e `docs/guias_praticos/`.
  4. **`M18` (Enxugamento de `docs/engenharia_software/`) — Próximo Marco Prioritário:** Reduzir `docs/engenharia_software/` de 8 para 4 arquivos essenciais (`ESPECIFICACAO_REQUISITOS.md`, `ARQUITETURA_E_CONTRATOS.md`, `PROCESSO_DE_ACEITE_DE_MARCOS.md` e `ROADMAP_EVOLUCAO.md`), removendo os 4 redundantes da árvore ativa e atualizando links internos sem alterar `.specs/` nem `src/`.
  5. **`M13` (`VAL-ENH-008`):** Exposição CLI de `--check-ks-drift` e `--analyze-oof-residuals` (`expml stats run` e `expml quickrun`).
  6. **`M15` (`VAL-ENH-009` — `RF4.4`):** Controle de threads internas por modelo (`inner_model_threads`) via `n_jobs` de estimadores e variáveis de ambiente BLAS/OpenMP em workers de `ProcessPoolExecutor`.
- **Validação externa:** Homologação científica pelo pesquisador em dados reais (`TA-POS.4` / `CA02`).

---

## 3. Ponteiros Rápidos de Governança

- Para o detalhamento histórico marco a marco (`M1` a `M12`) e contagens de testes, consulte [`PROCESSO_DE_ACEITE_DE_MARCOS.md`](./PROCESSO_DE_ACEITE_DE_MARCOS.md#5-situação-atual-dos-marcos).
- Para decisões arquiteturais ativas (`AD-001` a `AD-043`), consulte [`.specs/STATE.md`](../../.specs/STATE.md).
