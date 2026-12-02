import ast
from pathlib import Path

ENGINES = Path(__file__).resolve().parents[1] / "src/engines"
HEAVY = {"torch", "torchvision", "transformers"}


def imported_modules(engine: str) -> set[str]:
    folder = ENGINES / engine
    assert folder.is_dir(), f"missing engine package: {engine}"
    found = set()
    for path in folder.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                found.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                found.add(node.module)
    return found


def test_engines_do_not_cross_import():
    fast = imported_modules("fast")
    standard = imported_modules("standard")
    search = imported_modules("watch_search")
    assert not {m for m in fast if m.split(".")[0] in HEAVY}, "fast engine must not import torch or transformers"
    assert not {m for m in standard if m.startswith("src.engines.watch_search")}
    assert not {m for m in search if m.startswith("src.engines.standard")}


def test_old_packages_are_gone():
    root = ENGINES.parent
    assert not (root / "inference").exists() and not (root / "identify").exists()
