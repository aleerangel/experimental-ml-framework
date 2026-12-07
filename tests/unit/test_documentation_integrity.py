"""Testes automatizados em 5 níveis para integridade documental (TA-POS.2 / DOC-06).

Níveis validados:
1. Integridade de links relativos Markdown e âncoras internas;
2. Validação sintática via `ast.parse` de blocos Python (excluindo `# conceptual`);
3. Resolução estática AST de imports de `experimental_ml.*` contra a API pública;
4. Validação léxica de comandos `expml` em blocos shell contra os subcomandos reais;
5. Execução ponta a ponta (smoke test) de blocos marcados com `# executable-smoke-test`.
"""

from __future__ import annotations

import ast
import importlib
from pathlib import Path
import re
import shlex
import unicodedata

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"
README_PATH = REPO_ROOT / "README.md"

VALID_EXPML_COMMANDS: dict[str, set[str]] = {
    "data": {"profile", "sanitize"},
    "partition": {"build", "verify"},
    "features": {"explore", "scenarios", "verify"},
    "models": {"validate", "verify"},
    "run": {"start", "resume", "status", "verify"},
    "stats": {"run", "status", "verify"},
    "report": {"generate", "export", "verify"},
}

PUBLIC_PACKAGES: set[str] = {
    "core",
    "data",
    "metrics",
    "features",
    "models",
    "tuning",
    "validation",
    "orchestration",
    "statistics",
    "reporting",
    "stages",
}

_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
_FENCE_RE = re.compile(r"```([a-zA-Z0-9_-]*)\n(.*?)```", re.DOTALL)
_HEADING_RE = re.compile(r"^#{1,6}\s+(.+)$", re.MULTILINE)


def _iter_markdown_files() -> list[Path]:
    files: list[Path] = []
    if README_PATH.is_file():
        files.append(README_PATH)
    if DOCS_DIR.is_dir():
        files.extend(sorted(DOCS_DIR.rglob("*.md")))
    return files


def _slugify_github_anchor(heading_text: str) -> str:
    """Converte título Markdown em âncora GitHub Flavored Markdown aproximada."""
    cleaned = re.sub(r"`([^`]*)`", r"\1", heading_text).strip().lower()
    cleaned = unicodedata.normalize("NFKC", cleaned)
    # Remove pontuação mantendo letras unicode, dígitos, espaços e hífens
    out_chars: list[str] = []
    for ch in cleaned:
        if ch.isalnum() or ch in (" ", "-", "_"):
            out_chars.append(ch)
    slug = "".join(out_chars).replace(" ", "-")
    return slug


def _extract_anchors(md_path: Path) -> set[str]:
    text = md_path.read_text(encoding="utf-8")
    # Remove blocos de código antes de extrair cabeçalhos
    text_no_code = _FENCE_RE.sub("", text)
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    for match in _HEADING_RE.finditer(text_no_code):
        base = _slugify_github_anchor(match.group(1))
        if not base:
            continue
        idx = counts.get(base, 0)
        counts[base] = idx + 1
        anchors.add(base if idx == 0 else f"{base}-{idx}")
    return anchors


def _strip_code_fences(text: str) -> str:
    return _FENCE_RE.sub("", text)


def test_markdown_links_and_anchors_valid() -> None:
    """Nível 1: Todos os links relativos e âncoras em README.md e docs/ devem existir."""
    md_files = _iter_markdown_files()
    assert md_files, "Nenhum arquivo Markdown encontrado para validação."

    broken_links: list[str] = []
    anchor_cache: dict[Path, set[str]] = {}

    for md_file in md_files:
        content = _strip_code_fences(md_file.read_text(encoding="utf-8"))
        for match in _LINK_RE.finditer(content):
            raw_target = match.group(1).strip()
            if not raw_target or raw_target.startswith(("http://", "https://", "mailto:")):
                continue
            # Remove título opcional entre aspas no link
            target_part = raw_target.split()[0]
            if "#" in target_part:
                file_part, anchor_part = target_part.split("#", 1)
            else:
                file_part, anchor_part = target_part, ""

            if not file_part:
                target_path = md_file
            else:
                if file_part.startswith("file://"):
                    continue
                target_path = (md_file.parent / file_part).resolve()

            if not target_path.exists():
                broken_links.append(f"{md_file.relative_to(REPO_ROOT)} -> {raw_target} (destino ausente)")
                continue

            if anchor_part and target_path.is_file() and target_path.suffix == ".md":
                if re.match(r"^L\d+(?:-L?\d+)?$", anchor_part):
                    continue
                if target_path not in anchor_cache:
                    anchor_cache[target_path] = _extract_anchors(target_path)
                if anchor_part not in anchor_cache[target_path]:
                    broken_links.append(
                        f"{md_file.relative_to(REPO_ROOT)} -> {raw_target} (âncora '#{anchor_part}' ausente)"
                    )

    assert not broken_links, "Links quebrados encontrados:\n" + "\n".join(broken_links)


