# Engenharia de Software — `experimental-ml-framework`

> **Documento de Registro Executivo do Estado Atual**<br/>
> **Data:** 28 de Novembro de 2026<br/>
> **Repositório:** `experimental-ml-framework`<br/>
> **Fase Atual:** **Validação Contínua do MVP (Onda 1) & Consolidação Documental (`M12`)**<br/>
> **Estado Técnico:** Marcos `M1`–`M11.4` integrados em `main` (**651 testes automatizados**; ressalva CLI `M11.2` registrada em `VAL-ENH-008`)<br/>
> **Fontes Únicas da Verdade (SSOT):**
> - **Histórico de Marcos e Aceite:** [`PROCESSO_DE_ACEITE_DE_MARCOS.md`](./PROCESSO_DE_ACEITE_DE_MARCOS.md#5-situação-atual-dos-marcos)
> - **Arquitetura, Contratos e Layout `src/`:** [`ARQUITETURA_E_CONTRATOS.md`](./ARQUITETURA_E_CONTRATOS.md)
> - **Requisitos (SRS v2.3.0):** [`ESPECIFICACAO_REQUISITOS.md`](./ESPECIFICACAO_REQUISITOS.md)
> - **Auditoria, Validação e Evolução:** [`AUDITORIA_TECNICA_DO_MVP.md`](./AUDITORIA_TECNICA_DO_MVP.md) | [`PLANO_DE_VALIDACAO_DO_MVP.md`](./PLANO_DE_VALIDACAO_DO_MVP.md) | [`REGISTRO_DE_VALIDACAO_DO_MVP.md`](./REGISTRO_DE_VALIDACAO_DO_MVP.md) | [`ROADMAP_EVOLUCAO.md`](./ROADMAP_EVOLUCAO.md)

---

## 1. Etapa Atual no Ciclo de Vida da Engenharia

O projeto encontra-se na **Fase 5: Validação Contínua do MVP (Onda 1)** e **Consolidação Documental (`M12`)**, preparando a entrada controlada na **Segunda Onda (`Onda 2`)** após a homologação científica externa (`TA-POS.4` / `CA02`).

```mermaid
flowchart LR
    Fase1["Fase 1: Auditoria Técnica<br/>(Concluída)"] --> Fase2["Fase 2: Requisitos das 6 Etapas<br/>(Concluída — SRS v2.3.0)"]
    Fase2 --> Fase3["Fase 3: Arquitetura & Contratos<br/>(Concluída — v1.4.0)"]
    Fase3 --> Fase4["Fase 4: MVP M1–M11.4<br/>(Integrado em main — 651 testes)"]
    Fase4 --> Fase5["Fase 5: Consolidação M12 & CA02<br/>(Em Andamento)"]
    
    style Fase1 fill:#d4edda,stroke:#28a745
    style Fase2 fill:#d4edda,stroke:#28a745
    style Fase3 fill:#d4edda,stroke:#28a745
    style Fase4 fill:#d4edda,stroke:#28a745
    style Fase5 fill:#fff3cd,stroke:#ffc107,stroke-width:2px
```

---

## 2. Síntese das Entregas Ativas

- **Núcleo Científico (`XCUT-02`):** `core`, `metrics`, `data`, `features` (estatística/seleção), `models`, `tuning`, `validation`, `stages`, `orchestration` e `statistics` operam 100% em Python stdlib + NumPy, com `matplotlib>=3.7.0` restrito à renderização visual (`features/visualization.py`, `reporting/figures.py` — `AD-033`) e `pandas>=2.0.0` restrito à preparação tabular (`reporting/tables.py` — `AD-034`).
- **Evoluções `M8`–`M11.4` integradas:** estabilização de contratos e Nested CV `ADR-003` (`M8`), imputação/codificação intra-fold e `FINAL_HOLDOUT` (`M9`), visualização científica Matplotlib e relatórios `pt-BR` (`M10`), `train_metrics` opt-in (`M11.1`), KS drift e resíduos OOF via API Python (`M11.2`), caracterização estrutural ampliada / `dataset_meta_features` (`M11.3`), e `PLANNED_PAIRS`/Pareto + `inner_fold_cache` + `ProcessPoolExecutor` (`M11.4`).
- **Pendências explícitas:**
  1. Exposição CLI das flags de `M11.2` (`--check-ks-drift`, `--analyze-oof-residuals`), formalmente adiada (`D2` / `VAL-ENH-008`).
  2. Homologação científica externa pelo pesquisador em dados reais (`TA-POS.4` / `CA02`).

---

## 3. Ponteiros Rápidos de Governança

- Para o detalhamento histórico marco a marco (`M1` a `M12`) e contagens de testes, consulte [`PROCESSO_DE_ACEITE_DE_MARCOS.md`](./PROCESSO_DE_ACEITE_DE_MARCOS.md#5-situação-atual-dos-marcos).
- Para decisões arquiteturais ativas (`AD-001` a `AD-040`), consulte [`.specs/STATE.md`](../../.specs/STATE.md).
