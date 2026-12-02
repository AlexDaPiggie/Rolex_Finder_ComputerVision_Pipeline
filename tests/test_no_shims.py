"""Every module has one real path: no compatibility shims."""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {"__pycache__", "node_modules", ".venv", "venv", ".superpowers"}


def _is_shim(path: Path) -> bool:
    source = path.read_text(encoding="utf-8")
    if "sys.modules[__name__] =" in source:
        return True
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    body = [
        node for node in tree.body
        if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))
    ]
    return bool(body) and all(
        isinstance(node, ast.ImportFrom) and any(a.name == "*" for a in node.names)
        for node in body
    )


def find_shims(root: Path) -> list[Path]:
    files = list(root.glob("*.py"))
    for sub in ("src", "deploy"):
        files += (root / sub).rglob("*.py")
    return sorted(
        p for p in files if not SKIP_DIRS.intersection(p.parts) and _is_shim(p)
    )


@pytest.mark.xfail(strict=True, reason="shims removed in Tasks 2-3")
def test_no_shims():
    assert [p.relative_to(ROOT).as_posix() for p in find_shims(ROOT)] == []