def test_python_snippets_ast_and_public_imports() -> None:
    """Níveis 2 e 3: Blocos Python válidos via AST e imports públicos de experimental_ml reais."""
    md_files = _iter_markdown_files()
    syntax_errors: list[str] = []
    import_errors: list[str] = []

    for md_file in md_files:
        text = md_file.read_text(encoding="utf-8")
        rel_name = str(md_file.relative_to(REPO_ROOT))
        for block_idx, match in enumerate(_FENCE_RE.finditer(text), start=1):
            lang = match.group(1).strip().lower()
            code = match.group(2)
            if lang != "python":
                continue
            first_line = code.lstrip().splitlines()[0] if code.strip() else ""
            if "# conceptual" in first_line or "# pseudocode" in first_line:
                continue

            try:
                tree = ast.parse(code, filename=f"{rel_name}#block-{block_idx}")
            except SyntaxError as exc:
                syntax_errors.append(f"{rel_name} bloco {block_idx}: {exc}")
                continue

            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    if node.module == "experimental_ml":
                        pkg = importlib.import_module("experimental_ml")
                        for alias in node.names:
                            if alias.name != "*" and not hasattr(pkg, alias.name):
                                import_errors.append(
                                    f"{rel_name} bloco {block_idx}: símbolo '{alias.name}' ausente em experimental_ml"
                                )
                    elif node.module.startswith("experimental_ml."):
                        parts = node.module.split(".")
                        subpkg = parts[1]
                        if subpkg not in PUBLIC_PACKAGES:
                            import_errors.append(
                                f"{rel_name} bloco {block_idx}: subpacote '{subpkg}' não é público"
                            )
                            continue
                        try:
                            mod = importlib.import_module(node.module)
                        except ImportError as exc:
                            import_errors.append(
                                f"{rel_name} bloco {block_idx}: falha ao importar '{node.module}': {exc}"
                            )
                            continue
                        for alias in node.names:
                            if alias.name != "*" and not hasattr(mod, alias.name):
                                import_errors.append(
                                    f"{rel_name} bloco {block_idx}: '{alias.name}' ausente em '{node.module}'"
                                )

    assert not syntax_errors, "Erros de sintaxe Python:\n" + "\n".join(syntax_errors)
    assert not import_errors, "Erros de imports da API pública:\n" + "\n".join(import_errors)


def test_cli_blocks_and_quickstart_smoke_execution(tmp_path: Path) -> None:
    """Níveis 4 e 5: Validação gramatical real de CLI `expml` via argparse e smoke-test."""
    from experimental_ml.cli.main import build_parser

    parser = build_parser()
    md_files = _iter_markdown_files()
    cli_errors: list[str] = []
    smoke_blocks: list[tuple[str, str]] = []

    for md_file in md_files:
        text = md_file.read_text(encoding="utf-8")
        rel_name = str(md_file.relative_to(REPO_ROOT))
        for block_idx, match in enumerate(_FENCE_RE.finditer(text), start=1):
            lang = match.group(1).strip().lower()
            body = match.group(2)

            if lang in {"bash", "sh", "console"}:
                for line in body.splitlines():
                    stripped = line.strip()
                    if not stripped or stripped.startswith("#"):
                        continue
                    if stripped.startswith("$ "):
                        stripped = stripped[2:].strip()
                    try:
                        tokens = shlex.split(stripped)
                    except ValueError:
                        continue
                    if not tokens:
                        continue
                    if tokens[0] == "expml":
                        if len(tokens) < 2 or tokens[1] in {"--help", "-h", "--version"}:
                            continue
                        try:
                            parser.parse_args(tokens[1:])
                        except SystemExit as exc:
                            if exc.code != 0:
                                cli_errors.append(
                                    f"{rel_name} bloco {block_idx}: comando CLI inválido '{stripped}'"
                                )

            if lang == "python" and "# executable-smoke-test" in body:
                smoke_blocks.append((f"{rel_name}#block-{block_idx}", body))

    assert not cli_errors, "Comandos CLI inválidos encontrados:\n" + "\n".join(cli_errors)

    for label, code in smoke_blocks:
        exec_globals: dict[str, object] = {"__name__": "__main__", "SMOKE_TMP_DIR": tmp_path}
        try:
            compiled = compile(code, label, "exec")
            exec(compiled, exec_globals)
        except Exception as exc:
            pytest.fail(f"Falha ao executar smoke-test '{label}': {exc}")


