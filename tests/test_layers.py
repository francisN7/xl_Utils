"""Contrato de camadas (ADR 0002): quem pode importar quem, e sem ciclos.

Lê os arquivos com ``ast`` e não importa nada do app. Contam todos os imports,
inclusive os de dentro de função e os de ``TYPE_CHECKING``.
"""

from __future__ import annotations

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
PACKAGE = "xl_utils"

# Camada → o que ela não pode importar (camadas do próprio pacote e `flet`).
FORBIDDEN: dict[str, frozenset[str]] = {
    "core": frozenset({"shared", "controllers", "ui", "flet"}),
    "controllers": frozenset({"ui", "flet"}),
    "shared": frozenset({"ui", "controllers", "flet"}),
}

# Ciclos só de tipo (S41e): `tool_*` importa `ToolLayout` sob `TYPE_CHECKING`.
# Lista fechada: par novo falha.
TYPE_ONLY_CYCLES: frozenset[tuple[str, str]] = frozenset(
    (f"xl_utils.ui.components.tool_{name}", "xl_utils.ui.components.tool_layout")
    for name in ("busy", "inputs", "run", "save", "drive_save")
)

Edge = tuple[str, str, bool]  # (origem, destino, só em tempo de tipo)


def _modules(src: Path, package: str) -> dict[str, Path]:
    """Nome pontilhado → arquivo, para todo ``.py`` do pacote."""
    found: dict[str, Path] = {}
    for path in sorted((src / package).rglob("*.py")):
        parts = list(path.relative_to(src).with_suffix("").parts)
        if parts[-1] == "__init__":
            parts.pop()
        found[".".join(parts)] = path
    return found


def _is_type_checking(test: ast.expr) -> bool:
    return (isinstance(test, ast.Name) and test.id == "TYPE_CHECKING") or (
        isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"
    )


def _walk(node: ast.AST, type_only: bool):
    """Gera cada import com a marca de ``if TYPE_CHECKING``."""
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.Import | ast.ImportFrom):
            yield child, type_only
        elif isinstance(child, ast.If) and _is_type_checking(child.test):
            for inner in child.body:
                yield from _walk_one(inner, True)
            for inner in child.orelse:
                yield from _walk_one(inner, type_only)
        else:
            yield from _walk(child, type_only)


def _walk_one(node: ast.AST, type_only: bool):
    if isinstance(node, ast.Import | ast.ImportFrom):
        yield node, type_only
    else:
        yield from _walk(node, type_only)


def _targets(node: ast.Import | ast.ImportFrom, module: str, is_package: bool):
    """Nomes pontilhados que o import pode alcançar (módulo e submódulos)."""
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    base = node.module or ""
    if node.level:
        parts = module.split(".")
        if not is_package:
            parts = parts[:-1]
        parts = parts[: len(parts) - (node.level - 1)]
        base = ".".join([*parts, *([node.module] if node.module else [])])
    return [base, *(f"{base}.{alias.name}" for alias in node.names)]


def collect_edges(src: Path, package: str) -> tuple[list[Edge], list[tuple[str, str]]]:
    """Arestas entre módulos do pacote e imports externos (módulo, nome)."""
    modules = _modules(src, package)
    edges: list[Edge] = []
    external: list[tuple[str, str]] = []
    for module, path in modules.items():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node, type_only in _walk(tree, False):
            names = _targets(node, module, path.name == "__init__.py")
            internal = [n for n in names if n in modules]
            # `from pkg import x`: se todos os nomes são submódulos, a dependência
            # é neles; senão o pacote base (`__init__`) também conta.
            if isinstance(node, ast.ImportFrom) and len(internal) == len(names):
                internal = internal[1:]
            edges.extend(
                (module, target, type_only) for target in internal if target != module
            )
            # `import a, b` tem vários nomes; `from x import y` só o `x`.
            raw = names if isinstance(node, ast.Import) else names[:1]
            # Nome do próprio pacote que não achou módulo (sem `__init__`, ainda
            # inexistente) segue para a checagem de camada.
            external.extend(
                (module, name)
                for name in raw
                if name.split(".")[0] != package or name not in modules
            )
    return edges, external


def _layer(module: str, package: str) -> str:
    parts = module.split(".")
    return parts[1] if len(parts) > 1 and parts[0] == package else ""


def layer_violations(src: Path, package: str) -> list[str]:
    """Imports que uma camada não pode fazer, um texto por violação."""
    edges, external = collect_edges(src, package)
    found: list[str] = []
    for origin, target, _ in edges:
        layer = _layer(origin, package)
        if _layer(target, package) in FORBIDDEN.get(layer, frozenset()):
            found.append(f"{origin} importa {target}")
    for origin, name in external:
        forbidden = FORBIDDEN.get(_layer(origin, package), frozenset())
        head = name.split(".")[0]
        if (_layer(name, package) if head == package else head) in forbidden:
            found.append(f"{origin} importa {name}")
    return sorted(set(found))