def test_readme_lean_structure_and_pointers() -> None:
    """Nível estrutural (Check C4): README.md enxuto, sem código Python e com ponteiros úteis."""
    content = README_PATH.read_text(encoding="utf-8")
    lines = content.splitlines()
    assert len(lines) <= 160, f"README.md deve ser enxuto (<= 160 linhas), possui {len(lines)}."
    assert "```python" not in content, "README.md não deve conter blocos de código Python."
    for required_target in (
        "docs/README.md",
        "docs/engenharia_software/ARQUITETURA_E_CONTRATOS.md",
        "docs/REFERENCIAS_E_FUNDAMENTACAO.md",
        "Alexandre Rangel",
        "Licença MIT",
    ):
        assert required_target in content, f"README.md deve apontar para '{required_target}'."


def test_m16_didactic_guide_covers_all_stages_and_dirs() -> None:
    """M16/M17 (RNF07): Guia prático consolidado cobre Etapas 1..6 em Python e CLI + 8 pastas."""
    guide_path = DOCS_DIR / "guia_pratico_6_etapas.md"
    assert guide_path.is_file(), "Guia guia_pratico_6_etapas.md ausente."
    text = guide_path.read_text(encoding="utf-8")

    for stage_hdr in ("Etapa 1:", "Etapa 2:", "Etapa 3:", "Etapa 4A:", "Etapa 4B:", "Etapa 5:", "Etapa 6:"):
        assert stage_hdr in text, f"Seção obrigatória ausente no roteiro: '{stage_hdr}'"

    for dir_name in (
        "data/",
        "configuration/",
        "partitions/",
        "runs/",
        "statistics/",
        "reports/",
        "figures/",
        "reproducibility/",
    ):
        assert dir_name in text, f"Diretório '{dir_name}' não explicado no roteiro."

    assert text.count("Script Python") >= 7
    assert text.count("CLI (`expml`)") >= 7
    assert text.count("Parar e inspecionar") >= 7
    assert "# executable-smoke-test" in text


def test_m16_config_reference_covers_all_required_contracts() -> None:
    """M16/M17 (RNF07): Referência consolidada cobre as 13 configurações e os 8 diretórios."""
    ref_path = DOCS_DIR / "referencia_cli_configuracoes.md"
    assert ref_path.is_file(), "Referência referencia_cli_configuracoes.md ausente."
    text = ref_path.read_text(encoding="utf-8")

    required_tokens = (
        "DatasetSchemaSpec",
        "schema.json",
        "CsvFormatSpec",
        "csv_format",
        "ProfileConfig",
        "PreparationPlan",
        "PreparationRule",
        "rules.json",
        "DEFER_INTRA_FOLD",
        "top_n",
        "columns",
        "all",
        "no_plots",
        "FeatureScenario",
        "scenarios.json",
        "ModelSpec",
        "models.json",
        "TwoLayerPreprocessingSpec",
        "HyperparameterSearchSpec",
        "PartitionConfig",
        "partition.json",
        "run_experiment_matrix",
        "expml run",
        "ComparisonSpec",
        "stats_config.json",
        "ReportContentSelection",
        "expml report",
        "data/",
        "configuration/",
        "partitions/",
        "runs/",
        "statistics/",
        "reports/",
        "figures/",
        "reproducibility/",
    )
    missing = [tok for tok in required_tokens if tok not in text]
    assert not missing, f"Contratos ausentes em configuracoes_completas.md: {missing}"


def test_m16_cli_parser_and_docs_parity() -> None:
    """M16/M17 (RNF07): Paridade estrita entre build_parser() e referencia_cli_configuracoes.md."""
    import argparse
    from experimental_ml.cli.main import build_parser

    parser = build_parser()
    catalogo = (DOCS_DIR / "referencia_cli_configuracoes.md").read_text(encoding="utf-8")

    top_sub = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    for cmd_name, sub_p in top_sub.choices.items():
        nested = [a for a in sub_p._actions if isinstance(a, argparse._SubParsersAction)]
        if not nested:
            assert f"expml {cmd_name}" in catalogo, f"Comando 'expml {cmd_name}' ausente em referencia_cli_configuracoes.md"
        else:
            for sub_name in nested[0].choices:
                assert (
                    f"expml {cmd_name} {sub_name}" in catalogo
                ), f"Subcomando 'expml {cmd_name} {sub_name}' ausente em referencia_cli_configuracoes.md"


def test_m17_consolidated_docs_layout_and_cleanup() -> None:
    """M17 (CONS-01, CONS-02): Exatamente 5 docs do pesquisador + REFERENCIAS na raiz e pastas legadas removidas."""
    expected_root_md = {
        "README.md",
        "guia_pratico_6_etapas.md",
        "guia_resultados_estatistica.md",
        "referencia_cli_configuracoes.md",
        "referencia_api_python.md",
        "REFERENCIAS_E_FUNDAMENTACAO.md",
    }
    actual_root_md = {p.name for p in DOCS_DIR.glob("*.md")}
    assert actual_root_md == expected_root_md, (
        f"Esperado {sorted(expected_root_md)} na raiz de docs/, encontrado {sorted(actual_root_md)}"
    )

    for legacy_dir in ("guia", "referencia", "guias_praticos"):
        assert not (DOCS_DIR / legacy_dir).exists(), f"Pasta legada 'docs/{legacy_dir}/' deve ser removida no M17."

    nb_text = (REPO_ROOT / "notebooks" / "03_tour_6_etapas.ipynb").read_text(encoding="utf-8")
    assert "docs/guia/" not in nb_text
    assert "../docs/guia_pratico_6_etapas.md" in nb_text


def test_m17_zero_src_changes() -> None:
    """M17 (CONS-05): Garante zero alterações em src/ no diff main..HEAD na branch documental M17."""
    import subprocess

    branch = subprocess.check_output(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        cwd=REPO_ROOT,
        text=True,
    ).strip()
    if not branch.startswith("docs/m17-"):
        return

    out = subprocess.check_output(
        ["git", "diff", "--name-only", "main..HEAD", "--", "src/"],
        cwd=REPO_ROOT,
        text=True,
    ).strip()
    assert not out, f"Alterações inesperadas em src/: {out}"


def test_m18_engineering_docs_layout_and_cleanup() -> None:
    """M18 (ENG-01, ENG-02): docs/engenharia_software/ contém exatamente os 4 arquivos essenciais."""
    eng_dir = DOCS_DIR / "engenharia_software"
    expected = {
        "ESPECIFICACAO_REQUISITOS.md",
        "ARQUITETURA_E_CONTRATOS.md",
        "PROCESSO_DE_ACEITE_DE_MARCOS.md",
        "ROADMAP_EVOLUCAO.md",
    }
    actual = {p.name for p in eng_dir.iterdir() if p.is_file()}
    assert actual == expected, f"Esperado {sorted(expected)} em docs/engenharia_software/, encontrado {sorted(actual)}"


def test_m18_constraints_and_state_untouched() -> None:
    """M18 (ENG-03): PROCESSO_DE_ACEITE_DE_MARCOS.md preservado; checks de diff main..HEAD restritos à branch M18."""
    import subprocess

    assert (DOCS_DIR / "engenharia_software" / "PROCESSO_DE_ACEITE_DE_MARCOS.md").is_file()
    branch = subprocess.check_output(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        cwd=REPO_ROOT,
        text=True,
    ).strip()
    if not branch.startswith("docs/m18-"):
        return

    changed = subprocess.check_output(
        ["git", "diff", "--name-only", "main..HEAD", "--", ".specs/STATE.md", "src/"],
        cwd=REPO_ROOT,
        text=True,
    ).strip()
    assert not changed, f"Arquivos protegidos alterados: {changed}"

    feat_changed = subprocess.check_output(
        ["git", "diff", "--name-only", "main..HEAD", "--", ".specs/features/"],
        cwd=REPO_ROOT,
        text=True,
    ).splitlines()
    unexpected_feat = [
        p for p in feat_changed if p and not p.startswith(".specs/features/m18-engineering-docs-consolidation/")
    ]
    assert not unexpected_feat, f"Diretórios históricos em .specs/features/ alterados: {unexpected_feat}"


def test_m18_roadmap_preserves_open_items_and_ca02() -> None:
    """M18 (ENG-04): ROADMAP_EVOLUCAO.md preserva pendências M13, M15, Onda 2 e CA02."""
    roadmap = (DOCS_DIR / "engenharia_software" / "ROADMAP_EVOLUCAO.md").read_text(encoding="utf-8")
    for token in ("M13", "VAL-ENH-008", "D2", "M15", "RF4.4", "Onda 2", "CA02"):
        assert token in roadmap, f"Item obrigatório '{token}' ausente em ROADMAP_EVOLUCAO.md"