def _components(edges: list[tuple[str, str]]) -> list[list[str]]:
    """Componentes fortemente conexos com mais de um módulo (Tarjan)."""
    graph: dict[str, list[str]] = {}
    for origin, target in edges:
        graph.setdefault(origin, []).append(target)
        graph.setdefault(target, [])
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    found: list[list[str]] = []

    def visit(node: str) -> None:
        index[node] = low[node] = len(index)
        stack.append(node)
        on_stack.add(node)
        for nxt in graph[node]:
            if nxt not in index:
                visit(nxt)
                low[node] = min(low[node], low[nxt])
            elif nxt in on_stack:
                low[node] = min(low[node], index[nxt])
        if low[node] == index[node]:
            group = []
            while True:
                item = stack.pop()
                on_stack.discard(item)
                group.append(item)
                if item == node:
                    break
            if len(group) > 1:
                found.append(sorted(group))

    for node in graph:
        if node not in index:
            visit(node)
    return sorted(found)


def import_cycles(
    src: Path,
    package: str,
    allowed: frozenset[tuple[str, str]] = frozenset(),
) -> list[list[str]]:
    """Ciclos em tempo de execução e ciclos de tipo fora da lista fechada."""
    edges, _ = collect_edges(src, package)
    runtime = [(a, b) for a, b, type_only in edges if not type_only]
    typed = [(a, b) for a, b, _ in edges if (a, b) not in allowed]
    return _components(runtime) + _components(typed)


def test_layers_hold_in_the_real_code() -> None:
    assert layer_violations(SRC, PACKAGE) == []


def test_no_import_cycles_in_the_real_code() -> None:
    assert import_cycles(SRC, PACKAGE, TYPE_ONLY_CYCLES) == []


def test_type_only_cycles_are_the_closed_list() -> None:
    """A lista fechada não envelhece: cada par dela ainda existe de fato."""
    edges, _ = collect_edges(SRC, PACKAGE)
    typed = {(a, b) for a, b, type_only in edges if type_only}
    every = {(a, b) for a, b, _ in edges}
    assert typed >= TYPE_ONLY_CYCLES
    assert {(b, a) for a, b in TYPE_ONLY_CYCLES} <= every  # o outro sentido


def _write(root: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        path = root / "pkg" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def test_contract_fails_when_core_imports_a_higher_layer(tmp_path: Path) -> None:
    _write(
        tmp_path,
        {
            "__init__.py": "",
            "core/__init__.py": "",
            "core/a.py": "from pkg.ui import b\n",
            "ui/__init__.py": "",
            "ui/b.py": "",
        },
    )

    assert layer_violations(tmp_path, "pkg") == ["pkg.core.a importa pkg.ui.b"]


def test_contract_counts_function_level_and_relative_imports(tmp_path: Path) -> None:
    _write(
        tmp_path,
        {
            "__init__.py": "",
            "shared/__init__.py": "",
            "shared/a.py": "def f():\n    from ..ui import b\n",
            "ui/__init__.py": "",
            "ui/b.py": "",
        },
    )

    assert layer_violations(tmp_path, "pkg") == ["pkg.shared.a importa pkg.ui.b"]


def test_contract_sees_every_name_of_a_multi_import(tmp_path: Path) -> None:
    _write(
        tmp_path,
        {
            "__init__.py": "",
            "core/__init__.py": "",
            "core/a.py": "import os, flet\nimport pkg.ui.nova\n",
        },
    )

    assert layer_violations(tmp_path, "pkg") == [
        "pkg.core.a importa flet",
        "pkg.core.a importa pkg.ui.nova",
    ]


def test_contract_fails_when_a_lower_layer_imports_flet(tmp_path: Path) -> None:
    _write(
        tmp_path,
        {
            "__init__.py": "",
            "controllers/__init__.py": "",
            "controllers/a.py": "import flet as ft\n",
        },
    )

    assert layer_violations(tmp_path, "pkg") == ["pkg.controllers.a importa flet"]


def test_contract_fails_on_a_runtime_cycle(tmp_path: Path) -> None:
    _write(
        tmp_path,
        {
            "__init__.py": "",
            "core/__init__.py": "",
            "core/a.py": "from pkg.core import b\n",
            "core/b.py": "from pkg.core import a\n",
        },
    )

    assert import_cycles(tmp_path, "pkg") == [["pkg.core.a", "pkg.core.b"]] * 2


def test_type_only_cycle_needs_the_closed_list(tmp_path: Path) -> None:
    _write(
        tmp_path,
        {
            "__init__.py": "",
            "core/__init__.py": "",
            "core/a.py": (
                "from typing import TYPE_CHECKING\n"
                "if TYPE_CHECKING:\n    from pkg.core import b\n"
            ),
            "core/b.py": "from pkg.core import a\n",
        },
    )

    assert import_cycles(tmp_path, "pkg") == [["pkg.core.a", "pkg.core.b"]]
    allowed = frozenset({("pkg.core.a", "pkg.core.b")})
    assert import_cycles(tmp_path, "pkg", allowed) == []
